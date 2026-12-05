//! Cầu Python — chạy các script trong `skills-v2/_shared/scripts/` và báo tiến trình về UI.
//!
//! Thiết kế:
//! * Mỗi bước là một `Step` khai báo sẵn: script, cờ, cách kiểm tra tiền điều kiện.
//! * `Runner` giữ danh sách tiến trình đang chạy để `cancel` giết được cả cây process
//!   (Python sinh `ffmpeg`/`node` con — chỉ kill pid cha là không đủ).
//! * Mỗi dòng stdout/stderr được phát ra bằng event `pipeline:line`, kèm `step` để UI gom nhóm.
//! * Kết thúc phát `pipeline:done` với mã thoát.
//!
//! Interpreter:
//! * `build_voiceover.py` và `voice_clone.py` **bắt buộc** dùng python của venv
//!   `<voiceclone>/.venv/Scripts/python.exe` (`p.vieneu`; có `vieneu`, `torch`, `soundfile`).
//! * Các script còn lại chỉ cần stdlib + ffmpeg ⇒ dùng python nào cũng được;
//!   ưu tiên venv để đồng nhất, fallback `python` trong PATH.

use std::collections::HashMap;
use std::io::{BufRead, BufReader};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Mutex;

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Emitter};

use crate::config::Paths;

// ---------------------------------------------------------------------------
// Mô tả các bước
// ---------------------------------------------------------------------------

/// Một bước trong dây chuyền dựng video — dùng cho test và cho event.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct Step {
    /// Định danh dùng trong event + UI: `voiceover`, `mix`, `assets`, `cards`, `lint`, `render`, `engine`, `package`, `qa`.
    pub id: String,
    /// Tên hiển thị.
    pub label: String,
}

/// Danh sách bước hợp lệ, theo đúng thứ tự trong `_shared/PIPELINE.md`.
pub const STEPS: &[(&str, &str)] = &[
    ("voiceover", "Sinh giọng đọc"),
    ("mix", "Trộn nhạc + chuẩn hoá −14 LUFS"),
    ("assets", "Tải ảnh/bản đồ thật"),
    ("cards", "Ghép card Vox"),
    ("lint", "Kiểm tra HyperFrames"),
    ("render", "Render MP4"),
    ("package", "Đóng gói output"),
    ("qa", "Kiểm tra thành phẩm"),
];

/// Các bước của họ stickman: engine Python của preset tự dựng MP4 từ
/// storyboard (schema riêng, không qua HTML), nên cụm `cards`/`lint`/
/// `render` của HyperFrames được thay bằng một bước `engine` ở vị trí
/// của `render`.
pub const STICKMAN_STEPS: &[(&str, &str)] = &[
    ("voiceover", "Sinh giọng đọc"),
    ("mix", "Trộn nhạc + chuẩn hoá −14 LUFS"),
    ("assets", "Tải ảnh/bản đồ thật"),
    ("engine", "Dựng hình stickman"),
    ("package", "Đóng gói output"),
    ("qa", "Kiểm tra thành phẩm"),
];

/// Các bước của họ blueprint: engine của preset tự dựng MP4 từ
/// storyboard đã dịch sang schema `scenes` (cầu nối `app_bridge.py`
/// trong preset lo phần dịch), nên cụm `cards`/`lint`/`render` cũng
/// được thay bằng một bước `engine` như họ stickman.
pub const BLUEPRINT_STEPS: &[(&str, &str)] = &[
    ("voiceover", "Sinh giọng đọc"),
    ("mix", "Trộn nhạc + chuẩn hoá −14 LUFS"),
    ("assets", "Tải ảnh/bản đồ thật"),
    ("engine", "Dựng hình blueprint"),
    ("package", "Đóng gói output"),
    ("qa", "Kiểm tra thành phẩm"),
];

/// Các bước của họ Bds: chỉ một bước `engine` — engine của preset chạy
/// trọn gói (bảng INPUT.md → bản đồ → giọng → nhạc → render → đóng gói)
/// và tự chạy `qa_video.py` ở bước cuối của nó (dạng khuyến nghị, log
/// nằm trong bước engine). Không thêm bước `qa` của app: tiêu chí nhịp
/// đọc/hình tĩnh của nó hiệu chỉnh cho timeline họ cards, áp lên cảnh
/// bản đồ vệ tinh của preset này chỉ sinh báo động oan.
pub const BDS_STEPS: &[(&str, &str)] = &[("engine", "Dựng video bất động sản")];

/// Các bước của họ Finpath: `build_voiceover.py` sinh `assets/vo.wav` +
/// `assets/timing.json`, sau đó `finpath_engine.py render --fetch` tự tải ảnh/bản đồ,
/// render từng cảnh 9:16 có cache, trộn nhạc + SFX −14 LUFS và xuất MP4 trực tiếp.
pub const FINPATH_STEPS: &[(&str, &str)] = &[
    ("voiceover", "Sinh giọng đọc"),
    ("engine", "Dựng hình Finpath"),
    ("qa", "Kiểm tra thành phẩm"),
];

/// Các bước của họ HTML compiler riêng (chronicle, dossier, geo-map, chibi,
/// pro-editorial/geobrief/geostory): chạy compiler HTML gốc của preset trước
/// `assets` để sinh `assets.json` + `index.html`, rồi đi qua HyperFrames.
pub const HTML_COMPILER_STEPS: &[(&str, &str)] = &[
    ("voiceover", "Sinh giọng đọc"),
    ("mix", "Trộn nhạc + chuẩn hoá −14 LUFS"),
    ("engine", "Biên dịch HTML preset"),
    ("assets", "Tải ảnh/bản đồ thật"),
    ("lint", "Kiểm tra HyperFrames"),
    ("render", "Render MP4"),
    ("package", "Đóng gói output"),
    ("qa", "Kiểm tra thành phẩm"),
];

fn steps_of(list: &[(&str, &str)]) -> Vec<Step> {
    list.iter()
        .map(|(id, label)| Step {
            id: (*id).to_string(),
            label: (*label).to_string(),
        })
        .collect()
}

/// Danh sách bước dưới dạng struct (cho UI).
pub fn steps() -> Vec<Step> {
    steps_of(STEPS)
}

/// Họ dây chuyền của một dự án. Nguồn chính là preset đã ghi trong
/// `meta.json` của dự án (scaffold và khâu soạn đều ghi); dự án tạo
/// trước khi có bản ghi đó thì suy từ `storyboard.json` như cũ.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Family {
    /// `cards.py` + HyperFrames (mọi preset không có engine riêng).
    Cards,
    StickmanSplit,
    StickmanStagePan,
    Blueprint,
    /// `bds-review-sales`: engine riêng của preset tự lo toàn bộ từ
    /// `INPUT.md` (bản đồ vệ tinh, giọng, nhạc, render, đóng gói) qua cầu
    /// nối `bds_bridge.py` — không storyboard, không cards.
    Bds,
    /// `finpath-editorial-9x16`: engine Python thuần (`finpath_engine.py`)
    /// dựng 9:16 trực tiếp từ `storyboard.json` (`scenes[]`) + `assets/vo.wav`
    /// + `assets/timing.json`, tự tải ảnh/bản đồ và trộn nhạc −14 LUFS.
    Finpath,
    /// `illustrated-geo-route`: engine Python bản đồ minh hoạ 9:16 (`georoute_engine.py`).
    GeoRoute,
    /// Nhóm preset có compiler HTML riêng (`engine/build_*.py`) chạy qua
    /// `html_compiler_bridge.py` rồi render bằng HyperFrames.
    HtmlCompiler,
}

