//! Test cho tầng pipeline (Phase 2): tách câu lệnh, sinh slug, dựng lệnh từng bước,
//! tiền điều kiện. Không chạy script thật — chỉ kiểm tra phần logic thuần.

use std::fs;
use std::path::PathBuf;

use vidskill_studio_lib::testing::{
    invocation_for_test, new_project_invocation_for_test, parse_command_for_test,
    precheck_for_test, project_preset_for_test, record_project_preset_for_test,
    slugify_for_test, step_args_for_test, steps_for_project_for_test, steps_for_test,
    unique_slug_for_test, valid_slug_for_test, PathsForTest,
};

/// Dựng `PathsForTest` với cấu trúc thư mục tối thiểu (không cần repo thật).
fn tmp_paths(tag: &str) -> (PathsForTest, PathBuf) {
    let mut root = std::env::temp_dir();
    root.push(format!("vidskill-pipe-{tag}-{}", std::process::id()));
    let _ = fs::remove_dir_all(&root);
    fs::create_dir_all(&root).unwrap();

    let repo = root.join("vidskill");
    // Script dùng chung phải tồn tại để `invocation` dựng được lệnh.
    let scripts = repo.join("skills-v2").join("_shared").join("scripts");
    fs::create_dir_all(&scripts).unwrap();
    for f in [
        "build_voiceover.py",
        "mix_audio.py",
        "fetch_assets.py",
        "cards.py",
        "package_output.py",
        "qa_video.py",
        "clone_voice.py",
        "new-project.bat",
    ] {
        fs::write(scripts.join(f), b"# stub").unwrap();
    }
    fs::create_dir_all(root.join("herk-edit-kit")).unwrap();
    fs::create_dir_all(root.join("output")).unwrap();

    // Venv giả để `python_for` chọn đường dẫn venv (không cần chạy được).
    let venv = root
        .join("VieNeu-TTS")
        .join(".venv")
        .join("Scripts")
        .join("python.exe");
    fs::create_dir_all(venv.parent().unwrap()).unwrap();
    fs::write(&venv, b"stub").unwrap();

    let p = PathsForTest {
        root: root.clone(),
        repo,
        output: root.join("output"),
        voice_samples: root.join("voice_samples"),
    };
    (p, root)
}

// ---------------------------------------------------------------------------
// Câu lệnh chat
// ---------------------------------------------------------------------------

#[test]
fn tach_cau_lenh_chuan_do_ui_sinh() {
    // Câu lệnh thật của `buildCommand` trong App.tsx.
    let (preset, voice, secs, theme, topic) =
        parse_command_for_test("A, Vox Cards (v2 Chống lặp), Adam bựa, 60 giây, [Vox Cổ Điển], Elon lên Sao Hoả");
    assert_eq!(preset.as_deref(), Some("Vox Cards (v2 Chống lặp)"));
    assert_eq!(voice.as_deref(), Some("Adam bựa"));
    assert_eq!(secs, Some(60));
    assert_eq!(theme.as_deref(), Some("Vox Cổ Điển"));
    assert_eq!(topic, "Elon lên Sao Hoả");
}

#[test]
fn tach_cau_lenh_khi_chua_go_chu_de() {
    let (preset, voice, secs, theme, topic) =
        parse_command_for_test("A, Vox Cards (v2 Chống lặp), Adam bựa, 60 giây, [Vox Cổ Điển], ");
    assert_eq!(preset.as_deref(), Some("Vox Cards (v2 Chống lặp)"));
    assert_eq!(voice.as_deref(), Some("Adam bựa"));
    assert_eq!(secs, Some(60));
    assert_eq!(theme.as_deref(), Some("Vox Cổ Điển"));
    assert_eq!(topic, "");
}

#[test]
fn tach_cau_lenh_khong_co_theme() {
    let (_, _, secs, theme, topic) = parse_command_for_test("A, FDI Timeline, Trúc Ly, 90s, Kinh tế Việt Nam");
    assert_eq!(secs, Some(90));
    assert_eq!(theme, None);
    assert_eq!(topic, "Kinh tế Việt Nam");
}

#[test]
fn tach_cau_lenh_dau_phay_trong_ngoac_khong_cat() {
    // Theme có dấu phẩy — không được cắt làm đôi.
    let (_, _, _, theme, _) = parse_command_for_test("A, P, V, 60 giây, [Vox, bản đặc biệt], chủ đề");
    assert_eq!(theme.as_deref(), Some("Vox, bản đặc biệt"));
}

