use std::path::{Path, PathBuf};
use std::time::UNIX_EPOCH;

use serde::Serialize;

use crate::config::Paths;

#[derive(Serialize, Clone)]
pub struct VideoItem {
    pub slug: String,
    pub name: String,
    pub path: String,
    pub size: u64,
    /// Thời điểm ghi file (mili giây) — dùng để cache-bust và sắp xếp mới nhất lên đầu.
    pub modified: u64,
    pub has_qa: bool,
    pub qa_path: Option<String>,
}

#[derive(Serialize, Clone)]
pub struct VoiceFile {
    pub name: String,
    pub path: String,
}

/// Quét video trong `<ROOT>/output/` theo CẢ HAI cách tổ chức đã dùng trong repo:
///   1. Dạng mới (đúng chuẩn `AGENTS.md`): `output/<slug>/<slug>.mp4`
///   2. Dạng cũ (các project đã dựng trước đó): `output/<slug>.mp4` nằm phẳng
/// Bỏ qua các file trong thư mục con sâu hơn (broll snippets, assets...).
pub fn list_videos(p: &Paths) -> Vec<VideoItem> {
    let mut out = Vec::new();
    let Ok(entries) = std::fs::read_dir(&p.output) else {
        return out;
    };
    for e in entries.flatten() {
        let path = e.path();
        let name = path.file_name().and_then(|s| s.to_str()).map(str::to_string);

        if path.is_dir() {
            // Dạng 1: output/<slug>/<slug>.mp4
            let Some(slug) = name.clone() else { continue };
            let mp4 = path.join(format!("{slug}.mp4"));
            if mp4.is_file() {
                if let Some(item) = make_item(p, &slug, &mp4) {
                    out.push(item);
                }
            }
            continue;
        }

        // Dạng 2: output/<slug>.mp4 nằm phẳng — bỏ file rời rạc (không phải mp4)
        if path.extension().and_then(|s| s.to_str()).map(|s| s.eq_ignore_ascii_case("mp4")) != Some(true) {
            continue;
        }
        let Some(file_name) = name else { continue };
        let slug = file_name.trim_end_matches(".mp4").trim_end_matches(".MP4").to_string();
        if slug.is_empty() {
            continue;
        }
        if let Some(item) = make_item(p, &slug, &path) {
            out.push(item);
        }
    }
    out.sort_by(|a, b| b.modified.cmp(&a.modified));
    out
}

/// Dựng `VideoItem` từ 1 file mp4 + tìm ảnh QA đi kèm.
/// Ảnh QA được dò theo thứ tự: cùng thư mục với file mp4 → `output/<slug>-qa.jpg`.
fn make_item(p: &Paths, slug: &str, mp4: &Path) -> Option<VideoItem> {
    let meta = std::fs::metadata(mp4).ok()?;
    let size = meta.len();
    let modified = meta
        .modified()
        .ok()
        .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0);

    let same_dir = mp4.with_file_name(format!("{slug}-qa.jpg"));
    let flat_dir = p.output.join(format!("{slug}-qa.jpg"));
    let qa = if same_dir.is_file() {
        Some(same_dir)
    } else if flat_dir.is_file() {
        Some(flat_dir)
    } else {
        None
    };
    let has_qa = qa.is_some();

    Some(VideoItem {
        name: mp4.file_name().and_then(|s| s.to_str()).unwrap_or(slug).to_string(),
        slug: slug.to_string(),
        path: mp4.display().to_string(),
        size,
        modified,
        has_qa,
        qa_path: qa.map(|q| q.display().to_string()),
    })
}

/// Chuyển đường dẫn file tuyệt đối thành URL mà WebView2 phát được.
///
/// **Vì sao lại là `http://vidskill.localhost/...` thay vì `vidskill://...`?**
///
/// WebView2 trên Windows không tự biết scheme tùy chỉnh, nên wry dùng một
/// lớp workaround: nó đăng ký bộ lọc `http://<scheme>.*` rồi hoàn nguyên
/// URI về scheme gốc trước khi gọi handler. Nếu ta đưa `vidskill://...`
/// thẳng vào `<img src>` / `<video src>`, WebView2 sẽ coi đó là một
/// **navigation** tới scheme lạ và báo "can't reach this page".
///
/// Với `http://vidskill.localhost/<path>`:
///   1. WebView2 phát một request HTTP bình thường,
///   2. bộ lọc của wry khớp → URI được hoàn nguyên thành
///      `vidskill://localhost/<path>`,
///   3. handler của ta nhận URI đó.
///
/// Đường dẫn được làm tương đối so với `<ROOT>`; protocol tự kiểm tra lại
/// rằng file nằm trong `<ROOT>` trước khi trả về.
pub fn file_url(p: &Paths, path: &str) -> Option<String> {
    let pb = strip_verbatim(Path::new(path));
    if !pb.is_file() {
        return None;
    }
    // So sánh trên dạng canonicalize của cả hai vế: `<ROOT>` có thể do
    // `canonicalize()` sinh ra (prefix `\\?\`) còn path truyền vào thì không.
    let pb_canon = std::fs::canonicalize(&pb).ok()?;
    let pb_clean = strip_verbatim(&pb_canon);
    // Thử lần lượt các gốc: <ROOT> (không tiền tố), OUTPUT, runtime,
    // bundled — protocol hiểu tiền tố segment tương ứng.
    let mut bases: Vec<(PathBuf, &str)> = vec![(p.root.clone(), "")];
    bases.push((p.output.clone(), "__out__"));
    if let Some(r) = &p.runtime {
        bases.push((r.clone(), "__rt__"));
    }
    if let Some(b) = &p.bundled {
        bases.push((b.clone(), "__bd__"));
    }
    let mut found: Option<(&str, PathBuf)> = None;
    for (base, tag) in &bases {
        let Ok(base_canon) = std::fs::canonicalize(base) else {
            continue;
        };
        let base_clean = strip_verbatim(&base_canon);
        if let Ok(rel) = pb_clean.strip_prefix(&base_clean) {
            found = Some((tag, rel.to_path_buf()));
            break;
        }
    }
    let (tag, rel) = found?;
    let mut s = media_prefix();
    if !tag.is_empty() {
        s.push_str(tag);
        s.push('/');
    }
    let mut first = true;
    for part in rel.components() {
        if !first {
            s.push('/');
        }
        first = false;
        s.push_str(&percent_encode(&part.as_os_str().to_string_lossy()));
    }
    Some(s)
}