impl Family {
    /// (preset, script engine) của các họ có engine riêng; `None` với họ cards.
    fn engine(self) -> Option<(&'static str, &'static str)> {
        match self {
            Family::StickmanSplit => Some(("stickman-split-comedy", "split_engine.py")),
            Family::StickmanStagePan => Some(("stickman-stage-pan", "stagepan_engine.py")),
            Family::Blueprint => Some(("aigeek-blueprint", "app_bridge.py")),
            Family::GeoRoute => Some(("illustrated-geo-route", "georoute_engine.py")),
            // Bds, Finpath và HtmlCompiler có hợp đồng lệnh riêng — xem `invocation`.
            Family::Bds | Family::Finpath | Family::HtmlCompiler | Family::Cards => None,
        }
    }
}

/// Kiểm tra một preset id có thuộc nhóm HTML compiler riêng không.
fn is_html_compiler_preset(preset: &str) -> bool {
    matches!(
        preset,
        "explained-history-dossier"
            | "explained-history-chronicle"
            | "explained-geo-map"
            | "pro-editorial-9x16"
            | "pro-geobrief-16x9"
            | "pro-geostory-9x16"
            | "explained-oversimplified-chibi"
    )
}

/// Nhận họ từ storyboard đã parse: split-comedy dùng `shots[]`;
/// stage-pan dùng `beats[]` mang `focus`/cảm xúc hai nhân vật và không
/// beat nào có `card` (beat Vox luôn có `card` + `from`/`to`).
pub fn family_of_storyboard(sb: &serde_json::Value) -> Family {
    // Ưu tiên preset ghi trong storyboard (`style` do runner ép = preset id):
    // hai preset stickman phải vào nhánh engine của chúng kể cả khi khâu soạn
    // lỡ xuất storyboard dạng beats của họ cards (ca dự án
    // 2-ba-noi-tro-ke-chuyen-con-di-hoc: style = stickman-split-comedy nhưng
    // beats là card vox -> trước đây rơi vào họ cards và chết ở cả hai đường).
    match sb.get("style").and_then(|v| v.as_str()) {
        Some("stickman-split-comedy") => return Family::StickmanSplit,
        Some("stickman-stage-pan") => return Family::StickmanStagePan,
        Some("aigeek-blueprint") => return Family::Blueprint,
        Some("bds-review-sales") => return Family::Bds,
        Some(
            "finpath-editorial-9x16"
            | "finpath-classic"
            | "terminal-hud"
            | "paper-dossier"
            | "kinetic-brutalist"
            | "cinema-noir"
            | "clean-modern",
        ) => return Family::Finpath,
        _ => {}
    }
    if sb
        .get("scenes")
        .and_then(|v| v.as_array())
        .is_some_and(|scenes| {
            !scenes.is_empty()
                && scenes
                    .iter()
                    .any(|s| s.get("stage").is_some() && s.get("type").is_some())
        })
    {
        return Family::Finpath;
    }
    if sb
        .get("shots")
        .and_then(|v| v.as_array())
        .is_some_and(|shots| !shots.is_empty())
    {
        return Family::StickmanSplit;
    }
    // Beat stage-pan luôn có `speaker` + cảm xúc của hai nhân vật. Beat của
    // illustrated-geo-route cũng mang `focus` nhưng không có speaker/cảm xúc,
    // nên chỉ nhìn `focus` sẽ nhận nhầm geo-route sang engine stage-pan.
    let stage_pan = sb
        .get("beats")
        .and_then(|v| v.as_array())
        .is_some_and(|beats| {
            !beats.is_empty()
                && beats.iter().all(|b| b.get("card").is_none())
                && beats.iter().all(|b| b.get("speaker").is_some())
                && beats
                    .iter()
                    .any(|b| b.get("left_emotion").is_some() || b.get("right_emotion").is_some())
        });
    if stage_pan {
        Family::StickmanStagePan
    } else {
        Family::Cards
    }
}

/// Ghi preset của dự án vào `meta.json` (file mẫu của new-project, giữ
/// nguyên các trường sẵn có). Trả về false nếu không ghi được — định
/// tuyến còn các lớp dự phòng nên lỗi ở đây không chặn tạo dự án.
pub fn record_project_preset(project: &Path, preset: &str) -> bool {
    let path = project.join("meta.json");
    let mut meta = std::fs::read_to_string(&path)
        .ok()
        .and_then(|raw| serde_json::from_str::<serde_json::Value>(&raw).ok())
        .filter(|v| v.is_object())
        .unwrap_or_else(|| serde_json::json!({}));
    meta["preset"] = serde_json::Value::String(preset.to_string());
    let Ok(text) = serde_json::to_string_pretty(&meta) else {
        return false;
    };
    std::fs::write(&path, text + "\n").is_ok()
}

/// Preset đã ghi trong `meta.json` của dự án, nếu có.
pub fn project_preset(project: &Path) -> Option<String> {
    let raw = std::fs::read_to_string(project.join("meta.json")).ok()?;
    let meta: serde_json::Value = serde_json::from_str(&raw).ok()?;
    meta.get("preset")?
        .as_str()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(str::to_string)
}

/// Họ của dự án trên đĩa: preset trong meta là nguồn chính; dự án cũ
/// chưa có bản ghi thì suy từ storyboard, storyboard thiếu/hỏng thì
/// rơi về họ cards.
pub fn family_of_project(project: &Path) -> Family {
    match project_preset(project).as_deref() {
        Some("stickman-split-comedy") => return Family::StickmanSplit,
        Some("stickman-stage-pan") => return Family::StickmanStagePan,
        Some("aigeek-blueprint") => return Family::Blueprint,
        Some("bds-review-sales") => return Family::Bds,
        Some("finpath-editorial-9x16") => return Family::Finpath,
        Some("illustrated-geo-route") => return Family::GeoRoute,
        Some(p) if is_html_compiler_preset(p) => return Family::HtmlCompiler,
        Some(_) => return Family::Cards,
        None => {}
    }
    let Ok(raw) = std::fs::read_to_string(project.join("storyboard.json")) else {
        return Family::Cards;
    };
    let Ok(sb) = serde_json::from_str::<serde_json::Value>(&raw) else {
        return Family::Cards;
    };
    family_of_storyboard(&sb)
}

