//! Kiểm tra phần soạn kịch bản: script.json + storyboard.json phải khớp schema mà
//! `build_voiceover.py` và `cards.py build` chờ đợi, để dây chuyền thật chạy được
//! mà không cần sửa tay.

use std::fs;
use std::path::PathBuf;

use vidskill_studio_lib::testing;

fn tmp_dir(name: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "vidskill-story-{}-{}",
        std::process::id(),
        name
    ));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    dir
}

#[test]
fn soan_kich_ban_co_du_cau_va_dung_pause_hop_le() {
    let (script, _) = testing::draft_for_test(
        "Vì sao giá cà phê Việt Nam tăng kỷ lục trong năm 2025",
        "gia-ca-phe",
        60,
    );
    assert!(script.sentences.len() >= 4, "phải có tối thiểu 4 câu");
    for s in &script.sentences {
        assert!(
            ["sentence", "scene", "question"].contains(&s.pause.as_str()),
            "pause lạ: {}",
            s.pause
        );
        assert!(!s.text.trim().is_empty());
        assert!(
            s.text.chars().next().unwrap().is_uppercase(),
            "câu phải viết hoa đầu: {}",
            s.text
        );
        assert!(
            !s.text.contains("  "),
            "khoảng trắng đôi trong câu: {}",
            s.text
        );
    }
}

#[test]
fn cau_hoi_ket_thuc_bang_dau_hoi_va_nghi_dai() {
    let (script, _) = testing::draft_for_test("Thị trường bất động sản 2026", "bds-2026", 60);
    let questions: Vec<_> = script
        .sentences
        .iter()
        .filter(|s| s.pause == "question")
        .collect();
    assert!(!questions.is_empty(), "phải có ít nhất một câu hỏi dẫn dắt");
    for q in questions {
        assert!(q.text.ends_with('?'), "câu question thiếu dấu ?: {}", q.text);
    }
    assert_eq!(script.lead, 0.5);
    assert_eq!(script.tail, 1.5);
}

#[test]
fn khong_co_hai_cau_hoi_lien_tiep_cung_pause_sai() {
    let (script, _) = testing::draft_for_test("AI tạo sinh và việc làm", "ai-viec-lam", 90);
    // Câu kết thúc bằng '?' thì pause phải là question; ngược lại không được là question.
    for s in &script.sentences {
        if s.text.ends_with('?') {
            assert_eq!(s.pause, "question", "câu hỏi nhưng pause={}", s.pause);
        } else {
            assert_ne!(s.pause, "question", "pause question nhưng câu không hỏi");
        }
    }
}

#[test]
fn cau_qua_dai_bi_cat_thanh_nhieu_manh_de_doc() {
    let (script, _) = testing::draft_for_test(
        "Một câu chủ đề rất dài với nhiều vế liên tiếp, nói về xuất khẩu gạo, thuỷ sản, dệt may và cả linh kiện điện tử của Việt Nam trong bối cảnh chuỗi cung ứng toàn cầu đang tái cấu trúc mạnh mẽ",
        "xuat-khau",
        120,
    );
    for s in &script.sentences {
        let words = s.text.split_whitespace().count();
        assert!(words <= 22, "câu quá dài ({words} từ): {}", s.text);
    }
}

#[test]
fn thoi_luong_dai_thi_nhieu_cau_hon() {
    let ngan = testing::sentence_count_for_test(30);
    let vua = testing::sentence_count_for_test(60);
    let dai = testing::sentence_count_for_test(180);
    assert!(ngan < vua, "{ngan} phải < {vua}");
    assert!(vua < dai, "{vua} phải < {dai}");
    // Kẹp biên: video 5 giây vẫn phải có tối thiểu 4 câu để cards.py có beat.
    assert_eq!(testing::sentence_count_for_test(5), 4);
    assert_eq!(testing::sentence_count_for_test(3600), 26);
}

