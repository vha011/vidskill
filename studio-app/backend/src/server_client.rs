//! Client gọi Thin Server (`vidskill-server`) — Phase 3B.
//!
//! Nguyên tắc bảo vệ theo plan §3:
//! * Access token + session key chỉ sống trong RAM (không ghi đĩa).
//! * Skill giải mã trong RAM bằng `crypto.rs`, không qua frontend, không ghi file.
//! * File cấu hình `server.json` (app config dir) chỉ giữ `base_url`,
//!   `activation_key` và `device_id` — token không nằm trong file này.
//!   (Phase 5 sẽ chuyển activation key sang Windows Credential Manager.)
//! * Certificate pinning theo SPKI thuộc Phase 5 (cần domain server thật).

use std::path::PathBuf;
use std::sync::Mutex;
use std::time::{SystemTime, UNIX_EPOCH};

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use zeroize::Zeroizing;

use crate::crypto;

/// Domain server cố định do chủ dự án chốt 2026-12-02.
const DEFAULT_BASE_URL: &str = "https://motion.aimain.io.vn";
/// Mặc định cũ (server local) — gặp giá trị này trong `server.json` thì tự nâng cấp.
const LEGACY_DEFAULT_BASE_URL: &str = "http://127.0.0.1:8642";

#[derive(Clone, Serialize, Deserialize)]
pub struct ServerSettings {
    pub base_url: String,
    #[serde(default)]
    pub activation_key: Option<String>,
    #[serde(default)]
    pub device_id: Option<String>,
    /// AI router cục bộ (OnlyDEVS Antigravity): địa chỉ kiểu OpenAI
    /// `http://127.0.0.1:57120/v1`. Có giá trị thì runner gọi router này
    /// thay cho Gemini API key (quota theo pool tài khoản Antigravity).
    #[serde(default)]
    pub ai_base_url: Option<String>,
    #[serde(default)]
    pub ai_api_key: Option<String>,
    #[serde(default)]
    pub ai_model: Option<String>,
}

impl Default for ServerSettings {
    fn default() -> Self {
        Self {
            base_url: std::env::var("VIDSKILL_SERVER_URL").unwrap_or_else(|_| DEFAULT_BASE_URL.to_string()),
            activation_key: None,
            device_id: None,
            ai_base_url: None,
            ai_api_key: None,
            ai_model: None,
        }
    }
}

struct Session {
    access_token: String,
    session_key: Zeroizing<Vec<u8>>,
    expires_at: String,
}

pub struct ServerState {
    settings_file: PathBuf,
    settings: Mutex<ServerSettings>,
    session: Mutex<Option<Session>>,
    http: reqwest::Client,
}

#[derive(Serialize)]
pub struct ServerSettingsView {
    pub base_url: String,
    pub has_key: bool,
    pub device_id: String,
    pub connected: bool,
    pub expires_at: Option<String>,
    pub ai_base_url: String,
    pub ai_has_key: bool,
    pub ai_model: String,
}

impl ServerState {
    pub fn load(settings_file: PathBuf) -> Self {
        let mut settings: ServerSettings = std::fs::read_to_string(&settings_file)
            .ok()
            .and_then(|text| serde_json::from_str(&text).ok())
            .unwrap_or_default();
        if settings.base_url.trim().is_empty()
            || settings.base_url.trim() == LEGACY_DEFAULT_BASE_URL
        {
            settings.base_url = DEFAULT_BASE_URL.to_string();
        }
        if settings.device_id.is_none() {
            settings.device_id = Some(new_device_id());
            let state = Self {
                settings_file,
                settings: Mutex::new(settings),
                session: Mutex::new(None),
                http: build_http(),
            };
            state.persist();
            return state;
        }
        Self {
            settings_file,
            settings: Mutex::new(settings),
            session: Mutex::new(None),
            http: build_http(),
        }
    }

