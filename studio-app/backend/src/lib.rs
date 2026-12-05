mod config;
mod crypto;
mod http_server;
mod media;
mod muse_connect;
mod pipeline;
mod protocol;
mod runtime_setup;
mod server_client;
mod watcher;
pub mod story;

use std::path::PathBuf;
use std::sync::Mutex;

use serde::{Deserialize, Serialize};
use tauri::{Emitter, Manager};
#[derive(Serialize, Clone)]
pub struct PathsInfo {
    root: String,
    repo: String,
    kit: String,
    output: String,
    voice_samples: String,
    muse2api: String,
    voices: Vec<media::VoiceFile>,
}

#[tauri::command]
fn get_paths(state: tauri::State<Mutex<config::Paths>>) -> Result<PathsInfo, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    Ok(PathsInfo {
        root: p.root.display().to_string(),
        repo: p.repo.display().to_string(),
        kit: p.kit.display().to_string(),
        output: p.output.display().to_string(),
        voice_samples: p.voice_samples.display().to_string(),
        muse2api: p.muse2api.display().to_string(),
        voices: media::list_voice_files(&p),
    })
}

#[tauri::command]
fn app_exit(app: tauri::AppHandle) {
    app.exit(0);
}

#[tauri::command]
fn list_videos(state: tauri::State<Mutex<config::Paths>>) -> Result<Vec<media::VideoItem>, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    Ok(media::list_videos(&p))
}

#[tauri::command]
fn video_url(path: String) -> Result<String, String> {
    media::video_url(&path)
}

#[tauri::command]
fn qa_url(state: tauri::State<Mutex<config::Paths>>, slug: String) -> Option<String> {
    let p = state.lock().ok()?.clone();
    media::qa_url(&p, &slug)
}

#[tauri::command]
fn voice_url(state: tauri::State<Mutex<config::Paths>>, file: String) -> Option<String> {
    let p = state.lock().ok()?.clone();
    media::voice_url(&p, &file)
}

#[tauri::command]
fn image_url(state: tauri::State<Mutex<config::Paths>>, rel: String) -> Option<String> {
    let p = state.lock().ok()?.clone();
    media::image_url(&p, &rel)
}

#[tauri::command]
fn reveal_in_explorer(path: String) -> Result<(), String> {
    media::reveal(&path)
}

#[tauri::command]
fn write_voice_choice(state: tauri::State<Mutex<config::Paths>>, voice: String) -> Result<(), String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    std::fs::write(p.repo.join("voice_choice.txt"), format!("{}\n", voice))
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn read_voice_choice(state: tauri::State<Mutex<config::Paths>>) -> Option<String> {
    let p = state.lock().ok()?.clone();
    std::fs::read_to_string(p.repo.join("voice_choice.txt"))
        .ok()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
}

// ---------------------------------------------------------------------------
// Pipeline (Phase 2)
// ---------------------------------------------------------------------------

#[tauri::command]
fn pipeline_steps(
    state: tauri::State<Mutex<config::Paths>>,
    slug: Option<String>,
) -> Vec<pipeline::Step> {
    // Có slug dự án thì trả danh sách bước theo họ của dự án đó (stickman
    // dùng engine riêng thay cụm cards/lint/render); chưa có dự án thì
    // danh sách mặc định.
    let Some(slug) = slug.filter(|s| pipeline::valid_slug(s)) else {
        return pipeline::steps();
    };
    let Ok(p) = state.lock() else {
        return pipeline::steps();
    };
    pipeline::steps_for_project(&pipeline::project_dir(&p, &slug))
}

#[tauri::command]
fn check_env(state: tauri::State<Mutex<config::Paths>>) -> Result<pipeline::EnvReport, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    Ok(pipeline::check_env(&p))
}

/// Kết quả dựng lệnh cho một bước — trả về UI hiển thị trước khi chạy (chế độ "xem trước").
#[derive(Serialize)]
struct StepPlan {
    step: String,
    program: String,
    args: Vec<String>,
    cwd: String,
    /// Tiền điều kiện có thoả không; nếu không, `problem` giải thích.
    ok: bool,
    problem: Option<String>,
}

/// Tham số chạy một bước, do UI gửi lên.
#[derive(Deserialize, Default, Clone)]
#[serde(default)]
struct RunArgs {
    step: String,
    slug: String,
    /// `quality` cho render.
    quality: String,
    /// Mốc các hồi cho mix.
    acts: Option<String>,
    /// Chạy cả dây chuyền từ bước này trở đi (dừng ở lỗi đầu tiên).
    chain: bool,
    /// Bảng màu Vox cho `cards.py build --theme`.
    theme: Option<String>,
}

/// Quy đổi tham số UI → `StepArgs` (đường dẫn dự án suy ra từ slug).
fn step_args(p: &config::Paths, a: &RunArgs) -> Result<pipeline::StepArgs, String> {
    let slug = a.slug.trim();
    if !pipeline::valid_slug(slug) {
        return Err(format!(
            "Slug không hợp lệ: “{slug}”. Chỉ dùng chữ thường, số, dấu - và _."
        ));
    }
    Ok(pipeline::StepArgs {
        project: pipeline::project_dir(p, slug),
        slug: slug.to_string(),
        assets_json: None,
        script_json: None,
        storyboard_json: None,
        quality: if a.quality.trim().is_empty() {
            "standard".into()
        } else {
            a.quality.trim().to_string()
        },
        acts: a.acts.clone(),
        theme: a.theme.clone(),
    })
}

/// Dựng kế hoạch (chương trình + tham số) cho một bước mà không chạy.
#[tauri::command]
fn plan_step(
    state: tauri::State<Mutex<config::Paths>>,
    args: RunArgs,
) -> Result<StepPlan, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    let sa = step_args(&p, &args)?;
    let problem = pipeline::precheck(&p, &args.step, &sa).err();
    match pipeline::invocation(&p, &args.step, &sa) {
        Ok(inv) => Ok(StepPlan {
            step: args.step,
            program: inv.program,
            args: inv.args,
            cwd: inv.cwd.display().to_string(),
            ok: problem.is_none(),
            problem,
        }),
        Err(e) => Ok(StepPlan {
            step: args.step,
            program: String::new(),
            args: Vec::new(),
            cwd: sa.project.display().to_string(),
            ok: false,
            problem: Some(problem.unwrap_or(e)),
        }),
    }
}

/// Chạy một bước (hoặc cả dây chuyền từ bước đó). Trả về `run_id` để UI lọc event.
///
/// `Runner` được đặt trong `Arc` để thread chạy nền giữ được tham chiếu sống
/// (`tauri::State` chỉ sống trong phạm vi lệnh).
#[tauri::command]
async fn run_step(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    args: RunArgs,
) -> Result<String, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    let sa = step_args(&p, &args)?;

    let step_list = pipeline::steps_for_project(&sa.project);
    let start = step_list
        .iter()
        .position(|s| s.id == args.step)
        .ok_or_else(|| format!("Bước không hợp lệ: {}", args.step))?;
    let plan: Vec<String> = if args.chain {
        step_list[start..].iter().map(|s| s.id.clone()).collect()
    } else {
        vec![step_list[start].id.clone()]
    };

    // Tiền kiểm CHỈ bước bắt đầu (để lệnh hỏng ngay, rõ ràng, khi bước đầu
    // không chạy được). Các bước sau trong dây chuyền tiêu thụ sản phẩm của
    // bước trước (mix cần vo.wav do voiceover sinh, qa cần MP4 do render
    // sinh) nên không thể tiền kiểm toàn bộ lúc khởi đầu — từng bước được
    // tiền kiểm ngay trước khi chạy ở vòng lặp dưới.
    pipeline::precheck(&p, &args.step, &sa)?;

    let runner: tauri::State<'_, std::sync::Arc<pipeline::Runner>> = app.state();
    let svc = runner.inner().clone();
    let run_id = svc.new_run_id();

    let app2 = app.clone();
    let rid = run_id.clone();
    std::thread::spawn(move || {
        // Lý do đường server của bước cards đã lỗi (nếu có) — giữ lại để
        // khi cards.py local cũng lỗi thì lỗi chat báo cả hai đường.
        let mut cards_server_error: Option<String> = None;
        for step in plan {
            if let Err(e) = pipeline::precheck(&p, &step, &sa) {
                let _ = app2.emit("pipeline:error", (rid.clone(), step.clone(), e));
                return;
            }
            let mut sa_step = sa.clone();
            if step == "cards" {
                match server_cards(&app2, &sa, &rid) {
                    CardsOutcome::Done => continue,
                    CardsOutcome::Fallback(reason) => {
                        if reason.is_some() {
                            cards_server_error = reason;
                        }
                        // Đường local phải build bằng BẢN SAO storyboard đã
                        // chuẩn hoá style (id preset → style engine của kit
                        // mà cards.py tra được); file storyboard.json gốc
                        // của dự án giữ nguyên.
                        if let Some(local_sb) = prepare_local_storyboard(&app2, &sa, &rid) {
                            sa_step.storyboard_json = Some(local_sb);
                        }
                    }
                }
            }
            let inv = match pipeline::invocation(&p, &step, &sa_step) {
                Ok(i) => i,
                Err(e) => {
                    let _ = app2.emit("pipeline:error", (rid.clone(), step.clone(), e));
                    return;
                }
            };
            match pipeline::run_streaming(&app2, &svc, &rid, &step, &inv) {
                Ok(Some(0)) => continue,
                Ok(code) => {
                    if step == "cards" {
                        if let Some(server_err) = &cards_server_error {
                            let _ = app2.emit(
                                "pipeline:error",
                                (
                                    rid.clone(),
                                    step.clone(),
                                    format!(
                                        "Bước cards lỗi cả hai đường — server compile đã lỗi: {server_err}; cards.py local cũng lỗi (mã {}).",
                                        code.map(|c| c.to_string()).unwrap_or_else(|| "?".to_string())
                                    ),
                                ),
                            );
                        }
                    }
                    let _ = app2.emit("pipeline:abort", (rid.clone(), step.clone(), code));
                    return;
                }
                Err(e) => {
                    let msg = if step == "cards" {
                        match &cards_server_error {
                            Some(server_err) => format!(
                                "Bước cards lỗi cả hai đường — server compile đã lỗi: {server_err}; cards.py local không chạy được: {e}"
                            ),
                            None => e,
                        }
                    } else {
                        e
                    };
                    let _ = app2.emit("pipeline:error", (rid.clone(), step.clone(), msg));
                    return;
                }
            }
        }
        let _ = app2.emit("pipeline:complete", rid.clone());
    });

    Ok(run_id)
}

