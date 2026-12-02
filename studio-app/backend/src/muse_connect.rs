//! muse2api — tiến trình local (127.0.0.1:18610) sinh clip AI bằng tài khoản
//! Muse của chính khách hàng, gắn ở bước `assets` của pipeline (Phase 3B
//! mục 6).
//!
//! * Tự khởi động nền khi cần, nếu bố cục hiện tại đã có thư mục muse2api.
//! * "Kết nối tài khoản Muse": cửa sổ WebView2 con mở https://muse.ai cho
//!   khách đăng nhập, Rust đọc cookie của cửa sổ đó rồi POST sang
//!   `/admin/accounts/import`. Lối dự phòng: extension Chrome local đi kèm
//!   muse2api (mở chrome://extensions + đường dẫn extension để khách nạp).
//!
//! ĐÃ VERIFY với muse2api thật (www222fff/muse2api 0.4.0 tại
//! `D:\Downloads\git\muse2api`, 2026-12-02): mọi route `/admin/*` bắt buộc
//! header `Authorization: Bearer <key>` — key lấy từ file `data/api_key` của
//! muse2api; payload import đúng dạng `{"accounts": [{"label", "cookies"}]}`;
//! GET /admin/accounts trả `{"data": [...]}`. Bề mặt cookie WebView2 chỉ
//! chốt được hẳn khi chạy GUI thật.

use std::path::PathBuf;
use std::time::Duration;

use serde::Serialize;
use serde_json::{json, Value};
use tauri::Manager;

use crate::config::Paths;

pub const MUSE2API_BASE: &str = "http://127.0.0.1:18610";
const LOGIN_WINDOW: &str = "muse-login";

#[derive(Serialize)]
pub struct MuseStatus {
    /// Thư mục muse2api có tồn tại trong bố cục hiện tại không.
    pub installed: bool,
    pub dir: String,
    /// Cổng 18610 có đang mở không.
    pub running: bool,
    /// Kết quả GET /admin/accounts (null khi chưa lấy được).
    pub accounts: Option<Value>,
    pub connected: bool,
    /// Thư mục extension Chrome (lối dự phòng).
    pub extension_dir: String,
}

fn extension_dir(paths: &Paths) -> PathBuf {
    paths.muse2api.join("src").join("muse2api").join("web").join("extension")
}

/// Khoá admin của muse2api: file `data/api_key` do muse2api tự sinh ở lần
/// chạy đầu (được chấp nhận như admin key khi `MUSE2API_ADMIN_KEY` chưa đặt
/// riêng — đã verify với bản 0.4.0). Không đọc được file thì gọi không khoá.
fn admin_key(paths: &Paths) -> Option<String> {
    let raw = std::fs::read_to_string(paths.muse2api.join("data").join("api_key")).ok()?;
    let key = raw.trim().to_string();
    if key.is_empty() { None } else { Some(key) }
}

fn http() -> reqwest::Client {
    reqwest::Client::builder()
        .timeout(Duration::from_secs(5))
        .build()
        .unwrap_or_default()
}

fn port_open() -> bool {
    let Ok(addr) = "127.0.0.1:18610".parse() else {
        return false;
    };
    std::net::TcpStream::connect_timeout(&addr, Duration::from_millis(600)).is_ok()
}

async fn fetch_accounts(key: Option<&str>) -> Option<Value> {
    let mut req = http().get(format!("{MUSE2API_BASE}/admin/accounts"));
    if let Some(k) = key {
        req = req.header("Authorization", format!("Bearer {k}"));
    }
    let resp = req.send().await.ok()?;
    if !resp.status().is_success() {
        return None;
    }
    resp.json().await.ok()
}

fn accounts_connected(accounts: &Option<Value>) -> bool {
    match accounts {
        Some(Value::Array(a)) => !a.is_empty(),
        Some(Value::Object(o)) => o
            .values()
            .any(|v| v.as_array().is_some_and(|a| !a.is_empty())),
        _ => false,
    }
}

#[tauri::command]
pub async fn muse_status(
    state: tauri::State<'_, std::sync::Mutex<Paths>>,
) -> Result<MuseStatus, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    let running = port_open();
    let key = admin_key(&p);
    let accounts = if running { fetch_accounts(key.as_deref()).await } else { None };
    Ok(MuseStatus {
        installed: p.muse2api.is_dir(),
        dir: p.muse2api.display().to_string(),
        running,
        connected: accounts_connected(&accounts),
        accounts,
        extension_dir: extension_dir(&p).display().to_string(),
    })
}

fn spawn_detached(cmd: &mut std::process::Command) -> Result<(), String> {
    cmd.stdin(std::process::Stdio::null())
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        // DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        cmd.creation_flags(0x0000_0008 | 0x0000_0200);
    }
    cmd.spawn().map(|_| ()).map_err(|e| format!("Không khởi động được muse2api: {e}"))
}

/// Khởi động muse2api nền nếu đã cài mà chưa chạy. Điểm vào được dò theo thứ
/// tự: `muse2api.exe` → `python -m muse2api` (PYTHONPATH=src).
#[tauri::command]
pub fn muse_start(state: tauri::State<'_, std::sync::Mutex<Paths>>) -> Result<String, String> {
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    if port_open() {
        return Ok("muse2api đã đang chạy".into());
    }
    let dir = &p.muse2api;
    if !dir.is_dir() {
        return Err(format!(
            "Chưa có muse2api tại {} — runtime chưa được tải/cài.",
            dir.display()
        ));
    }
    let exe = dir.join("muse2api.exe");
    if exe.is_file() {
        let mut cmd = std::process::Command::new(&exe);
        cmd.current_dir(dir);
        spawn_detached(&mut cmd)?;
        return Ok(format!("Đã khởi động {}", exe.display()));
    }
    if dir.join("src").join("muse2api").is_dir() {
        let py = crate::pipeline::python_for(&p, "assets")?;
        let mut cmd = std::process::Command::new(&py);
        cmd.arg("-m")
            .arg("muse2api")
            .current_dir(dir)
            .env("PYTHONPATH", dir.join("src"));
        spawn_detached(&mut cmd)?;
        return Ok("Đã khởi động muse2api bằng python -m muse2api".into());
    }
    Err(format!(
        "Không tìm thấy điểm vào của muse2api trong {} (cần muse2api.exe hoặc src/muse2api)",
        dir.display()
    ))
}

