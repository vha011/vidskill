use std::path::{Path, PathBuf};

/// Đường dẫn hệ thống, tự dò từ vị trí binary hoặc từ thư mục project khi chạy dev.
///
/// Hai bố cục được hỗ trợ:
/// * Dev: `<ROOT>` chứa `vidskill/skills-v2` cùng `herk-edit-kit`, `VieNeu-TTS`, `output`.
/// * Runtime (máy khách): thư mục runtime tải từ R2 chứa thẳng `herk-edit-kit`,
///   `VieNeu-TTS`, `muse2api`, `output` — không có `vidskill/skills-v2`.
#[derive(Clone)]
pub struct Paths {
    pub root: PathBuf,
    pub repo: PathBuf,
    pub kit: PathBuf,
    pub output: PathBuf,
    pub voice_samples: PathBuf,
    pub vieneu: PathBuf,
    pub muse2api: PathBuf,
    /// `Some(dir)` khi đang chạy từ bố cục runtime (máy khách), `None` khi dev.
    pub runtime: Option<PathBuf>,
}

/// Thư mục runtime chuẩn trên máy khách: `%LOCALAPPDATA%\VidskillStudio\runtime`.
/// Ghi đè bằng biến môi trường `VIDSKILL_RUNTIME_DIR` (dùng cho test/dev).
pub fn runtime_dir() -> Option<PathBuf> {
    if let Ok(v) = std::env::var("VIDSKILL_RUNTIME_DIR") {
        if !v.trim().is_empty() {
            return Some(PathBuf::from(v));
        }
    }
    let local = std::env::var_os("LOCALAPPDATA")?;
    Some(PathBuf::from(local).join("VidskillStudio").join("runtime"))
}

/// Một thư mục được coi là runtime hợp lệ khi chứa `herk-edit-kit`.
fn is_runtime_dir(dir: &Path) -> bool {
    dir.join("herk-edit-kit").is_dir()
}

fn from_runtime(dir: &Path) -> Paths {
    Paths {
        kit: dir.join("herk-edit-kit"),
        output: dir.join("output"),
        voice_samples: dir.join("voice_samples"),
        vieneu: dir.join("VieNeu-TTS"),
        muse2api: dir.join("muse2api"),
        root: dir.to_path_buf(),
        repo: dir.to_path_buf(),
        runtime: Some(dir.to_path_buf()),
    }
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

/// Bỏ tiền tố extended-length (`\\?\`, `\\?\UNC\`) mà `canonicalize()` sinh ra.
///
/// Đường dẫn verbatim chỉ hợp với API Win32; `cmd /c` (new-project.bat) và các
/// script ngoài không mở được path dạng này ("The system cannot find the path
/// specified."). Chuẩn hoá ngay tại nguồn để mọi `Paths` đều là đường dẫn sạch.
pub fn strip_extended_prefix(p: &Path) -> PathBuf {
    let Some(s) = p.to_str() else {
        return p.to_path_buf();
    };
    if let Some(rest) = s.strip_prefix(r"\\?\UNC\") {
        return PathBuf::from(format!(r"\\{rest}"));
    }
    if let Some(rest) = s.strip_prefix(r"\\?\") {
        return PathBuf::from(rest);
    }
    p.to_path_buf()
}

pub fn detect() -> Paths {
    // Ưu tiên bố cục runtime (máy khách không có vidskill/skills-v2).
    if let Some(dir) = runtime_dir() {
        if is_runtime_dir(&dir) {
            if let Ok(canon) = std::fs::canonicalize(&dir) {
                return from_runtime(&strip_extended_prefix(&canon));
            }
            return from_runtime(&dir);
        }
    }
    for cand in candidate_roots() {
        let cand = match std::fs::canonicalize(&cand) {
            Ok(c) => strip_extended_prefix(&c),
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
        vieneu: root.join("VieNeu-TTS"),
        muse2api: root.join("muse2api"),
        root: root.to_path_buf(),
        repo,
        runtime: None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicU32, Ordering};

    static SEQ: AtomicU32 = AtomicU32::new(0);

    fn temp_dir(tag: &str) -> PathBuf {
        let n = SEQ.fetch_add(1, Ordering::SeqCst);
        let dir = std::env::temp_dir().join(format!(
            "vidskill-config-test-{}-{}-{}",
            std::process::id(),
            tag,
            n
        ));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn runtime_dir_can_thieu_kit_thi_khong_hop_le() {
        let dir = temp_dir("empty");
        assert!(!is_runtime_dir(&dir));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn from_runtime_map_du_cac_duong_dan() {
        let dir = temp_dir("rt");
        std::fs::create_dir_all(dir.join("herk-edit-kit")).unwrap();
        assert!(is_runtime_dir(&dir));
        let p = from_runtime(&dir);
        assert_eq!(p.kit, dir.join("herk-edit-kit"));
        assert_eq!(p.vieneu, dir.join("VieNeu-TTS"));
        assert_eq!(p.muse2api, dir.join("muse2api"));
        assert_eq!(p.output, dir.join("output"));
        assert_eq!(p.runtime.as_deref(), Some(dir.as_path()));
        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn strip_prefix_extended_length_va_unc() {
        assert_eq!(
            strip_extended_prefix(Path::new(r"\\?\D:\Downloads\git")),
            PathBuf::from(r"D:\Downloads\git")
        );
        assert_eq!(
            strip_extended_prefix(Path::new(r"\\?\UNC\server\share\dir")),
            PathBuf::from(r"\\server\share\dir")
        );
        assert_eq!(
            strip_extended_prefix(Path::new(r"D:\plain\path")),
            PathBuf::from(r"D:\plain\path")
        );
    }

    #[test]
    fn from_root_dev_giu_runtime_none() {
        let dir = temp_dir("dev");
        let p = from_root(&dir);
        assert!(p.runtime.is_none());
        assert_eq!(p.kit, dir.join("herk-edit-kit"));
        assert_eq!(p.vieneu, dir.join("VieNeu-TTS"));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