/// Kết quả đường server của bước `cards`: server đã lo xong, hoặc rơi về
/// `cards.py` local. `Fallback(Some(lý do))` khi lần thử server thật sự lỗi
/// (compile HTTP lỗi, giải nén bundle lỗi) — lý do được giữ lại để báo gộp
/// vào lỗi chat nếu cả đường local cũng lỗi; `Fallback(None)` khi bỏ qua
/// thụ động (chưa kích hoạt, thiếu storyboard).
enum CardsOutcome {
    Done,
    Fallback(Option<String>),
}

/// Engine server compile được coi là THẬT: có khai báo rõ ràng và không phải
/// bản stub. Server chưa có kit ghép card thật trả HTTP 200 kèm bundle stub
/// với engine "fallback"; thiếu header thì `compile()` nhận "unknown" — cả
/// hai đều không được chấp nhận, phải rơi về `cards.py` local.
fn is_real_engine(engine: &str) -> bool {
    let e = engine.trim();
    !e.is_empty() && !e.eq_ignore_ascii_case("fallback") && !e.eq_ignore_ascii_case("unknown")
}

/// Style engine mà `cards.py` tra trực tiếp trong registry của kit
/// (`style-library/registry.json` — hiện có `vox-explainer`, `kallaway`).
/// Storyboard do app tự soạn (story.rs `plan_beats`) luôn mang sẵn style
/// engine; nhưng storyboard do runner AI viết có thể mang id preset ở
/// trường `style` (vd `explained-cartoon-story-hyd`) — cards.py không hiểu
/// id preset và chết với "Không có style '<preset>'". Ánh xạ: giữ nguyên
/// nếu đã là style của kit; nếu các beat dùng card `vox-explainer.*` thì
/// style engine là `vox-explainer` (đúng style story.rs đóng dấu cho bộ
/// card Vox, cũng là preset mặc định của đường compile server). Không suy
/// được thì `None`.
fn local_engine_style(storyboard: &serde_json::Value) -> Option<String> {
    let current = storyboard
        .get("style")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .trim()
        .to_string();
    if current == "vox-explainer" || current == "kallaway" {
        return Some(current);
    }
    let uses_vox_cards = storyboard
        .get("beats")
        .and_then(|v| v.as_array())
        .map(|beats| {
            beats.iter().any(|b| {
                b.get("card")
                    .and_then(|v| v.as_str())
                    .map(|c| c.starts_with("vox-explainer."))
                    .unwrap_or(false)
            })
        })
        .unwrap_or(false);
    if uses_vox_cards {
        Some("vox-explainer".to_string())
    } else {
        None
    }
}

/// Khi bước `cards` rơi về đường local: nếu `storyboard.json` mang id
/// preset ở trường `style`, ghi BẢN SAO `storyboard.local.json` trong thư
/// mục dự án với `style` đã chuẩn hoá sang style engine của kit (file gốc
/// giữ nguyên) và trả về đường dẫn bản sao để `invocation` dùng cho
/// cards.py. Trả `None` khi style đã hợp lệ, không suy được style engine,
/// hoặc đọc/ghi lỗi — khi đó đường local dùng file gốc như cũ và cards.py
/// tự báo lỗi của nó.
fn prepare_local_storyboard(
    app: &tauri::AppHandle,
    sa: &pipeline::StepArgs,
    run_id: &str,
) -> Option<std::path::PathBuf> {
    let emit_line = |text: String| {
        let _ = app.emit(
            "pipeline:line",
            pipeline::LineEvent {
                run_id: run_id.to_string(),
                step: "cards".to_string(),
                stream: "stdout".to_string(),
                text,
            },
        );
    };
    let src = sa.project.join("storyboard.json");
    let raw = std::fs::read_to_string(&src).ok()?;
    let mut storyboard: serde_json::Value = serde_json::from_str(&raw).ok()?;
    let current = storyboard
        .get("style")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    let engine = local_engine_style(&storyboard)?;
    if engine == current {
        return None;
    }
    storyboard["style"] = serde_json::json!(engine);
    let dest = sa.project.join("storyboard.local.json");
    let written = serde_json::to_string_pretty(&storyboard)
        .map_err(|e| e.to_string())
        .and_then(|text| std::fs::write(&dest, text).map_err(|e| e.to_string()));
    match written {
        Ok(()) => {
            emit_line(format!(
                "Storyboard mang style preset \"{current}\" — cards.py chỉ tra style engine của kit. Đã tạo bản sao storyboard.local.json với style \"{engine}\" cho đường local; file storyboard.json gốc giữ nguyên."
            ));
            Some(dest)
        }
        Err(e) => {
            emit_line(format!(
                "Không ghi được bản sao storyboard đã chuẩn hoá style ({e}) — dùng storyboard.json gốc."
            ));
            None
        }
    }
}

/// Bước `cards`: ưu tiên biên dịch trên Thin Server (`POST /api/v1/compile`,
/// plan Phase 3B mục 4). Mọi lý do rơi về `cards.py` local đều được ghi vào
/// log của bước qua event `pipeline:line` — không rơi im lặng.
fn server_cards(app: &tauri::AppHandle, sa: &pipeline::StepArgs, run_id: &str) -> CardsOutcome {
    let emit_line = |text: String| {
        let _ = app.emit(
            "pipeline:line",
            pipeline::LineEvent {
                run_id: run_id.to_string(),
                step: "cards".to_string(),
                stream: "stdout".to_string(),
                text,
            },
        );
    };
    let state = app.state::<server_client::ServerState>();
    if !state.view().has_key {
        emit_line("Chưa kích hoạt Media Server (chưa có key) — dùng cards.py local.".to_string());
        return CardsOutcome::Fallback(None);
    }
    let raw = match std::fs::read_to_string(sa.project.join("storyboard.json")) {
        Ok(r) => r,
        Err(e) => {
            emit_line(format!("Không đọc được storyboard.json ({e}) — dùng cards.py local."));
            return CardsOutcome::Fallback(None);
        }
    };
    let storyboard: serde_json::Value = match serde_json::from_str(&raw) {
        Ok(v) => v,
        Err(e) => {
            emit_line(format!("storyboard.json không phải JSON hợp lệ ({e}) — dùng cards.py local."));
            return CardsOutcome::Fallback(None);
        }
    };
    let preset = storyboard
        .get("style")
        .and_then(|v| v.as_str())
        .unwrap_or("explained-vox-cards")
        .to_string();
    let theme = sa
        .theme
        .clone()
        .filter(|t| !t.trim().is_empty())
        .or_else(|| storyboard.get("theme").and_then(|v| v.as_str()).map(str::to_string));
    let durations = beat_durations(&sa.project, &storyboard);
    let (sent_storyboard, normalized) = compile_storyboard(&storyboard);
    if normalized > 0 {
        emit_line(format!(
            "Đã chuẩn hoá {normalized} beat đơn-câu (to = from + 1) trong bản gửi server cho khớp validator — storyboard của dự án không đổi."
        ));
    }
    emit_line(format!("Biên dịch cards trên Thin Server (preset {preset})…"));
    let started = std::time::Instant::now();
    let result = tauri::async_runtime::block_on(server_client::compile(
        state.inner(),
        &preset,
        theme.as_deref(),
        &sent_storyboard,
        &durations,
    ));
    match result {
        Ok((zip_bytes, engine)) => {
            if !is_real_engine(&engine) {
                emit_line(format!(
                    "Server compile trả bundle STUB (engine \"{engine}\") — server chưa có engine ghép card thật, chuyển sang ghép card local bằng cards.py."
                ));
                return CardsOutcome::Fallback(Some(format!(
                    "server trả bundle stub (engine {engine})"
                )));
            }
            match extract_bundle(&zip_bytes, &sa.project) {
                Ok(n) => {
                    emit_line(format!(
                        "Server compile xong (engine {engine}) — {n} file vào thư mục dự án."
                    ));
                    let _ = app.emit(
                        "pipeline:done",
                        pipeline::DoneEvent {
                            run_id: run_id.to_string(),
                            step: "cards".to_string(),
                            code: Some(0),
                            cancelled: false,
                            secs: started.elapsed().as_secs_f64(),
                        },
                    );
                    CardsOutcome::Done
                }
                Err(e) => {
                    emit_line(format!("Giải nén bundle server lỗi ({e}) — chuyển sang cards.py local."));
                    CardsOutcome::Fallback(Some(format!("giải nén bundle server lỗi: {e}")))
                }
            }
        },
        Err(e) => {
            emit_line(format!("Thin Server không biên dịch được ({e}) — chuyển sang cards.py local."));
            CardsOutcome::Fallback(Some(e))
        }
    }
}

