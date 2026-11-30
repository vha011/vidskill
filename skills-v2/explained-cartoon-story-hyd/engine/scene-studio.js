// ============================================================================
// SCENE STUDIO ENGINE — 80 Bối cảnh khác nhau + 30 Asset/Props mix tự do + 6 Atmosphere
// Dùng cho preset `explained-cartoon-story-hyd` (Anti-Repetition 100%).
// ============================================================================
(function (global) {
  // 80 Background Definitions (8 categories x 10 distinct scenes)
  // Each scene composes: sky/wall gradient + architectural silhouette + mid-ground details + floor/desk
  const SCENES_80 = {
    // --- 1. CÔNG NGHIỆP & NĂNG LƯỢNG (10) ---
    "refinery-day":      { sky: ["#38bdf8", "#bae6fd"], ground: "#334155", arch: "refinery",    tint: "#f8fafc", floor: "concrete" },
    "refinery-night":    { sky: ["#070d1f", "#172554"], ground: "#1e293b", arch: "refinery",    tint: "#facc15", floor: "concrete", lights: true },
    "offshore-rig":      { sky: ["#0c4a6e", "#0369a1"], ground: "#0f2942", arch: "rig",         tint: "#f97316", floor: "ocean" },
    "seaport-cranes":    { sky: ["#0284c7", "#7dd3fc"], ground: "#1e3a5f", arch: "seaport",     tint: "#ef4444", floor: "ocean" },
    "container-ship":    { sky: ["#0f172a", "#1e3a8a"], ground: "#0c2d48", arch: "ship",        tint: "#f59e0b", floor: "ocean" },
    "power-plant":       { sky: ["#334155", "#64748b"], ground: "#1e293b", arch: "cooling",     tint: "#e2e8f0", floor: "concrete" },
    "solar-farm":        { sky: ["#0284c7", "#fde047"], ground: "#92400e", arch: "solar",       tint: "#1d4ed8", floor: "desert" },
    "wind-turbines":     { sky: ["#0ea5e9", "#e0f2fe"], ground: "#15803d", arch: "wind",        tint: "#ffffff", floor: "grass" },
    "factory-assembly":  { sky: ["#1e293b", "#334155"], ground: "#475569", arch: "factory-in",  tint: "#f59e0b", floor: "tile-dark" },
    "construction-site": { sky: ["#f59e0b", "#fef3c7"], ground: "#78350f", arch: "cranes",      tint: "#eab308", floor: "dirt" },

    // --- 2. TÀI CHÍNH, KINH TẾ & DOANH NGHIỆP (10) ---
    "wallstreet-floor":  { sky: ["#090d16", "#111827"], ground: "#1e293b", arch: "trading",     tint: "#22c55e", floor: "tile-dark" },
    "bank-vault":        { sky: ["#18181b", "#27272a"], ground: "#3f3f46", arch: "vault",       tint: "#eab308", floor: "steel" },
    "boardroom-glass":   { sky: ["#1e3a5f", "#334155"], ground: "#1e293b", arch: "glass-win",   tint: "#38bdf8", floor: "desk-dark" },
    "office-ceo":        { sky: ["#cbd5e1", "#f1f5f9"], ground: "#94a3b8", arch: "office-win",  tint: "#0f766e", floor: "desk-dark" },
    "office-open":       { sky: ["#e2e8f0", "#f8fafc"], ground: "#cbd5e1", arch: "cubicles",    tint: "#3b82f6", floor: "tile-light" },
    "office-night":      { sky: ["#090e1a", "#172033"], ground: "#1e293b", arch: "glass-win",   tint: "#facc15", floor: "desk-dark", lights: true },
    "startup-garage":    { sky: ["#451a03", "#78350f"], ground: "#292524", arch: "garage",      tint: "#f97316", floor: "concrete" },
    "stock-ticker-wall": { sky: ["#05080f", "#0f172a"], ground: "#111827", arch: "chart-wall",  tint: "#ef4444", floor: "tile-dark" },
    "crypto-mining":     { sky: ["#040b14", "#0c1e35"], ground: "#0f172a", arch: "racks",       tint: "#06b6d4", floor: "steel" },
    "warehouse-boxes":   { sky: ["#292018", "#443426"], ground: "#3b2f24", arch: "boxes",       tint: "#d97706", floor: "concrete" },

    // --- 3. CHÍNH TRỊ, LUẬT PHÁP & QUYỀN LỰC (10) ---
    "whitehouse-ext":    { sky: ["#0b132b", "#1c2541"], ground: "#14532d", arch: "whitehouse",  tint: "#f8fafc", floor: "grass" },
    "oval-office":       { sky: ["#422006", "#713f12"], ground: "#1e3a8a", arch: "oval",        tint: "#facc15", floor: "desk-wood" },
    "capitol-hall":      { sky: ["#1e1b4b", "#312e81"], ground: "#374151", arch: "pillars",     tint: "#e2e8f0", floor: "marble" },
    "courtroom":         { sky: ["#3b1d0f", "#5c2d16"], ground: "#2e170c", arch: "wood-panels", tint: "#d97706", floor: "desk-wood" },
    "un-assembly":       { sky: ["#0c4a6e", "#1e3a8a"], ground: "#1e293b", arch: "assembly",    tint: "#38bdf8", floor: "desk-dark" },
    "press-conference":  { sky: ["#0f172a", "#1e3a8a"], ground: "#111827", arch: "press-wall",  tint: "#ef4444", floor: "podium" },
    "kremlin-night":     { sky: ["#140a14", "#2e1024"], ground: "#1f1218", arch: "kremlin",     tint: "#dc2626", floor: "concrete", lights: true },
    "beijing-hall":      { sky: ["#450a0a", "#7f1d1d"], ground: "#291515", arch: "pillars",     tint: "#facc15", floor: "marble" },
    "embassy-gate":      { sky: ["#1e293b", "#475569"], ground: "#334155", arch: "gate",        tint: "#cbd5e1", floor: "concrete" },
    "war-room":          { sky: ["#050a0e", "#0f1e26"], ground: "#0b141a", arch: "radar-wall",  tint: "#22c55e", floor: "desk-dark" },

    // --- 4. CÔNG NGHỆ, AI & KHOA HỌC (10) ---
    "server-room":       { sky: ["#030712", "#0f172a"], ground: "#111827", arch: "racks",       tint: "#22c55e", floor: "steel" },
    "chip-cleanroom":    { sky: ["#e0f2fe", "#f0f9ff"], ground: "#bae6fd", arch: "cleanroom",   tint: "#0284c7", floor: "tile-light" },
    "ai-lab":            { sky: ["#09051a", "#1e1b4b"], ground: "#171333", arch: "neural",      tint: "#a855f7", floor: "tile-dark" },
    "rocket-launchpad":  { sky: ["#0c1426", "#1e3a5f"], ground: "#334155", arch: "launchpad",   tint: "#f97316", floor: "concrete" },
    "space-mars":        { sky: ["#070b18", "#1a1826"], ground: "#431407", arch: "mars",        tint: "#ff6b3d", floor: "desk-dark" },
    "mission-control":   { sky: ["#070b14", "#111827"], ground: "#1e293b", arch: "screens",     tint: "#38bdf8", floor: "desk-dark" },
    "cyber-darkweb":     { sky: ["#020a05", "#052e16"], ground: "#041a0d", arch: "matrix",      tint: "#4ade80", floor: "tile-dark" },
    "smartphone-store":  { sky: ["#f1f5f9", "#ffffff"], ground: "#e2e8f0", arch: "glass-win",   tint: "#0ea5e9", floor: "tile-light" },
    "ev-showroom":       { sky: ["#0f172a", "#1e293b"], ground: "#334155", arch: "showroom",    tint: "#38bdf8", floor: "marble" },
    "robotics-lab":      { sky: ["#18181b", "#27272a"], ground: "#3f3f46", arch: "factory-in",  tint: "#06b6d4", floor: "tile-dark" },

    // --- 5. ĐỜI SỐNG, PHỐ XÁ & THƯƠNG MẠI (10) ---
    "city-skyline-day":  { sky: ["#38bdf8", "#e0f2fe"], ground: "#334155", arch: "skyline",     tint: "#64748b", floor: "concrete" },
    "city-skyline-night":{ sky: ["#070b19", "#172554"], ground: "#0f172a", arch: "skyline",     tint: "#fde047", floor: "concrete", lights: true },
    "street-shops":      { sky: ["#7dd3fc", "#fef3c7"], ground: "#475569", arch: "shops",       tint: "#f59e0b", floor: "concrete" },
    "shopping-mall":     { sky: ["#fef9c3", "#fde68a"], ground: "#d6d3d1", arch: "mall",        tint: "#ec4899", floor: "tile-light" },
    "coffee-shop":       { sky: ["#451a03", "#78350f"], ground: "#292524", arch: "cafe",        tint: "#fbbf24", floor: "desk-wood" },
    "restaurant-vip":    { sky: ["#221712", "#140d0a"], ground: "#1c120e", arch: "wood-panels", tint: "#f59e0b", floor: "table-white" },
    "hotel-rain":        { sky: ["#0f172a", "#1e293b"], ground: "#090d16", arch: "windows-grid",tint: "#eab308", floor: "concrete", lights: true },
    "airport-terminal":  { sky: ["#38bdf8", "#cbd5e1"], ground: "#64748b", arch: "airport",     tint: "#0284c7", floor: "tile-light" },
    "airplane-cabin":    { sky: ["#0f172a", "#1e293b"], ground: "#334155", arch: "cabin",       tint: "#38bdf8", floor: "desk-dark" },
    "highway-traffic":   { sky: ["#fb923c", "#fde68a"], ground: "#27272a", arch: "highway",     tint: "#facc15", floor: "concrete" },

    // --- 6. TRUYỀN THÔNG, ĐIỀU TRA & DỮ LIỆU (10) ---
    "tv-newsroom":       { sky: ["#0f2557", "#08122b"], ground: "#1e293b", arch: "news-rings",  tint: "#38bdf8", floor: "desk-dark" },
    "podcast-studio":    { sky: ["#2d1e16", "#1a110c"], ground: "#1c1917", arch: "podcast",     tint: "#4ade80", floor: "desk-dark" },
    "corkboard-intel":   { sky: ["#6b4b30", "#4a321f"], ground: "#3b2718", arch: "cork",        tint: "#dc2626", floor: "none" },
    "archive-library":   { sky: ["#291d14", "#422e20"], ground: "#1f1610", arch: "shelves",     tint: "#eab308", floor: "desk-wood" },
    "police-interrog":   { sky: ["#1f2937", "#111827"], ground: "#0f172a", arch: "brick",       tint: "#94a3b8", floor: "desk-dark" },
    "cctv-control":      { sky: ["#06090e", "#111827"], ground: "#0f172a", arch: "screens",     tint: "#22c55e", floor: "desk-dark" },
    "newspaper-press":   { sky: ["#e7e0d0", "#d6ccb8"], ground: "#c7bca5", arch: "paper-grid",  tint: "#dc2626", floor: "none" },
    "blueprint-desk":    { sky: ["#0c2d57", "#1d4ed8"], ground: "#0a2342", arch: "blueprint",   tint: "#93c5fd", floor: "none" },
    "paper-grid":        { sky: ["#f5f2ea", "#dfd9ca"], ground: "#d6cfc0", arch: "paper-grid",  tint: "#18181b", floor: "none" },
    "black-stage":       { sky: ["#040405", "#090b12"], ground: "#040405", arch: "spotlight",   tint: "#facc15", floor: "none" },

    // --- 7. ĐỊA LÝ, THIÊN NHIÊN & VẬN TẢI (10) ---
    "world-map-dark":    { sky: ["#0b1524", "#102138"], ground: "#0b1524", arch: "map-dark",    tint: "#38bdf8", floor: "none" },
    "world-map-paper":   { sky: ["#ece6d8", "#dcd3bf"], ground: "#d5cbb5", arch: "map-paper",   tint: "#dc2626", floor: "none" },
    "vietnam-coast":     { sky: ["#0284c7", "#38bdf8"], ground: "#0369a1", arch: "coast",       tint: "#facc15", floor: "ocean" },
    "strait-shipping":   { sky: ["#0c4a6e", "#075985"], ground: "#082f49", arch: "seaport",     tint: "#38bdf8", floor: "ocean" },
    "oil-pipeline":      { sky: ["#d97706", "#fef08a"], ground: "#92400e", arch: "pipeline",    tint: "#18181b", floor: "desert" },
    "mountain-border":   { sky: ["#1e3a8a", "#93c5fd"], ground: "#334155", arch: "mountains",   tint: "#e2e8f0", floor: "concrete" },
    "arctic-ice":        { sky: ["#0c4a6e", "#bae6fd"], ground: "#e0f2fe", arch: "mountains",   tint: "#ffffff", floor: "ice" },
    "bridge-city":       { sky: ["#f97316", "#fde047"], ground: "#0c4a6e", arch: "bridge",      tint: "#dc2626", floor: "ocean" },
    "train-station":     { sky: ["#334155", "#64748b"], ground: "#1e293b", arch: "station",     tint: "#facc15", floor: "concrete" },
    "cargo-yard":        { sky: ["#475569", "#94a3b8"], ground: "#334155", arch: "containers",  tint: "#ef4444", floor: "concrete" },

    // --- 8. SỰ KIỆN, LỊCH SỬ & ẨN DỤ (10) ---
    "stage-keynote":     { sky: ["#09120e", "#111c17"], ground: "#060a08", arch: "spotlight",   tint: "#facc15", floor: "podium" },
    "red-carpet":        { sky: ["#2e0a12", "#5c1122"], ground: "#7f1d1d", arch: "spotlight",   tint: "#facc15", floor: "carpet" },
    "protest-crowd":     { sky: ["#450a0a", "#7f1d1d"], ground: "#1c1917", arch: "skyline",     tint: "#ef4444", floor: "concrete" },
    "ghost-town":        { sky: ["#3f3f46", "#71717a"], ground: "#52525b", arch: "shops",       tint: "#a1a1aa", floor: "dirt" },
    "gold-reserve":      { sky: ["#2e2206", "#422006"], ground: "#1c1404", arch: "vault",       tint: "#facc15", floor: "steel" },
    "chessboard-power":  { sky: ["#0f172a", "#1e293b"], ground: "#18181b", arch: "spotlight",   tint: "#e2e8f0", floor: "chess" },
    "clockwork-time":    { sky: ["#1c1917", "#292524"], ground: "#141210", arch: "gears",       tint: "#f59e0b", floor: "none" },
    "scale-arena":       { sky: ["#1c2433", "#090d16"], ground: "#090d16", arch: "spotlight",   tint: "#facc15", floor: "none" },
    "spotlight-void":    { sky: ["#090b12", "#040508"], ground: "#040508", arch: "spotlight",   tint: "#ff6b3d", floor: "none" },
    "fire-crisis":       { sky: ["#450a0a", "#991b1b"], ground: "#1c0a0a", arch: "refinery",    tint: "#f97316", floor: "concrete" }
  };

  function archSVG(arch, tint, lights, id) {
    switch (arch) {
      case "refinery":
        return `
          <g stroke="#111" stroke-width="5">
            <!-- Distillation towers & flare stacks -->
            <rect x="180" y="210" width="76" height="470" fill="#475569"/><rect x="290" y="290" width="90" height="390" fill="#64748b"/>
            <rect x="440" y="160" width="56" height="520" fill="#334155"/><circle cx="468" cy="142" r="24" fill="#f97316" opacity="0.9"/>
            <rect x="1280" y="240" width="110" height="440" fill="#475569"/><rect x="1440" y="190" width="84" height="490" fill="#64748b"/>
            <rect x="1580" y="320" width="160" height="360" fill="#334155"/>
            <!-- Storage tanks -->
            <rect x="620" y="470" width="240" height="210" rx="22" fill="#cbd5e1"/><rect x="920" y="490" width="220" height="190" rx="22" fill="#94a3b8"/>
            <path d="M256,360 L620,360 L620,470" fill="none" stroke="${tint}" stroke-width="10"/>
            <path d="M1140,560 L1280,560 L1280,380" fill="none" stroke="${tint}" stroke-width="10"/>
          </g>`;
      case "seaport":
      case "cranes":
        return `
          <g stroke="#111" stroke-width="5">
            <!-- Giant Port Cranes -->
            <path d="M260,680 L310,220 L380,220 L420,680 Z" fill="none" stroke="${tint}" stroke-width="12"/>
            <line x1="160" y1="260" x2="680" y2="260" stroke="${tint}" stroke-width="14"/>
            <path d="M1320,680 L1370,190 L1440,190 L1490,680 Z" fill="none" stroke="${tint}" stroke-width="12"/>
            <line x1="1180" y1="230" x2="1760" y2="230" stroke="${tint}" stroke-width="14"/>
            <!-- Container stacks -->
            <rect x="640" y="560" width="170" height="120" fill="#dc2626"/><rect x="820" y="560" width="170" height="120" fill="#2563eb"/>
            <rect x="720" y="440" width="170" height="120" fill="#eab308"/><rect x="1000" y="560" width="170" height="120" fill="#16a34a"/>
          </g>`;
      case "rig":
        return `
          <g stroke="#111" stroke-width="5">
            <rect x="660" y="420" width="600" height="90" fill="#334155"/>
            <rect x="720" y="510" width="64" height="240" fill="#1e293b"/><rect x="1136" y="510" width="64" height="240" fill="#1e293b"/>
            <polygon points="880,420 960,120 1040,420" fill="none" stroke="${tint}" stroke-width="12"/>
            <rect x="1120" y="300" width="120" height="120" fill="#475569"/>
            <circle cx="960" cy="110" r="26" fill="#f97316"/>
          </g>`;
      case "ship":
        return `
          <g stroke="#111" stroke-width="6">
            <path d="M220,560 L1700,560 L1580,710 L320,710 Z" fill="#991b1b"/>
            <rect x="380" y="430" width="160" height="130" fill="#2563eb"/><rect x="550" y="430" width="160" height="130" fill="#eab308"/>
            <rect x="720" y="430" width="160" height="130" fill="#16a34a"/><rect x="890" y="430" width="160" height="130" fill="#dc2626"/>
            <rect x="1180" y="290" width="220" height="270" fill="#f8fafc"/><rect x="1220" y="330" width="140" height="44" fill="#0f172a"/>
          </g>`;
      case "cooling":
        return `
          <g stroke="#111" stroke-width="6">
            <path d="M360,680 Q430,430 410,210 L630,210 Q610,430 680,680 Z" fill="#94a3b8"/>
            <path d="M1140,680 Q1210,430 1190,210 L1410,210 Q1390,430 1460,680 Z" fill="#cbd5e1"/>
            <ellipse cx="520" cy="150" rx="140" ry="60" fill="#f8fafc" opacity="0.65" stroke="none"/>
            <ellipse cx="1300" cy="140" rx="160" ry="65" fill="#f8fafc" opacity="0.65" stroke="none"/>
          </g>`;
      case "solar":
        return `<g stroke="#111" stroke-width="5" fill="#1d4ed8">
          <polygon points="180,660 320,460 660,460 540,660"/><polygon points="720,660 860,460 1200,460 1080,660"/><polygon points="1260,660 1400,460 1740,460 1620,660"/>
          <circle cx="1560" cy="190" r="95" fill="#fde047" stroke="none" opacity="0.9"/>
        </g>`;
      case "wind":
        return `<g stroke="#111" stroke-width="5" fill="#fff">
          <rect x="440" y="290" width="22" height="390"/><circle cx="451" cy="290" r="18"/><path d="M451,290 L330,190 L465,275 Z"/><path d="M451,290 L590,250 L460,305 Z"/><path d="M451,290 L410,430 L440,295 Z"/>
          <rect x="1320" y="240" width="24" height="440"/><circle cx="1332" cy="240" r="20"/><path d="M1332,240 L1210,140 L1346,225 Z"/><path d="M1332,240 L1470,200 L1342,255 Z"/><path d="M1332,240 L1290,380 L1320,245 Z"/>
        </g>`;
      case "trading":
      case "chart-wall":
        return `
          <g stroke="#1e293b" stroke-width="2"><line x1="0" y1="220" x2="1920" y2="220"/><line x1="0" y1="440" x2="1920" y2="440"/><line x1="480" y1="0" x2="480" y2="680"/><line x1="960" y1="0" x2="960" y2="680"/><line x1="1440" y1="0" x2="1440" y2="680"/></g>
          <polyline points="80,580 340,520 580,460 820,280 1080,170 1320,260 1560,490 1840,560" fill="none" stroke="${tint}" stroke-width="11" stroke-linejoin="round"/>`;
      case "racks":
        return `<g stroke="#111" stroke-width="5">
          <rect x="160" y="140" width="260" height="540" fill="#1e293b"/><rect x="520" y="140" width="260" height="540" fill="#1e293b"/>
          <rect x="1140" y="140" width="260" height="540" fill="#1e293b"/><rect x="1500" y="140" width="260" height="540" fill="#1e293b"/>
          <g fill="${tint}" stroke="none"><circle cx="210" cy="210" r="8"/><circle cx="250" cy="210" r="8"/><circle cx="570" cy="280" r="8"/><circle cx="1190" cy="220" r="8"/><circle cx="1550" cy="310" r="8"/></g>
        </g>`;
      case "whitehouse":
        return `<g transform="translate(540, 250)" fill="#e2e8f0" stroke="#0f172a" stroke-width="5">
          <rect x="60" y="180" width="720" height="250"/><polygon points="240,180 420,90 600,180" fill="#cbd5e1"/>
          <rect x="280" y="180" width="24" height="240" fill="#fff"/><rect x="350" y="180" width="24" height="240" fill="#fff"/><rect x="420" y="180" width="24" height="240" fill="#fff"/><rect x="490" y="180" width="24" height="240" fill="#fff"/>
          <line x1="420" y1="90" x2="420" y2="20" stroke="#fff" stroke-width="5"/><rect x="420" y="22" width="64" height="34" fill="#dc2626"/>
        </g>`;
      case "skyline":
      case "windows-grid":
        return `<g fill="#151e34" stroke="#060913" stroke-width="5">
          <rect x="80" y="210" width="240" height="470"/><rect x="350" y="120" width="280" height="560"/><rect x="680" y="260" width="220" height="420"/>
          <rect x="1020" y="150" width="310" height="530"/><rect x="1390" y="200" width="260" height="480"/><rect x="1690" y="290" width="200" height="390"/>
        </g>${lights ? `<g fill="${tint}" opacity="0.85"><rect x="120" y="260" width="44" height="48"/><rect x="410" y="190" width="52" height="54"/><rect x="1090" y="230" width="54" height="54"/><rect x="1450" y="270" width="48" height="48"/></g>` : ""}`;
      case "vault":
        return `<g stroke="#111" stroke-width="7"><circle cx="960" cy="440" r="240" fill="#52525b"/><circle cx="960" cy="440" r="180" fill="#71717a"/><circle cx="960" cy="440" r="60" fill="${tint}"/><line x1="960" y1="300" x2="960" y2="580" stroke="#18181b" stroke-width="14"/><line x1="820" y1="440" x2="1100" y2="440" stroke="#18181b" stroke-width="14"/></g>`;
      case "pillars":
        return `<g fill="#e2e8f0" stroke="#111" stroke-width="5" opacity="0.85"><rect x="160" y="60" width="90" height="620"/><rect x="480" y="60" width="90" height="620"/><rect x="1350" y="60" width="90" height="620"/><rect x="1670" y="60" width="90" height="620"/></g>`;
      case "shops":
        return `<g stroke="#111" stroke-width="6">
          <rect x="120" y="260" width="520" height="420" fill="#d97706"/><rect x="160" y="420" width="440" height="210" fill="#fef3c7"/>
          <rect x="700" y="220" width="520" height="460" fill="#b45309"/><rect x="740" y="420" width="440" height="210" fill="#e0f2fe"/>
          <rect x="1280" y="260" width="520" height="420" fill="#92400e"/><rect x="1320" y="420" width="440" height="210" fill="#fef3c7"/>
        </g>`;
      case "mountains":
        return `<g stroke="#111" stroke-width="5"><polygon points="0,680 420,240 880,680" fill="#475569"/><polygon points="640,680 1160,180 1680,680" fill="#64748b"/><polygon points="1240,680 1680,260 1920,560 1920,680" fill="#334155"/></g>`;
      case "pipeline":
        return `<g stroke="#111" stroke-width="6"><rect x="0" y="470" width="1920" height="72" fill="#475569"/><rect x="360" y="454" width="38" height="104" fill="#334155"/><rect x="940" y="454" width="38" height="104" fill="#334155"/><rect x="1520" y="454" width="38" height="104" fill="#334155"/></g>`;
      case "map-dark":
      case "map-paper":
        return `<path d="M180,320 C340,260 660,240 1040,260 C1380,280 1660,340 1760,460 C1720,620 1640,790 1520,840 C1380,760 1200,740 1020,810 C820,820 620,760 360,720 C220,640 160,480 180,320 Z" fill="${arch==='map-dark'?'#172a45':'#d6c7a9'}" stroke="${tint}" stroke-width="5"/>`;
      case "spotlight":
        return `<polygon points="740,0 1180,0 1440,1080 480,1080" fill="${tint}" opacity="0.16"/>`;
      case "paper-grid":
      case "blueprint":
        return `<defs><pattern id="sg${id}" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M 60 0 L 0 0 0 60" fill="none" stroke="${tint}" stroke-width="1.5" opacity="0.28"/></pattern></defs><rect width="1920" height="1080" fill="url(#sg${id})"/>`;
      case "showroom":
        return `
          <g>
            <!-- High-tech EV Showroom ceiling LEDs -->
            <polygon points="180,40 1740,40 1620,130 300,130" fill="#1e293b" stroke="#0f172a" stroke-width="4"/>
            <rect x="340" y="68" width="420" height="16" rx="8" fill="#38bdf8" opacity="0.9"/>
            <rect x="820" y="68" width="280" height="16" rx="8" fill="#e0f2fe" opacity="0.95"/>
            <rect x="1160" y="68" width="420" height="16" rx="8" fill="#38bdf8" opacity="0.9"/>
            <!-- Panoramic showroom glass wall & city silhouette -->
            <rect x="80" y="150" width="1760" height="530" fill="#0b1324" stroke="#334155" stroke-width="8"/>
            <g fill="#172554" opacity="0.85">
              <rect x="130" y="320" width="160" height="360"/><rect x="320" y="240" width="200" height="440"/>
              <rect x="1420" y="270" width="190" height="410"/><rect x="1640" y="340" width="160" height="340"/>
            </g>
            <!-- Glass reflections -->
            <polygon points="140,154 280,154 160,676 84,676" fill="#38bdf8" opacity="0.08"/>
            <polygon points="1520,154 1680,154 1540,676 1400,676" fill="#38bdf8" opacity="0.08"/>
            <!-- Center LED Wall Display -->
            <rect x="640" y="200" width="640" height="310" rx="14" fill="#0f172a" stroke="#38bdf8" stroke-width="6"/>
            <rect x="664" y="224" width="592" height="262" rx="8" fill="#0c1e35"/>
            <text x="960" y="325" text-anchor="middle" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="#f8fafc" letter-spacing="6">GIGAFACTORY EV</text>
            <rect x="760" y="352" width="400" height="6" rx="3" fill="#38bdf8"/>
            <text x="960" y="408" text-anchor="middle" font-family="IBM Plex Mono" font-size="26" font-weight="700" fill="#38bdf8">ZERO EMISSION · ELECTRIC FUTURE</text>
            <!-- Supercharger Pillar on left -->
            <g transform="translate(210, 480)">
              <rect x="-32" y="0" width="64" height="200" rx="14" fill="#f8fafc" stroke="#111" stroke-width="5"/>
              <rect x="-18" y="24" width="36" height="90" rx="8" fill="#dc2626"/>
              <path d="M0,44 L-10,72 L2,72 L-4,96 L12,64 L0,64 Z" fill="#facc15"/>
            </g>
            <!-- Floor turntable glow -->
            <ellipse cx="1440" cy="830" rx="230" ry="38" fill="#38bdf8" opacity="0.22"/>
          </g>`;
      case "launchpad":
        return `
          <g>
            <!-- Starry night sky + distant clouds -->
            <g fill="#fff" opacity="0.6"><circle cx="200" cy="120" r="2.5"/><circle cx="520" cy="90" r="3"/><circle cx="1100" cy="140" r="2"/><circle cx="1580" cy="110" r="3"/><circle cx="1760" cy="210" r="2.5"/></g>
            <!-- Giant SpaceX Launch Tower (Mechazilla) -->
            <g stroke="#0f172a" stroke-width="5">
              <rect x="1180" y="90" width="130" height="590" fill="#334155"/>
              <path d="M1180,150 L1310,230 M1310,150 L1180,230 M1180,270 L1310,350 M1310,270 L1180,350 M1180,390 L1310,470 M1310,390 L1180,470 M1180,510 L1310,590 M1310,510 L1180,590" stroke="#94a3b8" stroke-width="6"/>
              <!-- Chopstick catching arms -->
              <rect x="1030" y="210" width="170" height="26" rx="6" fill="#64748b"/>
              <rect x="1030" y="248" width="170" height="20" rx="6" fill="#475569"/>
              <!-- Floodlight beams -->
              <polygon points="1180,110 740,680 980,680" fill="#facc15" opacity="0.09" stroke="none"/>
              <polygon points="320,680 560,180 700,180 480,680" fill="#38bdf8" opacity="0.08" stroke="none"/>
              <!-- Concrete blast trench & propellant tanks -->
              <rect x="180" y="510" width="120" height="170" rx="40" fill="#e2e8f0"/>
              <rect x="320" y="510" width="120" height="170" rx="40" fill="#cbd5e1"/>
              <rect x="860" y="610" width="490" height="70" fill="#1e293b"/>
            </g>
          </g>`;
      case "factory-in":
        return `
          <g stroke="#111" stroke-width="5">
            <!-- Steel roof trusses & industrial skylights -->
            <polygon points="0,0 1920,0 1920,130 0,130" fill="#1e293b"/>
            <path d="M0,130 L160,20 L320,130 L480,20 L640,130 L800,20 L960,130 L1120,20 L1280,130 L1440,20 L1600,130 L1760,20 L1920,130" fill="none" stroke="#475569" stroke-width="8"/>
            <!-- Overhead industrial lights -->
            <g fill="#facc15" stroke="none" opacity="0.9">
              <rect x="260" y="130" width="120" height="14" rx="4"/><rect x="900" y="130" width="120" height="14" rx="4"/><rect x="1540" y="130" width="120" height="14" rx="4"/>
            </g>
            <!-- Factory wall windows & Giga sign -->
            <rect x="120" y="220" width="380" height="220" fill="#0f172a"/><rect x="1420" y="220" width="380" height="220" fill="#0f172a"/>
            <rect x="640" y="210" width="640" height="110" rx="10" fill="#0f172a" stroke="${tint}" stroke-width="5"/>
            <text x="960" y="282" text-anchor="middle" font-family="Barlow Condensed" font-size="56" font-weight="800" fill="${tint}" letter-spacing="4" stroke="none">GIGAFACTORY LINE 01</text>
            <!-- Robotic Assembly Arms -->
            <g transform="translate(360, 680)">
              <rect x="-45" y="-40" width="90" height="40" fill="#334155"/>
              <path d="M0,-40 L-60,-210 L90,-310" fill="none" stroke="#f97316" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>
              <circle cx="-60" cy="-210" r="22" fill="#1e293b"/><circle cx="90" cy="-310" r="18" fill="#38bdf8"/>
            </g>
            <g transform="translate(1560, 680)">
              <rect x="-45" y="-40" width="90" height="40" fill="#334155"/>
              <path d="M0,-40 L60,-210 L-90,-310" fill="none" stroke="#f97316" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>
              <circle cx="60" cy="-210" r="22" fill="#1e293b"/><circle cx="-90" cy="-310" r="18" fill="#38bdf8"/>
            </g>
          </g>`;
      case "glass-win":
      case "office-win":
        return `
          <g>
            <!-- Executive panoramic glass windows -->
            <rect x="80" y="80" width="1760" height="600" fill="#0c1930" stroke="#334155" stroke-width="10"/>
            <g fill="#1e293b" opacity="0.9">
              <rect x="140" y="280" width="160" height="400"/><rect x="340" y="190" width="210" height="490"/>
              <rect x="610" y="310" width="180" height="370"/><rect x="1120" y="210" width="220" height="470"/>
              <rect x="1390" y="290" width="190" height="390"/><rect x="1620" y="240" width="170" height="440"/>
            </g>
            <g fill="${tint}" opacity="0.65">
              <rect x="380" y="240" width="32" height="36"/><rect x="440" y="240" width="32" height="36"/><rect x="380" y="300" width="32" height="36"/>
              <rect x="1170" y="260" width="36" height="40"/><rect x="1240" y="260" width="36" height="40"/><rect x="1170" y="330" width="36" height="40"/>
            </g>
            <!-- Window mullions -->
            <g stroke="#334155" stroke-width="14">
              <line x1="560" y1="80" x2="560" y2="680"/><line x1="960" y1="80" x2="960" y2="680"/><line x1="1360" y1="80" x2="1360" y2="680"/>
            </g>
          </g>`;
      case "wood-panels":
        return `
          <g>
            <!-- Luxury wood wainscoting & warm sconces -->
            <g stroke="#0e0907" stroke-width="6">
              <rect x="70" y="110" width="380" height="520" rx="8" fill="#2e1d15"/><rect x="100" y="140" width="320" height="460" rx="4" fill="#3a241a"/>
              <rect x="1470" y="110" width="380" height="520" rx="8" fill="#2e1d15"/><rect x="1500" y="140" width="320" height="460" rx="4" fill="#3a241a"/>
            </g>
            <!-- Center night window -->
            <rect x="640" y="110" width="640" height="430" rx="8" fill="#0b1526" stroke="#1a110d" stroke-width="14"/>
            <line x1="960" y1="110" x2="960" y2="540" stroke="#1a110d" stroke-width="10"/>
            <line x1="640" y1="325" x2="1280" y2="325" stroke="#1a110d" stroke-width="10"/>
            <g fill="#fff" opacity="0.7"><circle cx="720" cy="180" r="3"/><circle cx="840" cy="240" r="2.5"/><circle cx="1100" cy="170" r="3"/><circle cx="1200" cy="260" r="2"/></g>
            <!-- Warm wall lamps -->
            <circle cx="260" cy="280" r="85" fill="${tint}" opacity="0.16"/><polygon points="236,295 284,295 274,250 246,250" fill="#fde68a" stroke="#111" stroke-width="4"/>
            <circle cx="1660" cy="280" r="85" fill="${tint}" opacity="0.16"/><polygon points="1636,295 1684,295 1674,250 1646,250" fill="#fde68a" stroke="#111" stroke-width="4"/>
          </g>`;
      case "screens":
      case "radar-wall":
        return `
          <g>
            <rect x="100" y="110" width="520" height="320" rx="10" fill="#091322" stroke="${tint}" stroke-width="5"/>
            <rect x="700" y="90" width="520" height="360" rx="10" fill="#091322" stroke="${tint}" stroke-width="6"/>
            <rect x="1300" y="110" width="520" height="320" rx="10" fill="#091322" stroke="${tint}" stroke-width="5"/>
            <!-- Trajectory arc on center screen -->
            <path d="M740,390 Q960,150 1180,250" fill="none" stroke="#facc15" stroke-width="7" stroke-dasharray="14 10"/>
            <circle cx="960" cy="240" r="95" fill="none" stroke="${tint}" stroke-width="3" opacity="0.4"/>
            <circle cx="960" cy="240" r="50" fill="none" stroke="${tint}" stroke-width="3" opacity="0.6"/>
            <!-- Telemetry waves on side screens -->
            <polyline points="140,320 220,270 300,310 380,210 460,250 580,190" fill="none" stroke="#4ade80" stroke-width="6"/>
            <polyline points="1340,260 1440,260 1480,190 1540,340 1600,260 1760,260" fill="none" stroke="#38bdf8" stroke-width="6"/>
          </g>`;
      case "boxes":
        return `<g fill="#92400e" stroke="#111" stroke-width="5"><rect x="100" y="340" width="220" height="160"/><rect x="120" y="500" width="240" height="180"/><rect x="1560" y="320" width="240" height="170"/><rect x="1520" y="490" width="280" height="190"/></g>`;
      default:
        return `<g stroke="#1c2333" stroke-width="14" opacity="0.7"><line x1="0" y1="680" x2="1920" y2="680"/><line x1="480" y1="0" x2="480" y2="680"/><line x1="960" y1="0" x2="960" y2="680"/><line x1="1440" y1="0" x2="1440" y2="680"/></g>`;
    }
  }

  function floorSVG(floor, ground) {
    if (floor === "none") return "";
    if (floor === "ocean") return `<rect x="0" y="680" width="1920" height="400" fill="#0c4a6e"/><path d="M0,740 Q240,710 480,740 T960,740 T1440,740 T1920,740" fill="none" stroke="#38bdf8" stroke-width="5" opacity="0.45"/>`;
    if (floor === "desk-dark") return `<rect x="0" y="680" width="1920" height="400" fill="${ground}"/><rect x="120" y="790" width="1680" height="290" rx="14" fill="#1e293b" stroke="#090d16" stroke-width="8"/>`;
    if (floor === "desk-wood") return `<rect x="0" y="680" width="1920" height="400" fill="${ground}"/><rect x="120" y="790" width="1680" height="290" rx="14" fill="#5c2d16" stroke="#1a0b05" stroke-width="8"/>`;
    if (floor === "table-white") return `<rect x="0" y="680" width="1920" height="400" fill="${ground}"/><ellipse cx="960" cy="845" rx="690" ry="120" fill="#e7dfd1" stroke="#111" stroke-width="8"/><rect x="270" y="845" width="1380" height="240" fill="#d3c9b8" stroke="#111" stroke-width="8"/>`;
    if (floor === "podium") return `<rect x="0" y="680" width="1920" height="400" fill="${ground}"/><rect x="760" y="700" width="400" height="380" rx="10" fill="#1e293b" stroke="#090d16" stroke-width="8"/>`;
    if (floor === "chess") return `<rect x="0" y="680" width="1920" height="400" fill="#18181b"/><g fill="#f8fafc" opacity="0.85"><rect x="0" y="680" width="240" height="200"/><rect x="480" y="680" width="240" height="200"/><rect x="960" y="680" width="240" height="200"/><rect x="1440" y="680" width="240" height="200"/><rect x="240" y="880" width="240" height="200"/><rect x="720" y="880" width="240" height="200"/><rect x="1200" y="880" width="240" height="200"/><rect x="1680" y="880" width="240" height="200"/></g>`;
    return `<rect x="0" y="680" width="1920" height="400" fill="${ground}"/><line x1="0" y1="680" x2="1920" y2="680" stroke="#111" stroke-width="6"/>`;
  }

  // 30 Mixable Props (Assets) that can be dropped onto ANY of the 80 backgrounds
  const PROPS_30 = {
    "oil-barrel":         `<rect x="-48" y="-95" width="96" height="130" rx="10" fill="#18181b" stroke="#111" stroke-width="6"/><rect x="-48" y="-52" width="96" height="38" fill="#eab308" stroke="#111" stroke-width="4"/><text x="0" y="-25" text-anchor="middle" font-family="Barlow Condensed" font-size="28" font-weight="800" fill="#111">OIL</text>`,
    "coin-gold":          `<circle cx="0" cy="-40" r="78" fill="#eab308" stroke="#111" stroke-width="6"/><circle cx="0" cy="-40" r="60" fill="#fde047" stroke="#a16207" stroke-width="4"/><text x="0" y="-25" text-anchor="middle" font-family="Barlow Condensed" font-size="46" font-weight="800" fill="#713f12">$</text>`,
    "money-stack":        `
      <!-- Billionaire Money Mountain (3 stacked pillars + banded $100 bundles + gold coins) -->
      <ellipse cx="0" cy="24" rx="185" ry="22" fill="#000" opacity="0.35"/>
      <!-- Back left stack (4 layers) -->
      <g transform="translate(-88, 0)">
        <rect x="-64" y="-32" width="128" height="40" rx="5" fill="#15803d" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-64" y="-66" width="128" height="40" rx="5" fill="#16a34a" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-64" y="-100" width="128" height="40" rx="5" fill="#22c55e" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-64" y="-134" width="128" height="40" rx="5" fill="#4ade80" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-18" y="-134" width="36" height="142" fill="#facc15" stroke="#0b1f12" stroke-width="3.5"/>
        <text x="0" y="-106" text-anchor="middle" font-family="Barlow Condensed" font-size="28" font-weight="800" fill="#713f12">$</text>
      </g>
      <!-- Center tallest stack (6 layers) -->
      <g transform="translate(8, 6)">
        <rect x="-68" y="-34" width="136" height="42" rx="5" fill="#14532d" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-68" y="-68" width="136" height="42" rx="5" fill="#15803d" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-68" y="-102" width="136" height="42" rx="5" fill="#16a34a" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-68" y="-136" width="136" height="42" rx="5" fill="#22c55e" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-68" y="-170" width="136" height="42" rx="5" fill="#4ade80" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-20" y="-170" width="40" height="178" fill="#fde047" stroke="#0b1f12" stroke-width="3.5"/>
        <text x="0" y="-140" text-anchor="middle" font-family="Barlow Condensed" font-size="32" font-weight="800" fill="#713f12">$1B</text>
      </g>
      <!-- Right stack (3 layers) + gold coins -->
      <g transform="translate(104, 10)">
        <rect x="-60" y="-30" width="120" height="38" rx="5" fill="#15803d" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-60" y="-62" width="120" height="38" rx="5" fill="#16a34a" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-60" y="-94" width="120" height="38" rx="5" fill="#22c55e" stroke="#0b1f12" stroke-width="4"/>
        <rect x="-16" y="-94" width="32" height="102" fill="#facc15" stroke="#0b1f12" stroke-width="3.5"/>
        <circle cx="48" cy="2" r="24" fill="#eab308" stroke="#111" stroke-width="4"/><circle cx="48" cy="2" r="15" fill="#fde047"/>
        <text x="48" y="10" text-anchor="middle" font-family="Barlow Condensed" font-size="22" font-weight="800" fill="#713f12">$</text>
      </g>`,
    "briefcase":          `<rect x="-72" y="-76" width="144" height="96" rx="12" fill="#451a03" stroke="#111" stroke-width="6"/><path d="M-26,-76 L-26,-98 L26,-98 L26,-76" fill="none" stroke="#111" stroke-width="6"/><rect x="-14" y="-34" width="28" height="16" fill="#facc15" stroke="#111" stroke-width="3"/>`,
    "laptop":             `<rect x="-86" y="-102" width="172" height="106" rx="8" fill="#1e293b" stroke="#111" stroke-width="6"/><rect x="-72" y="-88" width="144" height="78" fill="#38bdf8"/><rect x="-106" y="4" width="212" height="16" rx="6" fill="#94a3b8" stroke="#111" stroke-width="5"/>`,
    "server-rack":        `<rect x="-56" y="-160" width="112" height="180" rx="8" fill="#1e293b" stroke="#111" stroke-width="6"/><circle cx="-26" cy="-120" r="7" fill="#4ade80"/><circle cx="-26" cy="-70" r="7" fill="#4ade80"/><circle cx="-26" cy="-20" r="7" fill="#ef4444"/>`,
    "shipping-container": `<rect x="-110" y="-96" width="220" height="116" fill="#dc2626" stroke="#111" stroke-width="6"/><line x1="-60" y1="-96" x2="-60" y2="20" stroke="#991b1b" stroke-width="6"/><line x1="0" y1="-96" x2="0" y2="20" stroke="#991b1b" stroke-width="6"/><line x1="60" y1="-96" x2="60" y2="20" stroke="#991b1b" stroke-width="6"/>`,
    "rocket-model":       `
      <!-- Detailed Starship / Falcon Rocket on Launch Stand -->
      <ellipse cx="0" cy="28" rx="95" ry="18" fill="#38bdf8" opacity="0.28"/>
      <rect x="-58" y="14" width="116" height="18" rx="6" fill="#1e293b" stroke="#0b0d12" stroke-width="4"/>
      <!-- Aft landing flaps -->
      <path d="M-34,-28 L-68,14 L-34,6 Z" fill="#475569" stroke="#111" stroke-width="4.5"/>
      <path d="M34,-28 L68,14 L34,6 Z" fill="#475569" stroke="#111" stroke-width="4.5"/>
      <!-- Forward aero flaps -->
      <path d="M-26,-168 L-52,-132 L-26,-126 Z" fill="#475569" stroke="#111" stroke-width="4"/>
      <path d="M26,-168 L52,-132 L26,-126 Z" fill="#475569" stroke="#111" stroke-width="4"/>
      <!-- Stainless steel hull + highlight -->
      <path d="M-34,14 L-34,-155 C-34,-208 0,-245 0,-245 C0,-245 34,-208 34,-155 L34,14 Z" fill="#e2e8f0" stroke="#111" stroke-width="5"/>
      <path d="M-16,12 L-16,-155 C-16,-195 -4,-228 0,-238 L0,12 Z" fill="#f8fafc" opacity="0.7"/>
      <!-- Nose cone accent + porthole + SpaceX stripe -->
      <path d="M-32,-165 C-28,-205 0,-245 0,-245 C0,-245 28,-205 32,-165 Z" fill="#dc2626" stroke="#111" stroke-width="4.5"/>
      <circle cx="0" cy="-120" r="14" fill="#38bdf8" stroke="#111" stroke-width="4"/>
      <rect x="-34" y="-76" width="68" height="22" fill="#0f172a"/>
      <text x="0" y="-60" text-anchor="middle" font-family="IBM Plex Mono" font-size="14" font-weight="700" fill="#f8fafc">SPACEX</text>`,
    "ai-chip":            `<rect x="-64" y="-96" width="128" height="116" rx="14" fill="#15803d" stroke="#111" stroke-width="6"/><rect x="-36" y="-68" width="72" height="60" rx="6" fill="#4ade80"/><text x="0" y="-30" text-anchor="middle" font-family="IBM Plex Mono" font-size="24" font-weight="700" fill="#052e16">AI</text>`,
    "warning-sign":       `<polygon points="0,-120 74,16 -74,16" fill="#facc15" stroke="#111" stroke-width="6"/><text x="0" y="-12" text-anchor="middle" font-family="Barlow Condensed" font-size="76" font-weight="800" fill="#111">!</text>`,
    "cctv-cam":           `<rect x="-64" y="-56" width="110" height="52" rx="8" fill="#e2e8f0" stroke="#111" stroke-width="5"/><circle cx="46" cy="-30" r="16" fill="#0f172a"/><circle cx="46" cy="-30" r="6" fill="#ef4444"/>`,
    "megaphone":          `<polygon points="-50,-40 60,-90 60,10 -50,-14" fill="#ef4444" stroke="#111" stroke-width="5"/><rect x="-74" y="-42" width="28" height="32" fill="#f8fafc" stroke="#111" stroke-width="5"/>`,
    "gavel":              `<rect x="-64" y="-84" width="128" height="50" rx="8" fill="#78350f" stroke="#111" stroke-width="5"/><rect x="-12" y="-34" width="24" height="72" fill="#92400e" stroke="#111" stroke-width="5"/>`,
    "contract-doc":       `<rect x="-56" y="-120" width="112" height="140" rx="6" fill="#fffdf7" stroke="#111" stroke-width="5"/><line x1="-36" y1="-84" x2="36" y2="-84" stroke="#52525b" stroke-width="6"/><line x1="-36" y1="-54" x2="36" y2="-54" stroke="#52525b" stroke-width="6"/><line x1="-36" y1="-24" x2="18" y2="-24" stroke="#dc2626" stroke-width="6"/>`,
    "receipt-long":       `<rect x="-50" y="-160" width="100" height="180" fill="#fff" stroke="#111" stroke-width="5"/><line x1="-30" y1="-120" x2="30" y2="-120" stroke="#111" stroke-width="4"/><line x1="-30" y1="-80" x2="30" y2="-80" stroke="#111" stroke-width="4"/><text x="0" y="-12" text-anchor="middle" font-family="IBM Plex Mono" font-size="22" font-weight="700" fill="#dc2626">$$$</text>`,
    "trophy":             `<path d="M-46,-110 L46,-110 L32,-34 L-32,-34 Z" fill="#facc15" stroke="#111" stroke-width="5"/><rect x="-12" y="-34" width="24" height="34" fill="#eab308" stroke="#111" stroke-width="4"/><rect x="-38" y="0" width="76" height="20" fill="#78350f" stroke="#111" stroke-width="4"/>`,
    "globe":              `<circle cx="0" cy="-64" r="64" fill="#0284c7" stroke="#111" stroke-width="6"/><ellipse cx="-14" cy="-76" rx="28" ry="18" fill="#22c55e"/><ellipse cx="22" cy="-42" rx="22" ry="16" fill="#22c55e"/>`,
    "radar-dish":         `<path d="M-64,-96 Q0,-18 64,-96 Z" fill="#cbd5e1" stroke="#111" stroke-width="5"/><line x1="0" y1="-56" x2="0" y2="20" stroke="#475569" stroke-width="12"/>`,
    "drone":              `<rect x="-46" y="-44" width="92" height="28" rx="8" fill="#334155" stroke="#111" stroke-width="5"/><line x1="-86" y1="-52" x2="-26" y2="-52" stroke="#38bdf8" stroke-width="6"/><line x1="26" y1="-52" x2="86" y2="-52" stroke="#38bdf8" stroke-width="6"/>`,
    "gold-bar":           `<polygon points="-76,16 -52,-40 52,-40 76,16" fill="#facc15" stroke="#111" stroke-width="5"/>`,
    "ev-car":             `
      <!-- Sleek Modern Electric Vehicle (Tesla-style Fastback Sedan + EV Lightning Badge) -->
      <ellipse cx="0" cy="28" rx="195" ry="20" fill="#000" opacity="0.4"/>
      <!-- Lower aerodynamic chassis -->
      <path d="M-178,12 C-180,-12 -166,-32 -130,-42 L-64,-86 C-34,-102 38,-102 74,-84 L138,-40 C172,-30 184,-10 182,14 L-178,12 Z" fill="#dc2626" stroke="#0f172a" stroke-width="5.5" stroke-linejoin="round"/>
      <!-- Metallic body highlight -->
      <path d="M-142,-28 L142,-28 L164,-12 L-156,-12 Z" fill="#f87171" opacity="0.5"/>
      <!-- Tinted panoramic glass roof & side windows -->
      <path d="M-98,-42 L-54,-82 C-24,-92 34,-92 64,-78 L112,-42 Z" fill="#0f172a" stroke="#1e293b" stroke-width="4"/>
      <polygon points="-50,-78 -14,-78 -36,-44 -76,-44" fill="#38bdf8" opacity="0.28"/>
      <line x1="-2" y1="-88" x2="-6" y2="-42" stroke="#334155" stroke-width="5"/>
      <!-- Door line & flush handle -->
      <line x1="-8" y1="-40" x2="-10" y2="8" stroke="#991b1b" stroke-width="3.5"/>
      <rect x="6" y="-26" width="24" height="5" rx="2" fill="#e2e8f0"/>
      <!-- Sleek LED headlight (right) & taillight (left) -->
      <path d="M138,-32 L176,-22 L172,-10 L144,-18 Z" fill="#e0f2fe" stroke="#38bdf8" stroke-width="3"/>
      <ellipse cx="182" cy="-16" rx="26" ry="12" fill="#38bdf8" opacity="0.35"/>
      <path d="M-176,-24 L-148,-30 L-148,-16 L-174,-12 Z" fill="#fca5a5" stroke="#991b1b" stroke-width="3"/>
      <!-- Alloy Wheels (left & right) -->
      <g transform="translate(-104, 14)">
        <circle cx="0" cy="0" r="32" fill="#18181b" stroke="#09090b" stroke-width="5"/>
        <circle cx="0" cy="0" r="20" fill="#cbd5e1" stroke="#334155" stroke-width="3"/>
        <circle cx="0" cy="0" r="7" fill="#dc2626"/>
        <line x1="-18" y1="0" x2="18" y2="0" stroke="#475569" stroke-width="3"/><line x1="0" y1="-18" x2="0" y2="18" stroke="#475569" stroke-width="3"/>
      </g>
      <g transform="translate(106, 14)">
        <circle cx="0" cy="0" r="32" fill="#18181b" stroke="#09090b" stroke-width="5"/>
        <circle cx="0" cy="0" r="20" fill="#cbd5e1" stroke="#334155" stroke-width="3"/>
        <circle cx="0" cy="0" r="7" fill="#dc2626"/>
        <line x1="-18" y1="0" x2="18" y2="0" stroke="#475569" stroke-width="3"/><line x1="0" y1="-18" x2="0" y2="18" stroke="#475569" stroke-width="3"/>
      </g>
      <!-- Floating EV Electric Bolt Badge -->
      <g transform="translate(0, -124)">
        <circle cx="0" cy="0" r="22" fill="#0f172a" stroke="#38bdf8" stroke-width="4"/>
        <path d="M3,-12 L-8,2 L0,2 L-3,12 L8,-2 L0,-2 Z" fill="#38bdf8"/>
      </g>`,
    "tanker-truck":       `<rect x="-120" y="-78" width="165" height="78" rx="24" fill="#e2e8f0" stroke="#111" stroke-width="6"/><rect x="52" y="-56" width="66" height="56" rx="8" fill="#2563eb" stroke="#111" stroke-width="6"/><circle cx="-78" cy="10" r="20" fill="#111"/><circle cx="14" cy="10" r="20" fill="#111"/><circle cx="88" cy="10" r="20" fill="#111"/>`,
    "fire-flame":         `<path d="M0,-130 C44,-70 64,-20 42,16 C20,34 -20,34 -42,16 C-64,-20 -44,-70 0,-130 Z" fill="#f97316" stroke="#111" stroke-width="5"/><path d="M0,-76 C22,-42 30,-10 18,10 C8,18 -8,18 -18,10 C-30,-10 -22,-42 0,-76 Z" fill="#fde047"/>`,
    "chart-up":           `<rect x="-90" y="-120" width="180" height="130" rx="8" fill="#0f172a" stroke="#111" stroke-width="5"/><polyline points="-66,-18 -24,-34 12,-66 64,-98" fill="none" stroke="#4ade80" stroke-width="9" stroke-linecap="round"/>`,
    "chart-down":         `<rect x="-90" y="-120" width="180" height="130" rx="8" fill="#0f172a" stroke="#111" stroke-width="5"/><polyline points="-66,-94 -24,-78 12,-42 64,-12" fill="none" stroke="#ef4444" stroke-width="9" stroke-linecap="round"/>`,
    "stamp-approved":     `<rect x="-94" y="-56" width="188" height="66" rx="8" fill="none" stroke="#16a34a" stroke-width="8" transform="rotate(-8)"/><text x="0" y="-12" text-anchor="middle" font-family="Barlow Condensed" font-size="42" font-weight="800" fill="#16a34a" transform="rotate(-8)">APPROVED</text>`,
    "stamp-rejected":     `<rect x="-94" y="-56" width="188" height="66" rx="8" fill="none" stroke="#dc2626" stroke-width="8" transform="rotate(8)"/><text x="0" y="-12" text-anchor="middle" font-family="Barlow Condensed" font-size="42" font-weight="800" fill="#dc2626" transform="rotate(8)">REJECTED</text>`,
    "microscope":         `<rect x="-44" y="0" width="88" height="18" fill="#334155" stroke="#111" stroke-width="4"/><path d="M10,0 Q46,-46 10,-96" fill="none" stroke="#475569" stroke-width="16"/><rect x="-26" y="-116" width="32" height="64" transform="rotate(20 -10 -84)" fill="#e2e8f0" stroke="#111" stroke-width="4"/>`,
    "medicine-bottle":    `<rect x="-36" y="-96" width="72" height="114" rx="10" fill="#f97316" stroke="#111" stroke-width="5"/><rect x="-42" y="-114" width="84" height="22" rx="4" fill="#fff" stroke="#111" stroke-width="5"/><rect x="-36" y="-60" width="72" height="44" fill="#fff"/>`,
    "crane-hook":         `<line x1="0" y1="-220" x2="0" y2="-60" stroke="#111" stroke-width="6"/><rect x="-26" y="-70" width="52" height="36" fill="#facc15" stroke="#111" stroke-width="5"/><path d="M0,-34 C0,10 34,10 34,-12" fill="none" stroke="#111" stroke-width="8" stroke-linecap="round"/>`
  };

  function renderStudioBackdrop(containerId, bgId, propsList, atmosphere) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const cfg = SCENES_80[bgId] || SCENES_80["city-skyline-night"];
    const propsSvg = (propsList || []).map((p, idx) => {
      const pid = typeof p === "string" ? p : p.id;
      const px = typeof p === "object" && p.x != null ? p.x : (960 + (idx - 1) * 260);
      const py = typeof p === "object" && p.y != null ? p.y : 785;
      const sc = typeof p === "object" && p.scale != null ? p.scale : 1;
      const body = PROPS_30[pid] || "";
      return body ? `<g class="studio-prop" transform="translate(${px},${py}) scale(${sc})">${body}</g>` : "";
    }).join("");

    let atmSvg = "";
    if (atmosphere === "rain") {
      let drops = "";
      for (let i = 0; i < 36; i++) {
        const rx = (i * 57) % 1920, ry = (i * 93) % 900;
        drops += `<line x1="${rx}" y1="${ry}" x2="${rx - 14}" y2="${ry + 48}" stroke="#bae6fd" stroke-width="3" opacity="0.45"/>`;
      }
      atmSvg = `<g>${drops}</g>`;
    } else if (atmosphere === "sunset") {
      atmSvg = `<rect width="1920" height="1080" fill="#f97316" opacity="0.18"/>`;
    } else if (atmosphere === "night") {
      atmSvg = `<rect width="1920" height="1080" fill="#020617" opacity="0.34"/>`;
    } else if (atmosphere === "alert-red") {
      atmSvg = `<rect width="1920" height="1080" fill="#dc2626" opacity="0.22"/>`;
    } else if (atmosphere === "smoke") {
      atmSvg = `<ellipse cx="420" cy="720" rx="460" ry="140" fill="#cbd5e1" opacity="0.18"/><ellipse cx="1480" cy="700" rx="520" ry="150" fill="#cbd5e1" opacity="0.18"/>`;
    }

    el.innerHTML = `<svg viewBox="0 0 1920 1080" width="100%" height="100%">
      <defs><linearGradient id="sky_${containerId}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="${cfg.sky[0]}"/><stop offset="100%" stop-color="${cfg.sky[1]}"/></linearGradient></defs>
      <rect width="1920" height="1080" fill="url(#sky_${containerId})"/>
      ${archSVG(cfg.arch, cfg.tint, cfg.lights, containerId)}
      ${floorSVG(cfg.floor, cfg.ground)}
      ${propsSvg}
      ${atmSvg}
    </svg>`;
  }

  global.STUDIO_BACKGROUNDS = Object.keys(SCENES_80);
  global.STUDIO_PROPS = Object.keys(PROPS_30);
  global.renderStudioBackdrop = renderStudioBackdrop;
})(window);
