//! HTTP server nội bộ (chỉ nghe `127.0.0.1`) để cấp file media cho WebView.
//!
//! Vì sao cần đường này bên cạnh protocol `vidskill://`?
//! Trên Windows, protocol tùy chỉnh đi qua lớp chặn `WebResourceRequested`
//! của WebView2 (wry): response được bọc lại thành một stream bộ nhớ và
//! Chromium đối xử với nó như một luồng không có độ dài xác định — phần tử
//! `<video>` báo `duration = Infinity` (giao diện hiện `00:00`), không tua
//! được, dù handler đã trả đủ `Content-Length`/`Accept-Ranges`/206 và file
//! MP4 có moov ở ngay đầu file. Một HTTP server thật trên loopback cho
//! Chromium đúng ngữ nghĩa HTTP (Range → 206 + Content-Range +
//! Content-Length) như khi phát video từ một web server bình thường.
//!
//! Luật an toàn giữ nguyên như protocol: đường dẫn được phân giải bằng
//! `protocol::resolve_media_path` — chỉ file nằm trong các gốc đã cấu hình
//! (ROOT / OUTPUT / runtime / bundled) mới được phục vụ.

use std::io::{BufWriter, Read, Seek, SeekFrom, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::Mutex;
use std::time::Duration;

use tauri::Manager;

use crate::config::Paths;
use crate::protocol;

/// Khởi động server trên `127.0.0.1` với cổng do OS cấp (tránh đụng cổng cố
/// định). Trả về cổng đang nghe; `None` nếu bind thất bại — khi đó app giữ
/// nguyên đường protocol như cũ.
pub fn start(app: tauri::AppHandle) -> Option<u16> {
    let listener = TcpListener::bind(("127.0.0.1", 0)).ok()?;
    let port = listener.local_addr().ok()?.port();
    std::thread::spawn(move || {
        serve(listener, move || {
            app.try_state::<Mutex<Paths>>()
                .and_then(|s| s.lock().ok().map(|p| p.clone()))
        });
    });
    Some(port)
}

/// Vòng lặp nhận kết nối; mỗi kết nối xử lý trên một thread riêng.
fn serve<F>(listener: TcpListener, resolve_paths: F)
where
    F: Fn() -> Option<Paths> + Send + Sync + 'static,
{
    let resolve_paths = std::sync::Arc::new(resolve_paths);
    for stream in listener.incoming() {
        if let Ok(stream) = stream {
            let resolve_paths = resolve_paths.clone();
            std::thread::spawn(move || {
                if let Some(paths) = resolve_paths() {
                    let _ = handle_connection(&paths, stream);
                }
            });
        }
    }
}

struct RequestHead {
    method: String,
    target: String,
    range: Option<String>,
}

/// Đọc phần head của request (tới `\r\n\r\n`, tối đa 32 KB).
fn read_head(reader: &mut impl Read) -> Option<String> {
    let mut buf = Vec::with_capacity(4096);
    let mut chunk = [0u8; 1024];
    loop {
        let n = reader.read(&mut chunk).ok()?;
        if n == 0 {
            return None;
        }
        buf.extend_from_slice(&chunk[..n]);
        if buf.windows(4).any(|w| w == b"\r\n\r\n") || buf.len() > 32 * 1024 {
            break;
        }
    }
    Some(String::from_utf8_lossy(&buf).into_owned())
}

fn parse_head(head: &str) -> Option<RequestHead> {
    let mut lines = head.lines();
    let first = lines.next()?;
    let mut parts = first.split_whitespace();
    let method = parts.next()?.to_string();
    let target = parts.next()?.to_string();
    let mut range = None;
    for line in lines {
        if line.is_empty() {
            break;
        }
        if let Some((k, v)) = line.split_once(':') {
            if k.trim().eq_ignore_ascii_case("range") {
                range = Some(v.trim().to_string());
            }
        }
    }
    Some(RequestHead {
        method,
        target,
        range,
    })
}

fn reason(code: u16) -> &'static str {
    match code {
        200 => "OK",
        206 => "Partial Content",
        400 => "Bad Request",
        403 => "Forbidden",
        404 => "Not Found",
        405 => "Method Not Allowed",
        416 => "Range Not Satisfiable",
        _ => "Internal Server Error",
    }
}