/// Độ dài audio của từng beat (giây, đúng thứ tự beat) suy từ
/// `assets/timing.json` — câu `from`..`to` của beat — để gửi kèm `/compile`.
/// Hợp đồng server (`CompileRequest.audio_durations`) là `list[float]`:
/// mảng số theo beat, KHÔNG phải object map. Thiếu timing thì trả mảng rỗng.
fn beat_durations(project: &std::path::Path, storyboard: &serde_json::Value) -> serde_json::Value {
    let empty = || serde_json::Value::Array(vec![]);
    let Ok(raw) = std::fs::read_to_string(project.join("assets").join("timing.json")) else {
        return empty();
    };
    let Ok(timing) = serde_json::from_str::<serde_json::Value>(&raw) else {
        return empty();
    };
    serde_json::Value::Array(
        beat_durations_from(&timing, storyboard)
            .into_iter()
            .map(|d| serde_json::json!(d))
            .collect(),
    )
}

/// Cuối cảnh của một câu trong `timing.json`: `scene_end` nếu có, không thì
/// `end + pause_after`, không thì `end`.
fn sentence_scene_end(sentence: &serde_json::Value) -> f64 {
    if let Some(v) = sentence.get("scene_end").and_then(|v| v.as_f64()) {
        return v;
    }
    let end = sentence.get("end").and_then(|v| v.as_f64()).unwrap_or(0.0);
    end + sentence
        .get("pause_after")
        .and_then(|v| v.as_f64())
        .unwrap_or(0.0)
}

/// Phần thuần của `beat_durations`: beat không map được vào timing (thiếu
/// `from`/`to` hoặc vượt số câu) nhận 0.0 để mảng luôn khớp 1-1 với số beat.
///
/// Mỗi beat dài từ ranh giới cảnh của beat trước (beat đầu bắt đầu ở 0.0 —
/// nuốt cả khoảng lặng mở đầu trước câu đầu) tới `scene_end` của câu cuối
/// beat đó, tức gồm cả `pause_after` sau câu cuối. Công thức cũ
/// (`end - start`) chỉ tính phần đọc, lược mất khoảng nghỉ giữa các beat
/// + lặng đầu/cuối, khiến video engine (dossier/FDI) ngắn hơn giọng chuẩn
/// đúng tổng các khoảng nghỉ đó.
fn beat_durations_from(timing: &serde_json::Value, storyboard: &serde_json::Value) -> Vec<f64> {
    let Some(sentences) = timing.get("sentences").and_then(|v| v.as_array()) else {
        return vec![];
    };
    let Some(beats) = storyboard.get("beats").and_then(|v| v.as_array()) else {
        return vec![];
    };
    let mut boundary = 0.0f64;
    beats
        .iter()
        .map(|beat| {
            let from = beat.get("from").and_then(|v| v.as_u64()).unwrap_or(0) as usize;
            let to = beat.get("to").and_then(|v| v.as_u64()).unwrap_or(0) as usize;
            if from >= 1 && to >= from && to <= sentences.len() {
                let end = sentence_scene_end(&sentences[to - 1]);
                let duration = ((end - boundary).max(0.0) * 1000.0).round() / 1000.0;
                boundary = end;
                duration
            } else {
                0.0
            }
        })
        .collect()
}

/// Bản sao storyboard dùng riêng cho `/compile`. Quy ước chung của
/// `cards.py` là khoảng câu 1-based hai đầu đóng — beat một câu có
/// `from == to` là hợp lệ, và `cards.py` không đọc `to` khi tính timing.
/// Validator server lại đòi `to > from`, nên trên BẢN SAO gửi đi, beat nào
/// có `to <= from` được nâng thành `to = from + 1`; kết quả biên dịch
/// không đổi và file storyboard của dự án giữ nguyên. Trả về (bản sao đã
/// chuẩn hoá, số beat đã sửa).
fn compile_storyboard(storyboard: &serde_json::Value) -> (serde_json::Value, usize) {
    let mut out = storyboard.clone();
    let mut fixed = 0;
    if let Some(beats) = out.get_mut("beats").and_then(|v| v.as_array_mut()) {
        for beat in beats.iter_mut() {
            let range = (
                beat.get("from").and_then(|v| v.as_i64()),
                beat.get("to").and_then(|v| v.as_i64()),
            );
            if let (Some(f), Some(t)) = range {
                if t <= f {
                    beat["to"] = serde_json::json!(f + 1);
                    fixed += 1;
                }
            }
        }
    }
    (out, fixed)
}

/// Giải nén bundle HTML của server vào thư mục dự án (chặn path traversal
/// bằng `enclosed_name` của crate zip).
fn extract_bundle(zip_bytes: &[u8], dest: &std::path::Path) -> Result<usize, String> {
    let mut archive = zip::ZipArchive::new(std::io::Cursor::new(zip_bytes.to_vec()))
        .map_err(|e| format!("bundle không phải zip hợp lệ: {e}"))?;
    let mut count = 0;
    for i in 0..archive.len() {
        let mut file = archive.by_index(i).map_err(|e| e.to_string())?;
        let Some(rel) = file.enclosed_name().map(|p| p.to_path_buf()) else {
            continue;
        };
        let out = dest.join(rel);
        if file.is_dir() {
            std::fs::create_dir_all(&out).map_err(|e| e.to_string())?;
            continue;
        }
        if let Some(parent) = out.parent() {
            std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        let mut f = std::fs::File::create(&out).map_err(|e| e.to_string())?;
        std::io::copy(&mut file, &mut f).map_err(|e| e.to_string())?;
        count += 1;
    }
    Ok(count)
}

/// Huỷ tiến trình theo `run_id`.
#[tauri::command]
fn cancel_step(app: tauri::AppHandle, run_id: String) -> bool {
    let r: std::sync::Arc<pipeline::Runner> = app.state::<std::sync::Arc<pipeline::Runner>>().inner().clone();
    r.cancel(&run_id)
}

/// Sinh slug từ chủ đề (dùng cho nút "Tạo dự án"); tự thêm hậu tố `-2`, `-3`...
/// nếu thư mục cùng slug đã tồn tại trong OUTPUT để tạo được nhiều video khác nhau
/// cho cùng một chủ đề mà không lỗi trùng thư mục.
#[tauri::command]
fn make_slug(state: tauri::State<'_, Mutex<config::Paths>>, topic: String) -> String {
    let base = pipeline::slugify(&topic);
    if let Ok(p) = state.lock() {
        return pipeline::unique_slug(&p.output, &base);
    }
    base
}

/// Tạo thư mục dự án mới từ template của preset (`new-project`).
///
/// Chạy xong thì ghi `script.json` (nếu UI đã có kịch bản) rồi trả về đường dẫn dự án.
#[derive(Serialize)]
struct ScaffoldResult {
    slug: String,
    project: String,
    output: String,
    log: Vec<String>,
}

#[tauri::command]
async fn scaffold_project(
    state: tauri::State<'_, Mutex<config::Paths>>,
    skill: String,
    slug: String,
    theme: Option<String>,
    script_json: Option<String>,
) -> Result<ScaffoldResult, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    // Preset được coi là có khi thư mục của nó tồn tại trong skills-v2/.
    // Không dùng SKILL.md làm dấu nhận diện: theo chính sách bảo vệ skill,
    // SKILL.md không đóng gói theo app (chỉ sống trên Media Server) — đợt
    // loại SKILL.md khỏi bundled đã làm dấu cũ mất sạch, khiến scaffold
    // báo "không thấy preset" cho mọi preset dù thư mục còn nguyên.
    if !p.repo.join("skills-v2").join(&skill).is_dir() {
        return Err(format!("Không thấy preset “{skill}” trong skills-v2/."));
    }

    let inv = pipeline::new_project_invocation(&p, &skill, &slug, theme.as_deref())
        .ok_or_else(|| "Không thấy script new-project.bat/sh.".to_string())?;

    let mut cmd = std::process::Command::new(&inv.program);
    cmd.args(&inv.args)
        .current_dir(&inv.cwd)
        .stdin(std::process::Stdio::null());
    pipeline::apply_env(&mut cmd);
    for (k, v) in &inv.envs {
        cmd.env(k, v);
    }
    pipeline::hide_console(&mut cmd);
    let output = cmd
        .output()
        .map_err(|e| format!("Không chạy được {}: {e}", inv.program))?;
    let log: Vec<String> = String::from_utf8_lossy(&output.stdout)
        .lines()
        .chain(String::from_utf8_lossy(&output.stderr).lines())
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .collect();

    let project = pipeline::project_dir(&p, &slug);
    if !project.is_dir() {
        return Err(format!(
            "new-project không tạo được thư mục {}.\n{}",
            project.display(),
            log.iter().rev().take(8).cloned().collect::<Vec<_>>().join("\n")
        ));
    }

    if let Some(js) = script_json.filter(|s| !s.trim().is_empty()) {
        pipeline::write_script_json(&project, &js)?;
    }

    pipeline::record_project_preset(&project, &skill);

    Ok(ScaffoldResult {
        slug: slug.clone(),
        project: project.display().to_string(),
        output: p.output.join(&slug).display().to_string(),
        log,
    })
}

