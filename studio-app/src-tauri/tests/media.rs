//! Test cho tầng media: quét video, phát file, chặn đường dẫn ngoài <ROOT>.

use std::fs;
use std::path::PathBuf;

use vidskill_studio_lib::testing::{
    file_url_for_test, list_videos_for_test, sanitize_rel_for_test, serve_range_for_test,
    strip_media_prefix_for_test, PathsForTest,
};

fn tmp_dir(tag: &str) -> PathBuf {
    let mut d = std::env::temp_dir();
    d.push(format!("vidskill-test-{tag}-{}", std::process::id()));
    let _ = fs::remove_dir_all(&d);
    fs::create_dir_all(&d).unwrap();
    d
}

fn touch(path: &std::path::Path, size: usize) {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).unwrap();
    }
    fs::write(path, vec![0u8; size]).unwrap();
}

#[test]
fn quet_ca_hai_layout_phang_va_thu_muc() {
    let root = tmp_dir("layout");
    let out = root.join("output");
    fs::create_dir_all(&out).unwrap();

    // Layout mới (AGENTS.md): output/<slug>/<slug>.mp4
    touch(&out.join("project-a").join("project-a.mp4"), 100);
    touch(&out.join("project-a").join("project-a-qa.jpg"), 10);
    // Layout cũ: output/<slug>.mp4 nằm phẳng
    touch(&out.join("project-b.mp4"), 200);
    touch(&out.join("project-b-qa.jpg"), 10);
    // File rời không phải mp4 — phải bị bỏ qua
    touch(&out.join("notes.txt"), 5);
    touch(&out.join("credits.txt"), 5);
    // Subdirectory sâu hơn — bỏ qua
    touch(&out.join("proj").join("assets").join("clip.mp4"), 50);

    let p = PathsForTest {
        root: root.clone(),
        repo: root.join("vidskill"),
        output: out.clone(),
        voice_samples: root.join("vidskill").join("voice_samples"),
    };

    let items = list_videos_for_test(&p);
    let slugs: Vec<&str> = items.iter().map(|i| i.slug.as_str()).collect();

    assert_eq!(slugs.len(), 2, "phải tìm thấy đúng 2 video, got {slugs:?}");
    assert!(slugs.contains(&"project-a"), "thiếu project-a: {slugs:?}");
    assert!(slugs.contains(&"project-b"), "thiếu project-b: {slugs:?}");

    // Ảnh QA phải được gắn đúng
    let a = items.iter().find(|i| i.slug == "project-a").unwrap();
    assert!(a.has_qa, "project-a phải có ảnh QA");
    assert!(a.qa_path.as_ref().unwrap().contains("project-a-qa.jpg"));

    let b = items.iter().find(|i| i.slug == "project-b").unwrap();
    assert!(b.has_qa, "project-b phải có ảnh QA");

    // Sắp xếp mới nhất lên đầu
    assert!(
        items[0].modified >= items[1].modified,
        "phải sắp xếp mới nhất lên đầu"
    );

    let _ = fs::remove_dir_all(&root);
}

#[test]
fn url_bo_prefix_verbatim_cua_windows() {
    let root = tmp_dir("verbatim");
    let out = root.join("output");
    fs::create_dir_all(&out).unwrap();
    touch(&out.join("video voi dấu tiếng Việt.mp4"), 10);

    let p = PathsForTest {
        root: root.clone(),
        repo: root.join("vidskill"),
        output: out.clone(),
        voice_samples: root.join("vidskill").join("voice_samples"),
    };

    let f = out.join("video voi dấu tiếng Việt.mp4");
    let url = file_url_for_test(&p, &f.display().to_string()).expect("phải sinh được URL");

    assert!(
        url.starts_with("http://vidskill.localhost/"),
        "URL sai định dạng: {url}"
    );
    // Không được chứa prefix UNC dài của Windows
    assert!(!url.contains("%5C") && !url.contains(r"\\"), "URL còn prefix verbatim: {url}");
    // Tên file tiếng Việt phải được percent-encode
    assert!(url.contains("%20"), "tên file chưa được encode: {url}");

    let _ = fs::remove_dir_all(&root);
}

