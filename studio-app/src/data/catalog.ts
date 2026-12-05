export type Voice = {
  id: string;
  file: string;
  gender: "Nam" | "Nữ";
  region: "Bắc" | "Trung" | "Nam";
  style: string;
  star: boolean;
  num: number;
  cloned?: boolean;
};

export type ThemeOption = {
  id: string;
  name: string;
  bg: string;
  ink: string;
  accent: string;
  accentInk: string;
  red: string;
  note: string;
};

export type FixedColor = { hex: string; label: string };

export type Preset = {
  id: string;
  name: string;
  ratio: string;
  category: string[];
  badge: string;
  img: string;
  img2?: string;
  desc: string;
  bestFor: string;
  themes?: ThemeOption[];
  fixedColors?: FixedColor[];
};

/** 20 preset theo showreel_presets.html bản GitHub mới nhất (commit 95931bf) — đúng tập preset được dùng; dữ liệu đồng bộ từ payload v9 trong gói showreel-github-20261204. */
export const PRESETS: Preset[] = [
  {
    id: "explained-vox-cards",
    name: "Vox Cards (Chống lặp)",
    ratio: "16:9",
    category: ["16:9", "themed"],
    badge: "KHUYÊN DÙNG · 114 CARD",
    img: "/showreel-images/explained-vox-cards-1.jpg",
    img2: "/showreel-images/explained-vox-cards-2.jpg",
    desc: "Phong cách cắt dán báo chí kiểu Vox: giấy báo, ảnh đen trắng, chữ Fraunces + Archivo, đa ảnh Polaroid theo nhịp câu, bản đồ tuyến thật, biểu đồ chứng khoán, đối đầu chéo VS và bộ chống lặp giữa 100 video.",
    bestFor: "Giải thích chung · Sự kiện · Điều tra · Kinh tế · Công nghệ",
    themes: [
      { id: "vox-yellow", name: "Vox Cổ Điển", bg: "#f2ece0", ink: "#17130e", accent: "#f4c430", accentInk: "#17130e", red: "#d93829", note: "Giấy báo ấm + vàng nghệ Vox" },
      { id: "vox-crimson", name: "Báo Chí Điều Tra", bg: "#ebe2ce", ink: "#181310", accent: "#e04836", accentInk: "#faf6ec", red: "#b91c1c", note: "Giấy kraft + đỏ báo chí (bê bối, hồ sơ)" },
      { id: "vox-blue", name: "Xanh AIS (Gốc)", bg: "#efe9dc", ink: "#17130e", accent: "#37BDF8", accentInk: "#17130e", red: "#e23b2e", note: "Giấy báo kem + xanh dương nhấn" },
      { id: "vox-emerald", name: "Tài Chính Ngọc", bg: "#eaece7", ink: "#111714", accent: "#10b981", accentInk: "#0f1714", red: "#dc2626", note: "Giấy sáng + xanh ngọc kinh tế" },
      { id: "vox-cobalt", name: "Địa Chính Trị", bg: "#eceff3", ink: "#11141c", accent: "#3b82f6", accentInk: "#ffffff", red: "#e11d48", note: "Giấy lạnh + xanh cobalt công nghệ" },
      { id: "vox-noir", name: "Phòng Tin Tối", bg: "#161513", ink: "#f3ede0", accent: "#f5c518", accentInk: "#161513", red: "#ef4444", note: "Nền than + chữ kem + vàng điện" },
    ],
  },
  {
    id: "explained-history-chronicle",
    name: "History Chronicle (22 Layout)",
    ratio: "16:9",
    category: ["16:9", "themed"],
    badge: "22 LAYOUT · HỖ TRỢ B-ROLL",
    img: "/showreel-images/explained-history-chronicle-1.jpg",
    img2: "/showreel-images/explained-history-chronicle-2.jpg",
    desc: "Biên niên sử trên giấy (kiểu Chiến tranh Triều Tiên): 22 layout đa dạng (Filmstrip, Đa ảnh Polaroid nối mũi tên, Video B-roll, Bản đồ Natural Earth, Biểu đồ đường/cột, Đối đầu chéo), chữ Barlow Condensed + IBM Plex Mono.",
    bestFor: "Lịch sử dài · Chiến tranh · Địa chính trị · Kinh tế vĩ mô",
    themes: [
      { id: "paper", name: "Paper (Mặc định)", bg: "#E1E1DB", ink: "#0F0F0F", accent: "#F3C31B", accentInk: "#0F0F0F", red: "#D53F27", note: "Giấy xám đa giác + vàng nhấn" },
      { id: "sepia-archive", name: "Sepia Archive", bg: "#D9C9A8", ink: "#1B1610", accent: "#E3A83B", accentInk: "#1B1610", red: "#B83B2A", note: "Tư liệu ố vàng hoài cổ" },
      { id: "ocean-chart", name: "Ocean Chart", bg: "#D3DCE1", ink: "#0F171E", accent: "#63C7E6", accentInk: "#0F171E", red: "#D53F27", note: "Hải đồ xanh lạnh địa chính trị" },
      { id: "slate-grid", name: "Slate Grid", bg: "#141920", ink: "#F2F5F8", accent: "#FF6B35", accentInk: "#111418", red: "#E84A3C", note: "Nền tối lưới kỹ thuật + cam tín hiệu" },
      { id: "sage-graph", name: "Sage Graph", bg: "#D8E0D6", ink: "#161C16", accent: "#E05A3A", accentInk: "#FFFFFF", red: "#C9382B", note: "Xanh rêu kẻ ô ly + đỏ đất nung" },
      { id: "crimson-press", name: "Crimson Press", bg: "#E8DFCE", ink: "#14110E", accent: "#D93829", accentInk: "#FAF6EC", red: "#B91C1C", note: "Giấy kraft + đỏ báo chí điều tra" },
      { id: "midnight-atlas", name: "Midnight Atlas", bg: "#0F1722", ink: "#F1F5F9", accent: "#F5C518", accentInk: "#0F1722", red: "#EF4444", note: "Bản đồ đêm xanh than + vàng điện" },
    ],
  },
  {
    id: "explained-history-dossier",
    name: "History Dossier (v3 — 28 Layout)",
    ratio: "16:9",
    category: ["16:9", "themed"],
    badge: "V3 · 5.760 TỔ HỢP VỎ",
    img: "/showreel-images/explained-history-dossier-1.jpg",
    img2: "/showreel-images/explained-history-dossier-2.jpg",
    desc: "Hồ sơ tư liệu mật v3 chống lặp 100+ video: 28 layout beat theo intent, 12 bảng màu (7 nền tối quân sự/tình báo + 5 nền giấy sáng tạp chí/kỹ thuật), 6 chrome, 5 texture, hỗ trợ plan & remix tự động.",
    bestFor: "Hồ sơ mật · Chiến dịch quân sự · Chính sách · Phân tích chuyên sâu",
    themes: [
      { id: "olive-archive", name: "Olive Archive", bg: "#121411", ink: "#F2E6D2", accent: "#E1BA74", accentInk: "#121411", red: "#B4322C", note: "Rêu quân sự + vàng cát + đỏ hồ sơ" },
      { id: "slate-intel", name: "Slate Intel", bg: "#0E1319", ink: "#EDF2F7", accent: "#64B5F6", accentInk: "#0E1319", red: "#D63B3B", note: "Tình báo công nghệ xanh đậm" },
      { id: "charcoal-bureau", name: "Charcoal Bureau", bg: "#141416", ink: "#F2EEE4", accent: "#E5A94C", accentInk: "#141416", red: "#D9532F", note: "Than chì điều tra chính sách" },
      { id: "sepia-ledger", name: "Sepia Ledger", bg: "#181410", ink: "#F3E7D1", accent: "#D9AD66", accentInk: "#181410", red: "#A83228", note: "Lưu trữ cổ điển nâu trầm" },
      { id: "navy-maritime", name: "Navy Maritime", bg: "#0C1520", ink: "#F1ECE0", accent: "#E3B659", accentInk: "#0C1520", red: "#C93838", note: "Hàng hải thương mại toàn cầu" },
      { id: "obsidian-red", name: "Obsidian Red", bg: "#101012", ink: "#F0F0EC", accent: "#D4B475", accentInk: "#101012", red: "#C92A2A", note: "Hồ sơ tối mật an ninh" },
      { id: "forest-vault", name: "Forest Vault", bg: "#0D1614", ink: "#EEF3EF", accent: "#72C7A8", accentInk: "#0D1614", red: "#C84B31", note: "Xanh rừng sâu + ngọc bích" },
      { id: "blueprint-paper", name: "Blueprint Paper", bg: "#EBF0F5", ink: "#102030", accent: "#1D5FD6", accentInk: "#FFFFFF", red: "#C82829", note: "Giấy kỹ thuật trắng lạnh + cobalt" },
      { id: "ivory-editorial", name: "Ivory Editorial", bg: "#F4F1EA", ink: "#141414", accent: "#0F766E", accentInk: "#FFFFFF", red: "#C2410C", note: "Trắng ngà tạp chí + ngọc đậm" },
      { id: "newsprint-press", name: "Newsprint Press", bg: "#E7E5DF", ink: "#151515", accent: "#A67308", accentInk: "#FFFFFF", red: "#C62828", note: "Giấy báo xám sáng + vàng mực" },
      { id: "parchment-ink", name: "Parchment Ink", bg: "#EFE8D8", ink: "#181612", accent: "#9A5B13", accentInk: "#FFFFFF", red: "#B82924", note: "Giấy hồ sơ kem sáng + mộc đỏ" },
      { id: "warm-manila", name: "Warm Manila", bg: "#EDE0C8", ink: "#1F1811", accent: "#8A5312", accentInk: "#FFFFFF", red: "#B53422", note: "Bìa manila vàng nhạt + đỏ gạch" },
    ],
  },
  {
    id: "explained-cartoon-story-hyd",
    name: "Stickman Cartoon Story (2D Character di chuyển)",
    ratio: "16:9",
    category: ["16:9", "themed", "special"],
    badge: "80 BỐI CẢNH · ĐA GIỌNG",
    img: "/showreel-images/explained-cartoon-story-hyd-1.jpg",
    img2: "/showreel-images/explained-cartoon-story-hyd-2.jpg",
    desc: "Hoạt hình kể chuyện 2D Caricature chống lặp 100% (80 bối cảnh + 30 props mix tự do + 6 thời tiết + 8 hành động đi/chạy/quay đầu + kho nhân vật nổi tiếng + cameo đa giọng). Chạy 1 lệnh run_hyd.py xuất vào thư mục riêng.",
    bestFor: "Kinh tế · Chính trị · Công nghệ · Case study đối thoại kịch tính",
    themes: [
      { id: "geopolitics-slate", name: "Geopolitics Slate", bg: "#0F172A", ink: "#F8FAFC", accent: "#F59E0B", accentInk: "#111111", red: "#38BDF8", note: "Xanh đá phiến + vàng cát (Địa chính trị / Công nghiệp)" },
      { id: "midnight-thriller", name: "Midnight Thriller", bg: "#070B18", ink: "#F8FAFC", accent: "#FF4D36", accentInk: "#FFFFFF", red: "#FACC15", note: "Xanh đêm + cam đỏ (Gián điệp / Bí ẩn)" },
      { id: "wallstreet-neon", name: "Wall Street Neon", bg: "#060911", ink: "#F8FAFC", accent: "#22C55E", accentInk: "#111111", red: "#EF4444", note: "Đen tuyền + neon xanh/đỏ (Tài chính / Crypto)" },
      { id: "editorial-warm", name: "Editorial Warm", bg: "#EFE9DC", ink: "#141414", accent: "#DC2626", accentInk: "#FFFFFF", red: "#CA8A04", note: "Giấy báo ấm + đỏ/vàng (Kinh doanh / Lịch sử)" },
      { id: "daylight-satire", name: "Daylight Satire", bg: "#E2E8F0", ink: "#0F172A", accent: "#0F766E", accentInk: "#FFFFFF", red: "#F97316", note: "Nền sáng tươi + xanh ngọc (Châm biếm công sở / AI)" },
    ],
  },
  {
    id: "aigeek-documentary",
    name: "AI Geek Documentary (Bảng Chứng Cứ)",
    ratio: "16:9",
    category: ["16:9", "special"],
    badge: "MỚI · BẢNG CHỨNG CỨ",
    img: "/showreel-images/aigeek-documentary-2.jpg",
    img2: "/showreel-images/aigeek-documentary-3.jpg",
    desc: "Phim tài liệu bảng chứng cứ xanh teal kiểu AI Geek: camera lia liên tục trên bản đồ lịch sử, ảnh tư liệu ghim đinh nối dây đỏ, trang báo cổ, dấu mộc đỏ và cảnh phim câm 2D sepia xen kẽ.",
    bestFor: "Phim tài liệu lịch sử · Điều tra hồ sơ · Sự kiện UFO / Bí ẩn",
    fixedColors: [
      { hex: "#122428", label: "Bảng xanh teal" },
      { hex: "#D0312D", label: "Dây & Mộc đỏ" },
      { hex: "#EAE3D2", label: "Giấy báo cổ" },
    ],
  },
  {
    id: "aigeek-blueprint",
    name: "AI Geek Blueprint (Bản Vẽ Kỹ Thuật)",
    ratio: "16:9 · 9:16",
    category: ["16:9", "9:16", "themed", "special"],
    badge: "MỚI · RADAR CRT + BLUEPRINT",
    img: "/showreel-images/aigeek-blueprint-1.jpg",
    img2: "/showreel-images/aigeek-blueprint-2.jpg",
    desc: "Biến thể bản vẽ kỹ thuật data-driven của AI Geek: tờ drafting lưới mm có tọa độ, icon nét vẽ plotter, chú thích đánh số, khung khóa mục tiêu và màn hình Radar CRT phosphor xanh ngay trên timeline.",
    bestFor: "Quân sự · Hàng không · Công nghệ · UFO / Radar phân tích kỹ thuật",
    themes: [
      { id: "cyanotype", name: "Cyanotype (Xanh Prussian)", bg: "#0D2442", ink: "#E6F1FF", accent: "#F59E0B", accentInk: "#0D2442", red: "#EF4444", note: "Bản vẽ xanh Prussian + cam an toàn" },
      { id: "graphite", name: "Graphite (Than Chì)", bg: "#16181D", ink: "#F1F5F9", accent: "#F97316", accentInk: "#16181D", red: "#EF4444", note: "Nền than chì kỹ thuật + cam tín hiệu" },
      { id: "diazo", name: "Diazo (Giấy Can Sáng)", bg: "#ECEAE2", ink: "#12263A", accent: "#1D4ED8", accentInk: "#FFFFFF", red: "#DC2626", note: "Giấy can sáng + mực xanh kỹ thuật + đỏ" },
    ],
  },
  {
    id: "explained-geo-map",
    name: "Geo Map (Bản đồ & Địa chính trị)",
    ratio: "9:16",
    category: ["9:16", "themed"],
    badge: "DỌC 9:16 · BẢN ĐỒ",
    img: "/showreel-images/explained-geo-map-1.jpg",
    desc: "Bản đồ vector Natural Earth kết hợp ảnh thực tế: tô vùng chiến lược, thẻ spotlight địa điểm, mũi tên tuyến hàng hải/giao thông phát sáng và phụ đề từ khóa nhấn màu.",
    bestFor: "Địa chính trị · Cảng biển · Hạ tầng đô thị · Tuyến hàng hải",
    themes: [
      { id: "tactical-radar", name: "Tactical Radar", bg: "#0A1914", ink: "#ECFDF5", accent: "#A3E635", accentInk: "#0A1914", red: "#FB923C", note: "Radar chiến thuật xanh đậm + lime + đỏ" },
      { id: "atlas-coastal", name: "Atlas Coastal (Gốc)", bg: "#6B9AA0", ink: "#1F2937", accent: "#FFD708", accentInk: "#1F2937", red: "#C61F2E", note: "Bản đồ phẳng ven biển + vàng tuyến" },
      { id: "night-satellite", name: "Night Satellite", bg: "#0B1320", ink: "#F8FAFC", accent: "#FACC15", accentInk: "#0B1320", red: "#EF4444", note: "Vệ tinh ban đêm + vàng sáng" },
      { id: "vintage-cartography", name: "Vintage Cartography", bg: "#D9CEB2", ink: "#292524", accent: "#B91C1C", accentInk: "#FFFFFF", red: "#991B1B", note: "Bản đồ cổ giấy kem + đỏ son" },
      { id: "crimson-geopolitics", name: "Crimson Geopolitics", bg: "#141418", ink: "#FFFFFF", accent: "#FBBF24", accentInk: "#141418", red: "#DC2626", note: "Địa chính trị nền tối + đỏ/vàng" },
      { id: "cobalt-ocean", name: "Cobalt Ocean", bg: "#0F2942", ink: "#FFFFFF", accent: "#F97316", accentInk: "#FFFFFF", red: "#DC2626", note: "Đại dương xanh cobalt + cam nhấn" },
    ],
  },
  {
    id: "explained-oversimplified-chibi",
    name: "Stickman OverSimplified Chibi (Hoạt hình hài hước)",
    ratio: "9:16 · 16:9",
    category: ["9:16", "16:9", "special"],
    badge: "MỚI · 18 NGÀNH NGHỀ CHIBI",
    img: "/showreel-images/explained-oversimplified-chibi-1.jpg",
    desc: "Hoạt hình giải thích hài hước kiểu OverSimplified: nhân vật chibi đầu tròn thân chuông, 18 ngành nghề hiện đại, 6 biểu cảm (có shock_jaw há hốc mồm), cameo đa giọng + bong bóng thoại.",
    bestFor: "Giải thích kiến thức vui · Văn hóa · Lịch sử hài hước · Shorts/TikTok",
    fixedColors: [
      { hex: "#2563EB", label: "Bản đồ xanh" },
      { hex: "#F59E0B", label: "Nhấn ấm" },
      { hex: "#1D1916", label: "Nét mực chibi" },
    ],
  },
  {
    id: "animated-story-ai",
    name: "Animated Story AI (Hoạt hình 3D AI)",
    ratio: "16:9",
    category: ["16:9", "special"],
    badge: "HOẠT HÌNH 3D · CLIP AI",
    img: "/showreel-images/animated-story-ai-1.jpg",
    img2: "/showreel-images/animated-story-ai-2.jpg",
    desc: "Sản xuất truyện hoạt hình nhân vật 3D dài bằng quy trình sổ nhân vật + ảnh khóa nhất quán → sinh clip video AI 2–5s → HyperFrames ghép clip + thuyết minh + nhạc.",
    bestFor: "Truyện kể dài · Phim hoạt hình 3D nhân vật AI",
    fixedColors: [
      { hex: "#1B2432", label: "Điện ảnh 3D" },
      { hex: "#F59E0B", label: "Ánh sáng ấm" },
      { hex: "#38BDF8", label: "Tương phản lạnh" },
    ],
  },
  {
    id: "finpath-editorial-9x16",
    name: "Finpath Editorial 9:16 (Kinh tế - Kinh doanh)",
    ratio: "9:16",
    category: ["9:16", "themed"],
    badge: "DỌC 9:16 · 14 CẢNH · 6 STYLE",
    img: "/showreel-images/finpath-editorial-9x16-1.jpg",
    img2: "/showreel-images/finpath-editorial-9x16-2.jpg",
    desc: "Động cơ Python thuần (Pillow + NumPy + FFmpeg) với 14 loại cảnh chuẩn Finpath, 6 style đồ họa × 14 bảng màu, 18 sticker viền trắng, motion blur thật, nhạc + SFX −14 LUFS có ngắt nhạc twist và cache từng cảnh siêu nhanh.",
    bestFor: "Tài chính · Kinh tế · Thị trường F&B · Phóng sự điều tra 9:16",
    themes: [
      { id: "finpath-lime", name: "Finpath Lime (Mặc định)", bg: "#101214", ink: "#F6F8F6", accent: "#CBF73E", accentInk: "#0E100E", red: "#E31E2E", note: "Chuẩn 4 video mẫu Finpath" },
      { id: "finpath-gold", name: "Sovereign Gold", bg: "#0E1013", ink: "#F8F8F4", accent: "#F8CA2A", accentInk: "#10100E", red: "#E52434", note: "Tài chính · Vàng · Ngân hàng" },
      { id: "finpath-crimson", name: "Investigative Alert", bg: "#121113", ink: "#F8F6F6", accent: "#CCF53C", accentInk: "#0E100E", red: "#EC1C2C", note: "Điều tra · Pháp lý · Nợ xấu" },
      { id: "finpath-cyan", name: "Tech & Macro", bg: "#0B1016", ink: "#F4F9FC", accent: "#48EBB8", accentInk: "#0C1012", red: "#EF3648", note: "Công nghệ · Chuỗi cung ứng · AI" },
      { id: "bloomberg-terminal", name: "Bloomberg Terminal", bg: "#070A0F", ink: "#F2F6FC", accent: "#FF8C1A", accentInk: "#0A0C10", red: "#FF3B4E", note: "Sàn chứng khoán · Dữ liệu vĩ mô" },
      { id: "cobalt-editorial", name: "Cobalt & Sun", bg: "#0B1528", ink: "#F6F8FC", accent: "#FFE24A", accentInk: "#0C1424", red: "#FF4C54", note: "Kinh tế quốc tế · Economist / WSJ" },
      { id: "noir-paper", name: "Noir Paper", bg: "#EFE9DD", ink: "#141618", accent: "#D92626", accentInk: "#FFFFFF", red: "#C61822", note: "Giấy báo sáng · Vox / NYT Editorial" },
      { id: "swiss-ivory", name: "Swiss Ivory", bg: "#F4F1EA", ink: "#111214", accent: "#E1251B", accentInk: "#FFFFFF", red: "#E1251B", note: "Tối giản Thuỵ Sĩ · Trắng ngà · Đỏ son" },
    ],
  },
  {
    id: "pro-editorial-9x16",
    name: "Pro Editorial 9:16 (Tài chính · Điều tra)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · 8 KHỐI",
    img: "/showreel-images/pro-editorial-9x16-1.jpg",
    desc: "Hợp nhất 4 skill dọc (FDI, Finance, Gym, Điều tra) vào một compiler build_editorial.py: báo highlight, cutout viền trắng, mộc đỏ, biểu đồ cột/đường, bảng giá và chuyển chất liệu nền dark/satellite/kraft/wood.",
    bestFor: "Tài chính · Kinh tế · Phóng sự điều tra · Case study 9:16",
    fixedColors: [
      { hex: "#0E1114", label: "Nền tối lưới" },
      { hex: "#CBF73E", label: "Lime nhấn" },
      { hex: "#E3202E", label: "Mộc đỏ" },
    ],
  },
  {
    id: "pro-geobrief-16x9",
    name: "Pro GeoBrief 16:9 (Phóng sự bản đồ)",
    ratio: "16:9",
    category: ["16:9"],
    badge: "NGANG 16:9 · VỆ TINH",
    img: "/showreel-images/pro-geobrief-16x9-1.jpg",
    img2: "/showreel-images/pro-geobrief-16x9-2.jpg",
    desc: "Bản đồ vệ tinh Esri/Sentinel-2 chạy liên tục toàn khung + camera pan/zoom mượt, tuyến vàng phát sáng, tuyến vòng nét đứt, hệ HUD thẻ kính tối (KPI, bar chart, chuỗi nút) và dải phụ đề đáy trái.",
    bestFor: "Phóng sự bản đồ · Địa chính trị · Chuỗi cung ứng · Hàng hải",
    fixedColors: [
      { hex: "#0B1320", label: "Vệ tinh tối" },
      { hex: "#FACC15", label: "Tuyến vàng" },
      { hex: "#E2E8F0", label: "HUD kính" },
    ],
  },
  {
    id: "pro-geostory-9x16",
    name: "Pro GeoStory 9:16 (Kể chuyện địa lý)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · ĐỊA LÝ",
    img: "/showreel-images/pro-geostory-9x16-1.jpg",
    desc: "Xen kẽ mượt vệ tinh thật Esri và bản đồ chính trị Natural Earth, vòng tròn vàng #FFD708, nhãn pill ✓/✕, ghim HQ và phụ đề viền đen nổi từ khóa vàng.",
    bestFor: "Kể chuyện địa lý · Lịch sử vùng đất · Hạ tầng & đô thị 9:16",
    fixedColors: [
      { hex: "#0B1320", label: "Vệ tinh Esri" },
      { hex: "#FFD708", label: "Vòng & Nhãn vàng" },
      { hex: "#10B981", label: "Nhãn pill" },
    ],
  },
  {
    id: "stickman-split-comedy",
    name: "Stickman Split Comedy (Hài đa phòng)",
    ratio: "9:16",
    category: ["9:16", "themed", "special"],
    badge: "DỌC 9:16 · 18 THEME",
    img: "/showreel-images/stickman-split-comedy-1.jpg",
    desc: "Hài đối thoại stickman 2D đầu tròn cắt cảnh giữa 12 bối cảnh phòng, 24 đồ vật, 18 theme màu × 6 kiểu tường × 4 ánh sáng, 8 transition, banner hook và phụ đề karaoke.",
    bestFor: "Hài đối thoại · Tình huống công sở / gia đình · Shorts/Reels",
    themes: [
      { id: "warm-peach", name: "Warm Peach", bg: "#EBD5C5", ink: "#1E1B18", accent: "#FACC15", accentInk: "#1E1B18", red: "#E11D48", note: "Tông đào ấm căn hộ" },
      { id: "office-mint", name: "Office Mint", bg: "#D7EAE3", ink: "#14211D", accent: "#F59E0B", accentInk: "#14211D", red: "#EF4444", note: "Xanh bạc hà văn phòng" },
      { id: "midnight-room", name: "Midnight Room", bg: "#141824", ink: "#F8FAFC", accent: "#38BDF8", accentInk: "#141824", red: "#F43F5E", note: "Phòng tối ban đêm" },
      { id: "cafe-cream", name: "Cafe Cream", bg: "#EFE5D5", ink: "#241C15", accent: "#D97706", accentInk: "#FFFFFF", red: "#DC2626", note: "Kem ấm quán cà phê" },
    ],
  },
  {
    id: "stickman-stage-pan",
    name: "Stickman Stage Pan (Sân khấu lia ngang)",
    ratio: "9:16",
    category: ["9:16", "themed", "special"],
    badge: "DỌC 9:16 · 18 THEME",
    img: "/showreel-images/stickman-stage-pan-1.jpg",
    desc: "Sân khấu toàn cảnh rộng 2700×2700 (32 địa điểm, 20 đồ bàn + 16 đồ cầm tay, 18 theme màu), hai nhân vật ngồi đối diện, camera whip-pan/glide qua lại và hành động đứng dậy bỏ đi chốt hài.",
    bestFor: "Hài đối thoại 2 người · Hẹn hò / Quán cà phê · Meme lia ngang",
    themes: [
      { id: "coffee-warm", name: "Coffee Warm", bg: "#E6D3BF", ink: "#1F1710", accent: "#F59E0B", accentInk: "#1F1710", red: "#DC2626", note: "Nâu kem quán cà phê" },
      { id: "neon-bistro", name: "Neon Bistro", bg: "#181424", ink: "#F8FAFC", accent: "#EC4899", accentInk: "#FFFFFF", red: "#FACC15", note: "Tối tím quán bar / hẹn hò" },
      { id: "park-daylight", name: "Park Daylight", bg: "#DCECE2", ink: "#132219", accent: "#10B981", accentInk: "#FFFFFF", red: "#EF4444", note: "Ngoài trời sáng tươi" },
    ],
  },
  {
    id: "illustrated-geo-route",
    name: "Illustrated Geo Route (Bản đồ minh họa)",
    ratio: "9:16",
    category: ["9:16", "themed", "special"],
    badge: "DỌC 9:16 · MASCOT",
    img: "/showreel-images/illustrated-geo-route-1.jpg",
    desc: "Bản đồ vẽ phẳng editorial 2200×2800 lia camera mượt liên tục, xe/tàu chạy dọc tuyến phát sáng, 20 icon sticker chibi viền trắng, 8 mascot góc màn hình, 18 theme màu và phụ đề karaoke.",
    bestFor: "Hành trình hàng hóa · Kinh tế địa phương · Kể chuyện bản đồ vui",
    themes: [
      { id: "terracotta-atlas", name: "Terracotta Atlas", bg: "#C85A3B", ink: "#FFFBF5", accent: "#FACC15", accentInk: "#1F1710", red: "#B91C1C", note: "Đất nung & biển xanh xám" },
      { id: "emerald-delta", name: "Emerald Delta", bg: "#1B4332", ink: "#ECFDF5", accent: "#FDE047", accentInk: "#1B4332", red: "#EF4444", note: "Xanh đồng bằng & tuyến vàng" },
      { id: "vintage-parchment", name: "Vintage Parchment", bg: "#E7DFCD", ink: "#241E18", accent: "#D97706", accentInk: "#FFFFFF", red: "#DC2626", note: "Giấy cổ & mực nâu" },
    ],
  },
  {
    id: "bds-review-sales",
    name: "BĐS Review Sales (Bản đồ nhà đất - Tiện ích)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · NHẬP BẢNG",
    img: "/showreel-images/bds-review-sales-1.jpg",
    desc: "Chỉ cần điền bảng INPUT.md (giá, vị trí, quỹ đất, tiện ích liền kề): run_bds.py tự tìm bản đồ OSM, zoom ảnh vệ tinh, vẽ sơ đồ phân lô hồng, ranh giới tím/xanh và thẻ CTA vàng-đỏ.",
    bestFor: "Review bất động sản · Quỹ đất · Phân lô · Video bán hàng 9:16",
    fixedColors: [
      { hex: "#14171C", label: "Thẻ lưới tối" },
      { hex: "#FACC15", label: "Viền & CTA vàng" },
      { hex: "#EC4899", label: "Phân lô hồng" },
    ],
  },
  {
    id: "promo-city-montage",
    name: "Promo City Montage (Quảng bá điểm đến)",
    ratio: "16:9",
    category: ["16:9"],
    badge: "NGANG 16:9 · MONTAGE",
    img: "/showreel-images/promo-city-montage-1.jpg",
    img2: "/showreel-images/promo-city-montage-2.jpg",
    desc: "Montage cảnh thật cắt nhanh 0,8–2,5s; chữ lớn trắng/vàng chanh #F5FF0F (5 kiểu chữ động), nhãn địa danh song ngữ và end-card logo nhiều màu.",
    bestFor: "Quảng bá thành phố · Du lịch · Thương hiệu · TVC 16:9",
    fixedColors: [
      { hex: "#0B0D12", label: "Nền tối" },
      { hex: "#F5FF0F", label: "Vàng chanh" },
      { hex: "#FFFFFF", label: "Chữ trắng" },
    ],
  },
  {
    id: "talking-head-edit",
    name: "Talking Head (Dựng người nói quay thật)",
    ratio: "9:16 · 16:9",
    category: ["9:16", "16:9", "special"],
    badge: "CHẾ ĐỘ C · QUAY THẬT",
    img: "/showreel-images/talking-head-edit-1.jpg",
    img2: "/showreel-images/talking-head-edit-2.jpg",
    desc: "Chép lời tiếng Việt offline trên máy (transcribe_vi.py), tự động bỏ khoảng lặng, cắt câu vấp (retake), thêm phụ đề động, split-screen, card số liệu aurora, cảnh chèn B-roll và SFX.",
    bestFor: "YouTuber · Chuyên gia nói trước ống kính · Podcast cắt ngắn",
    fixedColors: [
      { hex: "#0A0E14", label: "Nền Aurora tối" },
      { hex: "#38BDF8", label: "Card số liệu" },
      { hex: "#FFFFFF", label: "Phụ đề nổi" },
    ],
  },
  {
    id: "short-form-edit",
    name: "Short-form Edit (Reel kiểu herk)",
    ratio: "9:16",
    category: ["9:16", "special"],
    badge: "CHẾ ĐỘ C · KIỂU HERK",
    img: "/showreel-images/short-form-edit-1.jpg",
    desc: "Chép từ short-form-edit của herk-edit-kit: cắt cứng 1–2s, B-roll trên – người nói dưới, phụ đề 1–3 từ in hoa, punch-in; AI chỉ viết shots.json rồi plan_tool.py + build_reel.py dựng.",
    bestFor: "Reels / TikTok / Shorts người nói · Quảng cáo ngắn kiểu herk",
    fixedColors: [
      { hex: "#0D0F14", label: "Nền tối" },
      { hex: "#FACC15", label: "Từ khóa vàng" },
      { hex: "#FFFFFF", label: "Phụ đề in hoa" },
    ],
  },
];
/** Kho theme dùng chung: id theme -> ThemeOption đầy đủ, gom từ mọi preset local. */
const THEME_POOL = new Map<string, ThemeOption>();
for (const p of PRESETS) {
  for (const t of p.themes ?? []) {
    if (!THEME_POOL.has(t.id)) THEME_POOL.set(t.id, t);
  }
}

