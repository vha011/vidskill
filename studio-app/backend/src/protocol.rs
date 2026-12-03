//! Protocol tùy chỉnh `vidskill://` để phát file media (video/ảnh/voice) trong WebView2.
//!
//! Vì sao không dùng `assetProtocol` có sẵn của Tauri? Scope của nó được khai báo
//! tĩnh trong `tauri.conf.json`, trong khi `<ROOT>` của repo lại được dò động
//! lúc chạy (có thể nằm ở bất kỳ đâu trên ổ đĩa). Protocol tự viết giải quyết
//! đúng vấn đề này và cho phép áp chặt "chỉ phát file nằm trong `<ROOT>`".

use std::io::Read;
use std::path::PathBuf;
use std::sync::Mutex;

use tauri::http::{Request, Response, StatusCode};
use tauri::{Manager, UriSchemeContext};

use crate::config::Paths;

/// Đuôi file → kiểu MIME.
fn mime_for(path: &std::path::Path) -> &'static str {
    match path
        .extension()
        .and_then(|s| s.to_str())
        .map(|s| s.to_ascii_lowercase())
        .as_deref()
    {
        Some("mp4") => "video/mp4",
        Some("webm") => "video/webm",
        Some("mov") => "video/quicktime",
        Some("jpg") | Some("jpeg") => "image/jpeg",
        Some("png") => "image/png",
        Some("gif") => "image/gif",
        Some("webp") => "image/webp",
        Some("svg") => "image/svg+xml",
        Some("wav") => "audio/wav",
        Some("mp3") => "audio/mpeg",
        Some("m4a") => "audio/mp4",
        Some("json") => "application/json",
        Some("txt") | Some("md") => "text/plain; charset=utf-8",
        Some("html") => "text/html; charset=utf-8",
        _ => "application/octet-stream",
    }
}

/// Giải mã percent-encoding (tên file tiếng Việt).
fn percent_decode(input: &str) -> String {
    let bytes = input.as_bytes();
    let mut out: Vec<u8> = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' && i + 2 < bytes.len() {
            let hex = std::str::from_utf8(&bytes[i + 1..i + 3]).unwrap_or("");
            if let Ok(v) = u8::from_str_radix(hex, 16) {
                out.push(v);
                i += 3;
                continue;
            }
        }
        out.push(bytes[i]);
        i += 1;
    }
    String::from_utf8_lossy(&out).to_string()
}

/// Chặn path traversal (`../`) trước khi ghép path.
/// Trả về `None` nếu chuỗi chứa ký tự không hợp lệ hoặc cố trèo ra ngoài.
pub fn sanitize_rel(raw: &str) -> Option<std::path::PathBuf> {
    let decoded = percent_decode(raw);
    if decoded.is_empty() {
        return None;
    }
    let mut out = std::path::PathBuf::new();
    for part in decoded.split(['/', '\\']) {
        if part.is_empty() || part == "." {
            continue;
        }
        if part == ".." {
            return None; // cấm trèo ra ngoài <ROOT>
        }
        // cấm ký tự điều khiển và ký tự Windows không hợp lệ
        if part.chars().any(|c| (c as u32) < 0x20 || c == ':' || c == '*' || c == '?' || c == '"' || c == '<' || c == '>' || c == '|') {
            return None;
        }
        out.push(part);
    }
    if out.as_os_str().is_empty() {
        None
    } else {
        Some(out)
    }
}

/// Đọc file (giới hạn 512 MB).
fn serve_file(pb: &std::path::Path) -> Result<Vec<u8>, String> {
    const MAX: u64 = 512 * 1024 * 1024;
    let meta = std::fs::metadata(pb).map_err(|e| e.to_string())?;
    if meta.len() > MAX {
        return Err(format!("File quá lớn ({} MB)", meta.len() / 1024 / 1024));
    }
    let mut buf = Vec::with_capacity(meta.len() as usize);
    std::fs::File::open(pb)
        .map_err(|e| e.to_string())?
        .read_to_end(&mut buf)
        .map_err(|e| e.to_string())?;
    Ok(buf)
}