fn write_head(out: &mut impl Write, code: u16, headers: &[(&str, String)]) -> std::io::Result<()> {
    let mut head = format!("HTTP/1.1 {code} {}\r\n", reason(code));
    for (k, v) in headers {
        head.push_str(&format!("{k}: {v}\r\n"));
    }
    head.push_str("Connection: close\r\n\r\n");
    out.write_all(head.as_bytes())
}

fn write_error(out: &mut impl Write, code: u16, msg: &str) -> std::io::Result<()> {
    let body = msg.as_bytes();
    write_head(
        out,
        code,
        &[
            ("Content-Type", "text/plain; charset=utf-8".to_string()),
            ("Content-Length", body.len().to_string()),
        ],
    )?;
    out.write_all(body)?;
    out.flush()
}

/// Ghi `len` byte của file kể từ `start` ra stream, theo từng khúc 128 KB
/// (không nạp cả file vào RAM như đường protocol cũ).
fn stream_file(out: &mut impl Write, path: &std::path::Path, start: u64, len: u64) -> std::io::Result<()> {
    let mut f = std::fs::File::open(path)?;
    f.seek(SeekFrom::Start(start))?;
    let mut remaining = len;
    let mut buf = vec![0u8; 128 * 1024];
    while remaining > 0 {
        let want = remaining.min(buf.len() as u64) as usize;
        let n = f.read(&mut buf[..want])?;
        if n == 0 {
            break;
        }
        out.write_all(&buf[..n])?;
        remaining -= n as u64;
    }
    Ok(())
}