/// Danh sách bước của một dự án — UI và driver dùng chung một nguồn.
pub fn steps_for_project(project: &Path) -> Vec<Step> {
    match family_of_project(project) {
        Family::Cards => steps(),
        Family::Blueprint => steps_of(BLUEPRINT_STEPS),
        Family::Bds => steps_of(BDS_STEPS),
        Family::Finpath => steps_of(FINPATH_STEPS),
        Family::HtmlCompiler => steps_of(HTML_COMPILER_STEPS),
        _ => steps_of(STICKMAN_STEPS),
    }
}

/// Bước cần python của voiceclone: `voiceover`/`clone` có `torch`,
/// `vieneu`; `engine` của preset (stickman, blueprint) cần
/// `Pillow`/`numpy`/`opencv` — python hệ thống không có các gói này.
fn needs_venv(step: &str) -> bool {
    matches!(step, "voiceover" | "clone" | "engine")
}

/// Script Python của từng bước (tương đối so với `<repo>/skills-v2/_shared/scripts`).
fn script_for(step: &str) -> Option<&'static str> {
    Some(match step {
        "voiceover" => "build_voiceover.py",
        "mix" => "mix_audio.py",
        "assets" => "fetch_assets.py",
        "cards" => "cards.py",
        "package" => "package_output.py",
        "qa" => "qa_video.py",
        _ => return None,
    })
}

// ---------------------------------------------------------------------------
// Phát hiện interpreter
// ---------------------------------------------------------------------------

/// Đường dẫn python của voiceclone, nếu có.
pub fn venv_python(p: &Paths) -> Option<PathBuf> {
    let v = p.vieneu.join(".venv").join("Scripts").join("python.exe");
    v.is_file().then_some(v)
}

/// Python dùng cho một bước. `Err` khi bước đó bắt buộc venv mà venv không có.
pub fn python_for(p: &Paths, step: &str) -> Result<PathBuf, String> {
    if let Some(v) = venv_python(p) {
        return Ok(v);
    }
    if needs_venv(step) {
        return Err(format!(
            "Không tìm thấy python của voiceclone (VieNeu-TTS) tại {}. App tự chuẩn bị runtime ở lần mở đầu — hãy mở lại app và để bước chuẩn bị chạy xong.",
            p.vieneu.join(".venv/Scripts/python.exe").display()
        ));
    }
    Ok(PathBuf::from("python"))
}

/// Thư mục chứa script dùng chung.
pub fn scripts_dir(p: &Paths) -> PathBuf {
    p.repo.join("skills-v2").join("_shared").join("scripts")
}

// ---------------------------------------------------------------------------
// Dựng lệnh cho từng bước (thuần, test được)
// ---------------------------------------------------------------------------

/// Tham số dựng lệnh cho một bước.
#[derive(Clone, Debug, Default)]
pub struct StepArgs {
    /// Thư mục dự án: `<OUTPUT>/<slug>` — OUTPUT ở header là nguồn sự thật duy nhất.
    pub project: PathBuf,
    /// Slug video (tên thư mục trong `output/`).
    pub slug: String,
    /// `assets.json` (bước assets) — mặc định `<project>/assets.json`.
    pub assets_json: Option<PathBuf>,
    /// `script.json` (bước voiceover) — mặc định `<project>/script.json`.
    pub script_json: Option<PathBuf>,
    /// `storyboard.json` (bước cards) — mặc định `<project>/storyboard.json`.
    pub storyboard_json: Option<PathBuf>,
    /// Chất lượng render (`draft` | `standard` | `high`).
    pub quality: String,
    /// Mốc các hồi cho `mix_audio.py`, ví dụ `hook:0,build:12,climax:62,resolve:88`.
    pub acts: Option<String>,
    /// Bảng màu Vox cho `cards.py build --theme` (`vox-yellow`, `vox-noir`…).
    /// Khác `--theme` của `new-project` (chỉ skill có thư mục `themes/` mới nhận).
    pub theme: Option<String>,
}

/// Lệnh cần chạy: chương trình + tham số + thư mục làm việc.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Invocation {
    pub program: String,
    pub args: Vec<String>,
    pub cwd: PathBuf,
    /// Biến môi trường riêng của lệnh (ngoài `apply_env` chung). Dùng cho các
    /// giá trị không được đi qua tầng quoting của cmd/bat — vd đích scaffold.
    pub envs: Vec<(String, String)>,
}

/// Kiểm tra tiền điều kiện của từng bước — trả về thông báo lỗi tiếng Việt nếu thiếu.
pub fn precheck(p: &Paths, step: &str, a: &StepArgs) -> Result<(), String> {
    let project = &a.project;
    if a.slug.trim().is_empty() {
        return Err("Thiếu slug video (tên thư mục trong output/).".into());
    }
    if !matches!(step, "lint" | "render") && !project.is_dir() {
        return Err(format!("Chưa có thư mục dự án: {}", project.display()));
    }
    match step {
        "voiceover" => {
            let s = a
                .script_json
                .clone()
                .unwrap_or_else(|| project.join("script.json"));
            if !s.is_file() {
                return Err(format!(
                    "Chưa có script.json ({}). Cần soạn kịch bản trước khi sinh giọng.",
                    s.display()
                ));
            }
        }
        "mix" => {
            let vo = project.join("assets").join("vo.wav");
            if !vo.is_file() {
                return Err(format!(
                    "Chưa có {}. Chạy bước “Sinh giọng đọc” trước.",
                    vo.display()
                ));
            }
        }
        "cards" | "engine" => {
            // Họ Bds: engine của preset tự lo giọng/nhạc/render từ
            // INPUT.md — tiền điều kiện là bảng nhập liệu, không phải
            // storyboard + vo.wav.
            if step == "engine" && family_of_project(project) == Family::Bds {
                let input = project.join("INPUT.md");
                if !input.is_file() {
                    return Err(format!(
                        "Chưa có INPUT.md ({}). Preset bds-review-sales cần bảng nhập liệu — soạn kịch bản trước để app tạo INPUT.md từ dữ liệu bất động sản.",
                        input.display()
                    ));
                }
                return Ok(());
            }
            let s = a
                .storyboard_json
                .clone()
                .unwrap_or_else(|| project.join("storyboard.json"));
            if !s.is_file() {
                return Err(format!(
                    "Chưa có storyboard.json ({}). Cần dựng kịch bản hình ảnh trước.",
                    s.display()
                ));
            }
            if step == "engine" {
                let vo = project.join("assets").join("vo.wav");
                if !vo.is_file() {
                    return Err(format!(
                        "Chưa có {}. Chạy bước “Sinh giọng đọc” trước.",
                        vo.display()
                    ));
                }
            }
        }
        "qa" => {
            let mp4 = p.output.join(&a.slug).join(format!("{}.mp4", a.slug));
            if !mp4.is_file() {
                return Err(format!("Chưa có video để kiểm tra: {}", mp4.display()));
            }
        }
        _ => {}
    }
    Ok(())
}