/// Đọc `assets/timing.json` của dự án (nếu có) để UI vẽ timeline beat.
#[tauri::command]
fn read_timing(
    state: tauri::State<'_, Mutex<config::Paths>>,
    slug: String,
) -> Result<Option<pipeline::Timing>, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    let path = pipeline::project_dir(&p, &slug)
        .join("assets")
        .join("timing.json");
    if !path.is_file() {
        return Ok(None);
    }
    let raw = std::fs::read_to_string(&path).map_err(|e| e.to_string())?;
    serde_json::from_str(&raw)
        .map(Some)
        .map_err(|e| format!("timing.json hỏng: {e}"))
}

/// Tách câu lệnh chat thành các trường để UI hiển thị/kiểm tra.
#[tauri::command]
fn parse_command(text: String) -> ParsedCommandOut {
    let c = pipeline::parse_command(&text);
    ParsedCommandOut {
        preset: c.preset,
        voice: c.voice,
        seconds: c.seconds,
        theme: c.theme,
        topic: c.topic,
    }
}

#[derive(Serialize)]
struct ParsedCommandOut {
    preset: Option<String>,
    voice: Option<String>,
    seconds: Option<u32>,
    theme: Option<String>,
    topic: String,
}

/// Nhân bản giọng: chạy `clone_voice.py` trong thread nền và phát event, giống `run_step`.
///
/// Lệnh trả ngay `run_id`; kết quả về qua event `clone:done` (payload `CloneDoneEvent`)
/// hoặc `clone:error` (payload `(run_id, thông báo lỗi)`), log theo dòng qua `clone:line`.
/// Cách cũ chờ `Command::output()` ngay trong async fn nên clone dài làm đứng UI.
#[derive(Serialize, Clone)]
struct CloneResult {
    ok: bool,
    /// JSON gốc do script in ra (UI tự bóc `voices`, `id`…).
    raw: String,
    log: Vec<String>,
}

#[derive(Serialize, Clone)]
struct CloneLineEvent {
    run_id: String,
    stream: String,
    text: String,
}

#[derive(Serialize, Clone)]
struct CloneDoneEvent {
    run_id: String,
    result: CloneResult,
}

#[tauri::command]
async fn clone_voice(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    action: String,
    name: Option<String>,
    audio: Option<Vec<String>>,
    text: Option<String>,
    out_path: Option<String>,
    no_denoise: Option<bool>,
    desc: Option<String>,
    speed: Option<f32>,
    trim_silence: Option<bool>,
    trim_long: Option<bool>,
) -> Result<String, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    let audio_paths: Vec<PathBuf> = audio
        .unwrap_or_default()
        .into_iter()
        .map(PathBuf::from)
        .collect();
    let out = out_path.map(PathBuf::from);
    let inv = pipeline::clone_invocation(
        &p,
        &action,
        name.as_deref(),
        &audio_paths,
        text.as_deref(),
        out.as_deref(),
        no_denoise.unwrap_or(false),
        desc.as_deref(),
        speed,
        trim_silence.unwrap_or(true),
        trim_long.unwrap_or(true),
    )?;

    let runner: tauri::State<'_, std::sync::Arc<pipeline::Runner>> = app.state();
    let run_id = runner.inner().new_run_id();

    let app2 = app.clone();
    let rid = run_id.clone();
    std::thread::spawn(move || {
        match run_clone_process(&app2, &rid, &inv) {
            Ok(result) => {
                let _ = app2.emit("clone:done", CloneDoneEvent { run_id: rid, result });
            }
            Err(e) => {
                let _ = app2.emit("clone:error", (rid, e));
            }
        }
    });

    Ok(run_id)
}

/// Chạy tiến trình clone trong thread nền: bơm từng dòng log qua `clone:line`,
/// đồng thời thu stdout để bóc dòng JSON kết quả cuối cùng (cách đọc như bản cũ).
fn run_clone_process(
    app: &tauri::AppHandle,
    run_id: &str,
    inv: &pipeline::Invocation,
) -> Result<CloneResult, String> {
    use std::io::{BufRead, BufReader};
    use std::process::Stdio;

    let mut cmd = std::process::Command::new(&inv.program);
    cmd.args(&inv.args)
        .current_dir(&inv.cwd)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    pipeline::apply_env(&mut cmd);
    pipeline::hide_console(&mut cmd);

    let mut child = cmd
        .spawn()
        .map_err(|e| format!("Không chạy được {}: {e}", inv.program))?;

    let app_out = app.clone();
    let rid_out = run_id.to_string();
    let out_thread = child.stdout.take().map(|out| {
        std::thread::spawn(move || {
            let mut buf = String::new();
            for line in BufReader::new(out).lines() {
                let Ok(line) = line else { break };
                let _ = app_out.emit(
                    "clone:line",
                    CloneLineEvent {
                        run_id: rid_out.clone(),
                        stream: "stdout".to_string(),
                        text: line.clone(),
                    },
                );
                buf.push_str(&line);
                buf.push('\n');
            }
            buf
        })
    });

    let app_err = app.clone();
    let rid_err = run_id.to_string();
    let err_thread = child.stderr.take().map(|err| {
        std::thread::spawn(move || {
            let mut log: Vec<String> = Vec::new();
            for line in BufReader::new(err).lines() {
                let Ok(line) = line else { break };
                let text = line.trim().to_string();
                if text.is_empty() {
                    continue;
                }
                let _ = app_err.emit(
                    "clone:line",
                    CloneLineEvent {
                        run_id: rid_err.clone(),
                        stream: "stderr".to_string(),
                        text: text.clone(),
                    },
                );
                log.push(text);
            }
            log
        })
    });

    let status = child
        .wait()
        .map_err(|e| format!("Mất kết nối tiến trình clone: {e}"))?;
    let stdout = out_thread.and_then(|h| h.join().ok()).unwrap_or_default();
    let log = err_thread.and_then(|h| h.join().ok()).unwrap_or_default();

    // Dòng cuối cùng là JSON kết quả.
    let raw = stdout
        .lines()
        .rev()
        .find(|l| l.trim_start().starts_with('{'))
        .unwrap_or("")
        .trim()
        .to_string();
    if raw.is_empty() {
        return Err(format!(
            "clone_voice.py không trả kết quả (mã {:?}).\n{}",
            status.code(),
            log.iter().rev().take(6).cloned().collect::<Vec<_>>().join("\n")
        ));
    }
    let ok = serde_json::from_str::<serde_json::Value>(&raw)
        .ok()
        .and_then(|v| v.get("ok").and_then(|b| b.as_bool()))
        .unwrap_or(false);
    Ok(CloneResult { ok, raw, log })
}

/// Mở hộp chọn file audio mẫu cho giọng clone (plugin dialog phía Rust,
/// frontend không cần thêm gói npm nào). Trả về các đường dẫn đã chọn.
#[tauri::command]
async fn pick_audio_files(app: tauri::AppHandle) -> Result<Vec<String>, String> {
    use tauri_plugin_dialog::DialogExt;

    let picked = tauri::async_runtime::spawn_blocking(move || {
        app.dialog()
            .file()
            .set_title("Chọn file audio mẫu (20–60 giây giọng nói rõ ràng)")
            .add_filter("Audio", &["wav", "mp3", "m4a", "flac", "ogg"])
            .blocking_pick_files()
    })
    .await
    .map_err(|e| e.to_string())?;

    Ok(picked
        .unwrap_or_default()
        .into_iter()
        .map(|f| f.to_string())
        .collect())
}

/// File cấu hình riêng của studio (app config dir): giữ các thư mục do
/// người dùng tự chọn (output, root, voice_samples, muse2api), tách khỏi
/// `server.json` của Media Server.
fn studio_settings_path(app: &tauri::AppHandle) -> Option<PathBuf> {
    app.path()
        .app_config_dir()
        .ok()
        .map(|d| d.join("studio-settings.json"))
}

#[derive(Deserialize, Serialize, Default)]
struct StudioSettings {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    output_dir: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    root_dir: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    voice_samples_dir: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    muse2api_dir: Option<String>,
}

fn load_studio_settings(app: &tauri::AppHandle) -> StudioSettings {
    let raw = studio_settings_path(app)
        .and_then(|f| std::fs::read_to_string(f).ok())
        .unwrap_or_default();
    serde_json::from_str(&raw).unwrap_or_default()
}

fn save_studio_settings(app: &tauri::AppHandle, settings: &StudioSettings) -> Result<(), String> {
    let file = studio_settings_path(app).ok_or("Không dò được thư mục cấu hình của app")?;
    if let Some(parent) = file.parent() {
        std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    }
    let json = serde_json::to_string(settings).map_err(|e| e.to_string())?;
    std::fs::write(&file, json).map_err(|e| e.to_string())
}

/// Một thư mục đã lưu trong settings — chỉ nhận khi còn tồn tại trên đĩa.
/// Bản lưu cũ có thể chứa tiền tố `\\?\` (canonicalize trước đây) — làm sạch khi nạp.
fn saved_dir(raw: Option<&str>) -> Option<PathBuf> {
    let p = PathBuf::from(raw?);
    p.is_dir().then_some(config::strip_extended_prefix(&p))
}

pub(crate) fn load_output_override(app: &tauri::AppHandle) -> Option<PathBuf> {
    saved_dir(load_studio_settings(app).output_dir.as_deref())
}

/// Áp các thư mục người dùng đã chọn (nếu còn tồn tại) lên `Paths` sau
/// `detect()` — lựa chọn của người dùng luôn thắng kết quả tự dò.
fn apply_saved_dirs(app: &tauri::AppHandle, paths: &mut config::Paths) {
    let s = load_studio_settings(app);
    if let Some(p) = saved_dir(s.output_dir.as_deref()) {
        paths.output = p;
    }
    if let Some(p) = saved_dir(s.root_dir.as_deref()) {
        paths.root = p;
    }
    if let Some(p) = saved_dir(s.voice_samples_dir.as_deref()) {
        paths.voice_samples = p;
    }
    if let Some(p) = saved_dir(s.muse2api_dir.as_deref()) {
        paths.muse2api = p;
    }
}

