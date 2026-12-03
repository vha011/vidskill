//! Protocol tùy chỉnh `vidskill://` để phát file media (video/ảnh/voice) trong WebView2.
//!
//! Vì sao không dùng `assetProtocol` có sẵn của Tauri? Scope của nó được khai báo
//! tĩnh trong `tauri.conf.json`, trong khi `<ROOT>` của repo lại được dò động
//! lúc chạy (có thể nằm ở bất kỳ đâu trên ổ đĩa). Protocol tự viết giải quyết
//! đúng vấn đề này và cho phép áp chặt "chỉ phát file nằm trong `<ROOT>`".
//!
//! Lưu ý: trên Windows đường này đi qua lớp chặn `WebResourceRequested` của
//! WebView2 — Chromium đối xử response như luồng không có độ dài xác định
//! nên `<video>` không lấy được duration/seek. Đường cấp media chính cho
//! player là HTTP server nội bộ ở `http_server.rs`; module này giữ vai trò
//! dự phòng và là nơi chứa luật phân giải đường dẫn + Range dùng chung.

use std::io::Read;
use std::path::PathBuf;
use std::sync::Mutex;

use tauri::http::{Request, Response, StatusCode};
use tauri::{Manager, UriSchemeContext};

use crate::config::Paths;

/// Đuôi file → kiểu MIME.
pub(crate) fn mime_for(path: &std::path::Path) -> &'static str {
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

/// Lỗi khi phân tích header `Range`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RangeError {
    /// Cú pháp không hợp lệ (không phải `bytes=...`, nhiều range cùng lúc…).
    Invalid,
    /// Đúng cú pháp nhưng đoạn yêu cầu nằm ngoài file.
    Unsatisfiable,
}

/// Phân tích header `Range` cho file có `total` byte, theo RFC 9110.
///
/// Hỗ trợ cả ba dạng: `bytes=<start>-<end>`, `bytes=<start>-` và dạng hậu tố
/// `bytes=-<n>` (n byte cuối — Chromium dùng dạng này để đọc moov ở đuôi file).
/// Chỉ nhận một range duy nhất. Trả về `(start, end)` theo chỉ số byte đóng
/// (inclusive), đã kẹp `end` vào trong file.
pub fn parse_range(range: &str, total: u64) -> Result<(u64, u64), RangeError> {
    if total == 0 {
        return Err(RangeError::Unsatisfiable);
    }
    let spec = range
        .trim()
        .strip_prefix("bytes=")
        .ok_or(RangeError::Invalid)?;
    if spec.contains(',') {
        return Err(RangeError::Invalid);
    }
    let (start_s, end_s) = spec.split_once('-').ok_or(RangeError::Invalid)?;
    let (start_s, end_s) = (start_s.trim(), end_s.trim());
    if start_s.is_empty() {
        // Dạng hậu tố: n byte cuối của file.
        let n: u64 = end_s.parse().map_err(|_| RangeError::Invalid)?;
        if n == 0 {
            return Err(RangeError::Unsatisfiable);
        }
        return Ok((total.saturating_sub(n), total - 1));
    }
    let start: u64 = start_s.parse().map_err(|_| RangeError::Invalid)?;
    if start >= total {
        return Err(RangeError::Unsatisfiable);
    }
    let end: u64 = match end_s {
        "" => total - 1,
        v => v.parse().map_err(|_| RangeError::Invalid)?,
    };
    if end < start {
        return Err(RangeError::Invalid);
    }
    Ok((start, end.min(total - 1)))
}