    fn persist(&self) {
        if let Ok(settings) = self.settings.lock() {
            if let Some(parent) = self.settings_file.parent() {
                let _ = std::fs::create_dir_all(parent);
            }
            if let Ok(text) = serde_json::to_string_pretty(&*settings) {
                let _ = std::fs::write(&self.settings_file, text);
            }
        }
    }

    pub fn view(&self) -> ServerSettingsView {
        let settings = self.settings.lock().unwrap();
        let session = self.session.lock().unwrap();
        ServerSettingsView {
            base_url: settings.base_url.clone(),
            has_key: settings.activation_key.as_deref().is_some_and(|k| !k.trim().is_empty()),
            device_id: settings.device_id.clone().unwrap_or_default(),
            connected: session.is_some(),
            expires_at: session.as_ref().map(|s| s.expires_at.clone()),
            ai_base_url: settings.ai_base_url.clone().unwrap_or_default(),
            ai_has_key: settings.ai_api_key.as_deref().is_some_and(|k| !k.trim().is_empty()),
            ai_model: settings.ai_model.clone().unwrap_or_default(),
        }
    }

    pub fn set_settings(&self, base_url: String, activation_key: Option<String>) {
        {
            let mut settings = self.settings.lock().unwrap();
            let base = base_url.trim().trim_end_matches('/').to_string();
            if !base.is_empty() {
                settings.base_url = base;
            }
            if let Some(key) = activation_key {
                let key = key.trim().to_string();
                settings.activation_key = if key.is_empty() { None } else { Some(key) };
            }
        }
        // Đổi server hoặc key thì phiên cũ không còn ý nghĩa.
        *self.session.lock().unwrap() = None;
        self.persist();
    }

    /// Cấu hình AI router cục bộ: None = giữ nguyên, Some("") = xoá,
    /// Some(v) = đặt mới. Không đụng phiên Thin Server.
    pub fn set_ai_settings(&self, ai_base_url: Option<String>, ai_api_key: Option<String>, ai_model: Option<String>) {
        fn apply(slot: &mut Option<String>, value: Option<String>) {
            if let Some(v) = value {
                let v = v.trim().to_string();
                *slot = if v.is_empty() { None } else { Some(v) };
            }
        }
        {
            let mut settings = self.settings.lock().unwrap();
            apply(&mut settings.ai_base_url, ai_base_url);
            apply(&mut settings.ai_api_key, ai_api_key);
            apply(&mut settings.ai_model, ai_model);
        }
        self.persist();
    }

    /// Env truyền cho `antigravity_runner.py`: có VIDSKILL_AI_BASE_URL thì
    /// runner gọi router cục bộ thay cho Gemini API key.
    pub fn ai_env(&self) -> Vec<(String, String)> {
        let settings = self.settings.lock().unwrap();
        let mut out = Vec::new();
        for (name, value) in [
            ("VIDSKILL_AI_BASE_URL", &settings.ai_base_url),
            ("VIDSKILL_AI_API_KEY", &settings.ai_api_key),
            ("VIDSKILL_MODEL", &settings.ai_model),
        ] {
            if let Some(v) = value.as_deref().map(str::trim).filter(|v| !v.is_empty()) {
                out.push((name.to_string(), v.to_string()));
            }
        }
        out
    }

    fn base_url(&self) -> String {
        self.settings.lock().unwrap().base_url.clone()
    }

    /// File khóa key: cùng thư mục app config với `server.json`.
    fn key_lock_path(&self) -> PathBuf {
        self.settings_file.with_file_name("key-lock.json")
    }