/// Mở cửa sổ WebView2 con tới https://muse.ai cho khách đăng nhập.
#[tauri::command]
pub fn muse_open_login(app: tauri::AppHandle) -> Result<(), String> {
    if let Some(w) = app.get_webview_window(LOGIN_WINDOW) {
        let _ = w.set_focus();
        return Ok(());
    }
    let url: tauri::Url = "https://muse.ai".parse().map_err(|e| format!("URL không hợp lệ: {e}"))?;
    tauri::WebviewWindowBuilder::new(&app, LOGIN_WINDOW, tauri::WebviewUrl::External(url))
        .title("Đăng nhập Muse")
        .inner_size(480.0, 720.0)
        .build()
        .map_err(|e| format!("Không mở được cửa sổ đăng nhập Muse: {e}"))?;
    Ok(())
}

/// Đọc cookie của cửa sổ đăng nhập rồi POST sang muse2api
/// `/admin/accounts/import`.
#[tauri::command]
pub async fn muse_import_cookies(
    app: tauri::AppHandle,
    state: tauri::State<'_, std::sync::Mutex<Paths>>,
) -> Result<Value, String> {
    let window = app
        .get_webview_window(LOGIN_WINDOW)
        .ok_or("Chưa mở cửa sổ đăng nhập Muse")?;
    let cookies = window
        .cookies()
        .map_err(|e| format!("Không đọc được cookie của cửa sổ đăng nhập: {e}"))?;
    let list: Vec<Value> = cookies
        .iter()
        .map(|c| {
            json!({
                "name": c.name(),
                "value": c.value(),
                "domain": c.domain(),
                "path": c.path(),
            })
        })
        .collect();
    if list.is_empty() {
        return Err("Chưa có cookie nào — hãy đăng nhập Muse trong cửa sổ vừa mở trước.".into());
    }
    let p = state.lock().map_err(|e| e.to_string())?.clone();
    let mut req = http().post(format!("{MUSE2API_BASE}/admin/accounts/import"));
    if let Some(key) = admin_key(&p) {
        req = req.header("Authorization", format!("Bearer {key}"));
    }
    let resp = req
        .json(&json!({ "accounts": [{ "label": "Vidskill Studio", "cookies": list }] }))
        .send()
        .await
        .map_err(|e| format!("Không gọi được muse2api: {e}"))?;
    let status = resp.status();
    let text = resp.text().await.unwrap_or_default();
    if !status.is_success() {
        return Err(format!("muse2api từ chối import ({status}): {text}"));
    }
    let value: Value = serde_json::from_str(&text).unwrap_or_else(|_| json!({ "raw": text }));
    // Import hàng loạt trả results[] từng mục — mục đầu lỗi thì báo rõ lý do.
    if let Some(first) = value
        .get("results")
        .and_then(|r| r.as_array())
        .and_then(|a| a.first())
    {
        if first.get("ok").and_then(|v| v.as_bool()) == Some(false) {
            let msg = first
                .get("error")
                .and_then(|v| v.as_str())
                .unwrap_or("không rõ lỗi");
            return Err(format!("muse2api không import được tài khoản: {msg}"));
        }
    }
    Ok(value)
}

/// Mở trang web quản trị của muse2api (`GET /dashboard` — trang HTML thật của
/// muse2api, tự hỏi admin key trong trình duyệt) bằng TRÌNH DUYỆT MẶC ĐỊNH của
/// hệ điều hành (plugin opener, cùng cơ chế `muse_open_extensions`).
///
/// Bản trước mở cửa sổ WebView2 riêng và ra TRANG TRẮNG: kiểm chứng trên máy
/// thật cho thấy `GET /dashboard` trả 200 text/html (~100 KB, HTML tự chứa)
/// nên lỗi nằm ở cửa sổ WebView2 (nạp ngay khi cổng vừa mở, không tải lại),
/// không phải ở server — bỏ hẳn đường WebView2 cho nút này. Việc khởi động
/// muse2api + chờ cổng 18610 sẵn sàng vẫn do frontend đảm nhiệm trước khi
/// gọi lệnh này (xem `openDashboard` trong MuseConnect.tsx).
#[tauri::command]
pub fn muse_open_dashboard(app: tauri::AppHandle) -> Result<(), String> {
    use tauri_plugin_opener::OpenerExt;
    app.opener()
        .open_url(format!("{MUSE2API_BASE}/dashboard"), None::<&str>)
        .map_err(|e| format!("Không mở được trang web muse2api: {e}"))
}

/// Lối dự phòng: mở trang quản lý extension của Chrome.
#[tauri::command]
pub fn muse_open_extensions(app: tauri::AppHandle) -> Result<(), String> {
    use tauri_plugin_opener::OpenerExt;
    app.opener()
        .open_url("chrome://extensions", None::<&str>)
        .map_err(|e| format!("Không mở được chrome://extensions: {e}"))
}