#[test]
fn tach_cau_lenh_thieu_thoi_luong() {
    let (preset, _, secs, _, topic) = parse_command_for_test("A, Vox Cards, Adam bựa, chủ đề tự do");
    assert_eq!(preset.as_deref(), Some("Vox Cards"));
    assert_eq!(secs, None);
    // Không có thời lượng ⇒ không dám gán giọng, phần còn lại là chủ đề.
    assert_eq!(topic, "Adam bựa, chủ đề tự do");
}

#[test]
fn tach_cau_lenh_phut_thanh_giay() {
    let (_, _, secs, _, _) = parse_command_for_test("A, P, V, 2 phút, abc");
    assert_eq!(secs, Some(120));
}

// ---------------------------------------------------------------------------
// Slug
// ---------------------------------------------------------------------------

#[test]
fn slug_bo_dau_tieng_viet() {
    assert_eq!(slugify_for_test("Elon Musk lên Sao Hoả"), "elon-musk-len-sao-hoa");
    assert_eq!(slugify_for_test("Đường lên Điện Biên Phủ"), "duong-len-dien-bien-phu");
    assert_eq!(slugify_for_test("  Giá vàng tăng 20%  "), "gia-vang-tang-20");
    assert_eq!(slugify_for_test("Chip AI & Đài Loan"), "chip-ai-dai-loan");
}

#[test]
fn unique_slug_tu_tang_hau_to_khi_trung_thu_muc() {
    let (_p, d) = tmp_paths("uniq-slug");
    let out = d.join("output");
    fs::create_dir_all(&out).unwrap();
    assert_eq!(unique_slug_for_test(&out, "kinh-te-2027"), "kinh-te-2027");
    fs::create_dir_all(out.join("kinh-te-2027")).unwrap();
    assert_eq!(unique_slug_for_test(&out, "kinh-te-2027"), "kinh-te-2027-2");
    fs::create_dir_all(out.join("kinh-te-2027-2")).unwrap();
    assert_eq!(unique_slug_for_test(&out, "kinh-te-2027"), "kinh-te-2027-3");
}

#[test]
fn slug_rong_thi_co_mac_dinh() {
    assert_eq!(slugify_for_test(""), "video-moi");
    assert_eq!(slugify_for_test("!!! ??? ..."), "video-moi");
}

#[test]
fn slug_khong_dai_qua_gioi_han() {
    let s = slugify_for_test(&"a".repeat(200));
    assert!(s.len() <= 48, "slug dài {} ký tự", s.len());
    assert!(valid_slug_for_test(&s));
}

#[test]
fn chan_slug_doc_hai() {
    assert!(valid_slug_for_test("elon-mars-vox"));
    assert!(!valid_slug_for_test("../etc"));
    assert!(!valid_slug_for_test("Elon MARS"));
    assert!(!valid_slug_for_test("a/b"));
    assert!(!valid_slug_for_test(""));
    assert!(!valid_slug_for_test(&"x".repeat(80)));
}

// ---------------------------------------------------------------------------
// Dựng lệnh
// ---------------------------------------------------------------------------

#[test]
fn cac_buoc_dung_thu_tu_trong_pipeline_md() {
    let ids: Vec<String> = steps_for_test().into_iter().map(|(id, _)| id).collect();
    assert_eq!(
        ids,
        vec![
            "voiceover", "mix", "assets", "cards", "lint", "render", "package", "qa"
        ]
    );
}

#[test]
fn buoc_voiceover_chay_bang_python_cua_venv() {
    let (p, _d) = tmp_paths("voiceover");
    let a = step_args_for_test(&p, "demo-vox");
    let inv = invocation_for_test(&p, "voiceover", &a).unwrap();
    assert!(
        inv.program.ends_with("python.exe"),
        "phải dùng python của venv, nhận { }",
        inv.program
    );
    assert!(inv.program.contains("VieNeu-TTS"));
    // script + thư-mục-dự-án + script.json
    assert_eq!(inv.args.len(), 3);
    assert!(inv.args[0].ends_with("build_voiceover.py"));
    assert!(inv.args[1].ends_with("demo-vox"));
    assert!(inv.args[2].ends_with("script.json"));
}