    /// Ghi trạng thái khóa khi server báo key đã được绑定 trên máy khác.
    /// Chỉ lưu fingerprint SHA-256 của key + lý do + thời điểm — không lưu
    /// thêm bản sao key thô.
    fn record_key_lock(&self) {
        let key = self.settings.lock().unwrap().activation_key.clone();
        let Some(key) = key.filter(|k| !k.trim().is_empty()) else { return };
        let rec = KeyLockFile {
            fingerprint: key_fingerprint(&key),
            reason: "bound-to-another-machine".to_string(),
            locked_at: SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0),
        };
        let path = self.key_lock_path();
        if let Some(parent) = path.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        if let Ok(text) = serde_json::to_string_pretty(&rec) {
            let _ = std::fs::write(path, text);
        }
    }

    fn clear_key_lock(&self) {
        let _ = std::fs::remove_file(self.key_lock_path());
    }

    /// Còn file khóa là còn khóa: file chỉ bị xoá khi một lần kích hoạt
    /// thành công (key chính chủ mới, hoặc Admin đã gỡ binding phía server
    /// và kích hoạt lại) — đổi key trong cấu hình không tự gỡ khóa.
    pub fn key_lock_view(&self) -> KeyLockView {
        let rec: Option<KeyLockFile> = std::fs::read_to_string(self.key_lock_path())
            .ok()
            .and_then(|t| serde_json::from_str(&t).ok());
        match rec {
            Some(rec) => KeyLockView { locked: true, locked_at: Some(rec.locked_at) },
            None => KeyLockView { locked: false, locked_at: None },
        }
    }

    fn note_bound_error(&self, err: &str) {
        if is_bound_machine_error(err) {
            self.record_key_lock();
        }
    }

    async fn activate(&self) -> Result<(), String> {
        let (base_url, key, device_id) = {
            let settings = self.settings.lock().unwrap();
            (
                settings.base_url.clone(),
                settings.activation_key.clone(),
                settings.device_id.clone().unwrap_or_default(),
            )
        };
        let key = key.filter(|k| !k.trim().is_empty())
            .ok_or_else(|| "Chưa cấu hình activation key cho Thin Server".to_string())?;
        let resp = self
            .http
            .post(format!("{base_url}/api/v1/auth/activate"))
            .json(&json!({ "hwid": device_id, "activation_key": key }))
            .send()
            .await
            .map_err(|e| format!("Không gọi được Thin Server: {e}"))?;
        let body = read_json(resp).await.map_err(|e| {
            self.note_bound_error(&e);
            e
        })?;
        let access_token = body["access_token"].as_str().ok_or("Server không trả access_token")?.to_string();
        let wrapped = body["session_key_wrapped"].as_str().ok_or("Server không trả session_key_wrapped")?;
        let session_key = crypto::unwrap_session_key(&key, wrapped)?;
        let expires_at = body["expires_at"].as_str().unwrap_or_default().to_string();
        *self.session.lock().unwrap() = Some(Session { access_token, session_key, expires_at });
        // Kích hoạt thành công = key chính chủ trên máy này: gỡ khóa (nếu có).
        self.clear_key_lock();
        Ok(())
    }

    async fn refresh(&self) -> Result<(), String> {
        let (base_url, token) = {
            let session = self.session.lock().unwrap();
            let s = session.as_ref().ok_or("Chưa có phiên Thin Server")?;
            (self.base_url(), s.access_token.clone())
        };
        let resp = self
            .http
            .post(format!("{base_url}/api/v1/auth/refresh"))
            .bearer_auth(&token)
            .send()
            .await
            .map_err(|e| format!("Không gọi được Thin Server: {e}"))?;
        let body = read_json(resp).await?;
        let new_token = body["access_token"].as_str().ok_or("Server không trả access_token khi refresh")?.to_string();
        let mut session = self.session.lock().unwrap();
        if let Some(s) = session.as_mut() {
            s.access_token = new_token;
            if let Some(exp) = body["expires_at"].as_str() {
                s.expires_at = exp.to_string();
            }
        }
        Ok(())
    }

    /// Đảm bảo đã có phiên; trả về (token, bản sao session key) để dùng ngay.
    async fn ensure_session(&self) -> Result<(String, Zeroizing<Vec<u8>>), String> {
        if let Some(s) = self.session.lock().unwrap().as_ref() {
            return Ok((s.access_token.clone(), Zeroizing::new(s.session_key.to_vec())));
        }
        self.activate().await?;
        let s = self.session.lock().unwrap();
        let s = s.as_ref().ok_or("Kích hoạt Thin Server không tạo được phiên")?;
        Ok((s.access_token.clone(), Zeroizing::new(s.session_key.to_vec())))
    }

    async fn authed<T, F, Fut>(&self, call: F) -> Result<T, String>
    where
        F: Fn(String, Zeroizing<Vec<u8>>) -> Fut,
        Fut: std::future::Future<Output = Result<(u16, T), String>>,
    {
        let (token, key) = self.ensure_session().await?;
        let (status, out) = call(token, key).await.map_err(|e| {
            self.note_bound_error(&e);
            e
        })?;
        if status != 401 {
            return Ok(out);
        }
        // Token hết hạn: refresh một lần, hỏng nữa thì kích hoạt lại.
        if self.refresh().await.is_err() {
            *self.session.lock().unwrap() = None;
            self.activate().await?;
        }
        let (token, key) = self.ensure_session().await?;
        let (status, out) = call(token, key).await.map_err(|e| {
            self.note_bound_error(&e);
            e
        })?;
        if status == 401 {
            return Err("Thin Server từ chối phiên đăng nhập (401)".to_string());
        }
        Ok(out)
    }
}