const FALLBACK_THEME: Omit<ThemeOption, "id" | "name"> = {
  bg: "#1c1f26",
  ink: "#f2f2f2",
  accent: "#cbf73e",
  accentInk: "#111418",
  red: "#e5484d",
  note: "",
};

function strField(v: unknown): string | undefined {
  return typeof v === "string" && v.trim() ? v : undefined;
}

/**
 * Chuẩn hoá 1 theme từ server về ThemeOption đầy đủ chữ + màu. Server gửi
 * theme dạng chuỗi (chỉ id, ví dụ "vox-blue") hoặc object thiếu trường;
 * phần thiếu bổ sung từ catalog local (theme của chính preset đó trước,
 * rồi kho theme dùng chung), cuối cùng lùi về name = id + màu mặc định —
 * chip theme không bao giờ rỗng chữ như bản cũ (cast thẳng chuỗi sang
 * ThemeOption khiến name/accent đều undefined).
 */
function normalizeTheme(raw: unknown, localThemes?: ThemeOption[]): ThemeOption | null {
  if (typeof raw === "string") {
    const id = raw.trim();
    if (!id) return null;
    const known = localThemes?.find((t) => t.id === id) ?? THEME_POOL.get(id);
    return known ?? { id, name: id, ...FALLBACK_THEME };
  }
  if (raw && typeof raw === "object") {
    const o = raw as Record<string, unknown>;
    const id = strField(o.id);
    if (!id) return null;
    const known = localThemes?.find((t) => t.id === id) ?? THEME_POOL.get(id);
    return {
      id,
      name: strField(o.name) ?? known?.name ?? id,
      bg: strField(o.bg) ?? known?.bg ?? FALLBACK_THEME.bg,
      ink: strField(o.ink) ?? known?.ink ?? FALLBACK_THEME.ink,
      accent: strField(o.accent) ?? known?.accent ?? FALLBACK_THEME.accent,
      accentInk: strField(o.accentInk) ?? known?.accentInk ?? FALLBACK_THEME.accentInk,
      red: strField(o.red) ?? known?.red ?? FALLBACK_THEME.red,
      note: strField(o.note) ?? known?.note ?? "",
    };
  }
  return null;
}

