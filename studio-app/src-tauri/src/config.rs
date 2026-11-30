use std::path::{Path, PathBuf};

/// Đường dẫn hệ thống, tự dò từ vị trí binary hoặc từ thư mục project khi chạy dev.
#[derive(Clone)]
pub struct Paths {
    pub root: PathBuf,
    pub repo: PathBuf,
    pub kit: PathBuf,
    pub output: PathBuf,
    pub voice_samples: PathBuf,
}
/// ROOT = thư mục cha của repo vidskill (nơi chứa herk-edit-kit, VieNeu-TTS, output).
fn candidate_roots() -> Vec<PathBuf> {
    let mut out = Vec::new();
    // 1. Biến môi trường do người dùng đặt
    if let Ok(v) = std::env::var("VIDSKILL_ROOT") {
        out.push(PathBuf::from(v));
    }
    // 2. Từ current dir đi ngược lên
    if let Ok(cwd) = std::env::current_dir() {
        let mut cur = Some(cwd.as_path());
        while let Some(p) = cur {
            out.push(p.to_path_buf());
            if p.join("vidskill").join("skills-v2").is_dir() {
                break;
            }
            cur = p.parent();
        }
        // current dir có thể là studio-app -> lùi thêm
        out.push(cwd.join(".."));
        out.push(cwd.join("../.."));
    }
    // 3. Từ vị trí binary (khi build release)
    if let Ok(exe) = std::env::current_exe() {
        let mut cur = exe.parent();
        for _ in 0..6 {
            if let Some(p) = cur {
                out.push(p.to_path_buf());
                cur = p.parent();
            }
        }
    }
    out
}

pub fn detect() -> Paths {
    for cand in candidate_roots() {
        let cand = match std::fs::canonicalize(&cand) {
            Ok(c) => c,
            Err(_) => continue,
        };
        // TH1: <ROOT> chứa vidskill/
        if cand.join("vidskill").join("skills-v2").is_dir() {
            return from_root(&cand);
        }
        // TH2: đang đứng trong repo vidskill (hoặc studio-app)
        if cand.join("skills-v2").is_dir() {
            let repo = cand.clone();
            if let Some(root) = repo.parent() {
                return from_root(root);
            }
        }
    }
    // Fallback: giữ chỗ, UI sẽ báo lỗi
    let cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
    from_root(&cwd)
}

fn from_root(root: &Path) -> Paths {
    let repo = if root.join("vidskill").join("skills-v2").is_dir() {
        root.join("vidskill")
    } else {
        root.to_path_buf()
    };
    Paths {
        kit: root.join("herk-edit-kit"),
        output: root.join("output"),
        voice_samples: repo.join("voice_samples"),
        root: root.to_path_buf(),
        repo,
    }
}
