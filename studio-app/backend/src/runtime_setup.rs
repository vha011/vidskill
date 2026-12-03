//! Chuẩn bị runtime lần đầu (first-run).
//!
//! App đóng gói chỉ mang CODE nhẹ (`bundled/`). Phần nặng — venv của
//! voiceclone, models, `node_modules` của editkit, `node`/`ffmpeg` — nằm ở
//! `%LOCALAPPDATA%\VidskillStudio\runtime` và được dựng ở lần mở đầu khi
//! thiếu, theo thứ tự nguồn:
//!   (a) gói zip trong `runtime-package/` (cạnh exe / trong source app),
//!   (b) chép từ thư mục dev có sẵn trên máy (`D:\Downloads\git\...`),
//!   (c) `runtime_manifest` từ Media Server — hiện server CHƯA host gói
//!       (manifest không có URL tải) nên nguồn này chỉ được ghi log rõ ràng.
//!
//! Tiến độ phát qua event `runtime:progress` {component, phase, message}.

use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::Mutex;

use serde::Serialize;
use tauri::{AppHandle, Emitter, Manager};

use crate::config::{self, Paths};
use crate::pipeline;
use crate::server_client::{self, ServerState};

#[derive(Serialize, Clone)]
pub struct ComponentStatus {
    pub id: String,
    pub label: String,
    pub ok: bool,
    pub detail: String,
}

#[derive(Serialize, Clone)]
pub struct RuntimeStatus {
    pub ready: bool,
    pub runtime_dir: String,
    pub components: Vec<ComponentStatus>,
}

#[derive(Serialize, Clone)]
struct ProgressEvent {
    component: String,
    phase: String,
    message: String,
}

fn emit(app: &AppHandle, component: &str, phase: &str, message: &str) {
    let _ = app.emit(
        "runtime:progress",
        ProgressEvent {
            component: component.to_string(),
            phase: phase.to_string(),
            message: message.to_string(),
        },
    );
}

/// Hai thư mục model bắt buộc trong HF hub.
const MODEL_DIRS: [&str; 2] = [
    "models--pnnbao-ump--VieNeu-TTS-v3-Turbo",
    "models--OpenMOSS-Team--MOSS-Audio-Tokenizer-Nano-ONNX",
];

/// Các thư mục `hub/` ứng viên chứa models: models của runtime trước,
/// sau đó tới HF cache mặc định của máy.
fn hub_candidates(p: &Paths) -> Vec<PathBuf> {
    let mut out = Vec::new();
    if let Some(m) = p.models_dir() {
        out.push(m.join("hub"));
    }
    if let Ok(h) = std::env::var("HF_HOME") {
        if !h.trim().is_empty() {
            out.push(PathBuf::from(h).join("hub"));
        }
    }
    if let Some(home) = std::env::var_os("USERPROFILE").or_else(|| std::env::var_os("HOME")) {
        out.push(
            PathBuf::from(home)
                .join(".cache")
                .join("huggingface")
                .join("hub"),
        );
    }
    out
}

fn models_ok(p: &Paths) -> bool {
    hub_candidates(p)
        .iter()
        .any(|hub| MODEL_DIRS.iter().all(|d| hub.join(d).is_dir()))
}

fn probe_program(program: &str, arg: &str) -> bool {
    let mut cmd = Command::new(program);
    cmd.arg(arg);
    pipeline::hide_console(&mut cmd);
    cmd.output().map(|o| o.status.success()).unwrap_or(false)
}

fn bin_ok(p: &Paths) -> bool {
    let in_bin = p
        .bin_dir()
        .map(|b| b.join("node.exe").is_file() && b.join("ffmpeg.exe").is_file())
        .unwrap_or(false);
    in_bin || (probe_program("node", "--version") && probe_program("ffmpeg", "-version"))
}