/// Dựng `Invocation` cho một bước. Không kiểm tra file — xem [`precheck`].
pub fn invocation(p: &Paths, step: &str, a: &StepArgs) -> Result<Invocation, String> {
    let project = a.project.clone();
    let kit = p.kit.clone();
    let out_mp4 = p
        .output
        .join(&a.slug)
        .join(format!("{}.mp4", a.slug));

    if step == "lint" || step == "render" {
        let mut args = vec![
            "hyperframes".to_string(),
            if step == "lint" { "lint" } else { "render" }.to_string(),
            a.project.display().to_string(),
        ];
        if step == "render" {
            args.push("--output".into());
            // HyperFrames chạy trong editkit ⇒ đường dẫn output phải tuyệt đối.
            args.push(out_mp4.display().to_string());
            let q = if a.quality.trim().is_empty() {
                "standard"
            } else {
                a.quality.trim()
            };
            args.push("-q".into());
            args.push(q.to_string());
        }
        // `npx.cmd` trên Windows để `Command` không cần shell.
        let program = if cfg!(windows) { "npx.cmd" } else { "npx" };
        return Ok(Invocation {
            program: program.to_string(),
            args,
            cwd: kit,
            envs: layout_envs(p),
        });
    }

    if step == "engine" {
        // Họ Bds: engine của preset có hợp đồng lệnh riêng (`run_bds.py`
        // chạy trọn gói từ INPUT.md) — đi qua cầu nối trong
        // `_shared/scripts`, không dùng khung lệnh
        // `full <storyboard> --out --voice` của các họ engine còn lại.
        if family_of_project(&project) == Family::Bds {
            let bridge = scripts_dir(p).join("bds_bridge.py");
            if !bridge.is_file() {
                return Err(format!(
                    "Không thấy cầu nối BĐS: {}",
                    bridge.display()
                ));
            }
            let py = python_for(p, step)?;
            return Ok(Invocation {
                program: py.display().to_string(),
                args: vec![
                    bridge.display().to_string(),
                    a.slug.clone(),
                    "--input".to_string(),
                    project.join("INPUT.md").display().to_string(),
                    "--kit".to_string(),
                    kit.display().to_string(),
                    "--out".to_string(),
                    out_mp4.display().to_string(),
                ],
                cwd: project,
                envs: layout_envs(p),
            });
        }
        if family_of_project(&project) == Family::Finpath {
            let engine_path = p
                .repo
                .join("skills-v2")
                .join("finpath-editorial-9x16")
                .join("scripts")
                .join("finpath_engine.py");
            if !engine_path.is_file() {
                return Err(format!(
                    "Không thấy engine của preset Finpath: {}",
                    engine_path.display()
                ));
            }
            let py = python_for(p, step)?;
            return Ok(Invocation {
                program: py.display().to_string(),
                args: vec![
                    engine_path.display().to_string(),
                    project.display().to_string(),
                    "render".to_string(),
                    "--fetch".to_string(),
                    "--voice".to_string(),
                    project.join("assets").join("vo.wav").display().to_string(),
                    "--out".to_string(),
                    out_mp4.display().to_string(),
                ],
                cwd: project,
                envs: layout_envs(p),
            });
        }
        if family_of_project(&project) == Family::HtmlCompiler {
            let preset = project_preset(&project).ok_or_else(|| {
                "Không xác định được preset trong meta.json cho bước biên dịch HTML.".to_string()
            })?;
            let bridge = scripts_dir(p).join("html_compiler_bridge.py");
            if !bridge.is_file() {
                return Err(format!(
                    "Không thấy cầu nối biên dịch HTML: {}",
                    bridge.display()
                ));
            }
            let py = python_for(p, step)?;
            let mut args = vec![
                bridge.display().to_string(),
                preset,
                project.display().to_string(),
            ];
            if let Some(t) = a.theme.as_deref().filter(|t| !t.trim().is_empty()) {
                args.push("--theme".to_string());
                args.push(t.trim().to_string());
            }
            return Ok(Invocation {
                program: py.display().to_string(),
                args,
                cwd: project,
                envs: layout_envs(p),
            });
        }
        let (preset, script) = family_of_project(&project).engine().ok_or_else(|| {
            "Bước engine chỉ dùng cho preset có engine riêng (stickman, aigeek-blueprint, finpath) — dự án này thuộc họ cards.".to_string()
        })?;
        let engine_path = p
            .repo
            .join("skills-v2")
            .join(preset)
            .join("scripts")
            .join(script);
        if !engine_path.is_file() {
            return Err(format!(
                "Không thấy engine của preset: {}",
                engine_path.display()
            ));
        }
        let py = python_for(p, step)?;
        let sb = a
            .storyboard_json
            .clone()
            .unwrap_or_else(|| project.join("storyboard.json"));
        return Ok(Invocation {
            program: py.display().to_string(),
            args: vec![
                engine_path.display().to_string(),
                "full".to_string(),
                sb.display().to_string(),
                "--out".to_string(),
                out_mp4.display().to_string(),
                "--voice".to_string(),
                project.join("assets").join("vo.wav").display().to_string(),
            ],
            cwd: project,
            envs: layout_envs(p),
        });
    }

    let script = script_for(step)
        .ok_or_else(|| format!("Bước không hợp lệ: {step}"))?;
    let script_path = scripts_dir(p).join(script);
    let py = python_for(p, step)?;

    let mut args = vec![script_path.display().to_string()];

    match step {
        "voiceover" => {
            args.push(a.project.display().to_string());
            args.push(
                a.script_json
                    .clone()
                    .unwrap_or_else(|| project.join("script.json"))
                    .display()
                    .to_string(),
            );
        }
        "mix" => {
            args.push(a.project.display().to_string());
            if let Some(acts) = a.acts.as_ref().filter(|s| !s.trim().is_empty()) {
                args.push("--acts".into());
                args.push(acts.trim().to_string());
            }
        }
        "assets" => {
            args.push(a.project.display().to_string());
            args.push(
                a.assets_json
                    .clone()
                    .unwrap_or_else(|| project.join("assets.json"))
                    .display()
                    .to_string(),
            );
        }
        "cards" => {
            args.push("build".into());
            args.push(a.project.display().to_string());
            args.push(
                a.storyboard_json
                    .clone()
                    .unwrap_or_else(|| project.join("storyboard.json"))
                    .display()
                    .to_string(),
            );
            args.push("--kit".into());
            args.push(kit.display().to_string());
            if let Some(t) = a.theme.as_deref().filter(|t| !t.trim().is_empty()) {
                args.push("--theme".into());
                args.push(t.trim().to_string());
            }
        }
        "package" => {
            args.push(a.project.display().to_string());
            args.push("--slug".into());
            args.push(a.slug.clone());
            // Dự án nay nằm trong OUTPUT (không còn suy được kit/root từ vị trí
            // dự án) — truyền tường minh để package gom đúng chỗ.
            args.push("--out-root".into());
            args.push(p.output.display().to_string());
            args.push("--kit".into());
            args.push(kit.display().to_string());
        }
        "qa" => {
            args.push(out_mp4.display().to_string());
            args.push("--project".into());
            args.push(a.project.display().to_string());
        }
        _ => unreachable!(),
    }

    Ok(Invocation {
        program: py.display().to_string(),
        args,
        cwd: project,
        envs: layout_envs(p),
    })
}

