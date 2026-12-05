import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
ENG = os.path.join(SKILL, "engine")
REPO = os.path.abspath(os.path.join(SKILL, "..", ".."))

sys.path.insert(0, ENG)
import bds_build as B  # noqa: E402
import bds_input as I  # noqa: E402
import bds_page as P  # noqa: E402
import bds_styles as ST  # noqa: E402


def _make_media(proj):
    os.makedirs(os.path.join(proj, "assets", "video"), exist_ok=True)
    os.makedirs(os.path.join(proj, "assets", "img"), exist_ok=True)
    v1 = os.path.join(proj, "assets", "video", "mat-tien.mp4")
    v2 = os.path.join(proj, "assets", "video", "phong-khach.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=#223344:s=540x960:d=5",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", v1],
        check=True,
    )
    shutil.copy(v1, v2)
    for nm, col in [
        ("phong-ngu.jpg", "#554433"),
        ("san-thuong.jpg", "#335544"),
        ("duong-truoc-nha.jpg", "#444455"),
        ("anh-1.jpg", "#224433"),
        ("anh-2.jpg", "#334422"),
    ]:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={col}:s=540x960:d=1",
             "-frames:v", "1", os.path.join(proj, "assets", "img", nm)],
            check=True,
        )


class TestBdsReviewSalesV2(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bds_v2_test_")
        self._orig_hp = ST._history_path
        ST._history_path = lambda: os.path.join(self.tmp, "style_history.json")

    def tearDown(self):
        ST._history_path = self._orig_hp
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_styles_cli(self):
        r = subprocess.run(
            [sys.executable, os.path.join(ENG, "build_bds.py"), "styles"],
            capture_output=True, text=True, check=True,
        )
        for st in ST.STYLES:
            self.assertIn(st, r.stdout)

    def test_strict_minimal_house_zero_fabrication(self):
        proj = os.path.join(self.tmp, "projects", "nha-toi-gian")
        os.makedirs(proj, exist_ok=True)
        open(os.path.join(proj, "INPUT.md"), "w", encoding="utf-8").write(
            "# INPUT\n| Mục | Nội dung |\n|---|---|\n"
            "| Loại hình | Nhà phố |\n"
            "| Tên dự án | Nhà phố 1 trệt 2 lầu Quận 7 |\n"
            "| Giá bán | 6,5 tỷ đồng |\n"
            "| Vị trí | 10.735, 106.721 |\n"
            "| Diện tích đất | 60 m² |\n"
            "| Kết cấu | 1 trệt 2 lầu |\n"
        )
        sb, _ = I.build_storyboard(os.path.join(proj, "INPUT.md"), proj)
        self.assertEqual(sb["property_type"], "nha-pho")
        self.assertEqual(sb["plan"], {})
        self.assertEqual(sb["site_label"], "VỊ TRÍ CĂN NHÀ")
        self.assertNotIn("loi-ich", [s["id"] for s in sb["scenes"]])
        blob = json.dumps(sb, ensure_ascii=False).lower()
        for bad in (
            "20 lô", "quỹ đất", "cực đẹp", "nhà trọ", "tăng giá",
            "giữ lô đẹp nhất", "xây nhà ở", "nghỉ dưỡng", "thoáng mát",
            "giá tốt ngay thời điểm này",
        ):
            self.assertNotIn(bad, blob)
        geo_stub = {"site": [10.735, 106.721], "places": {}, "shapes": {}, "layers": [], "thumbs": {}}
        P.build_page(proj, sb, geo_stub, REPO)
        html_out = open(os.path.join(proj, "index.html"), encoding="utf-8").read()
        self.assertNotIn("20 LÔ", html_out.upper())
        self.assertNotIn("XÂY NHÀ Ở", html_out.upper())

    def test_empty_template_leaks_no_sample_data(self):
        proj = os.path.join(self.tmp, "projects", "empty-tpl")
        os.makedirs(proj, exist_ok=True)
        sb, warns = I.build_storyboard(os.path.join(SKILL, "template", "INPUT.md"), proj)
        blob = json.dumps(sb, ensure_ascii=False)
        for leaked in ("Bình Lợi", "Tân Triều", "Xóm Rạch", "Thạnh Phú", "11.0482", "22 lô"):
            self.assertNotIn(leaked, blob)
        self.assertTrue(any("Vị trí" in w for w in warns))

    def test_single_parcel_outline(self):
        proj = os.path.join(self.tmp, "projects", "dat-le-1")
        os.makedirs(proj, exist_ok=True)
        open(os.path.join(proj, "INPUT.md"), "w", encoding="utf-8").write(
            "# INPUT\n| Mục | Nội dung |\n|---|---|\n"
            "| Loại hình | dat-le |\n"
            "| Tên dự án | Lô đất thổ cư 100 m² |\n"
            "| Giá bán | 2,1 tỷ đồng |\n"
            "| Vị trí | 10.90, 106.75 |\n"
            "| Mặt tiền (m) | 5 |\n"
            "| Chiều sâu (m) | 20 |\n"
            "| Diện tích đất | 100 m² |\n"
        )
        sb, _ = I.build_storyboard(os.path.join(proj, "INPUT.md"), proj)
        self.assertEqual(sb["property_type"], "dat-le")
        self.assertEqual(sb["plan"].get("lots"), 1)
        svg, tw, hh = B.plan_svg(sb["plan"], "t1")
        self.assertIn("5m", svg)
        self.assertIn("20m", svg)
        self.assertNotIn("#f7b4cb", svg)

    def test_subdivision_example_and_no_fake_circle_flag(self):
        proj = os.path.join(self.tmp, "projects", "quy-dat-ex")
        os.makedirs(proj, exist_ok=True)
        _make_media(proj)
        shutil.copy(os.path.join(SKILL, "template", "INPUT.example-quy-dat.md"), os.path.join(proj, "INPUT.md"))
        sb, _ = I.build_storyboard(os.path.join(proj, "INPUT.md"), proj)
        self.assertEqual(sb["property_type"], "quy-dat")
        self.assertEqual(sb["plan"].get("lots"), 22)
        self.assertFalse(any("radius_m" in json.dumps(s) for s in sb["scenes"]))

    def test_all_styles_hooks_cameras_flows_with_real_video(self):
        proj = os.path.join(self.tmp, "projects", "nha-pho-thao-dien")
        os.makedirs(proj, exist_ok=True)
        _make_media(proj)
        shutil.copy(os.path.join(SKILL, "template", "INPUT.example-nha-pho.md"), os.path.join(proj, "INPUT.md"))
        geo_house = {
            "site": [10.8042, 106.7336],
            "places": {"ga-metro-thao-dien": [10.802, 106.738], "vincom-mega-mall-thao-dien": [10.801, 106.741]},
            "shapes": {}, "layers": [], "thumbs": {},
        }
        combos = [
            ("luxury-noir", "media-hero", "smooth-drift", "property-tour"),
            ("editorial-ivory", "split-showcase", "angled-25d", "investor-brief"),
            ("modern-blueprint", "minimal-card", "angled-25d", "location-first"),
            ("warm-home", "media-hero", "smooth-drift", "property-tour"),
            ("street-reel", "media-hero", "dynamic-pan", "quick-highlight"),
            ("satellite-sales", "satellite-drop", "cinematic-zoom", "location-first"),
        ]
        for st, hk, cam, fl in combos:
            sb, _ = I.build_storyboard(
                os.path.join(proj, "INPUT.md"), proj,
                style_override=st, hook_override=hk, camera_override=cam, flow_override=fl,
            )
            self.assertEqual((sb["style"], sb["hook"], sb["camera"], sb["flow"]), (st, hk, cam, fl))
            json.dump(sb, open(os.path.join(proj, "storyboard.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            subprocess.run([sys.executable, os.path.join(ENG, "build_bds.py"), "check", proj], check=True, capture_output=True)
            P.build_page(proj, sb, geo_house, REPO)
            doc = open(os.path.join(proj, "index.html"), encoding="utf-8").read()
            self.assertIn(f'class="st-{st}"', doc)
            vids = re.findall(r"<video[^>]+>", doc)
            self.assertGreaterEqual(len(vids), 1)
            vtracks = [int(re.search(r'data-track-index="(\d+)"', v).group(1)) for v in vids]
            self.assertEqual(len(vtracks), len(set(vtracks)))
            for v in vids:
                self.assertIn("muted playsinline", v)
                self.assertIn("data-media-start=", v)
                vd = float(re.search(r'data-duration="([^"]+)"', v).group(1))
                self.assertTrue(0.2 <= vd <= 5.0)
            m_js = re.search(r"<script>\s*(\(function\(\)\{.*?\}\)\(\);)\s*</script>", doc, re.S)
            self.assertIsNotNone(m_js)
            js_file = os.path.join(self.tmp, f"check_{st}.js")
            open(js_file, "w", encoding="utf-8").write(m_js.group(1))
            subprocess.run(["node", "--check", js_file], check=True)

    def test_anti_repeat_rotation(self):
        rot_dir = os.path.join(self.tmp, "rot_projects")
        os.makedirs(rot_dir, exist_ok=True)
        picked = []
        for idx in range(1, 5):
            pr = os.path.join(rot_dir, f"nha-{idx}")
            os.makedirs(pr, exist_ok=True)
            _make_media(pr)
            open(os.path.join(pr, "INPUT.md"), "w", encoding="utf-8").write(
                f"# INPUT\n| Mục | Nội dung |\n|---|---|\n"
                f"| Loại hình | nha-pho |\n| Tên dự án | Nhà phố số {idx} |\n"
                f"| Giá bán | {5 + idx} tỷ đồng |\n| Vị trí | 10.80, 106.73 |\n"
                f"| Phong cách | auto |\n| Kiểu mở đầu | auto |\n| Camera | auto |\n\n"
                f"| File (ảnh/video) | Chữ chú thích | Khu vực / Cảnh | Từ giây | Câu đọc |\n"
                f"|---|---|---|---|---|\n"
                f"| assets/video/mat-tien.mp4 | Mặt tiền | mo-dau | 0 | |\n"
            )
            sb, _ = I.build_storyboard(os.path.join(pr, "INPUT.md"), pr)
            json.dump(sb, open(os.path.join(pr, "storyboard.json"), "w", encoding="utf-8"), ensure_ascii=False)
            ST.record_history(f"nha-{idx}", sb["style"], sb["hook"], sb["camera"], sb["flow"])
            picked.append((sb["style"], sb["hook"], sb["camera"]))
        for a, b in zip(picked, picked[1:]):
            self.assertNotEqual(a[0], b[0])
            self.assertNotEqual(a[1], b[1])
            self.assertNotEqual(a[2], b[2])
        self.assertEqual(len({x[0] for x in picked}), 4)

    def test_antigravity_runner_preserves_video(self):
        sys.path.insert(0, os.path.join(REPO, "skills-v2", "_shared", "scripts"))
        import antigravity_runner as AR

        src_proj = os.path.join(self.tmp, "src_vid")
        _make_media(src_proj)
        src_vid = os.path.join(src_proj, "assets", "video", "mat-tien.mp4")
        p_ar = os.path.join(self.tmp, "ar_proj")
        os.makedirs(p_ar, exist_ok=True)
        notes = []
        res = AR._create_bds({"preset_id": "bds-review-sales", "topic": f"Nhà phố Quận 2 {src_vid}"}, p_ar, "", notes)
        self.assertTrue(res["ok"])
        ar_input = open(os.path.join(p_ar, "INPUT.md"), encoding="utf-8").read()
        self.assertIn("assets/video/quay-thuc-te.mp4", ar_input)
        self.assertTrue(os.path.isfile(os.path.join(p_ar, "assets", "video", "quay-thuc-te.mp4")))


if __name__ == "__main__":
    unittest.main()