#[test]
fn buoc_mix_truyen_acts_khi_co() {
    let (p, _d) = tmp_paths("mix");
    let mut a = step_args_for_test(&p, "demo-vox");
    a.acts = Some("hook:0,build:12,climax:62,resolve:88".into());
    let inv = invocation_for_test(&p, "mix", &a).unwrap();
    assert!(inv.args[0].ends_with("mix_audio.py"));
    assert!(inv.args.contains(&"--acts".to_string()));
    assert!(inv.args.contains(&"hook:0,build:12,climax:62,resolve:88".to_string()));
}

#[test]
fn buoc_cards_dung_subcommand_build_va_kit() {
    let (p, _d) = tmp_paths("cards");
    let a = step_args_for_test(&p, "demo-vox");
    let inv = invocation_for_test(&p, "cards", &a).unwrap();
    assert_eq!(inv.args[1], "build");
    assert!(inv.args[3].ends_with("storyboard.json"));
    assert!(inv.args.contains(&"--kit".to_string()));
}

#[test]
fn buoc_render_chay_trong_herk_edit_kit_va_xuat_mp4_tuyet_doi() {
    let (p, d) = tmp_paths("render");
    let a = step_args_for_test(&p, "demo-vox");
    let inv = invocation_for_test(&p, "render", &a).unwrap();
    assert_eq!(inv.cwd, d.join("herk-edit-kit"));
    assert_eq!(inv.args[0], "hyperframes");
    assert_eq!(inv.args[1], "render");
    assert_eq!(PathBuf::from(&inv.args[2]), d.join("output/demo-vox"));
    // Đường dẫn output phải tuyệt đối (HyperFrames chạy trong kit).
    let out = &inv.args[4];
    assert!(
        out.ends_with("output\\demo-vox\\demo-vox.mp4")
            || out.ends_with("output/demo-vox/demo-vox.mp4"),
        "output = {out}"
    );
    assert!(inv.args.contains(&"-q".to_string()));
    assert!(inv.args.contains(&"draft".to_string()));
}

#[test]
fn buoc_lint_khong_co_output() {
    let (p, _d) = tmp_paths("lint");
    let a = step_args_for_test(&p, "demo-vox");
    let inv = invocation_for_test(&p, "lint", &a).unwrap();
    assert_eq!(inv.args[1], "lint");
    assert!(!inv.args.contains(&"--output".to_string()));
}

#[test]
fn buoc_qa_truyen_mp4_va_project() {
    let (p, d) = tmp_paths("qa");
    let a = step_args_for_test(&p, "demo-vox");
    let inv = invocation_for_test(&p, "qa", &a).unwrap();
    assert!(inv.args[0].ends_with("qa_video.py"));
    let mp4 = &inv.args[1];
    assert!(mp4.ends_with("demo-vox.mp4"));
    assert!(mp4.contains("output"));
    assert_eq!(inv.args[2], "--project");
    assert_eq!(PathBuf::from(&inv.args[3]), d.join("output/demo-vox"));
}

#[test]
fn buoc_package_truyen_out_root_va_kit() {
    let (p, d) = tmp_paths("package");
    let a = step_args_for_test(&p, "demo-vox");
    let inv = invocation_for_test(&p, "package", &a).unwrap();
    let out_root = inv.args.iter().position(|x| x == "--out-root").unwrap();
    assert_eq!(PathBuf::from(&inv.args[out_root + 1]), d.join("output"));
    let kit = inv.args.iter().position(|x| x == "--kit").unwrap();
    assert_eq!(PathBuf::from(&inv.args[kit + 1]), d.join("herk-edit-kit"));
}

#[test]
fn scaffold_truyen_dest_vao_output() {
    let (p, d) = tmp_paths("scaffold");
    let inv = new_project_invocation_for_test(&p, "explained-vox-cards", "demo-vox", None)
        .expect("phải dựng được lệnh new-project");
    let dest = format!("--dest={}", d.join("output").join("demo-vox").display());
    assert!(inv.args.contains(&dest), "args = {:?}", inv.args);
}

// ---------------------------------------------------------------------------
// Tiền điều kiện
// ---------------------------------------------------------------------------

#[test]
fn thieu_script_json_thi_bao_loi_ro_rang() {
    let (p, _d) = tmp_paths("pre-vo");
    let a = step_args_for_test(&p, "demo-vox");
    fs::create_dir_all(&a.project).unwrap();
    let err = precheck_for_test(&p, "voiceover", &a).unwrap_err();
    assert!(err.contains("script.json"), "thông báo: {err}");
}