// ---------------------------------------------------------------------------
// Biến môi trường
// ---------------------------------------------------------------------------

/// Bỏ các biến proxy (chữ thường và chữ HOA) — trên Windows cả hai cùng tồn tại và
/// `reqwest`/`urllib` sẽ chọn ngẫu nhiên một cái; proxy hỏng làm tải ảnh treo.
const PROXY_VARS: &[&str] = &[
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "NO_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
    "no_proxy",
];

/// Env bố cục cho tiến trình con: gốc layout đang dùng (script Python đọc
/// `VIDSKILL_ROOT` thay cho khóa cứng đường dẫn) + `HF_HOME` trỏ vào models
/// của runtime khi models thật sự nằm ở đó.
pub fn layout_envs(p: &Paths) -> Vec<(String, String)> {
    let mut out = Vec::new();
    let root = if p.bundled.is_some() {
        p.repo.clone()
    } else {
        p.root.clone()
    };
    out.push(("VIDSKILL_ROOT".to_string(), root.display().to_string()));
    if let Some(m) = p.models_dir() {
        out.push(("HF_HOME".to_string(), m.display().to_string()));
    }
    out
}

/// Ép Python in UTF-8 và không đệm stdout (để log chảy về theo thời gian thực).
pub fn apply_env(cmd: &mut Command) {
    for k in PROXY_VARS {
        cmd.env_remove(k);
    }
    cmd.env("PYTHONIOENCODING", "utf-8")
        .env("PYTHONUTF8", "1")
        .env("PYTHONUNBUFFERED", "1")
        .env("FORCE_COLOR", "0")
        .env("NO_COLOR", "1");
}

/// Đặt cờ CREATE_NO_WINDOW (Windows) cho một `Command`: tiến trình con không
/// nháy cửa sổ console đen khi chạy. Mọi điểm spawn phía backend đều qua đây;
/// no-op trên hệ điều hành khác.
pub fn hide_console(cmd: &mut Command) {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000);
    }
    #[cfg(not(windows))]
    let _ = cmd;
}

// ---------------------------------------------------------------------------
// Runner — chạy, phát log, huỷ
// ---------------------------------------------------------------------------

/// Một dòng log phát về UI.
#[derive(Clone, Debug, Serialize)]
pub struct LineEvent {
    pub run_id: String,
    pub step: String,
    pub stream: String,
    pub text: String,
}

/// Kết thúc một bước.
#[derive(Clone, Debug, Serialize)]
pub struct DoneEvent {
    pub run_id: String,
    pub step: String,
    pub code: Option<i32>,
    pub cancelled: bool,
    pub secs: f64,
}

/// Quản lý tiến trình đang chạy theo `run_id`.
#[derive(Default)]
pub struct Runner {
    next: AtomicU64,
    alive: Mutex<HashMap<String, u32>>,
}

impl Runner {
    pub fn new() -> Self {
        Self::default()
    }

    /// Cấp `run_id` mới.
    pub fn new_run_id(&self) -> String {
        let n = self.next.fetch_add(1, Ordering::SeqCst) + 1;
        format!("r{n}")
    }

    /// Huỷ tiến trình (và cây con) theo `run_id`. Trả về `true` nếu có tiến trình để huỷ.
    pub fn cancel(&self, run_id: &str) -> bool {
        let map = match self.alive.lock() {
            Ok(m) => m,
            Err(_) => return false,
        };
        match map.get(run_id).copied() {
            Some(pid) => kill_tree(pid),
            None => false,
        }
    }

    fn register(&self, run_id: &str, pid: u32) {
        if let Ok(mut m) = self.alive.lock() {
            m.insert(run_id.to_string(), pid);
        }
    }

    fn unregister(&self, run_id: &str) {
        if let Ok(mut m) = self.alive.lock() {
            m.remove(run_id);
        }
    }

}

/// Giết cả cây tiến trình. Windows dùng `taskkill /T /F`; Unix dùng `kill` nhóm process.
pub fn kill_tree(pid: u32) -> bool {
    #[cfg(windows)]
    {
        let mut cmd = Command::new("taskkill");
        cmd.args(["/PID", &pid.to_string(), "/T", "/F"]);
        cmd.stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());
        // CREATE_NO_WINDOW qua helper chung — không nháy cửa sổ đen.
        hide_console(&mut cmd);
        cmd.status().map(|s| s.success()).unwrap_or(false)
    }
    #[cfg(not(windows))]
    {
        Command::new("kill")
            .args(["-TERM", &format!("-{pid}")])
            .status()
            .map(|s| s.success())
            .unwrap_or(false)
    }
}

/// Chạy một lệnh, phát log theo dòng. Trả về mã thoát (`None` nếu bị tín hiệu giết).
pub fn run_streaming(
    app: &AppHandle,
    runner: &Runner,
    run_id: &str,
    step: &str,
    inv: &Invocation,
) -> Result<Option<i32>, String> {
    let started = std::time::Instant::now();

    let mut cmd = Command::new(&inv.program);
    cmd.args(&inv.args)
        .current_dir(&inv.cwd)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    apply_env(&mut cmd);
    for (k, v) in &inv.envs {
        cmd.env(k, v);
    }
    hide_console(&mut cmd);

    let mut child = cmd.spawn().map_err(|e| {
        format!(
            "Không chạy được {}: {e}. Kiểm tra lại cài đặt (python / node).",
            inv.program
        )
    })?;
    let pid = child.id();
    runner.register(run_id, pid);

    let app_out = app.clone();
    let app_err = app.clone();
    let rid_out = run_id.to_string();
    let rid_err = run_id.to_string();
    let st_out = step.to_string();
    let st_err = step.to_string();

    let mut handles = Vec::new();
    if let Some(out) = child.stdout.take() {
        handles.push(std::thread::spawn(move || {
            pump(&app_out, &rid_out, &st_out, "stdout", out);
        }));
    }
    if let Some(err) = child.stderr.take() {
        handles.push(std::thread::spawn(move || {
            pump(&app_err, &rid_err, &st_err, "stderr", err);
        }));
    }

    let status = child.wait();
    for h in handles {
        let _ = h.join();
    }
    runner.unregister(run_id);

    let code = match status {
        Ok(s) => s.code(),
        Err(e) => return Err(format!("Mất kết nối tiến trình: {e}")),
    };

    let secs = started.elapsed().as_secs_f64();
    let _ = app.emit(
        "pipeline:done",
        DoneEvent {
            run_id: run_id.to_string(),
            step: step.to_string(),
            code,
            cancelled: code.is_none(),
            secs,
        },
    );
    Ok(code)
}

fn pump<R: std::io::Read + Send + 'static>(
    app: &AppHandle,
    run_id: &str,
    step: &str,
    stream: &str,
    src: R,
) {
    let reader = BufReader::new(src);
    for line in reader.split(b'\n') {
        let Ok(bytes) = line else { break };
        let text = String::from_utf8_lossy(&bytes).trim_end_matches('\r').to_string();
        if text.is_empty() {
            continue;
        }
        let _ = app.emit(
            "pipeline:line",
            LineEvent {
                run_id: run_id.to_string(),
                step: step.to_string(),
                stream: stream.to_string(),
                text,
            },
        );
    }
}