fn build_http() -> reqwest::Client {
    reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(120))
        .build()
        .unwrap_or_default()
}

fn new_device_id() -> String {
    let nanos = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0);
    let mixed = nanos ^ ((std::process::id() as u128) << 64) ^ 0x9E3779B97F4A7C15u128;
    format!("dev-{:032x}", mixed)
}

/// Nhận diện đúng lỗi "key đã được dùng trên máy khác" trong chuỗi lỗi đã
/// làm phẳng (`Thin Server trả lỗi 403 Forbidden: <detail>`). Chỉ khớp khi
/// đồng thời có 403 và detail binding của server — 401, mất mạng, key sai
/// hay 403 vì lý do khác đều không khóa app.
pub fn is_bound_machine_error(err: &str) -> bool {
    err.contains("403") && err.contains("bound to another machine")
}

/// SHA-256 hex của activation key — fingerprint lưu trong file khóa thay
/// cho key thô.
pub fn key_fingerprint(key: &str) -> String {
    use sha2::{Digest, Sha256};
    format!("{:x}", Sha256::digest(key.trim().as_bytes()))
}

#[derive(Serialize, Deserialize)]
struct KeyLockFile {
    fingerprint: String,
    reason: String,
    locked_at: u64,
}

#[derive(Serialize)]
pub struct KeyLockView {
    pub locked: bool,
    pub locked_at: Option<u64>,
}

async fn read_json(resp: reqwest::Response) -> Result<Value, String> {
    let status = resp.status();
    let text = resp.text().await.map_err(|e| format!("Không đọc được phản hồi server: {e}"))?;
    if !status.is_success() {
        let detail = serde_json::from_str::<Value>(&text)
            .ok()
            .and_then(|v| v["detail"].as_str().map(str::to_string))
            .unwrap_or(text);
        return Err(format!("Thin Server trả lỗi {status}: {detail}"));
    }
    serde_json::from_str(&text).map_err(|e| format!("Phản hồi server không phải JSON: {e}"))
}

// ---------------------------------------------------------------------------
// API mức cao — dùng bởi Tauri commands và pipeline
// ---------------------------------------------------------------------------

pub async fn showreels(state: &ServerState) -> Result<Value, String> {
    let base = state.base_url();
    state
        .authed(|token, _key| {
            let http = state.http.clone();
            let url = format!("{base}/api/v1/showreels");
            async move {
                let resp = http.get(url).bearer_auth(token).send().await
                    .map_err(|e| format!("Không gọi được Thin Server: {e}"))?;
                if resp.status().as_u16() == 401 {
                    return Ok((401, Value::Null));
                }
                Ok((resp.status().as_u16(), read_json(resp).await?))
            }
        })
        .await
}