fn handle_connection(paths: &Paths, stream: TcpStream) -> std::io::Result<()> {
    let _ = stream.set_read_timeout(Some(Duration::from_secs(30)));
    let mut reader = stream.try_clone()?;
    let Some(head) = read_head(&mut reader) else {
        return Ok(());
    };
    let Some(req) = parse_head(&head) else {
        return Ok(());
    };
    let mut out = BufWriter::new(&stream);

    if req.method != "GET" && req.method != "HEAD" {
        return write_error(&mut out, 405, "Chỉ hỗ trợ GET/HEAD");
    }
    let head_only = req.method == "HEAD";

    // Bỏ query string và dấu '/' đầu — phần còn lại có cùng định dạng mà
    // protocol::strip_media_prefix trả về (path tương đối so với gốc).
    let target_path = req.target.split('?').next().unwrap_or("");
    let raw = target_path.trim_start_matches('/');
    let canonical = match protocol::resolve_media_path(paths, raw) {
        Ok(c) => c,
        Err(e) => return write_error(&mut out, e.status().as_u16(), &e.message()),
    };
    let meta = match std::fs::metadata(&canonical) {
        Ok(m) => m,
        Err(e) => return write_error(&mut out, 500, &e.to_string()),
    };
    if !meta.is_file() {
        return write_error(&mut out, 404, "Không tìm thấy file");
    }
    let total = meta.len();
    let mime = protocol::mime_for(&canonical);

    match req.range.as_deref().map(|r| protocol::parse_range(r, total)) {
        Some(Ok((start, end))) => {
            let len = end - start + 1;
            write_head(
                &mut out,
                206,
                &[
                    ("Content-Type", mime.to_string()),
                    ("Content-Length", len.to_string()),
                    ("Content-Range", format!("bytes {start}-{end}/{total}")),
                    ("Accept-Ranges", "bytes".to_string()),
                ],
            )?;
            if !head_only {
                stream_file(&mut out, &canonical, start, len)?;
            }
        }
        Some(Err(_)) => {
            write_head(
                &mut out,
                416,
                &[
                    ("Content-Range", format!("bytes */{total}")),
                    ("Content-Length", "0".to_string()),
                    ("Accept-Ranges", "bytes".to_string()),
                ],
            )?;
        }
        None => {
            write_head(
                &mut out,
                200,
                &[
                    ("Content-Type", mime.to_string()),
                    ("Content-Length", total.to_string()),
                    ("Accept-Ranges", "bytes".to_string()),
                ],
            )?;
            if !head_only && total > 0 {
                stream_file(&mut out, &canonical, 0, total)?;
            }
        }
    }
    out.flush()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Read, Write};

    fn test_paths(root: &std::path::Path) -> Paths {
        Paths {
            root: root.to_path_buf(),
            repo: root.to_path_buf(),
            kit: root.to_path_buf(),
            output: root.to_path_buf(),
            voice_samples: root.to_path_buf(),
            vieneu: root.to_path_buf(),
            muse2api: root.to_path_buf(),
            runtime: None,
            bundled: None,
        }
    }

    fn start_test_server(paths: Paths) -> u16 {
        let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let port = listener.local_addr().unwrap().port();
        std::thread::spawn(move || serve(listener, move || Some(paths.clone())));
        port
    }

    fn raw_request(port: u16, request: &str) -> Vec<u8> {
        let mut s = TcpStream::connect(("127.0.0.1", port)).unwrap();
        s.write_all(request.as_bytes()).unwrap();
        let mut buf = Vec::new();
        s.read_to_end(&mut buf).unwrap();
        buf
    }

    fn split_body(resp: &[u8]) -> &[u8] {
        let pos = resp
            .windows(4)
            .position(|w| w == b"\r\n\r\n")
            .expect("response phải có head/body cách nhau bằng CRLFCRLF");
        &resp[pos + 4..]
    }

    #[test]
    fn serves_full_and_range_requests() {
        let dir = std::env::temp_dir().join(format!("vidskill-http-test-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let data: Vec<u8> = (0..4096u32).map(|i| (i % 251) as u8).collect();
        std::fs::write(dir.join("clip.mp4"), &data).unwrap();
        let port = start_test_server(test_paths(&dir));

        // 1) Không Range → 200 + Content-Length đầy đủ + Accept-Ranges
        let resp = raw_request(port, "GET /clip.mp4 HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n");
        let text = String::from_utf8_lossy(&resp).into_owned();
        assert!(text.starts_with("HTTP/1.1 200"), "resp: {text:.200}");
        assert!(text.contains("Content-Length: 4096"), "resp: {text:.300}");
        assert!(text.contains("Accept-Ranges: bytes"), "resp: {text:.300}");
        assert_eq!(split_body(&resp), &data[..]);

        // 2) Range đầu file → 206 + Content-Range đúng + đúng đoạn byte
        let resp = raw_request(
            port,
            "GET /clip.mp4 HTTP/1.1\r\nHost: 127.0.0.1\r\nRange: bytes=0-1023\r\n\r\n",
        );
        let text = String::from_utf8_lossy(&resp).into_owned();
        assert!(text.starts_with("HTTP/1.1 206"), "resp: {text:.200}");
        assert!(text.contains("Content-Range: bytes 0-1023/4096"), "resp: {text:.300}");
        assert!(text.contains("Content-Length: 1024"), "resp: {text:.300}");
        assert_eq!(split_body(&resp), &data[0..1024]);

        // 3) Range ở cuối file (nơi chứa moov với file không faststart)
        let resp = raw_request(
            port,
            "GET /clip.mp4 HTTP/1.1\r\nHost: 127.0.0.1\r\nRange: bytes=3072-\r\n\r\n",
        );
        let text = String::from_utf8_lossy(&resp).into_owned();
        assert!(text.starts_with("HTTP/1.1 206"), "resp: {text:.200}");
        assert!(text.contains("Content-Range: bytes 3072-4095/4096"), "resp: {text:.300}");
        assert_eq!(split_body(&resp), &data[3072..]);

        // 4) Range hậu tố → n byte cuối
        let resp = raw_request(
            port,
            "GET /clip.mp4 HTTP/1.1\r\nHost: 127.0.0.1\r\nRange: bytes=-512\r\n\r\n",
        );
        let text = String::from_utf8_lossy(&resp).into_owned();
        assert!(text.starts_with("HTTP/1.1 206"), "resp: {text:.200}");
        assert!(text.contains("Content-Range: bytes 3584-4095/4096"), "resp: {text:.300}");
        assert_eq!(split_body(&resp), &data[3584..]);

        // 5) Range ngoài file → 416 + Content-Range: bytes */total
        let resp = raw_request(
            port,
            "GET /clip.mp4 HTTP/1.1\r\nHost: 127.0.0.1\r\nRange: bytes=4096-\r\n\r\n",
        );
        let text = String::from_utf8_lossy(&resp).into_owned();
        assert!(text.starts_with("HTTP/1.1 416"), "resp: {text:.200}");
        assert!(text.contains("Content-Range: bytes */4096"), "resp: {text:.300}");

        // 6) Trèo ra ngoài gốc → bị chặn (403 theo luật sanitize/containment)
        let resp = raw_request(port, "GET /..%2Fsecret.txt HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n");
        let text = String::from_utf8_lossy(&resp).into_owned();
        assert!(text.starts_with("HTTP/1.1 403"), "resp: {text:.200}");

        std::fs::remove_dir_all(&dir).ok();
    }
}