// ---------------------------------------------------------------------------
// Kiểm tra môi trường (UI gọi lúc khởi động)
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Serialize)]
pub struct EnvReport {
    pub venv_python: Option<String>,
    pub node: Option<String>,
    pub npx: Option<String>,
    pub ffmpeg: Option<String>,
    pub kit_dir: String,
    pub kit_ok: bool,
    pub scripts_ok: bool,
    pub problems: Vec<String>,
}

fn probe(program: &str, arg: &str) -> Option<String> {
    let mut cmd = Command::new(program);
    cmd.arg(arg)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    apply_env(&mut cmd);
    hide_console(&mut cmd);
    let out = cmd.output().ok()?;
    let mut s = String::from_utf8_lossy(&out.stdout).trim().to_string();
    if s.is_empty() {
        s = String::from_utf8_lossy(&out.stderr).trim().to_string();
    }
    let first = s.lines().next().unwrap_or("").trim().to_string();
    (out.status.success() && !first.is_empty()).then_some(first)
}

/// Dò python venv / node / npx / ffmpeg và các thư mục bắt buộc.
pub fn check_env(p: &Paths) -> EnvReport {
    let venv = venv_python(p);
    // Ưu tiên bin/ của runtime (node/ffmpeg đóng gói) trước PATH.
    let bin = p.bin_dir();
    let probe_bin = |name: &str, arg: &str| -> Option<String> {
        if let Some(b) = &bin {
            let exe = b.join(name);
            if exe.is_file() {
                if let Some(v) = probe(&exe.display().to_string(), arg) {
                    return Some(v);
                }
            }
        }
        probe(name.strip_suffix(".exe").unwrap_or(name), arg)
    };
    let node = probe_bin("node.exe", "--version");
    let npx = probe(if cfg!(windows) { "npx.cmd" } else { "npx" }, "--version");
    let ffmpeg = probe_bin("ffmpeg.exe", "-version");

    let kit_ok = p.kit.join("node_modules").is_dir();
    let scripts_ok = scripts_dir(p).join("build_voiceover.py").is_file();

    let mut problems = Vec::new();
    if venv.is_none() {
        problems.push(
            "Thiếu voiceclone/.venv — không sinh được giọng đọc. App tự chuẩn bị runtime ở lần mở đầu; nếu vẫn thiếu, mở lại app để chạy bước chuẩn bị."
                .to_string(),
        );
    }
    if node.is_none() || npx.is_none() {
        problems.push("Thiếu Node.js/npx — không lint/render được. Cài Node 20+.".into());
    }
    if !kit_ok {
        problems.push(format!(
            "Thiếu {} — không render được. App tự chuẩn bị runtime ở lần mở đầu.",
            p.kit.join("node_modules").display()
        ));
    }
    if !scripts_ok {
        problems.push(format!(
            "Không thấy script dùng chung trong {}.",
            scripts_dir(p).display()
        ));
    }
    if ffmpeg.is_none() {
        problems.push("Không thấy ffmpeg trong PATH — mix_audio/qa_video sẽ lỗi.".into());
    }

    EnvReport {
        venv_python: venv.map(|v| v.display().to_string()),
        node,
        npx,
        ffmpeg,
        kit_dir: p.kit.display().to_string(),
        kit_ok,
        scripts_ok,
        problems,
    }
}

// ---------------------------------------------------------------------------
// Tiện ích cho lệnh Tauri
// ---------------------------------------------------------------------------

/// Thư mục dự án của một slug: `<OUTPUT>/<slug>`, với OUTPUT là thư mục
/// người dùng đặt ở header (đã gồm output override trong `Paths::output`).
pub fn project_dir(p: &Paths, slug: &str) -> PathBuf {
    p.output.join(slug)
}

/// `new-project` chỉ nhận `--theme` khi preset có thư mục `themes/` (vd. chronicle,
/// dossier). Riêng `explained-vox-cards` dùng theme của `cards.py` — truyền vào
/// `new-project` sẽ làm nó báo lỗi "Không có màu ... Có:" rồi thoát.
pub fn skill_has_themes(p: &Paths, skill: &str) -> bool {
    p.repo
        .join("skills-v2")
        .join(skill)
        .join("themes")
        .is_dir()
}

/// Tạo thư mục dự án từ template của preset bằng `new-project`.
///
/// `new-project.bat` nhận `<skill> <slug> [--theme=...] [--dest=...]`. Trên
/// Windows gọi `cmd /c` vì file là batch; trên Unix gọi `bash`. `--dest` là
/// `<OUTPUT>/<slug>` để dự án tạo ngay trong OUTPUT ở header.
pub fn new_project_invocation(p: &Paths, skill: &str, slug: &str, theme: Option<&str>) -> Option<Invocation> {
    let dir = scripts_dir(p);
    let mut args: Vec<String> = Vec::new();
    let program = if cfg!(windows) {
        let bat = dir.join("new-project.bat");
        if !bat.is_file() {
            return None;
        }
        args.push("/c".into());
        args.push(bat.display().to_string());
        "cmd".to_string()
    } else {
        let sh = dir.join("new-project.sh");
        if !sh.is_file() {
            return None;
        }
        args.push(sh.display().to_string());
        "bash".to_string()
    };
    args.push(skill.to_string());
    args.push(slug.to_string());
    args.push(format!("--dest={}", p.output.join(slug).display()));
    // Bỏ theme nếu preset không có thư mục themes/ — nếu không new-project sẽ thoát.
    if let Some(t) = theme
        .filter(|t| !t.trim().is_empty())
        .filter(|_| skill_has_themes(p, skill))
    {
        args.push(format!("--theme={}", t.trim()));
    }
    Some(Invocation {
        program,
        args,
        cwd: p.repo.clone(),
        // Đích dự án đi qua env, không chỉ qua tham số --dest: tầng cmd/bat
        // từng làm hỏng quoting khiến ps1 nhận $Dest bọc ngoặc kép.
        envs: {
            let mut e = layout_envs(p);
            e.push((
                "VIDSKILL_PROJECT_DEST".to_string(),
                p.output.join(slug).display().to_string(),
            ));
            e
        },
    })
}