/// Mở hộp chọn thư mục lưu video (plugin dialog phía Rust).
#[tauri::command]
async fn pick_output_dir(app: tauri::AppHandle) -> Result<Option<String>, String> {
    use tauri_plugin_dialog::DialogExt;

    let picked = tauri::async_runtime::spawn_blocking(move || {
        app.dialog()
            .file()
            .set_title("Chọn thư mục lưu video (OUTPUT)")
            .blocking_pick_folder()
    })
    .await
    .map_err(|e| e.to_string())?;

    Ok(picked.map(|f| f.to_string()))
}

/// Áp dụng thư mục output mới: cập nhật `Paths` dùng chung ngay trong phiên
/// (list_videos / pipeline đều đọc từ state này) và ghi `studio-settings.json`
/// để lần mở app sau vẫn dùng.
#[tauri::command]
fn set_output_dir(
    app: tauri::AppHandle,
    state: tauri::State<Mutex<config::Paths>>,
    dir: String,
) -> Result<String, String> {
    let p = PathBuf::from(&dir);
    if !p.is_dir() {
        std::fs::create_dir_all(&p).map_err(|e| e.to_string())?;
    }
    let canon = config::strip_extended_prefix(&std::fs::canonicalize(&p).unwrap_or(p));
    {
        let mut paths = state.lock().map_err(|e| e.to_string())?;
        paths.output = canon.clone();
    }
    let mut settings = load_studio_settings(&app);
    settings.output_dir = Some(canon.display().to_string());
    save_studio_settings(&app, &settings)?;
    Ok(canon.display().to_string())
}

/// Mở hộp chọn thư mục với tiêu đề tùy biến (dùng cho root / voices / muse2api).
#[tauri::command]
async fn pick_folder(app: tauri::AppHandle, title: String) -> Result<Option<String>, String> {
    use tauri_plugin_dialog::DialogExt;

    let picked = tauri::async_runtime::spawn_blocking(move || {
        app.dialog()
            .file()
            .set_title(title)
            .blocking_pick_folder()
    })
    .await
    .map_err(|e| e.to_string())?;

    Ok(picked.map(|f| f.to_string()))
}

/// Áp dụng một thư mục người dùng tự chọn (`root` / `voice_samples` /
/// `muse2api`): cập nhật `Paths` dùng chung ngay trong phiên và ghi
/// `studio-settings.json` để lần mở app sau vẫn dùng (thắng `detect()`).
#[tauri::command]
fn set_custom_dir(
    app: tauri::AppHandle,
    state: tauri::State<Mutex<config::Paths>>,
    kind: String,
    dir: String,
) -> Result<String, String> {
    let p = PathBuf::from(&dir);
    if !p.is_dir() {
        return Err(format!("Thư mục không tồn tại: {dir}"));
    }
    let canon = config::strip_extended_prefix(&std::fs::canonicalize(&p).unwrap_or(p));
    let value = canon.display().to_string();
    let mut settings = load_studio_settings(&app);
    {
        let mut paths = state.lock().map_err(|e| e.to_string())?;
        match kind.as_str() {
            "root" => {
                paths.root = canon.clone();
                settings.root_dir = Some(value.clone());
            }
            "voice_samples" => {
                paths.voice_samples = canon.clone();
                settings.voice_samples_dir = Some(value.clone());
            }
            "muse2api" => {
                paths.muse2api = canon;
                settings.muse2api_dir = Some(value.clone());
            }
            _ => return Err(format!("Loại thư mục không hỗ trợ: {kind}")),
        }
    }
    save_studio_settings(&app, &settings)?;
    Ok(value)
}

/// Soạn `script.json` + `storyboard.json` từ chủ đề — bước còn thiếu trước khi sinh giọng.
///
/// App chưa gọi LLM nên kịch bản là khuôn tất định (`story::draft`); người dùng sửa lại
/// `script.json` rồi chạy lại bước voiceover là được.
#[derive(Serialize)]
struct DraftResult {
    script: story::ScriptFile,
    storyboard: story::Storyboard,
    title: String,
    selected: String,
    project: String,
    notes: Vec<String>,
    script_path: String,
    storyboard_path: String,
    estimate_seconds: f64,
}

#[tauri::command]
fn draft_script(
    state: tauri::State<'_, Mutex<config::Paths>>,
    topic: String,
    slug: String,
    seconds: Option<u32>,
    voice: Option<String>,
    theme: Option<String>,
) -> Result<DraftResult, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    let topic = topic.trim();
    if topic.is_empty() {
        return Err("Chưa có chủ đề để soạn kịch bản.".into());
    }
    let d = story::draft(
        topic,
        &slug,
        seconds.unwrap_or(60),
        voice.as_deref().unwrap_or(""),
        theme.as_deref().unwrap_or(""),
    );
    let project = pipeline::project_dir(&p, &slug);
    let (sp, bp) = story::write_draft(&project, &d)?;
    Ok(DraftResult {
        selected: story::clamp_words(topic, 40),
        estimate_seconds: story::estimate_seconds(&d.script.sentences),
        project: project.display().to_string(),
        script_path: sp.display().to_string(),
        storyboard_path: bp.display().to_string(),
        title: d.title,
        notes: d.notes,
        script: d.script,
        storyboard: d.storyboard,
    })
}

/// Đọc lại `script.json` của dự án (để UI hiện kịch bản đang dùng).
#[tauri::command]
fn read_script(
    state: tauri::State<'_, Mutex<config::Paths>>,
    slug: String,
) -> Result<Option<story::ScriptFile>, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    Ok(story::read_script(&pipeline::project_dir(&p, &slug)))
}

/// Kết quả cầu AI cho luồng Create (Form).
#[derive(Serialize)]
struct AiDraftResult {
    project: String,
    script_path: String,
    storyboard_path: String,
    sentences: usize,
    beats: usize,
    notes: Vec<String>,
    used_server_skill: bool,
    /// Họ Bds: khối trạng thái hỏi–đáp dữ liệu thiếu do runner trả (nếu có).
    bds: Option<serde_json::Value>,
}

/// Kết quả cầu AI cho luồng Edit (Chat): chỉ gồm các dòng tóm tắt diff do
/// code tự sinh — ChatPanel không bao giờ hiện raw text của AI (plan §3 Lớp 1).
#[derive(Serialize)]
struct AiEditResult {
    summary: Vec<String>,
    /// Frontend chỉ dựng lại video khi true. Edit họ Bds có yêu cầu engine
    /// không hỗ trợ (vd zoom in/out trong từng cảnh) thì runner trả
    /// rerun=false kèm dòng giải thích trong summary.
    rerun: bool,
}

/// Chạy `antigravity_runner.py` với request JSON qua stdin, đọc object JSON
/// kết quả ở dòng cuối stdout. Skill (nếu có) chỉ nằm trong payload stdin.
fn run_antigravity(p: &config::Paths, request: &serde_json::Value, ai_env: &[(String, String)]) -> Result<serde_json::Value, String> {
    use std::io::Write;
    let py = pipeline::python_for(p, "assets")?;
    let script = pipeline::scripts_dir(p).join("antigravity_runner.py");
    if !script.is_file() {
        return Err(format!("Thiếu antigravity_runner.py tại {}", script.display()));
    }
    let mut cmd = std::process::Command::new(&py);
    cmd.arg(&script)
        .env("PYTHONUTF8", "1")
        .env("PYTHONIOENCODING", "utf-8");
    for (k, v) in ai_env {
        cmd.env(k, v);
    }
    pipeline::hide_console(&mut cmd);
    let mut child = cmd
        .stdin(std::process::Stdio::piped())
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .map_err(|e| format!("Không chạy được antigravity_runner.py: {e}"))?;
    let payload = zeroize::Zeroizing::new(serde_json::to_string(request).map_err(|e| e.to_string())?);
    if let Some(mut stdin) = child.stdin.take() {
        stdin
            .write_all(payload.as_bytes())
            .map_err(|e| format!("Không ghi được stdin cho runner: {e}"))?;
    }
    let out = child.wait_with_output().map_err(|e| e.to_string())?;
    let stdout = String::from_utf8_lossy(&out.stdout);
    let last = stdout
        .lines()
        .rev()
        .find(|l| !l.trim().is_empty())
        .ok_or_else(|| {
            format!(
                "antigravity_runner.py không trả kết quả. stderr: {}",
                String::from_utf8_lossy(&out.stderr)
            )
        })?;
    serde_json::from_str(last).map_err(|e| format!("Kết quả runner không phải JSON: {e}"))
}