#[test]
fn du_script_json_thi_qua_tien_kiem() {
    let (p, _d) = tmp_paths("pre-vo-ok");
    let a = step_args_for_test(&p, "demo-vox");
    fs::create_dir_all(&a.project).unwrap();
    fs::write(a.project.join("script.json"), b"{}").unwrap();
    assert!(precheck_for_test(&p, "voiceover", &a).is_ok());
}

#[test]
fn thieu_vo_wav_thi_khong_cho_tron_nhac() {
    let (p, _d) = tmp_paths("pre-mix");
    let a = step_args_for_test(&p, "demo-vox");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    let err = precheck_for_test(&p, "mix", &a).unwrap_err();
    assert!(err.contains("vo.wav"), "thông báo: {err}");

    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    assert!(precheck_for_test(&p, "mix", &a).is_ok());
}

#[test]
fn thieu_mp4_thi_khong_cho_qa() {
    let (p, d) = tmp_paths("pre-qa");
    let a = step_args_for_test(&p, "demo-vox");
    fs::create_dir_all(&a.project).unwrap();
    let err = precheck_for_test(&p, "qa", &a).unwrap_err();
    assert!(err.contains("mp4"), "thông báo: {err}");

    fs::create_dir_all(d.join("output/demo-vox")).unwrap();
    fs::write(d.join("output/demo-vox/demo-vox.mp4"), b"x").unwrap();
    assert!(precheck_for_test(&p, "qa", &a).is_ok());
}

#[test]
fn thieu_thu_muc_du_an_thi_bao_loi() {
    let (p, _d) = tmp_paths("pre-missing");
    let mut a = step_args_for_test(&p, "khong-ton-tai");
    a.script_json = None;
    let err = precheck_for_test(&p, "assets", &a).unwrap_err();
    assert!(err.contains("Chưa có thư mục dự án"), "thông báo: {err}");
}

// ---------------------------------------------------------------------------
// Họ stickman — engine riêng thay cụm cards/lint/render
// ---------------------------------------------------------------------------

/// Tạo stub engine của preset trong repo fixture (invocation kiểm tra file có thật).
fn stub_engine(p: &PathsForTest, preset: &str, file: &str) {
    let engine = p
        .repo
        .join("skills-v2")
        .join(preset)
        .join("scripts")
        .join(file);
    fs::create_dir_all(engine.parent().unwrap()).unwrap();
    fs::write(&engine, b"# stub").unwrap();
}

#[test]
fn du_an_stickman_split_dung_buoc_engine_va_split_engine() {
    let (p, d) = tmp_paths("stk-split");
    let a = step_args_for_test(&p, "demo-split");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"slug":"demo-split","shots":[{"location":"A","speaker":"a","text":"Xin chào","duration":2.8}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "stickman-split-comedy", "split_engine.py");

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec!["voiceover", "mix", "assets", "engine", "package", "qa"]
    );

    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(
        inv.program.ends_with("python.exe"),
        "engine phải dùng python của venv (Pillow/numpy), nhận {}",
        inv.program
    );
    assert!(inv.args[0].ends_with("split_engine.py"));
    assert_eq!(inv.args[1], "full");
    let out = inv.args.iter().position(|x| x == "--out").unwrap();
    assert_eq!(
        PathBuf::from(&inv.args[out + 1]),
        d.join("output/demo-split/demo-split.mp4")
    );
    let voice = inv.args.iter().position(|x| x == "--voice").unwrap();
    assert_eq!(
        PathBuf::from(&inv.args[voice + 1]),
        a.project.join("assets").join("vo.wav")
    );
}

#[test]
fn du_an_stickman_stage_pan_dung_stagepan_engine() {
    let (p, _d) = tmp_paths("stk-stage");
    let a = step_args_for_test(&p, "demo-stage");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"slug":"demo-stage","beats":[{"focus":"left","speaker":"left","left_emotion":"smug","text":"Chào anh","duration":2.8}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "stickman-stage-pan", "stagepan_engine.py");

    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("stagepan_engine.py"));
}