#[test]
fn chan_path_traversal_trong_protocol() {
    // Các đường dẫn cố trèo ra ngoài <ROOT> phải bị chặn
    for bad in [
        "../secret.txt",
        "output/../../Windows/System32/drivers/etc/hosts",
        "..%2Fsecret.txt",
        "%2e%2e%2fsecret.txt",
        "output/../../../etc/passwd",
    ] {
        assert!(
            sanitize_rel_for_test(bad).is_none(),
            "phải chặn path traversal: {bad}"
        );
    }

    // Đường dẫn hợp lệ phải qua được
    let ok = sanitize_rel_for_test("output/china-ai-chip-war-vox.mp4")
        .expect("đường dẫn hợp lệ phải qua");
    assert_eq!(ok.to_string_lossy(), "output\\china-ai-chip-war-vox.mp4");

    // Tên file tiếng Việt qua percent-encoding
    let vn = sanitize_rel_for_test("output/video%20v%E1%BB%9Bi%20Vi%E1%BB%87t.mp4")
        .expect("tên tiếng Việt phải giải mã được");
    assert!(vn.to_string_lossy().contains("Việt"));

    // Ký tự Windows không hợp lệ
    assert!(sanitize_rel_for_test("output/C:evil.txt").is_none());
    assert!(sanitize_rel_for_test("output/a|b.txt").is_none());
}

#[test]
fn uri_media_nhieu_dang_duoc_hoan_nguyen_dung() {
    // wry (Windows) hoàn nguyên `http://vidskill.localhost/x` thành
    // `vidskill://localhost/x` trước khi gọi handler. Các dạng khác cũng
    // phải ra cùng một path tương đối so với <ROOT>.
    for uri in [
        "vidskill://media/output/chipwar-chronicle.mp4",
        "vidskill://localhost/output/chipwar-chronicle.mp4",
        "vidskill://localhost/media/output/chipwar-chronicle.mp4",
    ] {
        let rel = strip_media_prefix_for_test(uri);
        assert_eq!(
            rel, "output/chipwar-chronicle.mp4",
            "URI {uri} phải cho cùng path"
        );
    }

    // Scheme lạ → path rỗng (bị từ chối)
    assert_eq!(strip_media_prefix_for_test("http://evil.localhost/x"), "");
    // Không được nuốt mất segment `media-old`
    assert_eq!(
        strip_media_prefix_for_test("vidskill://localhost/media-old/x.mp4"),
        "media-old/x.mp4"
    );
}

#[test]
fn doc_range_byte_phai_tra_dung_phan() {
    // Kiểm tra logic Range độc lập — dùng file 100 byte.
    let root = tmp_dir("range");
    let f = root.join("data.bin");
    fs::write(&f, (0u8..100).collect::<Vec<u8>>()).unwrap();

    let (data, start, end, total) = serve_range_for_test(&f, "bytes=10-19").expect("range hợp lệ");
    assert_eq!((start, end, total), (10, 19, 100));
    assert_eq!(data, (10u8..=19).collect::<Vec<u8>>());

    // `bytes=50-` → tới hết file
    let (data, start, end, total) = serve_range_for_test(&f, "bytes=50-").expect("range hợp lệ");
    assert_eq!((start, end, total), (50, 99, 100));
    assert_eq!(data.len(), 50);

    // Range vượt quá file → cắt về cuối file
    let (_, _, end, _) = serve_range_for_test(&f, "bytes=90-999").expect("range hợp lệ");
    assert_eq!(end, 99);

    // Range sai định dạng → lỗi
    assert!(serve_range_for_test(&f, "bytes=abc").is_err());
    assert!(serve_range_for_test(&f, "items=1-2").is_err());
    // Bắt đầu ngoài file → lỗi
    assert!(serve_range_for_test(&f, "bytes=200-300").is_err());

    let _ = fs::remove_dir_all(&root);
}

#[test]
fn cho_phep_file_ngoai_root_bi_chan() {
    let root = tmp_dir("guard");
    let out = root.join("output");
    fs::create_dir_all(&out).unwrap();
    touch(&out.join("inside.mp4"), 10);

    let outside = tmp_dir("outside");
    touch(&outside.join("secret.txt"), 10);

    let p = PathsForTest {
        root: root.clone(),
        repo: root.join("vidskill"),
        output: out.clone(),
        voice_samples: root.join("vidskill").join("voice_samples"),
    };

    // File trong <ROOT> → OK
    let inside = list_videos_for_test(&p);
    assert_eq!(inside.len(), 1);

    // File ngoài <ROOT> → từ chối
    let secret = outside.join("secret.txt").display().to_string();
    assert!(
        file_url_for_test(&p, &secret).is_none(),
        "file ngoài <ROOT> phải bị chặn"
    );

    // File trong <ROOT> → cho phép
    let ok = out.join("inside.mp4").display().to_string();
    assert!(
        file_url_for_test(&p, &ok).is_some(),
        "file trong <ROOT> phải được phép"
    );

    let _ = fs::remove_dir_all(&root);
    let _ = fs::remove_dir_all(&outside);
}