pub async fn runtime_manifest(state: &ServerState) -> Result<Value, String> {
    let base = state.base_url();
    state
        .authed(|token, _key| {
            let http = state.http.clone();
            let url = format!("{base}/api/v1/runtime/manifest");
            async move {
                let resp = http.get(url).bearer_auth(token).send().await
                    .map_err(|e| format!("Không gọi được Thin Server: {e}"))?;
                if resp.status().as_u16() == 401 {
                    return Ok((401, Value::Null));
                }
                Ok((resp.status().as_u16(), read_json(resp).await?))
            }
        })
        .await
}

/// Xoá phiên Thin Server đang giữ trong RAM — lần gọi `authed` kế tiếp sẽ
/// kích hoạt lại từ đầu. Dùng khi fetch lỗi một lần để thử lại với phiên
/// mới (phiên cũ có thể đã hỏng sau khi server restart).
pub fn reset_session(state: &ServerState) {
    *state.session.lock().unwrap() = None;
}

/// Lấy skill đã giải mã cho một preset. Bản rõ chỉ tồn tại trong RAM
/// (Zeroizing) và được truyền thẳng sang Python qua stdin — không qua
/// frontend, không ghi đĩa.
pub async fn fetch_skill(state: &ServerState, preset_id: &str, theme: Option<&str>) -> Result<Zeroizing<String>, String> {
    let base = state.base_url();
    // Server khai theme: str = "" — không bao giờ gửi null (422).
    let payload = json!({ "preset_id": preset_id, "theme": theme.unwrap_or_default() });
    state
        .authed(|token, key| {
            let http = state.http.clone();
            let url = format!("{base}/api/v1/skill");
            let payload = payload.clone();
            async move {
                let resp = http.post(url).bearer_auth(token).json(&payload).send().await
                    .map_err(|e| format!("Không gọi được Thin Server: {e}"))?;
                let status = resp.status().as_u16();
                if status == 401 {
                    return Ok((401, Zeroizing::new(String::new())));
                }
                let body = read_json(resp).await?;
                let ciphertext = body["ciphertext"].as_str().ok_or("Server không trả ciphertext cho skill")?;
                let plain = crypto::decrypt_skill(&key, ciphertext)?;
                Ok((status, plain))
            }
        })
        .await
}

/// Gửi storyboard lên `/compile`, nhận về (zip bytes, tên engine server đã dùng).
pub async fn compile(
    state: &ServerState,
    preset_id: &str,
    theme: Option<&str>,
    storyboard: &Value,
    audio_durations: &Value,
) -> Result<(Vec<u8>, String), String> {
    let base = state.base_url();
    let payload = json!({
        "preset_id": preset_id,
        "theme": theme.unwrap_or_default(),
        "storyboard_json": storyboard,
        "audio_durations": audio_durations,
    });
    state
        .authed(|token, _key| {
            let http = state.http.clone();
            let url = format!("{base}/api/v1/compile");
            let payload = payload.clone();
            async move {
                let resp = http.post(url).bearer_auth(token).json(&payload).send().await
                    .map_err(|e| format!("Không gọi được Thin Server: {e}"))?;
                let status = resp.status();
                let engine = resp
                    .headers()
                    .get("x-compile-engine")
                    .and_then(|v| v.to_str().ok())
                    .unwrap_or("unknown")
                    .to_string();
                if !status.is_success() {
                    let text = resp.text().await.unwrap_or_default();
                    return Ok((status.as_u16(), Err(format!("Thin Server trả lỗi {status}: {text}"))));
                }
                let bytes = resp.bytes().await.map_err(|e| format!("Không tải được bundle: {e}"))?;
                Ok((status.as_u16(), Ok((bytes.to_vec(), engine))))
            }
        })
        .await
        .and_then(|r| r)
}