fn component_list(p: &Paths) -> Vec<ComponentStatus> {
    let scripts_ok = pipeline::scripts_dir(p).join("new-project.ps1").is_file();
    let kit_code_ok = p.kit.join("package.json").is_file();
    let nm_ok = p.kit.join("node_modules").join("hyperframes").is_dir();
    let venv = pipeline::venv_python(p);
    let samples_ok = std::fs::read_dir(&p.voice_samples)
        .map(|mut it| {
            it.any(|e| {
                e.map(|x| {
                    x.path()
                        .extension()
                        .map(|s| s.eq_ignore_ascii_case("wav"))
                        .unwrap_or(false)
                })
                .unwrap_or(false)
            })
        })
        .unwrap_or(false);
    vec![
        ComponentStatus {
            id: "code".into(),
            label: "Mã nguồn pipeline (skills-v2)".into(),
            ok: scripts_ok,
            detail: pipeline::scripts_dir(p).display().to_string(),
        },
        ComponentStatus {
            id: "editkit".into(),
            label: "Mã nguồn editkit".into(),
            ok: kit_code_ok,
            detail: p.kit.display().to_string(),
        },
        ComponentStatus {
            id: "node_modules".into(),
            label: "Thư viện render (editkit/node_modules)".into(),
            ok: nm_ok,
            detail: p.kit.join("node_modules").display().to_string(),
        },
        ComponentStatus {
            id: "venv".into(),
            label: "Python giọng đọc (voiceclone/.venv)".into(),
            ok: venv.is_some(),
            detail: venv
                .map(|v| v.display().to_string())
                .unwrap_or_else(|| p.vieneu.join(".venv").display().to_string()),
        },
        ComponentStatus {
            id: "models".into(),
            label: "Model giọng (VieNeu v3 Turbo + MOSS)".into(),
            ok: models_ok(p),
            detail: "HF hub: VieNeu-TTS-v3-Turbo + MOSS-Audio-Tokenizer".into(),
        },
        ComponentStatus {
            id: "bin".into(),
            label: "Node.js + ffmpeg".into(),
            ok: bin_ok(p),
            detail: p
                .bin_dir()
                .map(|b| b.display().to_string())
                .unwrap_or_else(|| "PATH".into()),
        },
        ComponentStatus {
            id: "voice_samples".into(),
            label: "Giọng mẫu (voice_samples)".into(),
            ok: samples_ok,
            detail: p.voice_samples.display().to_string(),
        },
    ]
}

pub fn status(p: &Paths) -> RuntimeStatus {
    let components = component_list(p);
    RuntimeStatus {
        ready: components.iter().all(|c| c.ok),
        runtime_dir: config::runtime_dir()
            .map(|d| d.display().to_string())
            .unwrap_or_default(),
        components,
    }
}

#[tauri::command]
pub fn runtime_status(state: tauri::State<'_, Mutex<Paths>>) -> RuntimeStatus {
    let p = state.lock().map(|g| g.clone()).unwrap_or_else(|_| config::detect());
    status(&p)
}

// ---------------------------------------------------------------------------
// Nguồn (a): gói zip runtime-package
// ---------------------------------------------------------------------------

fn package_dirs(app: &AppHandle, p: &Paths) -> Vec<PathBuf> {
    let mut out = Vec::new();
    if let Ok(v) = std::env::var("VIDSKILL_RUNTIME_PACKAGE") {
        if !v.trim().is_empty() {
            out.push(PathBuf::from(v));
        }
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            out.push(dir.join("runtime-package"));
            if let Some(parent) = dir.parent() {
                out.push(parent.join("runtime-package"));
            }
        }
    }
    if let Ok(rd) = app.path().resource_dir() {
        out.push(rd.join("runtime-package"));
    }
    // Dev: runtime-package nằm trong studio-app (repo/studio-app hoặc bundled/..)
    out.push(p.repo.join("studio-app").join("runtime-package"));
    if let Some(b) = &p.bundled {
        if let Some(parent) = b.parent() {
            out.push(parent.join("runtime-package"));
        }
    }
    if let Ok(cwd) = std::env::current_dir() {
        out.push(cwd.join("runtime-package"));
        out.push(cwd.join("studio-app").join("runtime-package"));
    }
    out.retain(|d| d.is_dir());
    out
}

fn find_package(app: &AppHandle, p: &Paths, file: &str) -> Option<PathBuf> {
    package_dirs(app, p)
        .iter()
        .map(|d| d.join(file))
        .find(|f| f.is_file())
}