/// Lệnh cho `clone_voice.py`.
///
/// `action` ∈ `list | add | remove | say | gen`. `audio` dùng cho `add`/`gen`;
/// `text` + `out` dùng cho `say`/`gen`; `desc`/`speed`/cờ cắt dùng cho `gen`
/// (trang Upload Giọng — `desc` mang metadata giới tính/miền/phong cách/ngôn ngữ/tốc độ).
#[allow(clippy::too_many_arguments)]
pub fn clone_invocation(
    p: &Paths,
    action: &str,
    name: Option<&str>,
    audio: &[PathBuf],
    text: Option<&str>,
    out_path: Option<&Path>,
    no_denoise: bool,
    desc: Option<&str>,
    speed: Option<f32>,
    trim_silence: bool,
    trim_long: bool,
) -> Result<Invocation, String> {
    let script = scripts_dir(p).join("clone_voice.py");
    if !script.is_file() {
        return Err(format!(
            "Không thấy {}. Cập nhật lại repo vidskill.",
            script.display()
        ));
    }
    if !matches!(action, "list" | "add" | "remove" | "say" | "gen") {
        return Err(format!("Hành động không hợp lệ: {action}"));
    }
    let py = python_for(p, "clone")?;
    let mut args = vec![script.display().to_string(), action.to_string()];

    match action {
        "add" => {
            let n = name.unwrap_or("").trim();
            if n.is_empty() {
                return Err("Hãy đặt tên cho giọng clone.".into());
            }
            if n.chars().count() > 40 {
                return Err("Tên giọng tối đa 40 ký tự.".into());
            }
            if audio.is_empty() {
                return Err("Cần ít nhất 1 file audio mẫu.".into());
            }
            args.push("--name".into());
            args.push(n.to_string());
            args.push("--audio".into());
            for a in audio {
                args.push(a.display().to_string());
            }
            if no_denoise {
                args.push("--no-denoise".into());
            }
        }
        "gen" => {
            let n = name.unwrap_or("").trim();
            if n.is_empty() {
                return Err("Hãy đặt tên cho giọng clone.".into());
            }
            if n.chars().count() > 40 {
                return Err("Tên giọng tối đa 40 ký tự.".into());
            }
            if audio.is_empty() {
                return Err("Cần ít nhất 1 file audio mẫu.".into());
            }
            args.push("--name".into());
            args.push(n.to_string());
            args.push("--audio".into());
            for a in audio {
                args.push(a.display().to_string());
            }
            if let Some(d) = desc.map(str::trim).filter(|d| !d.is_empty()) {
                args.push("--desc".into());
                args.push(d.to_string());
            }
            args.push("--text".into());
            args.push(text.unwrap_or("").to_string());
            args.push("--out".into());
            args.push(
                out_path
                    .ok_or_else(|| "Thiếu đường dẫn file ra cho `gen`.".to_string())?
                    .display()
                    .to_string(),
            );
            if let Some(s) = speed {
                args.push("--speed".into());
                args.push(format!("{s:.2}"));
            }
            if no_denoise {
                args.push("--no-denoise".into());
            }
            if !trim_silence {
                args.push("--no-trim-silence".into());
            }
            if !trim_long {
                args.push("--no-trim-long".into());
            }
        }
        "remove" => {
            args.push("--name".into());
            args.push(name.unwrap_or("").to_string());
        }
        "say" => {
            args.push("--name".into());
            args.push(name.unwrap_or("").to_string());
            args.push("--text".into());
            args.push(text.unwrap_or("").to_string());
            args.push("--out".into());
            args.push(
                out_path
                    .ok_or_else(|| "Thiếu đường dẫn file ra cho `say`.".to_string())?
                    .display()
                    .to_string(),
            );
        }
        _ => {}
    }

    Ok(Invocation {
        program: py.display().to_string(),
        args,
        cwd: p.repo.clone(),
        envs: layout_envs(p),
    })
}

/// Ghi `script.json` vào thư mục dự án (tạo thư mục nếu cần).
pub fn write_script_json(project: &Path, json: &str) -> Result<PathBuf, String> {
    std::fs::create_dir_all(project).map_err(|e| format!("Không tạo được thư mục dự án: {e}"))?;
    let path = project.join("script.json");
    std::fs::write(&path, json.as_bytes())
        .map_err(|e| format!("Không ghi được {}: {e}", path.display()))?;
    Ok(path)
}

/// Đọc `timing.json` (do `build_voiceover.py` sinh) để UI biết tổng thời lượng.
#[derive(Debug, Deserialize, Serialize)]
pub struct Timing {
    pub total: f64,
    pub sentences: Vec<TimingSentence>,
}

#[derive(Debug, Deserialize, Serialize)]
pub struct TimingSentence {
    pub i: u32,
    pub text: String,
    #[serde(default)]
    pub voice: Option<String>,
    pub start: f64,
    pub end: f64,
    #[serde(default)]
    pub pause_after: f64,
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub scene_end: f64,
}

/// Slug hợp lệ: chữ thường, số, `-`, `_`. Chặn `../` và ký tự lạ.
pub fn valid_slug(slug: &str) -> bool {
    !slug.is_empty()
        && slug.len() <= 64
        && slug
            .chars()
            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '-' || c == '_')
}

/// Sinh slug từ chủ đề tiếng Việt: bỏ dấu, hạ chữ thường, nối bằng `-`.
pub fn slugify(input: &str) -> String {
    let mut out = String::new();
    let mut prev_dash = true; // bỏ `-` ở đầu
    for ch in input.chars() {
        let c = deaccent(ch);
        if c.is_ascii_alphanumeric() {
            for lc in c.to_lowercase() {
                out.push(lc);
            }
            prev_dash = false;
        } else if !prev_dash {
            out.push('-');
            prev_dash = true;
        }
        if out.len() >= 48 {
            break;
        }
    }
    let s = out.trim_matches('-').to_string();
    if s.is_empty() {
        "video-moi".to_string()
    } else {
        s
    }
}

/// Sinh slug không trùng với thư mục đã tồn tại trong `output_root`:
/// nếu `<base>` chưa có thì giữ nguyên; đã có thì thử `<base>-2`, `<base>-3`, ...
/// (giữ tổng độ dài <= 64 ký tự đúng quy chuẩn `valid_slug`).
pub fn unique_slug(output_root: &Path, base: &str) -> String {
    let clean = if valid_slug(base) {
        base.to_string()
    } else {
        slugify(base)
    };
    if !output_root.join(&clean).exists() {
        return clean;
    }
    for n in 2..=999u32 {
        let suffix = format!("-{n}");
        let max_base = 64usize.saturating_sub(suffix.len());
        let trimmed = clean
            .chars()
            .take(max_base)
            .collect::<String>()
            .trim_end_matches('-')
            .to_string();
        let cand = format!("{trimmed}{suffix}");
        if !output_root.join(&cand).exists() {
            return cand;
        }
    }
    clean
}

/// Bỏ dấu một ký tự tiếng Việt (giữ nguyên ký tự ASCII và ký tự khác).
pub fn deaccent_for_test(ch: char) -> char {
    deaccent(ch)
}