/// Kiểm tra router AI cục bộ (OnlyDEVS): GET {ai_base_url}/models với
/// Bearer key đã cấu hình; trả JSON gốc để frontend liệt kê model.
pub async fn ai_test(state: &ServerState) -> Result<Value, String> {
    let (base, key) = {
        let settings = state.settings.lock().unwrap();
        (
            settings.ai_base_url.clone().unwrap_or_default(),
            settings.ai_api_key.clone().unwrap_or_default(),
        )
    };
    let base = base.trim().trim_end_matches('/').to_string();
    if base.is_empty() {
        return Err("Chưa cấu hình địa chỉ AI router".into());
    }
    let resp = state
        .http
        .get(format!("{base}/models"))
        .bearer_auth(key.trim())
        .send()
        .await
        .map_err(|e| format!("Không gọi được AI router: {e}"))?;
    let status = resp.status();
    let text = resp
        .text()
        .await
        .map_err(|e| format!("Không đọc được phản hồi AI router: {e}"))?;
    if !status.is_success() {
        let detail: String = text.chars().take(300).collect();
        return Err(format!("AI router trả lỗi {status}: {detail}"));
    }
    serde_json::from_str(&text).map_err(|e| format!("Phản hồi AI router không phải JSON: {e}"))
}

// ---------------------------------------------------------------------------
// Tauri commands
// ---------------------------------------------------------------------------

#[tauri::command]
pub fn server_get_settings(state: tauri::State<'_, ServerState>) -> ServerSettingsView {
    state.view()
}

#[tauri::command]
pub fn server_set_settings(
    state: tauri::State<'_, ServerState>,
    base_url: String,
    activation_key: Option<String>,
) -> ServerSettingsView {
    state.set_settings(base_url, activation_key);
    state.view()
}

#[tauri::command]
pub async fn server_activate(state: tauri::State<'_, ServerState>) -> Result<ServerSettingsView, String> {
    *state.session.lock().unwrap() = None;
    state.activate().await?;
    Ok(state.view())
}

#[tauri::command]
pub fn server_key_lock(state: tauri::State<'_, ServerState>) -> KeyLockView {
    state.key_lock_view()
}

#[tauri::command]
pub async fn server_showreels(state: tauri::State<'_, ServerState>) -> Result<Value, String> {
    showreels(&state).await
}

#[tauri::command]
pub async fn server_runtime_manifest(state: tauri::State<'_, ServerState>) -> Result<Value, String> {
    runtime_manifest(&state).await
}

#[tauri::command]
pub fn server_set_ai_settings(
    state: tauri::State<'_, ServerState>,
    ai_base_url: Option<String>,
    ai_api_key: Option<String>,
    ai_model: Option<String>,
) -> ServerSettingsView {
    state.set_ai_settings(ai_base_url, ai_api_key, ai_model);
    state.view()
}

#[tauri::command]
pub async fn server_ai_test(state: tauri::State<'_, ServerState>) -> Result<Value, String> {
    ai_test(&state).await
}

#[cfg(test)]
mod tests {
    use super::{is_bound_machine_error, key_fingerprint};

    #[test]
    fn bound_machine_403_is_detected() {
        let err = "Thin Server trả lỗi 403 Forbidden: activation key is bound to another machine; contact admin to reset the binding";
        assert!(is_bound_machine_error(err));
        // compile trả body thô dạng JSON — detail binding vẫn nằm trong chuỗi
        let raw = "Thin Server trả lỗi 403 Forbidden: {\"detail\":\"activation key is bound to another machine; contact admin to reset the binding\"}";
        assert!(is_bound_machine_error(raw));
    }

    #[test]
    fn other_errors_do_not_lock() {
        assert!(!is_bound_machine_error("Thin Server trả lỗi 401 Unauthorized: invalid activation key"));
        assert!(!is_bound_machine_error("Thin Server trả lỗi 403 Forbidden: license disabled"));
        assert!(!is_bound_machine_error("Không gọi được Thin Server: error sending request"));
        assert!(!is_bound_machine_error("Chưa cấu hình activation key cho Thin Server"));
    }

    #[test]
    fn fingerprint_is_sha256_hex_and_trims() {
        assert_eq!(key_fingerprint("abc").len(), 64);
        assert_eq!(key_fingerprint(" abc "), key_fingerprint("abc"));
        assert_ne!(key_fingerprint("abc"), key_fingerprint("abd"));
    }
}
