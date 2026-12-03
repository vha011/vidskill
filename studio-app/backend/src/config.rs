use std::path::{Path, PathBuf};

/// Đường dẫn hệ thống, tự dò từ vị trí binary hoặc từ thư mục project khi chạy dev.
///
/// Ba bố cục được hỗ trợ (thứ tự ưu tiên trong `detect()`):
/// * **Bundled** (mã nguồn nhẹ đóng gói cùng app): thư mục `bundled/` cạnh exe /
///   resource dir, dev là `studio-app/bundled`. Chứa `skills-v2`, `editkit`,
///   `voiceclone`, `voice_samples` — chỉ CODE, phần nặng nằm ở runtime.
/// * **Runtime** (máy khách, `%LOCALAPPDATA%\VidskillStudio\runtime`): phần nặng
///   `voiceclone/.venv` + `voiceclone/models`, `editkit/node_modules`, `bin/`
///   (node/ffmpeg) do bước chuẩn bị lần đầu dựng; có thể chứa cả code khi app
///   chạy độc lập không kèm bundled.
/// * **Dev**: `<ROOT>` chứa `vidskill/skills-v2` cùng `herk-edit-kit`,
///   `VieNeu-TTS`, `output` — fallback cuối trên máy phát triển.
///
/// `OUTPUT` (dữ liệu người dùng) không bao giờ bị bố cục runtime/bundled chiếm:
/// khi máy có bố cục dev, output của dev thắng; ngoài ra header app có thể ghi
/// đè output qua `studio-settings.json` (áp sau `detect()` trong `lib.rs`).
#[derive(Clone)]
pub struct Paths {
    pub root: PathBuf,
    pub repo: PathBuf,
    pub kit: PathBuf,
    pub output: PathBuf,
    pub voice_samples: PathBuf,
    pub vieneu: PathBuf,
    pub muse2api: PathBuf,
    /// `Some(dir)` khi phần nặng đang lấy từ thư mục runtime, `None` khi dev thuần.
    pub runtime: Option<PathBuf>,
    /// Thư mục `bundled/` đang dùng cho CODE (nếu có).
    pub bundled: Option<PathBuf>,
}

impl Paths {
    /// Thư mục `bin/` chứa node/ffmpeg của runtime (nếu đang ở bố cục runtime).
    pub fn bin_dir(&self) -> Option<PathBuf> {
        self.runtime.as_ref().map(|r| r.join("bin"))
    }