fn extract_zip(zip_path: &Path, dest: &Path) -> Result<(), String> {
    let file = std::fs::File::open(zip_path).map_err(|e| e.to_string())?;
    let mut ar = zip::ZipArchive::new(file).map_err(|e| e.to_string())?;
    for i in 0..ar.len() {
        let mut entry = ar.by_index(i).map_err(|e| e.to_string())?;
        let Some(rel) = entry.enclosed_name() else {
            continue;
        };
        let out = dest.join(rel);
        if entry.is_dir() {
            std::fs::create_dir_all(&out).map_err(|e| e.to_string())?;
        } else {
            if let Some(parent) = out.parent() {
                std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
            }
            let mut f = std::fs::File::create(&out).map_err(|e| e.to_string())?;
            std::io::copy(&mut entry, &mut f).map_err(|e| e.to_string())?;
        }
    }
    Ok(())
}

// ---------------------------------------------------------------------------
// Nguồn (b): chép từ thư mục dev trên máy
// ---------------------------------------------------------------------------

fn copy_dir(src: &Path, dst: &Path, exclude_dirs: &[&str]) -> Result<(), String> {
    if !src.is_dir() {
        return Err(format!("Không có thư mục nguồn: {}", src.display()));
    }
    std::fs::create_dir_all(dst).map_err(|e| e.to_string())?;
    #[cfg(windows)]
    {
        let mut cmd = Command::new("robocopy");
        cmd.arg(src).arg(dst).args(["/E", "/MT:16", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"]);
        pipeline::hide_console(&mut cmd);
        if !exclude_dirs.is_empty() {
            cmd.arg("/XD");
            for d in exclude_dirs {
                cmd.arg(d);
            }
        }
        match cmd.status() {
            Ok(st) if st.code().map(|c| c < 8).unwrap_or(false) => return Ok(()),
            Ok(st) => return Err(format!("robocopy thoát với mã {:?}", st.code())),
            Err(_) => { /* rơi xuống chép bằng fs */ }
        }
    }
    copy_dir_fs(src, dst, exclude_dirs)
}

fn copy_dir_fs(src: &Path, dst: &Path, exclude_dirs: &[&str]) -> Result<(), String> {
    for entry in std::fs::read_dir(src).map_err(|e| e.to_string())? {
        let entry = entry.map_err(|e| e.to_string())?;
        let path = entry.path();
        let name = entry.file_name().to_string_lossy().to_string();
        let target = dst.join(&name);
        if path.is_dir() {
            if exclude_dirs.iter().any(|d| *d == name) {
                continue;
            }
            std::fs::create_dir_all(&target).map_err(|e| e.to_string())?;
            copy_dir_fs(&path, &target, exclude_dirs)?;
        } else {
            std::fs::copy(&path, &target).map_err(|e| e.to_string())?;
        }
    }
    Ok(())
}

/// Gốc dev trên máy (chứa VieNeu-TTS / herk-edit-kit) nếu có.
fn dev_root(p: &Paths) -> Option<PathBuf> {
    let mut cands = vec![p.root.clone()];
    if let Ok(v) = std::env::var("VIDSKILL_ROOT") {
        if !v.trim().is_empty() {
            cands.push(PathBuf::from(v));
        }
    }
    cands.into_iter().find(|r| {
        r.join("VieNeu-TTS").join(".venv").is_dir() || r.join("herk-edit-kit").is_dir()
    })
}

fn where_first(program: &str) -> Option<PathBuf> {
    let mut cmd = Command::new("where");
    cmd.arg(program);
    pipeline::hide_console(&mut cmd);
    let out = cmd.output().ok()?;
    if !out.status.success() {
        return None;
    }
    String::from_utf8_lossy(&out.stdout)
        .lines()
        .map(|l| l.trim().to_string())
        .find(|l| !l.is_empty())
        .map(PathBuf::from)
}

// ---------------------------------------------------------------------------
// Chuẩn bị
// ---------------------------------------------------------------------------

/// Đọc manifest từ Media Server và tóm tắt vào log chuẩn bị (nguồn c).
async fn manifest_note(app: &AppHandle) -> String {
    let Some(state) = app.try_state::<ServerState>() else {
        return "Media Server: chưa có trạng thái server — bỏ qua nguồn (c).".to_string();
    };
    match server_client::runtime_manifest(&state).await {
        Ok(v) => {
            let mut urls = 0usize;
            let mut names: Vec<String> = Vec::new();
            if let Some(pkgs) = v.get("packages").and_then(|x| x.as_array()) {
                for pkg in pkgs {
                    let id = pkg
                        .get("id")
                        .and_then(|x| x.as_str())
                        .unwrap_or("?")
                        .to_string();
                    let url = pkg.get("url").and_then(|x| x.as_str()).unwrap_or("");
                    if !url.trim().is_empty() {
                        urls += 1;
                    }
                    names.push(id);
                }
            }
            if urls == 0 {
                format!(
                    "Media Server: manifest có {} gói ({}) nhưng KHÔNG có URL tải — server chưa host gói runtime, bỏ qua nguồn (c).",
                    names.len(),
                    names.join(", ")
                )
            } else {
                format!(
                    "Media Server: manifest có {urls} URL tải — nguồn (c) khả dụng khi cần."
                )
            }
        }
        Err(e) => format!("Media Server: không đọc được runtime manifest ({e}) — bỏ qua nguồn (c)."),
    }
}

fn prepare_component(app: &AppHandle, p: &Paths, rt: &Path, id: &str) -> Result<(), String> {
    match id {
        "code" => {
            if let Some(z) = find_package(app, p, "code.zip") {
                emit(app, id, "log", &format!("Giải nén {} …", z.display()));
                return extract_zip(&z, rt);
            }
            let root = dev_root(p).ok_or("Không thấy gói code.zip và không có thư mục dev để chép.")?;
            emit(app, id, "log", "Chép skills-v2 + voice_samples từ thư mục dev…");
            copy_dir(&root.join("vidskill").join("skills-v2"), &rt.join("skills-v2"), &["__pycache__", "node_modules"])?;
            copy_dir(&root.join("vidskill").join("voice_samples"), &rt.join("voice_samples"), &[])?;
            // voiceclone code (không kèm .venv)
            copy_dir(&root.join("VieNeu-TTS"), &rt.join("voiceclone"), &[".venv", ".git", "__pycache__"])
        }
        "editkit" => {
            if pipeline::scripts_dir(p).join("new-project.ps1").is_file() {
                // code.zip ở bước "code" đã gồm editkit; ở đây thử lại zip nếu còn thiếu
            }
            if let Some(z) = find_package(app, p, "code.zip") {
                emit(app, id, "log", &format!("Giải nén {} …", z.display()));
                return extract_zip(&z, rt);
            }
            let root = dev_root(p).ok_or("Không thấy gói code.zip và không có thư mục dev để chép.")?;
            emit(app, id, "log", "Chép mã editkit từ thư mục dev…");
            copy_dir(
                &root.join("herk-edit-kit"),
                &rt.join("editkit"),
                &["node_modules", "video-projects", "examples", ".git", "__pycache__"],
            )
        }
        "node_modules" => {
            if let Some(z) = find_package(app, p, "editkit-node_modules.zip") {
                emit(app, id, "log", &format!("Giải nén {} …", z.display()));
                return extract_zip(&z, &rt.join("editkit"));
            }
            let root = dev_root(p).ok_or("Không thấy gói editkit-node_modules.zip và không có thư mục dev.")?;
            emit(app, id, "log", "Chép node_modules từ thư mục dev (có thể mất vài phút)…");
            copy_dir(
                &root.join("herk-edit-kit").join("node_modules"),
                &rt.join("editkit").join("node_modules"),
                &[],
            )
        }
        "venv" => {
            if let Some(z) = find_package(app, p, "voiceclone-venv.zip") {
                emit(app, id, "log", &format!("Giải nén {} …", z.display()));
                return extract_zip(&z, &rt.join("voiceclone"));
            }
            let root = dev_root(p).ok_or("Không thấy gói voiceclone-venv.zip và không có thư mục dev.")?;
            emit(app, id, "log", "Chép .venv từ thư mục dev (có thể mất vài phút)…");
            copy_dir(
                &root.join("VieNeu-TTS").join(".venv"),
                &rt.join("voiceclone").join(".venv"),
                &[],
            )
        }
        "models" => {
            if let Some(z) = find_package(app, p, "voiceclone-models.zip") {
                emit(app, id, "log", &format!("Giải nén {} …", z.display()));
                return extract_zip(&z, &rt.join("voiceclone").join("models"));
            }
            let hub = hub_candidates(p)
                .into_iter()
                .find(|h| MODEL_DIRS.iter().all(|d| h.join(d).is_dir()))
                .ok_or("Không thấy gói voiceclone-models.zip và không thấy models trong HF cache.")?;
            emit(app, id, "log", "Chép models từ HF cache của máy…");
            for d in MODEL_DIRS {
                copy_dir(&hub.join(d), &rt.join("voiceclone").join("models").join("hub").join(d), &[])?;
            }
            Ok(())
        }
        "bin" => {
            if let Some(z) = find_package(app, p, "bin.zip") {
                emit(app, id, "log", &format!("Giải nén {} …", z.display()));
                return extract_zip(&z, rt);
            }
            let node = where_first("node").ok_or("Không thấy node trong PATH để chép.")?;
            let ffmpeg = where_first("ffmpeg").ok_or("Không thấy ffmpeg trong PATH để chép.")?;
            let bin = rt.join("bin");
            std::fs::create_dir_all(&bin).map_err(|e| e.to_string())?;
            std::fs::copy(&node, bin.join("node.exe")).map_err(|e| e.to_string())?;
            std::fs::copy(&ffmpeg, bin.join("ffmpeg.exe")).map_err(|e| e.to_string())?;
            if let Some(dir) = ffmpeg.parent() {
                let probe = dir.join("ffprobe.exe");
                if probe.is_file() {
                    let _ = std::fs::copy(&probe, bin.join("ffprobe.exe"));
                }
            }
            Ok(())
        }
        "voice_samples" => {
            if let Some(z) = find_package(app, p, "code.zip") {
                emit(app, id, "log", &format!("Giải nén {} …", z.display()));
                return extract_zip(&z, rt);
            }
            let root = dev_root(p).ok_or("Không thấy gói code.zip và không có thư mục dev để chép.")?;
            copy_dir(&root.join("vidskill").join("voice_samples"), &rt.join("voice_samples"), &[])
        }
        _ => Ok(()),
    }
}

fn run_setup_sync(app: &AppHandle, note: &str) -> Result<RuntimeStatus, String> {
    let paths = app
        .state::<Mutex<Paths>>()
        .lock()
        .map(|g| g.clone())
        .map_err(|e| e.to_string())?;
    let rt = config::runtime_dir().ok_or("Không xác định được thư mục runtime (LOCALAPPDATA).")?;
    std::fs::create_dir_all(&rt).map_err(|e| e.to_string())?;

    emit(app, "all", "log", &format!("Thư mục runtime: {}", rt.display()));
    emit(app, "all", "log", note);

    for comp in component_list(&paths) {
        if comp.ok {
            emit(app, &comp.id, "ok", &format!("Đã có: {}", comp.label));
            continue;
        }
        emit(app, &comp.id, "start", &format!("Đang chuẩn bị: {}", comp.label));
        match prepare_component(app, &paths, &rt, &comp.id) {
            Ok(()) => emit(app, &comp.id, "ok", &format!("Xong: {}", comp.label)),
            Err(e) => emit(app, &comp.id, "fail", &format!("{} — {}", comp.label, e)),
        }
    }

    // Dò lại đường dẫn sau khi runtime đã đủ và nạp vào state (giữ output
    // override ở header nếu người dùng đã đặt).
    let mut fresh = config::detect();
    if let Some(out) = crate::load_output_override(app) {
        fresh.output = out;
    }
    if let Ok(mut g) = app.state::<Mutex<Paths>>().lock() {
        *g = fresh.clone();
    }
    let st = status(&fresh);
    emit(
        app,
        "all",
        "done",
        if st.ready {
            "Môi trường đã sẵn sàng."
        } else {
            "Còn thành phần chưa chuẩn bị được — xem log ở trên."
        },
    );
    Ok(st)
}

#[tauri::command]
pub async fn runtime_setup(app: AppHandle) -> Result<RuntimeStatus, String> {
    let note = manifest_note(&app).await;
    let app2 = app.clone();
    tauri::async_runtime::spawn_blocking(move || run_setup_sync(&app2, &note))
        .await
        .map_err(|e| e.to_string())?
}