/// Đọc một đoạn byte theo header `Range: bytes=start-end`.
pub fn serve_range(pb: &std::path::Path, range: &str) -> Result<(Vec<u8>, u64, u64, u64), String> {
    let meta = std::fs::metadata(pb).map_err(|e| e.to_string())?;
    let total = meta.len();
    let (start, end) = parse_range(range, total).map_err(|e| match e {
        RangeError::Invalid => "Range không hợp lệ".to_string(),
        RangeError::Unsatisfiable => "Range nằm ngoài file".to_string(),
    })?;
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

/// Lỗi phân giải đường dẫn media — mang theo status HTTP và thông điệp
/// để cả protocol lẫn HTTP server nội bộ dùng chung một luật trả lỗi.
#[derive(Debug)]
pub enum ResolveError {
    /// Chuỗi path không hợp lệ (traversal, ký tự cấm…).
    BadPath,
    /// Tiền tố trỏ tới một gốc chưa được cấu hình (runtime/bundled).
    MissingBase(&'static str),
    /// File (hoặc thư mục gốc) không tồn tại trên đĩa.
    NotFound,
    /// File đích nằm ngoài gốc đã chọn sau khi canonicalize.
    OutsideRoot,
    /// Lỗi hệ thống khác khi canonicalize gốc.
    Internal(String),
}

impl ResolveError {
    pub fn status(&self) -> StatusCode {
        match self {
            ResolveError::BadPath => StatusCode::FORBIDDEN,
            ResolveError::MissingBase(_) => StatusCode::NOT_FOUND,
            ResolveError::NotFound => StatusCode::NOT_FOUND,
            ResolveError::OutsideRoot => StatusCode::FORBIDDEN,
            ResolveError::Internal(_) => StatusCode::INTERNAL_SERVER_ERROR,
        }
    }

    pub fn message(&self) -> String {
        match self {
            ResolveError::BadPath => "Đường dẫn không hợp lệ".to_string(),
            ResolveError::MissingBase(what) => format!("Không có thư mục {what}"),
            ResolveError::NotFound => "Không tìm thấy file".to_string(),
            ResolveError::OutsideRoot => "File nằm ngoài <ROOT> — bị từ chối".to_string(),
            ResolveError::Internal(e) => e.clone(),
        }
    }
}

/// Phân giải đường dẫn tương đối (dạng `strip_media_prefix` trả về) thành
/// đường dẫn tuyệt đối đã canonicalize, nằm trong gốc được chọn theo segment
/// đầu tiên: `__out__` = OUTPUT, `__rt__` = runtime, `__bd__` = bundled;
/// không có tiền tố thì lấy `<ROOT>`. Dùng chung cho protocol `vidskill://`
/// và HTTP server nội bộ — một luật an toàn duy nhất cho mọi đường cấp file.
pub fn resolve_media_path(paths: &Paths, raw: &str) -> Result<PathBuf, ResolveError> {
    let rel = sanitize_rel(raw).ok_or(ResolveError::BadPath)?;
    let mut comps = rel.components();
    let first = comps
        .next()
        .and_then(|c| c.as_os_str().to_str().map(str::to_string));
    let (base, rel) = match first.as_deref() {
        Some("__out__") => (paths.output.clone(), comps.collect::<PathBuf>()),
        Some("__rt__") => match &paths.runtime {
            Some(r) => (r.clone(), comps.collect::<PathBuf>()),
            None => return Err(ResolveError::MissingBase("runtime")),
        },
        Some("__bd__") => match &paths.bundled {
            Some(b) => (b.clone(), comps.collect::<PathBuf>()),
            None => return Err(ResolveError::MissingBase("bundled")),
        },
        _ => (paths.root.clone(), rel.clone()),
    };

    let candidate = base.join(&rel);
    let canonical = std::fs::canonicalize(&candidate).map_err(|_| ResolveError::NotFound)?;
    let root_canon = std::fs::canonicalize(&base).map_err(|e| ResolveError::Internal(e.to_string()))?;
    if !canonical.starts_with(&root_canon) {
        return Err(ResolveError::OutsideRoot);
    }
    Ok(canonical)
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
    let canonical = match resolve_media_path(&paths, &raw) {
        Ok(c) => c,
        Err(e) => {
            log_line(&format!("{} {}: {uri}", e.status().as_u16(), e.message()));
            return error_response(e.status(), &e.message());
        }
    };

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

#[cfg(test)]
mod tests {
    use super::{parse_range, RangeError};

    #[test]
    fn range_explicit_bounds() {
        assert_eq!(parse_range("bytes=0-1023", 4096), Ok((0, 1023)));
        assert_eq!(parse_range("bytes=100-199", 4096), Ok((100, 199)));
    }

    #[test]
    fn range_open_end_and_clamping() {
        assert_eq!(parse_range("bytes=0-", 4096), Ok((0, 4095)));
        assert_eq!(parse_range("bytes=4000-", 4096), Ok((4000, 4095)));
        // end vượt file → kẹp về byte cuối
        assert_eq!(parse_range("bytes=0-99999", 4096), Ok((0, 4095)));
    }

    #[test]
    fn range_suffix_reads_tail() {
        assert_eq!(parse_range("bytes=-100", 4096), Ok((3996, 4095)));
        // hậu tố dài hơn cả file → toàn bộ file
        assert_eq!(parse_range("bytes=-99999", 4096), Ok((0, 4095)));
    }

    #[test]
    fn range_out_of_file_is_unsatisfiable() {
        assert_eq!(parse_range("bytes=4096-", 4096), Err(RangeError::Unsatisfiable));
        assert_eq!(parse_range("bytes=-0", 4096), Err(RangeError::Unsatisfiable));
        assert_eq!(parse_range("bytes=0-", 0), Err(RangeError::Unsatisfiable));
    }

    #[test]
    fn range_invalid_syntax() {
        assert_eq!(parse_range("items=0-1", 4096), Err(RangeError::Invalid));
        assert_eq!(parse_range("bytes=0-1,5-6", 4096), Err(RangeError::Invalid));
        assert_eq!(parse_range("bytes=500-400", 4096), Err(RangeError::Invalid));
        assert_eq!(parse_range("bytes=abc-def", 4096), Err(RangeError::Invalid));
    }
}