/// Đọc một đoạn byte theo header `Range: bytes=start-end`.
///
/// `<video>` gửi request dạng Range khi tua hoặc khi codec cần đọc tuần tự.
/// Nếu không xử lý Range, WebView2 vẫn tua được nhưng tốn băng thông và
/// một số codec (H.264 trong MP4) có thể không seek chính xác.
pub fn serve_range(pb: &std::path::Path, range: &str) -> Result<(Vec<u8>, u64, u64, u64), String> {
    let meta = std::fs::metadata(pb).map_err(|e| e.to_string())?;
    let total = meta.len();

    // Chỉ hỗ trợ dạng `bytes=<start>-<end>` (bỏ qua dạng `bytes=-N`).
    let spec = range
        .strip_prefix("bytes=")
        .ok_or_else(|| "Range không hợp lệ".to_string())?;
    let (start_s, end_s) = spec
        .split_once('-')
        .ok_or_else(|| "Range không hợp lệ".to_string())?;
    let start: u64 = start_s
        .trim()
        .parse()
        .map_err(|_| "Range không hợp lệ".to_string())?;
    if start >= total {
        return Err("Range nằm ngoài file".to_string());
    }
    let end: u64 = match end_s.trim() {
        "" => total - 1,
        v => v.parse::<u64>().map_err(|_| "Range không hợp lệ".to_string())?,
    };
    let end = end.min(total - 1);
    let len = end - start + 1;

    use std::io::{Read, Seek, SeekFrom};
    let mut f = std::fs::File::open(pb).map_err(|e| e.to_string())?;
    f.seek(SeekFrom::Start(start)).map_err(|e| e.to_string())?;
    let mut buf = vec![0u8; len as usize];
    f.read_exact(&mut buf).map_err(|e| e.to_string())?;
    Ok((buf, start, end, total))
}

fn error_response(status: StatusCode, msg: &str) -> Response<Vec<u8>> {
    Response::builder()
        .status(status)
        .header("Content-Type", "text/plain; charset=utf-8")
        .body(msg.as_bytes().to_vec())
        .unwrap()
}

/// Cắt tiền tố scheme để lấy phần path tương đối so với `<ROOT>`.
///
/// Vài dạng URI có thể xuất hiện tùy nền tảng và tầng WebView:
///   - `vidskill://media/<path>`          — dạng ta tự sinh trong Rust
///   - `vidskill://localhost/media/<path>` — wry (Windows) hoàn nguyên từ
///     `http://vidskill.localhost/...` qua lớp workaround của WebView2
///   - `vidskill://localhost/<path>`      — khi wry revert về scheme gốc
///
/// Hàm trả về `path` (đã percent-decode) hoặc chuỗi rỗng nếu không khớp.
pub fn strip_media_prefix(uri: &str) -> String {
    let rest = match uri.strip_prefix("vidskill://") {
        Some(r) => r,
        None => return String::new(),
    };
    // Bỏ authority (`localhost` hoặc rỗng) — chỉ giữ lại path.
    let path = match rest.find('/') {
        Some(i) => &rest[i..],
        None => return String::new(),
    };
    // Bỏ segment `media` đầu tiên nếu có (chỉ khi đúng là segment, không phải
    // tiền tố của một tên thư mục khác như `media-old/`).
    let path = match path.strip_prefix("/media/") {
        Some(rest) => rest,
        None if path == "/media" => "",
        None => path,
    };
    path.trim_start_matches('/').to_string()
}

/// Ghi log ra file — `eprintln!` không hiện trong bản release (windows_subsystem).
///
/// Dùng để chẩn đoán: xem `%TEMP%\vidskill-protocol.log`.
pub fn log_line(msg: &str) {
    use std::io::Write;
    let path = std::env::temp_dir().join("vidskill-protocol.log");
    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(path) {
        let _ = writeln!(f, "{msg}");
    }
}