fn deaccent(ch: char) -> char {
    match ch {
        'a' | 'à' | 'á' | 'ạ' | 'ả' | 'ã' | 'â' | 'ầ' | 'ấ' | 'ậ' | 'ẩ' | 'ẫ' | 'ă' | 'ằ' | 'ắ'
        | 'ặ' | 'ẳ' | 'ẵ' => 'a',
        'A' | 'À' | 'Á' | 'Ạ' | 'Ả' | 'Ã' | 'Â' | 'Ầ' | 'Ấ' | 'Ậ' | 'Ẩ' | 'Ẫ' | 'Ă' | 'Ằ' | 'Ắ'
        | 'Ặ' | 'Ẳ' | 'Ẵ' => 'A',
        'e' | 'è' | 'é' | 'ẹ' | 'ẻ' | 'ẽ' | 'ê' | 'ề' | 'ế' | 'ệ' | 'ể' | 'ễ' => 'e',
        'E' | 'È' | 'É' | 'Ẹ' | 'Ẻ' | 'Ẽ' | 'Ê' | 'Ề' | 'Ế' | 'Ệ' | 'Ể' | 'Ễ' => 'E',
        'i' | 'ì' | 'í' | 'ị' | 'ỉ' | 'ĩ' => 'i',
        'I' | 'Ì' | 'Í' | 'Ị' | 'Ỉ' | 'Ĩ' => 'I',
        'o' | 'ò' | 'ó' | 'ọ' | 'ỏ' | 'õ' | 'ô' | 'ồ' | 'ố' | 'ộ' | 'ổ' | 'ỗ' | 'ơ' | 'ờ' | 'ớ'
        | 'ợ' | 'ở' | 'ỡ' => 'o',
        'O' | 'Ò' | 'Ó' | 'Ọ' | 'Ỏ' | 'Õ' | 'Ô' | 'Ồ' | 'Ố' | 'Ộ' | 'Ổ' | 'Ỗ' | 'Ơ' | 'Ờ' | 'Ớ'
        | 'Ợ' | 'Ở' | 'Ỡ' => 'O',
        'u' | 'ù' | 'ú' | 'ụ' | 'ủ' | 'ũ' | 'ư' | 'ừ' | 'ứ' | 'ự' | 'ử' | 'ữ' => 'u',
        'U' | 'Ù' | 'Ú' | 'Ụ' | 'Ủ' | 'Ũ' | 'Ư' | 'Ừ' | 'Ứ' | 'Ự' | 'Ử' | 'Ữ' => 'U',
        'y' | 'ỳ' | 'ý' | 'ỵ' | 'ỷ' | 'ỹ' => 'y',
        'Y' | 'Ỳ' | 'Ý' | 'Ỵ' | 'Ỷ' | 'Ỹ' => 'Y',
        'd' | 'đ' => 'd',
        'D' | 'Đ' => 'D',
        other => other,
    }
}

// ---------------------------------------------------------------------------
// Bóc câu lệnh chat → tham số dựng video
// ---------------------------------------------------------------------------

/// Câu lệnh `A, <preset>, <giọng>, 60 giây, [theme], <chủ đề>` do `buildCommand` sinh ra.
#[derive(Clone, Debug, PartialEq, Default)]
pub struct ParsedCommand {
    pub preset: Option<String>,
    pub voice: Option<String>,
    pub seconds: Option<u32>,
    pub theme: Option<String>,
    pub topic: String,
}

/// Tách câu lệnh. Chịu được thiếu phần nào (người dùng gõ tay).
///
/// Quy ước câu lệnh do `buildCommand` sinh ra:
/// `A, <preset>, <giọng>, <thời lượng>, [<theme>], <chủ đề>`
/// nhưng người dùng hay gõ thiếu. Thuật toán:
/// 1. Bỏ tiền tố `A,`.
/// 2. Cắt theo dấu phẩy ở mức ngoài cùng (dấu phẩy trong `[...]` không cắt).
/// 3. Gán theo *dấu vết* chứ không theo vị trí: `[...]` → theme; `<n> giây/s/phút` →
///    thời lượng; sau đó lấy **hai** mục đầu còn lại làm preset và giọng; phần còn lại
///    là chủ đề. Nếu đã gặp thời lượng trước đó thì mục đầu còn lại chỉ là giọng
///    (trường hợp người dùng bỏ preset).
pub fn parse_command(input: &str) -> ParsedCommand {
    let mut out = ParsedCommand::default();
    let trimmed = input.trim();
    let body = trimmed
        .strip_prefix("A,")
        .or_else(|| trimmed.strip_prefix("a,"))
        .map(|s| s.trim_start())
        .unwrap_or(trimmed);

    // Cắt ở mức ngoài cùng.
    let mut parts: Vec<String> = Vec::new();
    let mut cur = String::new();
    let mut depth = 0i32;
    for ch in body.chars() {
        match ch {
            '[' => {
                depth += 1;
                cur.push(ch);
            }
            ']' => {
                depth -= 1;
                cur.push(ch);
            }
            ',' if depth == 0 => {
                parts.push(cur.trim().to_string());
                cur.clear();
            }
            _ => cur.push(ch),
        }
    }
    parts.push(cur.trim().to_string());

    // Lượt 1: bóc theme + thời lượng, giữ lại phần còn lại theo thứ tự.
    let mut rest: Vec<String> = Vec::new();
    let mut saw_duration = false;
    for part in parts {
        if part.is_empty() {
            continue;
        }
        if out.theme.is_none() && part.starts_with('[') && part.ends_with(']') {
            out.theme = Some(part[1..part.len() - 1].trim().to_string());
            continue;
        }
        if !saw_duration {
            if let Some(sec) = parse_seconds(&part) {
                out.seconds = Some(sec);
                saw_duration = true;
                continue;
            }
        }
        rest.push(part);
    }

    // Lượt 2: gán preset / giọng, phần còn lại là chủ đề.
    // `P` = số mục được phép lấy làm preset+giọng (tối đa 2).
    let take = |rest: &mut Vec<String>, n: usize| -> Vec<String> {
        let k = n.min(rest.len());
        let head: Vec<String> = rest.drain(..k).collect();
        head
    };
    if saw_duration {
        // Câu lệnh chuẩn: <preset>, <giọng>, <thời lượng>… hoặc <giọng>, <thời lượng>…
        // Không phân biệt được tuyệt đối nên lấy tối đa 2 mục đầu nếu câu lệnh
        // *bắt đầu* bằng `A,` (tức do UI sinh ra).
        let head = take(&mut rest, if trimmed.starts_with("A,") || trimmed.starts_with("a,") { 2 } else { 1 });
        for (i, h) in head.into_iter().enumerate() {
            if i == 0 {
                out.preset = Some(h);
            } else {
                out.voice = Some(h);
            }
        }
    } else {
        let head = take(&mut rest, 1);
        if let Some(h) = head.into_iter().next() {
            out.preset = Some(h);
        }
    }

    out.topic = rest.join(", ").trim().to_string();
    out
}

/// Đọc "60 giây" / "90s" / "2 phút" / "60" → số giây.
fn parse_seconds(s: &str) -> Option<u32> {
    let t = s.trim().to_lowercase();
    let digits: String = t.chars().take_while(|c| c.is_ascii_digit()).collect();
    if digits.is_empty() {
        return None;
    }
    let n: u32 = digits.parse().ok()?;
    if n == 0 || n > 900 {
        return None;
    }
    if t.contains("phút") || t.contains("min") || t.ends_with('m') {
        Some(n * 60)
    } else if t.contains("giây") || t.ends_with('s') || digits.len() == t.len() {
        Some(n)
    } else {
        Some(n)
    }
}