/// Create (Form): lấy skill tối giản của preset từ Thin Server (nếu đã cấu
/// hình activation key), truyền qua stdin cho `antigravity_runner.py` sinh
/// `script.json` + `storyboard.json`. Chưa cấu hình server thì runner chạy
/// bản tất định và ghi rõ vào `notes`.
#[tauri::command]
async fn ai_draft_script(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    topic: String,
    slug: String,
    preset: String,
    theme: Option<String>,
    voice: Option<String>,
    seconds: Option<u32>,
) -> Result<AiDraftResult, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    let topic = topic.trim();
    if topic.is_empty() {
        return Err("Chưa có chủ đề để soạn kịch bản.".into());
    }
    let project = pipeline::project_dir(&p, &slug);
    std::fs::create_dir_all(&project).map_err(|e| e.to_string())?;
    pipeline::record_project_preset(&project, &preset);

    let server_state = app.state::<server_client::ServerState>();
    let mut notes: Vec<String> = Vec::new();
    let mut skill_text: Option<zeroize::Zeroizing<String>> = None;
    if server_state.view().has_key {
        // Mọi kết quả fetch (kèm mã lỗi HTTP thật) đều ghi vào
        // `skill_fetch.log` trong thư mục dự án — trước đây lỗi chỉ hiện
        // thoáng ở dòng notes trong chat nên không chẩn đoán lại được.
        let fetch_log = project.join("skill_fetch.log");
        match server_client::fetch_skill(server_state.inner(), &preset, theme.as_deref()).await {
            Ok(s) => {
                let _ = std::fs::write(&fetch_log, format!("preset={preset} theme={} -> OK ({} ký tự)\n", theme.as_deref().unwrap_or_default(), s.len()));
                skill_text = Some(s);
            }
            Err(e1) => {
                // Thử lại đúng một lần với phiên mới: phiên/token cũ bắc qua
                // lần restart server có thể khiến fetch gãy dù server khỏe.
                server_client::reset_session(server_state.inner());
                match server_client::fetch_skill(server_state.inner(), &preset, theme.as_deref()).await {
                    Ok(s) => {
                        let _ = std::fs::write(&fetch_log, format!("preset={preset} -> ERROR: {e1} | retry sau khi reset phiên -> OK ({} ký tự)\n", s.len()));
                        notes.push("Media Server: lần lấy skill đầu lỗi, thử lại với phiên mới thì thành công.".to_string());
                        skill_text = Some(s);
                    }
                    Err(e) => {
                        let _ = std::fs::write(&fetch_log, format!("preset={preset} -> ERROR: {e1} | retry sau khi reset phiên -> ERROR: {e}\n"));
                        notes.push(format!(
                            "Media Server chưa có skill của preset này ({e}) — skill chỉ lấy từ Media Server, app không đọc skill local; runner dùng bản tất định."
                        ));
                    }
                }
            }
        }
    }
    let used_server_skill = skill_text.is_some();
    let request = serde_json::json!({
        "mode": "create",
        "skill": skill_text.as_deref().map(|s| s.as_str()).unwrap_or(""),
        "form": {
            "topic": topic,
            "preset_id": preset,
            "theme": theme.clone().unwrap_or_default(),
            "voice": voice.clone().unwrap_or_default(),
            "seconds": seconds.unwrap_or(60),
        },
        "project_dir": project.display().to_string(),
    });
    drop(skill_text);
    let mut ai_env = server_state.ai_env();
    if let Ok(dir) = app.path().app_config_dir() {
        ai_env.push((
            "VIDSKILL_VARIATION_DIR".to_string(),
            dir.join("variation_history").display().to_string(),
        ));
    }
    let result = run_antigravity(&p, &request, &ai_env)?;
    if result["ok"].as_bool() != Some(true) {
        return Err(result["error"]
            .as_str()
            .unwrap_or("antigravity_runner.py thất bại")
            .to_string());
    }
    if let Some(ns) = result["notes"].as_array() {
        notes.extend(ns.iter().filter_map(|n| n.as_str().map(str::to_string)));
    }
    Ok(AiDraftResult {
        script_path: project.join("script.json").display().to_string(),
        storyboard_path: project.join("storyboard.json").display().to_string(),
        project: project.display().to_string(),
        sentences: result["sentences"].as_u64().unwrap_or(0) as usize,
        beats: result["beats"].as_u64().unwrap_or(0) as usize,
        notes,
        used_server_skill,
        bds: result.get("bds").cloned(),
    })
}


/// Họ Bds: trạng thái hỏi–đáp dữ liệu thiếu của dự án (runner đọc INPUT.md +
/// bds_state.json). Frontend gọi khi mở dự án và sau khâu soạn: `awaiting`
/// = còn thiếu trường bắt buộc → STUDIO hỏi trong chat, chưa chạy dây chuyền.
#[tauri::command]
async fn ai_bds_status(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    slug: String,
) -> Result<serde_json::Value, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    let project = pipeline::project_dir(&p, &slug);
    if !project.is_dir() {
        return Ok(serde_json::json!({"ok": true, "is_bds": false, "awaiting": false}));
    }
    let server_state = app.state::<server_client::ServerState>();
    let ai_env = server_state.ai_env();
    let request = serde_json::json!({
        "mode": "bds_status",
        "project_dir": project.display().to_string(),
    });
    run_antigravity(&p, &request, &ai_env)
}

/// Họ Bds: user trả lời dữ liệu thiếu ngay trong chat (văn bản tự do, kể cả
/// dán nguyên tin rao) → runner bóc tách, điền INPUT.md, trả trạng thái mới.
/// Đủ trường bắt buộc thì frontend tự khởi động bước engine.
#[tauri::command]
async fn ai_bds_answer(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    slug: String,
    text: String,
) -> Result<serde_json::Value, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    let project = pipeline::project_dir(&p, &slug);
    let server_state = app.state::<server_client::ServerState>();
    let ai_env = server_state.ai_env();
    let request = serde_json::json!({
        "mode": "bds_answer",
        "project_dir": project.display().to_string(),
        "text": text,
    });
    let result = run_antigravity(&p, &request, &ai_env)?;
    if result["ok"].as_bool() != Some(true) {
        return Err(result["error"]
            .as_str()
            .unwrap_or("antigravity_runner.py thất bại")
            .to_string());
    }
    Ok(result)
}

/// Edit (Chat): gửi storyboard + script hiện tại và yêu cầu sửa cho runner.
/// Runner KHÔNG nhận skill ở luồng này (plan §3 Lớp 1).
#[tauri::command]
async fn ai_edit_project(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    slug: String,
    instruction: String,
) -> Result<AiEditResult, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    if instruction.trim().is_empty() {
        return Err("Chưa có yêu cầu chỉnh sửa.".into());
    }
    let project = pipeline::project_dir(&p, &slug);
    // Họ Bds: dự án KHÔNG có script.json — dữ liệu engine đọc nằm ở INPUT.md.
    // Lệnh sửa đi mode `bds_edit` của runner (áp vào INPUT.md), không qua
    // đường Edit storyboard của họ cards (đường cũ báo oan "chưa có script.json").
    if pipeline::project_preset(&project).as_deref() == Some("bds-review-sales")
        && project.join("INPUT.md").is_file()
    {
        let ai_env = app.state::<server_client::ServerState>().ai_env();
        let request = serde_json::json!({
            "mode": "bds_edit",
            "instruction": instruction,
            "project_dir": project.display().to_string(),
        });
        let result = run_antigravity(&p, &request, &ai_env)?;
        if result["ok"].as_bool() != Some(true) {
            return Err(result["error"]
                .as_str()
                .unwrap_or("Không thể xử lý yêu cầu sửa BDS")
                .to_string());
        }
        let summary = result["summary"]
            .as_array()
            .map(|a| a.iter().filter_map(|v| v.as_str().map(str::to_string)).collect())
            .unwrap_or_default();
        let rerun = result["rerun"].as_bool().unwrap_or(false);
        return Ok(AiEditResult { summary, rerun });
    }
    let read_json = |name: &str| -> Result<serde_json::Value, String> {
        let raw = std::fs::read_to_string(project.join(name))
            .map_err(|_| format!("Dự án chưa có {name}"))?;
        serde_json::from_str(&raw).map_err(|e| format!("{name} hỏng: {e}"))
    };
    let request = serde_json::json!({
        "mode": "edit",
        "instruction": instruction,
        "project_dir": project.display().to_string(),
        "script": read_json("script.json")?,
        "storyboard": read_json("storyboard.json")?,
    });
    let ai_env = app.state::<server_client::ServerState>().ai_env();
    let result = run_antigravity(&p, &request, &ai_env)?;
    if result["ok"].as_bool() != Some(true) {
        return Err(result["error"]
            .as_str()
            .unwrap_or("Không thể xử lý yêu cầu, vui lòng thử lại")
            .to_string());
    }
    let summary = result["summary"]
        .as_array()
        .map(|a| a.iter().filter_map(|v| v.as_str().map(str::to_string)).collect())
        .unwrap_or_default();
    Ok(AiEditResult { summary, rerun: true })
}

/// Chat hội thoại tự do qua AI router (mode `chat` của runner): system
/// prompt + rào phạm vi nằm cố định trong runner; frontend chỉ gửi tin
/// nhắn, lịch sử gần nhất và ngữ cảnh dự án đang mở. Skill KHÔNG đi qua
/// luồng này.
#[tauri::command]
async fn ai_chat(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    slug: Option<String>,
    text: String,
    history: Vec<serde_json::Value>,
    preset: Option<String>,
    voice: Option<String>,
) -> Result<serde_json::Value, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if text.trim().is_empty() {
        return Err("Chưa có nội dung tin nhắn.".into());
    }
    let project_dir = slug
        .as_deref()
        .filter(|s| pipeline::valid_slug(s))
        .map(|s| pipeline::project_dir(&p, s).display().to_string())
        .unwrap_or_default();
    let ai_env = app.state::<server_client::ServerState>().ai_env();
    let request = serde_json::json!({
        "mode": "chat",
        "text": text,
        "history": history,
        "project_dir": project_dir,
        "preset": preset.unwrap_or_default(),
        "voice": voice.unwrap_or_default(),
    });
    let result = run_antigravity(&p, &request, &ai_env)?;
    if result["ok"].as_bool() != Some(true) {
        return Err(result["error"]
            .as_str()
            .unwrap_or("Không trò chuyện được lúc này")
            .to_string());
    }
    Ok(result)
}