#[test]
fn du_an_finpath_dung_finpath_engine_va_3_buoc() {
    let (p, d) = tmp_paths("finpath");
    let a = step_args_for_test(&p, "demo-finpath");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    record_project_preset_for_test(&a.project, "finpath-editorial-9x16");
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"slug":"demo-finpath","style":"finpath-classic","palette":"finpath-lime","scenes":[{"id":"s01","type":"title_card_slam","stage":"dark","voice_text":"Xin chào"}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "finpath-editorial-9x16", "finpath_engine.py");

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(ids, vec!["voiceover", "engine", "qa"]);

    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.program.ends_with("python.exe"));
    assert!(inv.args[0].ends_with("finpath_engine.py"));
    assert_eq!(PathBuf::from(&inv.args[1]), a.project);
    assert_eq!(inv.args[2], "render");
    assert!(inv.args.contains(&"--fetch".to_string()));
    let out = inv.args.iter().position(|x| x == "--out").unwrap();
    assert_eq!(
        PathBuf::from(&inv.args[out + 1]),
        d.join("output/demo-finpath/demo-finpath.mp4")
    );
    let voice = inv.args.iter().position(|x| x == "--voice").unwrap();
    assert_eq!(
        PathBuf::from(&inv.args[voice + 1]),
        a.project.join("assets").join("vo.wav")
    );
}

#[test]
fn du_an_georoute_dung_georoute_engine() {
    let (p, _d) = tmp_paths("georoute-eng");
    let a = step_args_for_test(&p, "demo-georoute");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    record_project_preset_for_test(&a.project, "illustrated-geo-route");
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"slug":"demo-georoute","route_hubs":[],"beats":[{"focus":"overview","text":"Chào"}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "illustrated-geo-route", "georoute_engine.py");

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec!["voiceover", "mix", "assets", "engine", "package", "qa"]
    );
    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("georoute_engine.py"));
}

#[test]
fn du_an_html_compiler_dung_bridge_va_engine_truoc_assets() {
    let (p, _d) = tmp_paths("html-comp");
    let a = step_args_for_test(&p, "demo-geostory");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    record_project_preset_for_test(&a.project, "pro-geostory-9x16");
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"title":"Test","beats":[{"type":"sat_ring","caption":"Hi"}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    fs::write(
        p.repo
            .join("skills-v2")
            .join("_shared")
            .join("scripts")
            .join("html_compiler_bridge.py"),
        "# stub\n",
    )
    .unwrap();

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec![
            "voiceover",
            "mix",
            "engine",
            "assets",
            "lint",
            "render",
            "package",
            "qa"
        ]
    );
    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("html_compiler_bridge.py"));
    assert_eq!(inv.args[1], "pro-geostory-9x16");
}

#[test]
fn du_an_geo_route_khong_bi_nhan_nham_sang_stage_pan() {
    // Beat của illustrated-geo-route cũng có `focus` nhưng không có
    // speaker/cảm xúc — phải ở họ cards, không được chạy stagepan_engine.
    let (p, _d) = tmp_paths("geo-route");
    let a = step_args_for_test(&p, "demo-geo");
    fs::create_dir_all(&a.project).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"slug":"demo-geo","beats":[{"duration":3.0,"focus":"hub-a","route_progress":0.5,"show_title":true,"stickers":[],"text":"Đi thôi","zoom":1.2}]}"#,
    )
    .unwrap();
    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec![
            "voiceover", "mix", "assets", "cards", "lint", "render", "package", "qa"
        ]
    );
}

#[test]
fn du_an_stickman_split_style_preset_nhung_beats_card_van_vao_engine() {
    // Ca thật 2-ba-noi-tro-ke-chuyen-con-di-hoc: runner ghi style =
    // stickman-split-comedy nhưng beats lại là card vox (theme cyber_violet).
    // Định tuyến phải theo preset -> nhánh engine, không rơi vào họ cards.
    let (p, _d) = tmp_paths("stk-style-split");
    let a = step_args_for_test(&p, "demo-stk-style");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"style":"stickman-split-comedy","theme":"cyber_violet","lang":"vi","beats":[{"card":"vox-explainer.t1.section.fullbleed","from":1,"to":2,"slots":{},"images":{},"config":{}}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "stickman-split-comedy", "split_engine.py");

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec!["voiceover", "mix", "assets", "engine", "package", "qa"]
    );
    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("split_engine.py"));
}