function normalizeThemes(raw: unknown, local?: Preset): ThemeOption[] | undefined {
  if (!Array.isArray(raw) || !raw.length) return undefined;
  const out = raw
    .map((r) => normalizeTheme(r, local?.themes))
    .filter((t): t is ThemeOption => !!t);
  return out.length ? out : undefined;
}

/** Màu cố định từ server (payload v8): mảng {hex, label}; thiếu/sai dạng thì undefined để lùi về local. */
function normalizeFixedColors(raw: unknown): FixedColor[] | undefined {
  if (!Array.isArray(raw) || !raw.length) return undefined;
  const out = raw
    .map((r) => {
      if (!r || typeof r !== "object") return null;
      const o = r as Record<string, unknown>;
      const hex = strField(o.hex);
      if (!hex) return null;
      return { hex, label: strField(o.label) ?? "" };
    })
    .filter((c): c is FixedColor => !!c);
  return out.length ? out : undefined;
}

/**
 * URL hình do Media Server phục vụ: tuyệt đối http(s) thì dùng thẳng;
 * đường dẫn tương đối ("/showreel-images/x.jpg") thì nối với base_url
 * của server. Trống hoặc không nối được thì undefined để lùi về hình local.
 */
function resolveServerImg(value: unknown, baseUrl?: string): string | undefined {
  const v = strField(value);
  if (!v) return undefined;
  if (/^https?:\/\//i.test(v)) return v;
  if (!baseUrl) return undefined;
  const base = baseUrl.replace(/\/+$/, "");
  return v.startsWith("/") ? `${base}${v}` : `${base}/${v}`;
}

/**
 * Gộp danh sách preset từ Media Server (`GET /api/v1/showreels`) với
 * catalog local. NGUỒN DUY NHẤT là file showreel HTML mới nhất trên
 * GitHub: payload server trích từ file đó, catalog local cũng là bản
 * trích của cùng payload — merge chỉ phủ trường server lên bản local
 * cùng id, không pha dữ liệu từ nguồn nào khác. TẬP CARD = TẬP PAYLOAD
 * và THỨ TỰ CARD = ĐÚNG THỨ TỰ PAYLOAD (thứ tự trong file HTML): duyệt
 * payload theo thứ tự của nó, local chỉ bổ sung trường cho preset có
 * trong payload; preset local không có trong payload thì không hiện
 * (đã rút khỏi danh sách sử dụng). Payload không hợp lệ / rỗng (fetch
 * lỗi, server ngủ) thì giữ nguyên catalog local làm fallback — catalog
 * local cũng theo đúng thứ tự HTML.
 */
export function mergeServerPresets(serverList: unknown, baseUrl?: string): Preset[] {
  if (!Array.isArray(serverList)) return PRESETS;
  const localById = new Map(PRESETS.map((p) => [p.id, p]));
  const out: Preset[] = [];
  const seen = new Set<string>();
  for (const raw of serverList) {
    if (!raw || typeof raw !== "object") continue;
    const sp = raw as Record<string, unknown>;
    const id = strField(sp.id);
    if (!id || seen.has(id)) continue;
    seen.add(id);
    const local = localById.get(id);
    if (local) {
      out.push({
        ...local,
        name: strField(sp.name) ?? strField(sp.title) ?? local.name,
        desc: strField(sp.desc) ?? strField(sp.description) ?? local.desc,
        badge: typeof sp.badge === "string" ? sp.badge : local.badge,
        ratio: strField(sp.ratio) ?? local.ratio,
        category:
          Array.isArray(sp.category) && sp.category.length ? (sp.category as string[]) : local.category,
        bestFor: strField(sp.bestFor) ?? local.bestFor,
        fixedColors: normalizeFixedColors(sp.fixedColors) ?? local.fixedColors,
        themes: normalizeThemes(sp.themes, local) ?? local.themes,
        img:
          resolveServerImg(sp.img, baseUrl) ??
          resolveServerImg(sp.preview_url, baseUrl) ??
          local.img,
        img2: resolveServerImg(sp.img2, baseUrl) ?? local.img2,
      });
      continue;
    }
    const name = strField(sp.name) ?? strField(sp.title);
    if (!name) continue;
    out.push({
      id,
      name,
      // Không mặc định im lặng 16:9 cho preset lạ: server không gửi ratio
      // thì để "—" (chưa rõ) thay vì hiện sai khung hình.
      ratio: strField(sp.ratio) ?? "—",
      category: Array.isArray(sp.category) ? (sp.category as string[]) : [],
      badge: typeof sp.badge === "string" ? sp.badge : "",
      img: resolveServerImg(sp.img, baseUrl) ?? resolveServerImg(sp.preview_url, baseUrl) ?? "",
      img2: resolveServerImg(sp.img2, baseUrl),
      desc: strField(sp.desc) ?? "",
      bestFor: strField(sp.bestFor) ?? "",
      themes: normalizeThemes(sp.themes),
      fixedColors: normalizeFixedColors(sp.fixedColors),
    });
  }
  return out.length ? out : PRESETS;
}

/**
 * Lọc preset theo TÊN cho ô tìm kiếm ở panel PRESET: khớp một phần, không
 * phân biệt hoa thường; chuỗi rỗng (hoặc chỉ khoảng trắng) trả lại nguyên
 * danh sách. Giữ nguyên thứ tự của danh sách gốc.
 */
export function filterPresetsByName(list: Preset[], query: string): Preset[] {
  const q = query.trim().toLowerCase();
  if (!q) return list;
  return list.filter((p) => p.name.toLowerCase().includes(q));
}

/** 25 giọng VieNeu-TTS, tách từ nghe_thu_giong.html. */
export const VOICES: Voice[] = [
  { id: "Adam bựa", file: "Adam_bựa.wav", gender: "Nam", region: "Bắc", style: "Phong cách tự nhiên", star: true, num: 1 },
  { id: "Trúc Ly", file: "Trúc_Ly.wav", gender: "Nữ", region: "Bắc", style: "Phong cách tự nhiên", star: true, num: 2 },
  { id: "Thiện Minh", file: "Thiện_Minh.wav", gender: "Nam", region: "Bắc", style: "Phong cách kể chuyện", star: true, num: 3 },
  { id: "Mai Anh", file: "Mai_Anh.wav", gender: "Nữ", region: "Bắc", style: "Phong cách tin tức", star: true, num: 4 },
  { id: "Hải Đăng", file: "Hải_Đăng.wav", gender: "Nam", region: "Bắc", style: "Phong cách tự nhiên", star: true, num: 5 },
  { id: "Thùy Dung", file: "Thùy_Dung.wav", gender: "Nữ", region: "Nam", style: "Phong cách tin tức", star: true, num: 6 },
  { id: "Thiền Tâm Đức", file: "Thiền_Tâm_Đức.wav", gender: "Nam", region: "Bắc", style: "Phong cách kể chuyện", star: true, num: 7 },
  { id: "Ngọc Huyền", file: "Ngọc_Huyền.wav", gender: "Nữ", region: "Bắc", style: "Giọng đọc tự nhiên", star: true, num: 8 },
  { id: "Quang Sơn", file: "Quang_Sơn.wav", gender: "Nam", region: "Trung", style: "Phong cách tự nhiên", star: true, num: 9 },
  { id: "Ngọc Trân", file: "Ngọc_Trân.wav", gender: "Nữ", region: "Trung", style: "Phong cách tự nhiên", star: true, num: 10 },
  { id: "Minh Đức", file: "Minh_Đức.wav", gender: "Nam", region: "Bắc", style: "Phong cách tin tức", star: false, num: 11 },
  { id: "Phạm Tuyên", file: "Phạm_Tuyên.wav", gender: "Nam", region: "Bắc", style: "Phong cách tự nhiên", star: false, num: 12 },
  { id: "Thái Sơn", file: "Thái_Sơn.wav", gender: "Nam", region: "Nam", style: "Phong cách kể chuyện", star: false, num: 13 },
  { id: "Xuân Vĩnh", file: "Xuân_Vĩnh.wav", gender: "Nam", region: "Bắc", style: "Phong cách tự nhiên", star: false, num: 14 },
  { id: "Thanh Bình", file: "Thanh_Bình.wav", gender: "Nam", region: "Bắc", style: "Phong cách kể chuyện", star: false, num: 15 },
  { id: "Ngọc Linh", file: "Ngọc_Linh.wav", gender: "Nữ", region: "Bắc", style: "Phong cách kể chuyện", star: false, num: 16 },
  { id: "Đoan Trang", file: "Đoan_Trang.wav", gender: "Nữ", region: "Bắc", style: "Phong cách tự nhiên", star: false, num: 17 },
  { id: "Thục Đoan", file: "Thục_Đoan.wav", gender: "Nữ", region: "Nam", style: "Phong cách kể chuyện", star: false, num: 18 },
  { id: "Minh Triết", file: "Minh_Triết.wav", gender: "Nam", region: "Nam", style: "Phong cách tin tức", star: false, num: 19 },
  { id: "Mỹ Duyên", file: "Mỹ_Duyên.wav", gender: "Nữ", region: "Nam", style: "Phong cách đọc truyện", star: false, num: 20 },
  { id: "Quỳnh Anh", file: "Quỳnh_Anh.wav", gender: "Nữ", region: "Bắc", style: "Phong cách đọc truyện", star: false, num: 21 },
  { id: "Đức Trí", file: "Đức_Trí.wav", gender: "Nam", region: "Nam", style: "Phong cách đọc truyện", star: false, num: 22 },
  { id: "Kim Thanh", file: "Kim_Thanh.wav", gender: "Nữ", region: "Nam", style: "Phong cách đọc truyện", star: false, num: 23 },
  { id: "Adam", file: "Adam.wav", gender: "Nam", region: "Nam", style: "Giọng đọc tự nhiên", star: false, num: 24 },
  { id: "Quốc Tuấn", file: "Quốc_Tuấn.wav", gender: "Nam", region: "Bắc", style: "Phong cách tự nhiên", star: false, num: 25 },
];