/// Xử lý một request `vidskill://media/<path>`.
///
/// `ctx` chứa `app_handle` để lấy state `Paths` (đã resolve `<ROOT>` lúc khởi động).
pub fn handle(ctx: &UriSchemeContext<'_, tauri::Wry>, req: &Request<Vec<u8>>) -> Response<Vec<u8>> {
    let _ = req;

    let paths = match ctx.app_handle().try_state::<Mutex<Paths>>() {
        Some(state) => match state.lock() {
            Ok(p) => p.clone(),
            Err(e) => return error_response(StatusCode::INTERNAL_SERVER_ERROR, &e.to_string()),
        },
        None => return error_response(StatusCode::INTERNAL_SERVER_ERROR, "Chưa nạp được cấu hình đường dẫn"),
    };

    let uri = req.uri().to_string();
    // wry (Windows) hoàn nguyên URI thành `vidskill://localhost/<path>`.
    // Cần bỏ tiền tố `localhost` để lấy đúng path tương đối so với <ROOT>.
    let raw = strip_media_prefix(&uri);
    let rel = match sanitize_rel(&raw) {
        Some(r) => r,
        None => {
            log_line(&format!("403 bad path: {uri}"));
            return error_response(StatusCode::FORBIDDEN, "Đường dẫn không hợp lệ");
        }
    };

    // Chọn gốc phục vụ theo segment đầu tiên: `__out__` = OUTPUT,
    // `__rt__` = thư mục runtime, `__bd__` = bundled; không có tiền tố
    // thì <ROOT> như trước (tương thích ngược).
    let mut comps = rel.components();
    let first = comps
        .next()
        .and_then(|c| c.as_os_str().to_str().map(str::to_string));
    let (base, rel) = match first.as_deref() {
        Some("__out__") => (paths.output.clone(), comps.collect::<PathBuf>()),
        Some("__rt__") => match &paths.runtime {
            Some(r) => (r.clone(), comps.collect::<PathBuf>()),
            None => return error_response(StatusCode::NOT_FOUND, "Không có thư mục runtime"),
        },
        Some("__bd__") => match &paths.bundled {
            Some(b) => (b.clone(), comps.collect::<PathBuf>()),
            None => return error_response(StatusCode::NOT_FOUND, "Không có thư mục bundled"),
        },
        _ => (paths.root.clone(), rel.clone()),
    };

    // Ghép path tuyệt đối rồi kiểm tra nằm trong gốc đã chọn
    let candidate = base.join(&rel);
    let canonical = match std::fs::canonicalize(&candidate) {
        Ok(c) => c,
        Err(_) => {
            log_line(&format!("404 not found: {uri}"));
            return error_response(StatusCode::NOT_FOUND, "Không tìm thấy file");
        }
    };
    let root_canon = match std::fs::canonicalize(&base) {
        Ok(r) => r,
        Err(e) => return error_response(StatusCode::INTERNAL_SERVER_ERROR, &e.to_string()),
    };
    if !canonical.starts_with(&root_canon) {
        log_line(&format!("403 outside root: {uri}"));
        return error_response(StatusCode::FORBIDDEN, "File nằm ngoài <ROOT> — bị từ chối");
    }

    let mime = mime_for(&canonical);
    let range_hdr = req
        .headers()
        .get("Range")
        .and_then(|v| v.to_str().ok())
        .map(str::to_string);

    // Nếu client yêu cầu một đoạn (Range) → trả 206 Partial Content.
    if let Some(range) = range_hdr {
        return match serve_range(&canonical, &range) {
            Ok((data, start, end, total)) => Response::builder()
                .status(StatusCode::PARTIAL_CONTENT)
                .header("Content-Type", mime)
                .header("Content-Length", data.len().to_string())
                .header("Content-Range", format!("bytes {start}-{end}/{total}"))
                .header("Accept-Ranges", "bytes")
                .body(data)
                .unwrap(),
            Err(e) => error_response(StatusCode::RANGE_NOT_SATISFIABLE, &e),
        };
    }

    match serve_file(&canonical) {
        Ok(data) => {
            let len = data.len();
            Response::builder()
                .status(StatusCode::OK)
                .header("Content-Type", mime)
                .header("Content-Length", len.to_string())
                // cho phép <video> tua/seek trong vòng file
                .header("Accept-Ranges", "bytes")
                .body(data)
                .unwrap()
        }
        Err(e) => error_response(StatusCode::INTERNAL_SERVER_ERROR, &e),
    }
}