#[test]
fn du_an_stickman_stage_pan_style_preset_van_vao_engine() {
    let (p, _d) = tmp_paths("stk-style-pan");
    let a = step_args_for_test(&p, "demo-stk-pan");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"style":"stickman-stage-pan","theme":"cyber_violet","lang":"vi","beats":[{"card":"vox-explainer.t1.section.fullbleed","from":1,"to":1,"slots":{},"images":{},"config":{}}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "stickman-stage-pan", "stagepan_engine.py");

    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("stagepan_engine.py"));
}

#[test]
fn meta_preset_split_thang_storyboard_beats_thieu_style() {
    // Dự án tạo trước khi storyboard mang style: chỉ còn meta ghi preset
    // stickman-split-comedy, storyboard beats không style vẫn phải đi
    // đường engine — không rơi vào họ cards như ca lỗi 19:59.
    let (p, _d) = tmp_paths("meta-split");
    let a = step_args_for_test(&p, "demo-meta-split");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"theme":"cyber_violet","beats":[{"card":"vox-explainer.t1.section.fullbleed","from":1,"to":2}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "stickman-split-comedy", "split_engine.py");
    assert!(record_project_preset_for_test(&a.project, "stickman-split-comedy"));

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec!["voiceover", "mix", "assets", "engine", "package", "qa"]
    );
    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("split_engine.py"));
}

#[test]
fn meta_preset_stagepan_thang_ca_schema_shots() {
    // Meta là nguồn chính: preset stage-pan thắng storyboard shots[]
    // (schema của split) — engine phải là stagepan_engine.
    let (p, _d) = tmp_paths("meta-pan");
    let a = step_args_for_test(&p, "demo-meta-pan");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"shots":[{"location":"A","speaker":"a","text":"Xin chào","duration":2.8}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "stickman-stage-pan", "stagepan_engine.py");
    assert!(record_project_preset_for_test(&a.project, "stickman-stage-pan"));

    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("stagepan_engine.py"));
}

#[test]
fn meta_preset_vox_thang_ca_schema_shots() {
    // Preset thường ghi trong meta: storyboard shots[] lạc vào dự án vox
    // vẫn đi đường cards/lint/render như cũ.
    let (p, _d) = tmp_paths("meta-vox");
    let a = step_args_for_test(&p, "demo-meta-vox");
    fs::create_dir_all(&a.project).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"shots":[{"location":"A","speaker":"a","text":"Xin chào","duration":2.8}]}"#,
    )
    .unwrap();
    assert!(record_project_preset_for_test(&a.project, "explained-vox-cards"));

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec![
            "voiceover", "mix", "assets", "cards", "lint", "render", "package", "qa"
        ]
    );
}

#[test]
fn ghi_preset_vao_meta_giu_nguyen_cac_truong_khac() {
    let (_p, _d) = tmp_paths("meta-keep");
    let a = step_args_for_test(&_p, "demo-meta-keep");
    fs::create_dir_all(&a.project).unwrap();
    fs::write(
        a.project.join("meta.json"),
        r#"{"id":"starter","name":"Your next great edit","width":1920,"height":1080,"fps":30}"#,
    )
    .unwrap();
    assert_eq!(project_preset_for_test(&a.project), None);
    assert!(record_project_preset_for_test(&a.project, "stickman-split-comedy"));
    assert_eq!(
        project_preset_for_test(&a.project).as_deref(),
        Some("stickman-split-comedy")
    );
    let meta: serde_json::Value =
        serde_json::from_str(&fs::read_to_string(a.project.join("meta.json")).unwrap()).unwrap();
    assert_eq!(meta["id"], "starter");
    assert_eq!(meta["width"], 1920);
}

// ---------------------------------------------------------------------------
// Họ blueprint — engine riêng qua cầu nối app_bridge.py
// ---------------------------------------------------------------------------