/// Đường dẫn file trạng thái quét thư mục video: bảng số thứ tự → đường
/// dẫn file do runner ghi, nằm trong thư mục cấu hình app (cùng chỗ với
/// server.json) để sống qua các lần mở app.
fn folder_scan_state_path(app: &tauri::AppHandle) -> String {
    let dir = app
        .path()
        .app_config_dir()
        .unwrap_or_else(|_| PathBuf::from("."));
    dir.join("folder_scan.json").display().to_string()
}

/// Chat: đọc cả thư mục video (runner mode `folder_scan`) — quét từng file
/// video trong đúng thư mục user chỉ định: ffprobe (độ dài, độ phân giải,
/// track tiếng, dung lượng) + trích frame + AI thị giác qua router đọc
/// chữ/cảnh (best-effort). Frontend đăng bảng tổng hợp đánh số trong chat.
#[tauri::command]
async fn ai_folder_scan(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    path: String,
) -> Result<serde_json::Value, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if path.trim().is_empty() {
        return Err("Chưa có đường dẫn thư mục cần đọc.".into());
    }
    let ai_env = app.state::<server_client::ServerState>().ai_env();
    let request = serde_json::json!({
        "mode": "folder_scan",
        "path": path,
        "state_path": folder_scan_state_path(&app),
    });
    let result = run_antigravity(&p, &request, &ai_env)?;
    if result["ok"].as_bool() != Some(true) {
        return Err(result["error"]
            .as_str()
            .unwrap_or("Không đọc được thư mục video")
            .to_string());
    }
    Ok(result)
}

/// Chat: tra đường dẫn của file số N trong bảng quét thư mục gần nhất
/// (runner mode `folder_pick`, đọc folder_scan.json đã lưu bền).
#[tauri::command]
async fn ai_folder_pick(
    app: tauri::AppHandle,
    state: tauri::State<'_, Mutex<config::Paths>>,
    index: u32,
) -> Result<serde_json::Value, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    let ai_env = app.state::<server_client::ServerState>().ai_env();
    let request = serde_json::json!({
        "mode": "folder_pick",
        "index": index,
        "state_path": folder_scan_state_path(&app),
    });
    let result = run_antigravity(&p, &request, &ai_env)?;
    if result["ok"].as_bool() != Some(true) {
        return Err(result["error"]
            .as_str()
            .unwrap_or("Không tra được file trong bảng quét")
            .to_string());
    }
    Ok(result)
}

/// Xoá kết quả dựng lần trước (vo.wav, timing.json, mix.wav, compositions/, index.html)
/// nhưng **giữ** ảnh/bản đồ/sfx/font để không phải tải lại.
#[tauri::command]
fn clean_project(
    state: tauri::State<'_, Mutex<config::Paths>>,
    slug: String,
) -> Result<story::Cleaned, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if !pipeline::valid_slug(&slug) {
        return Err(format!("Slug không hợp lệ: “{slug}”."));
    }
    let project = pipeline::project_dir(&p, &slug);
    if !project.is_dir() {
        return Ok(story::Cleaned {
            kept: Vec::new(),
            removed: Vec::new(),
        });
    }
    Ok(story::clean_generated(&project))
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {    let paths = config::detect();
    println!("[vidskill] ROOT   = {}", paths.root.display());
    println!("[vidskill] OUTPUT = {}", paths.output.display());

    let app = tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .manage(Mutex::new(paths))
        .manage(std::sync::Arc::new(pipeline::Runner::new()))
        .setup(|app| {
            let dir = app
                .path()
                .app_config_dir()
                .unwrap_or_else(|_| std::path::PathBuf::from("."));
            app.manage(server_client::ServerState::load(dir.join("server.json")));
            if let Ok(mut p) = app.state::<Mutex<config::Paths>>().lock() {
                apply_saved_dirs(app.handle(), &mut p);
            }
            // Resource dir của bản cài có thể chứa bundled/ (khai trong
            // tauri.conf.json bundle.resources) — ưu tiên nó cho CODE nếu
            // detect() chưa thấy.
            if let Ok(rd) = app.path().resource_dir() {
                let b = rd.join("bundled");
                if b.join("skills-v2").is_dir() {
                    if let Ok(mut p) = app.state::<Mutex<config::Paths>>().lock() {
                        if p.bundled.is_none() {
                            p.repo = b.clone();
                            if b.join("editkit").is_dir() {
                                p.kit = b.join("editkit");
                            }
                            if b.join("voiceclone").is_dir()
                                && !p
                                    .vieneu
                                    .join(".venv")
                                    .join("Scripts")
                                    .join("python.exe")
                                    .is_file()
                            {
                                p.vieneu = b.join("voiceclone");
                            }
                            if b.join("voice_samples").is_dir() {
                                p.voice_samples = b.join("voice_samples");
                            }
                            p.bundled = Some(b);
                        }
                    }
                }
            }
            let paths = app.state::<Mutex<config::Paths>>().lock().unwrap().clone();
            watcher::start(app.handle().clone(), paths);

            // HTTP server nội bộ để cấp media cho player (duration/seek) —
            // bind lỗi thì bỏ qua, app vẫn dùng protocol như cũ.
            if let Some(port) = http_server::start(app.handle().clone()) {
                media::set_media_http_port(port);
            }
            Ok(())
        })
        .register_uri_scheme_protocol("vidskill", |ctx, req| protocol::handle(&ctx, &req))
        .invoke_handler(tauri::generate_handler![
            get_paths,
            app_exit,
            list_videos,
            video_url,
            qa_url,
            voice_url,
            image_url,
            reveal_in_explorer,
            write_voice_choice,
            read_voice_choice,
            pipeline_steps,
            check_env,
            plan_step,
            run_step,
            cancel_step,
            make_slug,
            parse_command,
            clone_voice,
            pick_audio_files,
            pick_output_dir,
            set_output_dir,
            pick_folder,
            set_custom_dir,
            scaffold_project,
            read_timing,
            draft_script,
            read_script,
            clean_project,
            server_client::server_get_settings,
            server_client::server_set_settings,
            server_client::server_activate,
            server_client::server_key_lock,
            server_client::server_showreels,
            server_client::server_runtime_manifest,
            server_client::server_set_ai_settings,
            server_client::server_ai_test,
            ai_draft_script,
            ai_edit_project,
            ai_chat,
            ai_bds_status,
            ai_bds_answer,
            ai_folder_scan,
            ai_folder_pick,
            muse_connect::muse_status,
            muse_connect::muse_start,
            muse_connect::muse_open_login,
            muse_connect::muse_open_dashboard,
            muse_connect::muse_import_cookies,
            muse_connect::muse_open_extensions,
            runtime_setup::runtime_status,
            runtime_setup::runtime_setup
        ])
        .build(tauri::generate_context!())
        .expect("error while building Vidskill Studio");

    app.run(|_app, _event| {});
}

/// Bề mặt test cho các module bên trong (chỉ dùng trong `tests/`).
pub mod testing {
    use std::path::PathBuf;

    use crate::config::Paths;
    use crate::media::VideoItem;

    /// Bản sao `Paths` có thể dựng trong test (các field gốc là private).
    #[derive(Clone)]
    pub struct PathsForTest {
        pub root: PathBuf,
        pub repo: PathBuf,
        pub output: PathBuf,
        pub voice_samples: PathBuf,
    }

    impl From<PathsForTest> for Paths {
        fn from(t: PathsForTest) -> Self {
            let kit = t.root.join("herk-edit-kit");
            Paths {
                vieneu: t.root.join("VieNeu-TTS"),
                muse2api: t.root.join("muse2api"),
                root: t.root,
                repo: t.repo,
                kit,
                output: t.output,
                voice_samples: t.voice_samples,
                runtime: None,
                bundled: None,
            }
        }
    }

    pub fn list_videos_for_test(p: &PathsForTest) -> Vec<VideoItem> {
        crate::media::list_videos(&p.clone().into())
    }

    /// Kiểm tra đường dẫn có nằm trong `<ROOT>` không (chống lộ ổ đĩa).
    pub fn file_url_for_test(p: &PathsForTest, path: &str) -> Option<String> {
        crate::media::file_url(&p.clone().into(), path)
    }

    /// Kiểm tra chuỗi path tương đối có an toàn không (chặn path traversal).
    pub fn sanitize_rel_for_test(raw: &str) -> Option<std::path::PathBuf> {
        crate::protocol::sanitize_rel(raw)
    }

    /// Cắt tiền tố scheme khỏi URI media (xem `protocol::strip_media_prefix`).
    pub fn strip_media_prefix_for_test(uri: &str) -> String {
        crate::protocol::strip_media_prefix(uri)
    }

    /// Đọc một đoạn byte theo header Range (xem `protocol::serve_range`).
    pub fn serve_range_for_test(
        path: &std::path::Path,
        range: &str,
    ) -> Result<(Vec<u8>, u64, u64, u64), String> {
        crate::protocol::serve_range(path, range)
    }

    // -- pipeline --------------------------------------------------------

    /// Tách câu lệnh chat → (preset, giọng, giây, theme, chủ đề).
    pub fn parse_command_for_test(
        text: &str,
    ) -> (Option<String>, Option<String>, Option<u32>, Option<String>, String) {
        let c = crate::pipeline::parse_command(text);
        (c.preset, c.voice, c.seconds, c.theme, c.topic)
    }

