mod config;
mod crypto;
mod media;
mod pipeline;
mod protocol;
mod server_client;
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
        voices: media::list_voice_files(&p),
    })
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
fn pipeline_steps() -> Vec<pipeline::Step> {
    pipeline::steps()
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

    let start = pipeline::STEPS
        .iter()
        .position(|(id, _)| *id == args.step)
        .ok_or_else(|| format!("Bước không hợp lệ: {}", args.step))?;
    let plan: Vec<String> = if args.chain {
        pipeline::STEPS[start..]
            .iter()
            .map(|(id, _)| (*id).to_string())
            .collect()
    } else {
        vec![pipeline::STEPS[start].0.to_string()]
    };

    // Tiền kiểm mọi bước trước khi chạy bất cứ thứ gì — tránh hỏng giữa đường.
    for step in &plan {
        pipeline::precheck(&p, step, &sa)?;
    }

    let runner: tauri::State<'_, std::sync::Arc<pipeline::Runner>> = app.state();
    let svc = runner.inner().clone();
    let run_id = svc.new_run_id();

    let app2 = app.clone();
    let rid = run_id.clone();
    std::thread::spawn(move || {
        for step in plan {
            let inv = match pipeline::invocation(&p, &step, &sa) {
                Ok(i) => i,
                Err(e) => {
                    let _ = app2.emit("pipeline:error", (rid.clone(), step.clone(), e));
                    return;
                }
            };
            match pipeline::run_streaming(&app2, &svc, &rid, &step, &inv) {
                Ok(Some(0)) => continue,
                Ok(code) => {
                    let _ = app2.emit("pipeline:abort", (rid.clone(), step.clone(), code));
                    return;
                }
                Err(e) => {
                    let _ = app2.emit("pipeline:error", (rid.clone(), step.clone(), e));
                    return;
                }
            }
        }
        let _ = app2.emit("pipeline:complete", rid.clone());
    });

    Ok(run_id)
}

/// Huỷ tiến trình theo `run_id`.
#[tauri::command]
fn cancel_step(app: tauri::AppHandle, run_id: String) -> bool {
    let r: std::sync::Arc<pipeline::Runner> = app.state::<std::sync::Arc<pipeline::Runner>>().inner().clone();
    r.cancel(&run_id)
}

/// Sinh slug từ chủ đề (dùng cho nút "Tạo dự án").
#[tauri::command]
fn make_slug(topic: String) -> String {
    pipeline::slugify(&topic)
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
    if !p
        .repo
        .join("skills-v2")
        .join(&skill)
        .join("SKILL.md")
        .is_file()
    {
        return Err(format!("Không thấy preset “{skill}” trong skills-v2/."));
    }

    let inv = pipeline::new_project_invocation(&p, &skill, &slug, theme.as_deref())
        .ok_or_else(|| "Không thấy script new-project.bat/sh.".to_string())?;

    let mut cmd = std::process::Command::new(&inv.program);
    cmd.args(&inv.args)
        .current_dir(&inv.cwd)
        .stdin(std::process::Stdio::null());
    pipeline::apply_env(&mut cmd);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000);
    }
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
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000);
    }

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
            Ok(())
        })
        .register_uri_scheme_protocol("vidskill", |ctx, req| protocol::handle(&ctx, &req))
        .invoke_handler(tauri::generate_handler![
            get_paths,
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
            scaffold_project,
            read_timing,
            draft_script,
            read_script,
            clean_project,
            server_client::server_get_settings,
            server_client::server_set_settings,
            server_client::server_activate,
            server_client::server_showreels,
            server_client::server_runtime_manifest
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