#[test]
fn storyboard_beat_tro_dung_cau_va_phu_kin_ca_kich_ban() {
    let (script, board) = testing::draft_for_test(
        "Cuộc đua bán dẫn giữa Mỹ và Trung Quốc",
        "ban-dan",
        90,
    );
    assert_eq!(board.style, "vox-explainer");
    assert_eq!(board.lang, "vi");
    assert!(!board.beats.is_empty());

    // Beat đầu phải bắt đầu ở câu 1, beat cuối kết thúc ở câu cuối, không chồng/lẫn.
    assert_eq!(board.beats[0].from, 1, "beat đầu phải từ câu 1");
    let mut expect = 1usize;
    for (i, b) in board.beats.iter().enumerate() {
        assert_eq!(b.from, expect, "beat {} bắt đầu sai", i + 1);
        assert!(b.to >= b.from, "beat {} có to < from", i + 1);
        expect = b.to + 1;
    }
    assert_eq!(
        expect - 1,
        script.sentences.len(),
        "storyboard phải phủ hết {} câu",
        script.sentences.len()
    );
}

#[test]
fn khong_hai_beat_lien_ke_trung_card() {
    let (_, board) = testing::draft_for_test(
        "Lạm phát và lãi suất điều hành của Ngân hàng Nhà nước",
        "lam-phat",
        120,
    );
    for w in board.beats.windows(2) {
        // Beat cuối cố định là section.stacked nên chỉ cần beat trước nó khác.
        assert_ne!(
            w[0].card, w[1].card,
            "hai beat liền kề trùng card {}",
            w[0].card
        );
    }
}

#[test]
fn moi_beat_co_it_nhat_mot_slot_chu() {
    let (_, board) = testing::draft_for_test("Giá vàng thế giới lập đỉnh", "gia-vang", 60);
    for b in &board.beats {
        assert!(!b.slots.is_empty(), "beat {} không có slot", b.card);
        for (k, v) in &b.slots {
            let s = v.as_str().unwrap_or_default();
            assert!(!s.trim().is_empty(), "slot {k} rỗng ở {}", b.card);
        }
    }
}

#[test]
fn slot_khong_vuot_gioi_han_ky_tu_cua_card() {
    let (_, board) = testing::draft_for_test(
        "Chiến lược phát triển kinh tế biển của Việt Nam đến năm 2030 và tầm nhìn 2045 với các trụ cột về du lịch, thuỷ sản, năng lượng tái tạo và logistics cảng biển",
        "kinh-te-bien",
        120,
    );
    for b in &board.beats {
        for (k, v) in &b.slots {
            let Some(text) = v.as_str() else { continue };
            let limit = testing::slot_limit_for_test(&b.card, k);
            let n = text.chars().count();
            assert!(
                n <= limit,
                "{} · slot {k} = {n} ký tự, vượt {limit}: “{text}”",
                b.card
            );
        }
    }
}

