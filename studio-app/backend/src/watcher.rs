//! Theo dõi `<ROOT>/output/` để UI tự nạp video mới nhất (Phase 3B mục 5).
//!
//! Dùng crate `notify` với debounce ~1.5 giây: khi một bản render/package
//! ghi xong `.mp4`, phát event `video-ready` kèm `VideoItem` mới nhất để
//! `VideoPlayerPanel` tự chuyển sang video đó.

use std::sync::mpsc::{channel, RecvTimeoutError};
use std::time::Duration;

use notify::{RecursiveMode, Watcher};
use tauri::Emitter;

use crate::config::Paths;
use crate::media;

pub fn start(app: tauri::AppHandle, paths: Paths) {
    std::thread::spawn(move || {
        let _ = std::fs::create_dir_all(&paths.output);
        let (tx, rx) = channel();
        let mut watcher = match notify::recommended_watcher(tx) {
            Ok(w) => w,
            Err(_) => return,
        };
        if watcher.watch(&paths.output, RecursiveMode::Recursive).is_err() {
            return;
        }
        loop {
            if rx.recv().is_err() {
                return;
            }
            // Gom mọi sự kiện dồn dập của một lần ghi file, chờ 1.5s yên lặng.
            loop {
                match rx.recv_timeout(Duration::from_millis(1500)) {
                    Ok(_) => continue,
                    Err(RecvTimeoutError::Timeout) => break,
                    Err(RecvTimeoutError::Disconnected) => return,
                }
            }
            if let Some(item) = media::list_videos(&paths).into_iter().next() {
                let _ = app.emit("video-ready", item);
            }
        }
    });
}