/// Tiền tố URL media — xem giải thích ở [`file_url`].
pub const MEDIA_URL_PREFIX: &str = "http://vidskill.localhost/";

/// Cổng của HTTP server nội bộ (127.0.0.1) cấp media — do `http_server`
/// khởi động lúc mở app. Khi có, URL media trỏ vào server này thay vì
/// protocol `vidskill.localhost` (xem lý do ở module `http_server`).
static MEDIA_HTTP_PORT: std::sync::OnceLock<u16> = std::sync::OnceLock::new();

/// Ghi nhận cổng HTTP media (gọi một lần trong setup, sau khi bind xong).
pub fn set_media_http_port(port: u16) {
    let _ = MEDIA_HTTP_PORT.set(port);
}

/// Tiền tố URL media đang dùng: HTTP loopback khi server nội bộ đã chạy,
/// ngược lại quay về protocol như trước.
fn media_prefix() -> String {
    match MEDIA_HTTP_PORT.get() {
        Some(port) => format!("http://127.0.0.1:{port}/"),
        None => MEDIA_URL_PREFIX.to_string(),
    }
}

/// Bỏ prefix UNC dài của Windows (`\\?\`) — `canonicalize()` trả về dạng này
/// và làm hỏng đường dẫn khi ghép thành URL.
fn strip_verbatim(path: &Path) -> PathBuf {
    let s = path.as_os_str().to_string_lossy();
    match s.strip_prefix(r"\\?\") {
        Some(rest) => PathBuf::from(rest),
        None => path.to_path_buf(),
    }
}

fn percent_encode(input: &str) -> String {
    let mut out = String::new();
    for b in input.as_bytes() {
        match b {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'_' | b'.' | b'~' => out.push(*b as char),
            b':' | b'\\' => out.push('/'),
            _ => out.push_str(&format!("%{:02X}", b)),
        }
    }
    out
}

pub fn video_url(path: &str) -> Result<String, String> {
    // Không có state ở đây: dùng phép kiểm tra trực tiếp với ROOT dò lại (an toàn, cùng logic)
    let p = crate::config::detect();
    file_url(&p, path).ok_or_else(|| format!("Không mở được file (ngoài <ROOT> hoặc không tồn tại): {path}"))
}

/// Tìm ảnh QA của 1 slug — dùng cả 2 cách tổ chức:
/// `output/<slug>/<slug>-qa.jpg` (dạng mới) và `output/<slug>-qa.jpg` (dạng cũ).
pub fn qa_url(p: &Paths, slug: &str) -> Option<String> {
    let candidates = [
        p.output.join(slug).join(format!("{slug}-qa.jpg")),
        p.output.join(format!("{slug}-qa.jpg")),
    ];
    for c in candidates {
        if c.is_file() {
            return file_url(p, &c.display().to_string());
        }
    }
    None
}

pub fn voice_url(p: &Paths, file: &str) -> Option<String> {
    if file.contains("..") || file.contains('/') || file.contains('\\') {
        return None;
    }
    file_url(p, &p.voice_samples.join(file).display().to_string())
}

pub fn image_url(p: &Paths, rel: &str) -> Option<String> {
    if rel.contains("..") {
        return None;
    }
    file_url(p, &p.repo.join(rel).display().to_string())
}

pub fn list_voice_files(p: &Paths) -> Vec<VoiceFile> {
    let mut out = Vec::new();
    let Ok(entries) = std::fs::read_dir(&p.voice_samples) else {
        return out;
    };
    for e in entries.flatten() {
        let path = e.path();
        if path.extension().and_then(|s| s.to_str()).map(|s| s.eq_ignore_ascii_case("wav")) == Some(true) {
            if let Some(name) = path.file_name().and_then(|s| s.to_str()) {
                out.push(VoiceFile { name: name.to_string(), path: path.display().to_string() });
            }
        }
    }
    out.sort_by(|a, b| a.name.cmp(&b.name));
    out
}

/// Mở Explorer và chọn đúng file (hoặc mở thư mục nếu là thư mục).
pub fn reveal(path: &str) -> Result<(), String> {
    let pb = Path::new(path);
    if !pb.exists() {
        return Err(format!("Không tìm thấy: {path}"));
    }
    #[cfg(windows)]
    {
        use std::process::Command;
        if pb.is_dir() {
            Command::new("explorer").arg(pb).spawn().map_err(|e| e.to_string())?;
        } else {
            Command::new("explorer")
                .arg(format!("/select,{}", pb.display()))
                .spawn()
                .map_err(|e| e.to_string())?;
        }
        Ok(())
    }
    #[cfg(not(windows))]
    {
        Err("reveal_in_explorer chỉ hỗ trợ Windows".into())
    }
}