    /// Thư mục models HF của voiceclone trong runtime (`voiceclone/models`),
    /// chỉ trả về khi thật sự tồn tại — tránh trỏ `HF_HOME` vào chỗ trống.
    pub fn models_dir(&self) -> Option<PathBuf> {
        let m = self.vieneu.join("models");
        if m.join("hub").is_dir() {
            return Some(m);
        }
        if let Some(rt) = &self.runtime {
            let m = rt.join("voiceclone").join("models");
            if m.join("hub").is_dir() {
                return Some(m);
            }
        }
        None
    }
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

/// Một thư mục được coi là runtime hợp lệ khi chứa code (`skills-v2` hoặc
/// `editkit`) theo tên MỚI. Tên cũ `herk-edit-kit` vẫn được nhận để tương
/// thích runtime đã dựng từ các bản trước.
fn is_runtime_dir(dir: &Path) -> bool {
    dir.join("skills-v2").is_dir() || dir.join("editkit").is_dir() || dir.join("herk-edit-kit").is_dir()
}

/// Runtime có phần nặng nào không (venv / node_modules) — dùng khi merge.
fn runtime_has_heavy(dir: &Path) -> bool {
    dir.join("voiceclone").join(".venv").join("Scripts").join("python.exe").is_file()
        || dir.join("editkit").join("node_modules").is_dir()
        || dir.join("herk-edit-kit").join("node_modules").is_dir()
}

fn from_runtime(dir: &Path, output: PathBuf) -> Paths {
    let kit = if dir.join("editkit").is_dir() {
        dir.join("editkit")
    } else {
        dir.join("herk-edit-kit")
    };
    let vieneu = if dir.join("voiceclone").is_dir() {
        dir.join("voiceclone")
    } else {
        dir.join("VieNeu-TTS")
    };
    Paths {
        kit,
        output,
        voice_samples: dir.join("voice_samples"),
        vieneu,
        muse2api: dir.join("muse2api"),
        root: dir.to_path_buf(),
        repo: dir.to_path_buf(),
        runtime: Some(dir.to_path_buf()),
        bundled: if dir.join("skills-v2").is_dir() {
            Some(dir.to_path_buf())
        } else {
            None
        },
    }
}

/// Dò thư mục `bundled/` (CODE đóng gói): cạnh exe, các thư mục cha của exe,
/// hoặc `studio-app/bundled` tính từ current dir khi chạy dev.
pub fn bundled_dir() -> Option<PathBuf> {
    if let Ok(v) = std::env::var("VIDSKILL_BUNDLED_DIR") {
        if !v.trim().is_empty() {
            let p = PathBuf::from(v);
            if p.join("skills-v2").is_dir() {
                return Some(p);
            }
        }
    }
    let mut candidates: Vec<PathBuf> = Vec::new();
    if let Ok(exe) = std::env::current_exe() {
        let mut cur = exe.parent().map(|p| p.to_path_buf());
        for _ in 0..5 {
            if let Some(p) = cur {
                candidates.push(p.join("bundled"));
                cur = p.parent().map(|x| x.to_path_buf());
            }
        }
    }
    if let Ok(cwd) = std::env::current_dir() {
        candidates.push(cwd.join("bundled"));
        candidates.push(cwd.join("..").join("bundled"));
        candidates.push(cwd.join("studio-app").join("bundled"));
    }
    for c in candidates {
        if c.join("skills-v2").is_dir() {
            if let Ok(canon) = std::fs::canonicalize(&c) {
                return Some(strip_extended_prefix(&canon));
            }
            return Some(c);
        }
    }
    None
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

/// Tìm bố cục dev (nếu máy có) — trả về `Paths` dev hoặc `None`.
fn detect_dev() -> Option<Paths> {
    for cand in candidate_roots() {
        let cand = match std::fs::canonicalize(&cand) {
            Ok(c) => strip_extended_prefix(&c),
            Err(_) => continue,
        };
        // TH1: <ROOT> chứa vidskill/
        if cand.join("vidskill").join("skills-v2").is_dir() {
            return Some(from_root(&cand));
        }
        // TH2: đang đứng trong repo vidskill (hoặc studio-app)
        if cand.join("skills-v2").is_dir() {
            let repo = cand.clone();
            if let Some(root) = repo.parent() {
                return Some(from_root(root));
            }
        }
    }
    None
}

pub fn detect() -> Paths {
    let dev = detect_dev();
    let rt = runtime_dir().filter(|d| is_runtime_dir(d) || runtime_has_heavy(d));

    // Gốc ban đầu: runtime (máy khách) hoặc dev; output của dev luôn thắng
    // để dữ liệu người dùng không âm thầm đổi chỗ khi runtime xuất hiện.
    let mut p = match (&rt, &dev) {
        (Some(dir), dev_opt) => {
            let dir = match std::fs::canonicalize(dir) {
                Ok(c) => strip_extended_prefix(&c),
                Err(_) => dir.clone(),
            };
            let output = dev_opt
                .as_ref()
                .map(|d| d.output.clone())
                .unwrap_or_else(|| dir.join("output"));
            from_runtime(&dir, output)
        }
        (None, Some(d)) => d.clone(),
        (None, None) => {
            let cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
            from_root(&cwd)
        }
    };

    // (1) CODE từ bundled/ nếu có: repo trỏ vào bundled để scripts/themes
    // dùng bản đóng gói; kit/vieneu/voice_samples lấy từ bundled khi có sẵn.
    if let Some(b) = bundled_dir() {
        if b.join("skills-v2").is_dir() {
            p.repo = b.clone();
            if b.join("editkit").is_dir() {
                p.kit = b.join("editkit");
            }
            if b.join("voiceclone").is_dir() {
                p.vieneu = b.join("voiceclone");
            }
            if b.join("voice_samples").is_dir() {
                p.voice_samples = b.join("voice_samples");
            }
            p.bundled = Some(b);
        }
    }

    // (2) Phần nặng từ runtime khi chỗ đang trỏ tới chưa có:
    // venv của voiceclone và node_modules của editkit.
    if let Some(dir) = &rt {
        let venv_ok = p
            .vieneu
            .join(".venv")
            .join("Scripts")
            .join("python.exe")
            .is_file();
        if !venv_ok && dir.join("voiceclone").join(".venv").join("Scripts").join("python.exe").is_file() {
            p.vieneu = dir.join("voiceclone");
        }
        if !p.kit.join("node_modules").is_dir() && dir.join("editkit").join("node_modules").is_dir() {
            p.kit = dir.join("editkit");
        }
        if p.runtime.is_none() {
            p.runtime = Some(dir.clone());
        }
    }

    p
}

fn from_root(root: &Path) -> Paths {
    let repo = if root.join("vidskill").join("skills-v2").is_dir() {
        root.join("vidskill")
    } else {
        root.to_path_buf()
    };
    // Tên mới (editkit/voiceclone) thắng khi thư mục thật đã đổi tên;
    // máy dev hiện tại vẫn dùng tên cũ nên giữ làm mặc định.
    let kit = if !root.join("herk-edit-kit").is_dir() && root.join("editkit").is_dir() {
        root.join("editkit")
    } else {
        root.join("herk-edit-kit")
    };
    let vieneu = if !root.join("VieNeu-TTS").is_dir() && root.join("voiceclone").is_dir() {
        root.join("voiceclone")
    } else {
        root.join("VieNeu-TTS")
    };
    Paths {
        kit,
        output: root.join("output"),
        voice_samples: repo.join("voice_samples"),
        vieneu,
        muse2api: root.join("muse2api"),
        root: root.to_path_buf(),
        repo,
        runtime: None,
        bundled: None,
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
        std::fs::create_dir_all(dir.join("editkit")).unwrap();
        std::fs::create_dir_all(dir.join("voiceclone")).unwrap();
        assert!(is_runtime_dir(&dir));
        let out = dir.join("user-output");
        let p = from_runtime(&dir, out.clone());
        assert_eq!(p.kit, dir.join("editkit"));
        assert_eq!(p.vieneu, dir.join("voiceclone"));
        assert_eq!(p.muse2api, dir.join("muse2api"));
        assert_eq!(p.output, out);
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
        assert!(p.bundled.is_none());
        assert_eq!(p.kit, dir.join("herk-edit-kit"));
        assert_eq!(p.vieneu, dir.join("VieNeu-TTS"));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