#[test]
fn ghi_va_doc_lai_script_khop_tung_truong() {
    let dir = tmp_dir("roundtrip");
    let path = testing::write_draft_for_test(&dir, "Năng lượng hạt nhân quay lại châu Âu", "hat-nhan", 75)
        .unwrap();
    assert!(std::path::Path::new(&path).is_file(), "phải tạo script.json");
    assert!(
        dir.join("storyboard.json").is_file(),
        "phải tạo storyboard.json"
    );

    let back = testing::read_script_for_test(&dir).expect("đọc lại được script.json");
    let (goc, _) = testing::draft_for_test("Năng lượng hạt nhân quay lại châu Âu", "hat-nhan", 75);
    assert_eq!(back.voice, goc.voice);
    assert_eq!(back.sentences.len(), goc.sentences.len());
    assert_eq!(back.sentences[0].text, goc.sentences[0].text);
    assert_eq!(back.pauses.sentence, 0.7);
    assert_eq!(back.pauses.scene, 1.3);
    assert_eq!(back.pauses.question, 1.5);

    let board: serde_json::Value =
        serde_json::from_str(&fs::read_to_string(dir.join("storyboard.json")).unwrap()).unwrap();
    assert_eq!(board["style"], "vox-explainer");
    assert!(board["beats"].as_array().unwrap().len() > 0);
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn script_json_dung_schema_build_voiceover_doc_duoc() {
    let dir = tmp_dir("schema");
    testing::write_draft_for_test(&dir, "Du lịch Việt Nam phục hồi sau đại dịch", "du-lich", 60)
        .unwrap();
    let raw: serde_json::Value =
        serde_json::from_str(&fs::read_to_string(dir.join("script.json")).unwrap()).unwrap();
    // build_voiceover.py đọc: cfg["voice"], cfg["sentences"][i]["text"], ["pause"].
    assert!(raw["voice"].is_string(), "thiếu voice");
    assert!(raw["lead"].is_number(), "thiếu lead");
    assert!(raw["tail"].is_number(), "thiếu tail");
    assert!(raw["pauses"]["sentence"].is_number());
    for s in raw["sentences"].as_array().unwrap() {
        assert!(s["text"].is_string(), "câu thiếu text");
        assert!(s["pause"].is_string(), "câu thiếu pause");
    }
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn don_dep_xoa_ket_qua_dung_nhung_giu_anh_va_sfx() {
    let dir = tmp_dir("clean");
    let assets = dir.join("assets");
    fs::create_dir_all(assets.join("img")).unwrap();
    fs::create_dir_all(dir.join("compositions")).unwrap();
    // Kết quả dựng lần trước
    for f in ["vo.wav", "vo_01.wav", "vo_02.wav", "timing.json", "mix.wav"] {
        fs::write(assets.join(f), b"x").unwrap();
    }
    fs::write(dir.join("index.html"), "<html></html>").unwrap();
    fs::write(dir.join("compositions").join("b01.html"), "<html></html>").unwrap();
    // Tài nguyên phải giữ
    fs::write(assets.join("sfx_whoosh.wav"), b"x").unwrap();
    fs::write(assets.join("gsap.min.js"), b"x").unwrap();
    fs::write(assets.join("img").join("b01.jpg"), b"x").unwrap();
    fs::write(dir.join("meta.json"), "{}").unwrap();

    let (kept, removed) = testing::clean_generated_for_test(&dir);
    for f in ["vo.wav", "vo_01.wav", "vo_02.wav", "timing.json", "mix.wav"] {
        assert!(!assets.join(f).exists(), "{f} phải bị xoá");
        assert!(removed.iter().any(|r| r == f), "{f} phải nằm trong removed");
    }
    assert!(!dir.join("index.html").exists());
    assert!(!dir.join("compositions").exists());
    for f in ["sfx_whoosh.wav", "gsap.min.js", "img"] {
        assert!(assets.join(f).exists(), "{f} phải được giữ");
        assert!(kept.iter().any(|k| k == f), "{f} phải nằm trong kept");
    }
    assert!(dir.join("meta.json").exists());
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn uoc_luong_thoi_luong_gan_voi_muc_tieu() {
    let dir = tmp_dir("estimate");
    testing::write_draft_for_test(&dir, "Kinh tế số Việt Nam 2026", "kinh-te-so", 60).unwrap();
    let secs = testing::estimate_seconds_for_test(&dir).expect("có script để ước lượng");
    assert!(secs > 20.0, "video quá ngắn: {secs:.1}s");
    assert!(secs < 200.0, "video quá dài: {secs:.1}s");
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn chu_de_trong_van_tao_duoc_kich_ban_tu_slug() {
    let (script, board) = testing::draft_for_test("", "video-moi", 60);
    assert!(!script.sentences.is_empty());
    assert!(!board.beats.is_empty());
    assert_eq!(script.voice, "Hải Đăng", "giọng mặc định");
}

#[test]
fn giong_va_theme_tuy_chinh_duoc_giu_nguyen() {
    let d = vidskill_studio_lib::story::draft("Thị trường chứng khoán", "ck", 60, "Trúc Ly", "vox-noir");
    assert_eq!(d.script.voice, "Trúc Ly");
    assert_eq!(d.storyboard.theme, "vox-noir");
    assert!(!d.notes.is_empty(), "luôn kèm ghi chú cho người dùng");
}

#[test]
fn cat_gon_theo_so_tu() {
    assert_eq!(testing::clamp_words_for_test("một hai ba bốn", 10), "một hai ba bốn");
    assert_eq!(
        testing::clamp_words_for_test("một hai ba bốn năm sáu", 3),
        "một hai ba…"
    );
}

#[test]
fn cat_gon_theo_so_ky_tu_them_dau_luoc() {
    assert_eq!(testing::clamp_chars_for_test("ngắn", 10), "ngắn");
    let cut = testing::clamp_chars_for_test("một chuỗi rất dài để thử cắt ký tự", 12);
    assert!(cut.chars().count() <= 12, "cắt xong vẫn quá dài: {cut}");
    assert!(cut.ends_with('…'), "phải có dấu lược: {cut}");
    // Không cắt cụt giữa từ khi còn chỗ ngắt.
    assert!(!cut.trim_end_matches('…').ends_with(' '));
}

// ---------------------------------------------------------------------------
// Kiểm tra tích hợp thật: ghi thẳng vào dự án đã scaffold rồi để Python đọc.
// Chạy tay: STUDIO_E2E=1 cargo test --test story -- --ignored
// ---------------------------------------------------------------------------

#[test]
#[ignore = "cần dự án thật trong herk-edit-kit/video-projects/studio-e2e"]
fn ghi_kich_ban_vao_du_an_that_roi_python_doc_duoc() {
    let proj = std::path::PathBuf::from(
        std::env::var("STUDIO_E2E_PROJECT").unwrap_or_else(|_| {
            "D:/Downloads/git/herk-edit-kit/video-projects/studio-e2e".to_string()
        }),
    );
    assert!(proj.is_dir(), "chưa scaffold {}", proj.display());
    let path = testing::write_draft_for_test(
        &proj,
        "Vì sao giá vàng thế giới liên tục lập đỉnh trong năm 2025",
        "studio-e2e",
        60,
    )
    .unwrap();
    println!("script.json -> {path}");
    let back = testing::read_script_for_test(&proj).unwrap();
    println!("{} câu, giọng {}", back.sentences.len(), back.voice);
    assert!(back.sentences.len() >= 4);
    assert!(proj.join("storyboard.json").is_file());
}

#[test]
fn beat_du_ngan_de_khop_khung_thiet_ke_card() {
    // Card tier1 thiết kế 5–8 s; overview 7–11 s. Beat 2 câu ≈ 9–11 s là mức trần
    // hợp lý — 3 câu/beat (12–14 s) sẽ bị cards.py cảnh báo tràn khung.
    let (script, board) = testing::draft_for_test(
        "Vì sao giá vàng thế giới liên tục lập đỉnh trong năm 2025",
        "gia-vang",
        60,
    );
    assert_eq!(board.beats.len(), (script.sentences.len() + 1) / 2);
    for b in &board.beats {
        let n = b.to - b.from + 1;
        assert!(n <= 2, "beat {} gộp {n} câu — quá dài cho một card", b.card);
    }
}

#[test]
fn khong_beat_nao_trung_hinh_hoc_voi_beat_lien_truoc() {
    // Hình học bố cục lấy từ cards.py; trùng nhau là Variety Audit báo lỗi ngay.
    let geo = |card: &str| -> &'static str {
        match card {
            "vox-explainer.t1.section.fullbleed" | "vox-explainer.t1.stat.over-photo" => "fullbleed",
            "vox-explainer.t1.section.markerbox"
            | "vox-explainer.t1.section.stacked"
            | "vox-explainer.t1.section.bracket"
            | "vox-explainer.t1.section.highlight"
            | "vox-explainer.t1.section.tornstrip" => "centered-typo",
            "vox-explainer.t1.section.numeral" => "other",
            "vox-explainer.t1.overview.numbered-list" => "rows",
            "vox-explainer.t1.overview.card-deck" => "grid-tiles",
            "vox-explainer.t1.stat.giant-left" => "stat-hero",
            "vox-explainer.t1.section.indexcard" | "vox-explainer.t1.section.classified" => "document",
            "vox-explainer.t1.stat.timeline-point" | "vox-explainer.t1.overview.stepper" => {
                "timeline"
            }
            "vox-explainer.t1.section.cutout" => "split-lr",
            _ => "unknown",
        }
    };
    for (topic, slug, secs) in [
        ("Giá vàng lập đỉnh liên tiếp", "vang", 60),
        ("AI thay đổi ngành luật như thế nào", "ai-luat", 120),
        ("Kinh tế Việt Nam quý ba", "kt-vn", 90),
        ("Bất động sản nghỉ dưỡng phục hồi", "bds", 150),
    ] {
        let (_, board) = testing::draft_for_test(topic, slug, secs);
        for w in board.beats.windows(2) {
            assert_ne!(
                geo(&w[0].card),
                geo(&w[1].card),
                "{}: {} rồi {} cùng hình học",
                slug,
                w[0].card,
                w[1].card
            );
        }
    }
}
