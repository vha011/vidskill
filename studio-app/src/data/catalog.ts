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

/** 11 preset, tách từ showreel_presets.html (nguồn dữ liệu gốc của repo). */
export const PRESETS: Preset[] = [
  {
    id: "explained-vox-cards",
    name: "Vox Cards (v2 Chống lặp)",
    ratio: "16:9",
    category: ["16:9", "themed"],
    badge: "KHUYÊN DÙNG · 114 CARD",
    img: "skills-v2/explained-vox-cards/reference/demo-fixes.jpg",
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
    name: "History Chronicle (v2 — 22 Layout)",
    ratio: "16:9",
    category: ["16:9", "themed"],
    badge: "V2 CHỐNG LẶP · HỖ TRỢ VIDEO",
    img: "skills-v2/explained-history-chronicle/reference/themes-compare.jpg",
    img2: "skills-v2/explained-history-chronicle/reference/hc-sheet_01.jpg",
    desc: "Biên niên sử trên giấy (kiểu Chiến tranh Triều Tiên): 22 layout đa dạng (Filmstrip, Đa ảnh Polaroid, Video B-roll, Bản đồ Natural Earth, Biểu đồ đường/cột, Đối đầu chéo, Lưới Bento), chữ Barlow Condensed + IBM Plex Mono.",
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
    name: "History Dossier (v2 — 20 Layout)",
    ratio: "16:9",
    category: ["16:9", "themed"],
    badge: "12 BẢNG MÀU · DATA-DRIVEN",
    img: "skills-v2/explained-history-dossier/reference/ls-sheet_01.jpg",
    img2: "skills-v2/explained-history-dossier/reference/ls-sheet_02.jpg",
    desc: "Hồ sơ tư liệu mật chuyên sâu: 20 layout theo intent, 4 kiểu khung chrome, 12 bảng màu (7 nền tối quân sự/tình báo + 5 nền giấy sáng tạp chí/kỹ thuật), xoay vòng tự động qua build_dossier.py.",
    bestFor: "Hồ sơ mật · Chiến dịch quân sự · Phân tích chuyên sâu",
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
    id: "explained-fdi-timeline",
    name: "FDI Timeline (Kinh tế vĩ mô)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · KARAOKE",
    img: "skills-v2/explained-fdi-timeline/reference/template-snapshot.jpg",
    img2: "skills-v2/explained-fdi-timeline/reference/fdi-sheet_01.jpg",
    desc: "Thước TimelineRunner chạy trên đỉnh, thùng hàng xếp tầng, sơ đồ phát sáng, con dấu đỏ và phụ đề Karaoke nhảy từng từ màu Lime cực bắt mắt cho Shorts/TikTok/Reels.",
    bestFor: "Kinh tế vĩ mô · Chính sách theo năm · Chuỗi cung ứng",
    fixedColors: [
      { hex: "#0D0B0C", label: "Nền than" },
      { hex: "#CBF73E", label: "Lime nhấn" },
      { hex: "#E3202E", label: "Mộc đỏ" },
      { hex: "#FFFFFF", label: "Chữ trắng" },
    ],
  },
  {
    id: "explained-data-finance",
    name: "Data Finance (Tài chính & Cổ phiếu)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · BIỂU ĐỒ",
    img: "skills-v2/explained-data-finance/reference/template-snapshot.jpg",
    img2: "skills-v2/explained-data-finance/reference/pnj-sheet-01.jpg",
    desc: "Chuyên báo cáo tài chính, doanh thu & cổ phiếu (kiểu PNJ): biểu đồ đường/cột phát sáng, thẻ báo khoanh đỏ, con dấu kiểm toán, phụ đề Karaoke.",
    bestFor: "Báo cáo tài chính · Cổ phiếu · Doanh nghiệp niêm yết",
    fixedColors: [
      { hex: "#080F0D", label: "Nền xanh đen" },
      { hex: "#ADF400", label: "Lime dữ liệu" },
      { hex: "#FEC73C", label: "Vàng nhấn" },
      { hex: "#E70A23", label: "Đỏ cảnh báo" },
    ],
  },
  {
    id: "explained-geo-map",
    name: "Geo Map (Bản đồ & Địa chính trị)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · BẢN ĐỒ",
    img: "skills-v2/explained-geo-map/reference/template-snapshot.jpg",
    img2: "skills-v2/explained-geo-map/reference/singapore-sheet-01-0-60s.jpg",
    desc: "Bản đồ phẳng màu kết hợp ảnh vệ tinh (kiểu Singapore): vòng tròn tiêu điểm, năm, đường tuyến tàu/bay màu vàng rực, nhãn pop-up và phụ đề từ khóa vàng.",
    bestFor: "Địa chính trị · Hạ tầng đô thị · Tuyến hàng hải",
    fixedColors: [
      { hex: "#141A22", label: "Nền bản đồ" },
      { hex: "#FFD708", label: "Vàng tuyến" },
      { hex: "#FFFFFF", label: "Nhãn sáng" },
    ],
  },
  {
    id: "explained-investigative",
    name: "Investigative (Phóng sự điều tra)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · ĐIỀU TRA",
    img: "skills-v2/explained-investigative/reference/template-snapshot.jpg",
    img2: "skills-v2/explained-investigative/reference/vj-sheet_01.jpg",
    desc: "Nền xám than có lưới, nhãn giấy kraft + lime xé mép, băng giấy rách, dây nối lime nét đứt và dấu mộc tòa án/nợ (kiểu Vietjet).",
    bestFor: "Phóng sự điều tra · Kiện tụng · Nợ doanh nghiệp",
    fixedColors: [
      { hex: "#252525", label: "Nền lưới than" },
      { hex: "#CCF53C", label: "Lime xé mép" },
      { hex: "#E3202E", label: "Đỏ hồ sơ" },
      { hex: "#D6C4A3", label: "Giấy kraft" },
    ],
  },
  {
    id: "explained-gym-business",
    name: "Gym Business (Mô hình kinh doanh)",
    ratio: "9:16",
    category: ["9:16"],
    badge: "DỌC 9:16 · KINH DOANH",
    img: "skills-v2/explained-gym-business/reference/template-snapshot.jpg",
    img2: "skills-v2/explained-gym-business/reference/gym-sheet_01.jpg",
    desc: "Nền ảnh vệ tinh tối, bảng giá viền trắng, thẻ báo highlight lime, biểu đồ cột điểm hòa vốn và chú giải bản đồ địa điểm.",
    bestFor: "Mô hình kinh doanh · Điểm hòa vốn · Chiến lược giá",
    fixedColors: [
      { hex: "#0E1114", label: "Vệ tinh tối" },
      { hex: "#CBF73E", label: "Lime nhấn" },
      { hex: "#C5202B", label: "Đỏ chi phí" },
    ],
  },
  {
    id: "explained-cartoon-story-hyd",
    name: "Cartoon Story 2D Caricature (Hydrogen)",
    ratio: "16:9",
    category: ["16:9", "special"],
    badge: "80 BỐI CẢNH · ĐI/CHẠY · ĐA GIỌNG",
    img: "skills-v2/explained-cartoon-story-hyd/reference/preview.jpg",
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
    id: "animated-story-ai",
    name: "Animated Story AI (Hoạt hình 3D AI)",
    ratio: "16:9",
    category: ["16:9", "special"],
    badge: "HOẠT HÌNH 3D · CLIP AI",
    img: "skills-v2/animated-story-ai/reference/am-sheet-2s.jpg",
    img2: "skills-v2/animated-story-ai/reference/am13.jpg",
    desc: "Sản xuất truyện hoạt hình nhân vật 3D dài bằng quy trình ảnh khóa nhất quán nhân vật → sinh clip video AI 2–5s → HyperFrames ghép clip + thuyết minh + nhạc.",
    bestFor: "Truyện kể dài · Phim hoạt hình 3D nhân vật AI",
    fixedColors: [
      { hex: "#1B2432", label: "Điện ảnh 3D" },
      { hex: "#F59E0B", label: "Ánh sáng ấm" },
      { hex: "#38BDF8", label: "Tương phản lạnh" },
    ],
  },
  {
    id: "talking-head-edit",
    name: "Talking Head (Dựng người nói quay thật)",
    ratio: "9:16 · 16:9",
    category: ["9:16", "16:9", "special"],
    badge: "QUAY THẬT · TỰ CẮT LẶNG",
    img: "skills-v2/explained-fdi-timeline/reference/fdi-sheet_01.jpg",
    img2: "skills-v2/explained-fdi-timeline/reference/fdi-sheet_02.jpg",
    desc: "Chép lời tiếng Việt offline trên máy (transcribe_vi.py), tự động bỏ khoảng lặng, cắt câu vấp, thêm phụ đề động, card chữ/số Kallaway, cảnh chèn B-roll và SFX.",
    bestFor: "YouTuber · Chuyên gia nói trước ống kính · Podcast cắt ngắn",
    fixedColors: [
      { hex: "#111318", label: "Video gốc" },
      { hex: "#CBF73E", label: "Phụ đề nổi" },
      { hex: "#FFFFFF", label: "Card chữ/số" },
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
 * catalog local: catalog local là khung — giữ đủ 11 preset theo thứ tự
 * gốc; preset server trùng id thì phủ các trường server quản (title/name,
 * desc, badge, ratio, themes đã chuẩn hoá, img/img2 của server khi có);
 * preset server mới thì nối thêm ở cuối. Server không gửi gì hợp lệ thì
 * giữ nguyên catalog local.
 */
export function mergeServerPresets(serverList: unknown, baseUrl?: string): Preset[] {
  if (!Array.isArray(serverList)) return PRESETS;
  const serverById = new Map<string, Record<string, unknown>>();
  for (const raw of serverList) {
    if (!raw || typeof raw !== "object") continue;
    const sp = raw as Record<string, unknown>;
    const id = strField(sp.id);
    if (id && !serverById.has(id)) serverById.set(id, sp);
  }
  if (!serverById.size) return PRESETS;

  const localIds = new Set(PRESETS.map((p) => p.id));
  const merged = PRESETS.map((local) => {
    const sp = serverById.get(local.id);
    if (!sp) return local;
    return {
      ...local,
      name: strField(sp.name) ?? strField(sp.title) ?? local.name,
      desc: strField(sp.desc) ?? strField(sp.description) ?? local.desc,
      badge: typeof sp.badge === "string" ? sp.badge : local.badge,
      ratio: strField(sp.ratio) ?? local.ratio,
      themes: normalizeThemes(sp.themes, local) ?? local.themes,
      img:
        resolveServerImg(sp.img, baseUrl) ??
        resolveServerImg(sp.preview_url, baseUrl) ??
        local.img,
      img2: resolveServerImg(sp.img2, baseUrl) ?? local.img2,
    };
  });

  const extras: Preset[] = [];
  for (const [id, sp] of serverById) {
    if (localIds.has(id)) continue;
    const name = strField(sp.name) ?? strField(sp.title);
    if (!name) continue;
    extras.push({
      id,
      name,
      ratio: strField(sp.ratio) ?? "16:9",
      category: Array.isArray(sp.category) ? (sp.category as string[]) : [],
      badge: typeof sp.badge === "string" ? sp.badge : "",
      img: resolveServerImg(sp.img, baseUrl) ?? resolveServerImg(sp.preview_url, baseUrl) ?? "",
      img2: resolveServerImg(sp.img2, baseUrl),
      desc: strField(sp.desc) ?? "",
      bestFor: strField(sp.bestFor) ?? "",
      themes: normalizeThemes(sp.themes),
    });
  }
  return [...merged, ...extras];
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