#[test]
fn du_an_blueprint_meta_preset_dung_buoc_engine_va_bridge() {
    // Ca thật ten-lua-spacex-kich-thuoc: meta ghi preset aigeek-blueprint,
    // storyboard beats là card blueprint-* -> phải vào nhánh engine qua
    // app_bridge.py, không rơi vào họ cards (cards.py không có style này).
    let (p, d) = tmp_paths("bp-meta");
    let a = step_args_for_test(&p, "demo-blueprint");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"style":"aigeek-blueprint","theme":"cyanotype","lang":"vi","beats":[{"card":"blueprint-title","from":1,"to":1,"slots":{},"images":{},"config":{"intent":"title"}}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "aigeek-blueprint", "app_bridge.py");
    assert!(record_project_preset_for_test(&a.project, "aigeek-blueprint"));

    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec!["voiceover", "mix", "assets", "engine", "package", "qa"]
    );

    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("app_bridge.py"));
    assert_eq!(inv.args[1], "full");
    let out = inv.args.iter().position(|x| x == "--out").unwrap();
    assert_eq!(
        PathBuf::from(&inv.args[out + 1]),
        d.join("output/demo-blueprint/demo-blueprint.mp4")
    );
    let voice = inv.args.iter().position(|x| x == "--voice").unwrap();
    assert_eq!(
        PathBuf::from(&inv.args[voice + 1]),
        a.project.join("assets").join("vo.wav")
    );
}

#[test]
fn du_an_blueprint_style_preset_khong_meta_van_vao_engine() {
    // Dự án chưa có meta: style = aigeek-blueprint trong storyboard cũng
    // đủ để định tuyến sang engine blueprint.
    let (p, _d) = tmp_paths("bp-style");
    let a = step_args_for_test(&p, "demo-bp-style");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"style":"aigeek-blueprint","theme":"cyanotype","beats":[{"card":"blueprint-stat","from":1,"to":1,"slots":{},"images":{},"config":{"intent":"stat"}}]}"#,
    )
    .unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    stub_engine(&p, "aigeek-blueprint", "app_bridge.py");

    let inv = invocation_for_test(&p, "engine", &a).unwrap();
    assert!(inv.args[0].ends_with("app_bridge.py"));
}

#[test]
fn du_an_vox_giu_nguyen_cum_cards_lint_render() {
    let (p, _d) = tmp_paths("stk-vox");
    let a = step_args_for_test(&p, "demo-vox");
    fs::create_dir_all(&a.project).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        br#"{"style":"explained-vox-cards","beats":[{"card":"vox-explainer.t1.title","from":1,"to":1}]}"#,
    )
    .unwrap();
    let ids: Vec<String> = steps_for_project_for_test(&a.project)
        .into_iter()
        .map(|(id, _)| id)
        .collect();
    assert_eq!(
        ids,
        vec![
            "voiceover", "mix", "assets", "cards", "lint", "render", "package", "qa"
        ]
    );
}

#[test]
fn buoc_engine_tren_du_an_vox_thi_bao_loi() {
    let (p, _d) = tmp_paths("stk-engine-vox");
    let a = step_args_for_test(&p, "demo-vox");
    fs::create_dir_all(&a.project).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        br#"{"style":"explained-vox-cards","beats":[{"card":"vox-explainer.t1.title","from":1,"to":1}]}"#,
    )
    .unwrap();
    let err = invocation_for_test(&p, "engine", &a).unwrap_err();
    assert!(err.contains("engine riêng"), "thông báo: {err}");
}

#[test]
fn buoc_engine_thieu_vo_wav_thi_bao_loi() {
    let (p, _d) = tmp_paths("stk-engine-pre");
    let a = step_args_for_test(&p, "demo-split");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(
        a.project.join("storyboard.json"),
        r#"{"slug":"demo-split","shots":[{"location":"A","speaker":"a","text":"Xin chào","duration":2.8}]}"#,
    )
    .unwrap();
    let err = precheck_for_test(&p, "engine", &a).unwrap_err();
    assert!(err.contains("vo.wav"), "thông báo: {err}");

    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();
    assert!(precheck_for_test(&p, "engine", &a).is_ok());
}

#[test]
fn thieu_venv_thi_voiceover_bao_loi_con_mix_thi_khong() {
    let (p, d) = tmp_paths("pre-venv");
    // Xoá venv giả.
    fs::remove_dir_all(d.join("VieNeu-TTS")).unwrap();
    let a = step_args_for_test(&p, "demo-vox");
    fs::create_dir_all(a.project.join("assets")).unwrap();
    fs::write(a.project.join("script.json"), b"{}").unwrap();
    fs::write(a.project.join("assets").join("vo.wav"), b"RIFF").unwrap();

    let err = invocation_for_test(&p, "voiceover", &a).unwrap_err();
    assert!(err.contains("VieNeu-TTS"), "thông báo: {err}");

    // mix chỉ cần python trong PATH.
    let inv = invocation_for_test(&p, "mix", &a).unwrap();
    assert_eq!(inv.program, "python");
}