    /// Sinh slug từ chủ đề.
    pub fn slugify_for_test(s: &str) -> String {
        crate::pipeline::slugify(s)
    }

    /// Kiểm tra slug hợp lệ.
    pub fn valid_slug_for_test(s: &str) -> bool {
        crate::pipeline::valid_slug(s)
    }

    /// Dựng tham số bước cho test (đường dẫn dự án suy từ slug).
    pub fn step_args_for_test(p: &PathsForTest, slug: &str) -> crate::pipeline::StepArgs {
        let paths: Paths = p.clone().into();
        crate::pipeline::StepArgs {
            project: crate::pipeline::project_dir(&paths, slug),
            slug: slug.to_string(),
            assets_json: None,
            script_json: None,
            storyboard_json: None,
            quality: "draft".into(),
            acts: None,
            theme: None,
        }
    }

    /// Dựng `Invocation` cho một bước (không chạy).
    pub fn invocation_for_test(
        p: &PathsForTest,
        step: &str,
        a: &crate::pipeline::StepArgs,
    ) -> Result<crate::pipeline::Invocation, String> {
        crate::pipeline::invocation(&p.clone().into(), step, a)
    }

    /// Dựng lệnh scaffold `new-project` (không chạy).
    pub fn new_project_invocation_for_test(
        p: &PathsForTest,
        skill: &str,
        slug: &str,
        theme: Option<&str>,
    ) -> Option<crate::pipeline::Invocation> {
        crate::pipeline::new_project_invocation(&p.clone().into(), skill, slug, theme)
    }

    /// Kiểm tra tiền điều kiện của một bước.
    pub fn precheck_for_test(
        p: &PathsForTest,
        step: &str,
        a: &crate::pipeline::StepArgs,
    ) -> Result<(), String> {
        crate::pipeline::precheck(&p.clone().into(), step, a)
    }

    /// Danh sách bước + thứ tự.
    pub fn steps_for_test() -> Vec<(String, String)> {
        crate::pipeline::STEPS
            .iter()
            .map(|(a, b)| (a.to_string(), b.to_string()))
            .collect()
    }

    /// Danh sách bước của một dự án, theo họ preset của storyboard.
    pub fn steps_for_project_for_test(project: &std::path::Path) -> Vec<(String, String)> {
        crate::pipeline::steps_for_project(project)
            .into_iter()
            .map(|s| (s.id, s.label))
            .collect()
    }

    /// Ghi preset vào meta.json của dự án.
    pub fn record_project_preset_for_test(project: &std::path::Path, preset: &str) -> bool {
        crate::pipeline::record_project_preset(project, preset)
    }

    /// Đọc preset đã ghi trong meta.json của dự án.
    pub fn project_preset_for_test(project: &std::path::Path) -> Option<String> {
        crate::pipeline::project_preset(project)
    }

    /// Sinh slug duy nhất không trùng thư mục đã tồn tại.
    pub fn unique_slug_for_test(output_root: &std::path::Path, base: &str) -> String {
        crate::pipeline::unique_slug(output_root, base)
    }

    /// Bỏ dấu tiếng Việt một ký tự.
    pub fn deaccent_for_test(c: char) -> char {
        crate::pipeline::deaccent_for_test(c)
    }

    // -- story -----------------------------------------------------------

    /// Soạn kịch bản từ chủ đề (không ghi file).
    pub fn draft_for_test(
        topic: &str,
        slug: &str,
        seconds: u32,
    ) -> (crate::story::ScriptFile, crate::story::Storyboard) {
        let d = crate::story::draft(topic, slug, seconds, "", "");
        (d.script, d.storyboard)
    }

    /// Ghi kịch bản vào thư mục dự án, trả về đường dẫn script.json.
    pub fn write_draft_for_test(
        project: &std::path::Path,
        topic: &str,
        slug: &str,
        seconds: u32,
    ) -> Result<String, String> {
        let d = crate::story::draft(topic, slug, seconds, "", "");
        let (sp, _) = crate::story::write_draft(project, &d)?;
        Ok(sp.display().to_string())
    }

    /// Đọc lại script.json đã ghi.
    pub fn read_script_for_test(project: &std::path::Path) -> Option<crate::story::ScriptFile> {
        crate::story::read_script(project)
    }

    /// Dọn kết quả dựng cũ, trả về (giữ lại, đã xoá).
    pub fn clean_generated_for_test(project: &std::path::Path) -> (Vec<String>, Vec<String>) {
        let c = crate::story::clean_generated(project);
        (c.kept, c.removed)
    }

    /// Thời lượng ước tính theo số câu.
    pub fn estimate_seconds_for_test(project: &std::path::Path) -> Option<f64> {
        crate::story::read_script(project).map(|s| crate::story::estimate_seconds(&s.sentences))
    }

    /// Số câu cho một thời lượng mục tiêu.
    pub fn sentence_count_for_test(seconds: u32) -> usize {
        crate::story::sentence_count(seconds)
    }

    /// Cắt gọn theo số từ.
    pub fn clamp_words_for_test(s: &str, max: usize) -> String {
        crate::story::clamp_words(s, max)
    }

    /// Cắt gọn theo số ký tự (giới hạn slot của card).
    pub fn clamp_chars_for_test(s: &str, max: usize) -> String {
        crate::story::clamp_chars(s, max)
    }

    /// Giới hạn ký tự thật của một slot trong card.
    pub fn slot_limit_for_test(card: &str, slot: &str) -> usize {
        crate::story::slot_limit(card, slot)
    }
}

#[cfg(test)]
mod tests {
    use super::{beat_durations_from, compile_storyboard, is_real_engine, local_engine_style};

    #[test]
    fn beat_durations_are_a_per_beat_list() {
        let timing = serde_json::json!({
            "sentences": [
                {"start": 0.0, "end": 2.0},
                {"start": 2.0, "end": 5.0},
                {"start": 5.0, "end": 9.0}
            ],
            "total": 9.0
        });
        let storyboard = serde_json::json!({
            "beats": [
                {"from": 1, "to": 2},
                {"from": 3, "to": 3},
                {"from": 9, "to": 9}
            ]
        });
        // Beat 1-2 spans sentences 1..2 (0→5s), beat 3 is sentence 3 alone
        // (5→9s), beat 4 is out of range and pads to 0.0 to stay 1-1.
        assert_eq!(beat_durations_from(&timing, &storyboard), vec![5.0, 4.0, 0.0]);
    }

    #[test]
    fn beat_durations_keep_inter_beat_pauses() {
        // 3 câu có nghỉ sau mỗi câu; beat 1 ôm câu 1-2, beat 2 ôm câu 3.
        let timing = serde_json::json!({
            "sentences": [
                {"start": 0.4, "end": 6.0, "pause_after": 1.3, "scene_end": 7.3},
                {"start": 7.3, "end": 11.14, "pause_after": 1.5, "scene_end": 12.64},
                {"start": 12.64, "end": 16.96, "pause_after": 0.7, "scene_end": 17.66}
            ],
            "total": 17.66
        });
        let storyboard = serde_json::json!({
            "beats": [{"from": 1, "to": 2}, {"from": 3, "to": 3}]
        });
        // Beat 1: 0.0 -> 12.64 (gồm lặng mở đầu 0.4s + nghỉ sau câu 2);
        // beat 2: 12.64 -> 17.66. Tổng = 17.66 = total của timing.
        assert_eq!(beat_durations_from(&timing, &storyboard), vec![12.64, 5.02]);
    }

    #[test]
    fn compile_storyboard_widens_single_sentence_beats_only() {
        let storyboard = serde_json::json!({
            "beats": [
                {"from": 1, "to": 29},
                {"from": 30, "to": 30},
                {"from": 31, "to": 57}
            ]
        });
        let (sent, fixed) = compile_storyboard(&storyboard);
        assert_eq!(fixed, 1);
        assert_eq!(sent["beats"][0]["to"], 29);
        assert_eq!(sent["beats"][1]["to"], 31);
        assert_eq!(sent["beats"][2]["to"], 57);
        // The project's own storyboard is untouched.
        assert_eq!(storyboard["beats"][1]["to"], 30);
    }

    #[test]
    fn real_engine_rejects_stub_and_unknown() {
        assert!(!is_real_engine("fallback"));
        assert!(!is_real_engine(" FALLBACK "));
        assert!(!is_real_engine(""));
        assert!(!is_real_engine("unknown"));
        assert!(is_real_engine("cards-v2"));
        assert!(is_real_engine("hyperframes"));
    }

    #[test]
    fn local_engine_style_maps_preset_ids_to_kit_styles() {
        // Style đã là style engine của kit → giữ nguyên.
        let sb = serde_json::json!({"style": "vox-explainer", "beats": []});
        assert_eq!(local_engine_style(&sb).as_deref(), Some("vox-explainer"));
        let sb = serde_json::json!({"style": "kallaway", "beats": []});
        assert_eq!(local_engine_style(&sb).as_deref(), Some("kallaway"));
        // Storyboard mang id preset nhưng dùng card vox-explainer.* → vox-explainer.
        let sb = serde_json::json!({
            "style": "explained-cartoon-story-hyd",
            "beats": [{"card": "vox-explainer.t1.section.stacked", "from": 1, "to": 2}]
        });
        assert_eq!(local_engine_style(&sb).as_deref(), Some("vox-explainer"));
        // Id preset + card lạ → không suy được, để cards.py tự báo lỗi.
        let sb = serde_json::json!({
            "style": "some-other-preset",
            "beats": [{"card": "other.t1.x", "from": 1, "to": 2}]
        });
        assert_eq!(local_engine_style(&sb), None);
    }
}
