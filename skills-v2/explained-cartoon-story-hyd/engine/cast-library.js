// ============================================================================
// CAST LIBRARY — Đợt 1: 15 Chính trị gia thế giới + Archetypes phổ thông
// Phong cách: 2D Caricature Cutout (viền đen dày, tóc silhouette sạch + highlight mềm,
// KHÔNG đường kẻ chéo trên tóc, cấu trúc mặt đặc trưng, hỗ trợ 5 biểu cảm + nhép miệng).
// ============================================================================
(function (global) {
  const FACE_SHAPES = {
    square:  "M74,118 C72,62 110,44 152,44 C194,44 232,62 230,118 C236,158 232,196 206,214 C184,228 120,228 98,214 C72,196 68,158 74,118 Z",
    oval:    "M78,120 C78,60 112,44 152,44 C192,44 226,60 226,120 C226,174 196,222 152,224 C108,222 78,174 78,120 Z",
    round:   "M68,128 C68,66 106,46 152,46 C198,46 236,66 236,128 C236,184 202,226 152,226 C102,226 68,184 68,128 Z",
    slim:    "M82,118 C82,62 114,44 152,44 C190,44 222,62 222,118 C220,168 192,220 152,224 C112,220 84,168 82,118 Z",
    heart:   "M78,116 C78,62 112,46 152,46 C192,46 226,62 226,116 C224,164 190,218 152,224 C114,218 80,164 78,116 Z"
  };

  // Clean hair silhouettes: outer contour + soft highlight blob (ZERO diagonal hatch lines!)
  const HAIRS = {
    "trump": `
      <path d="M62,124 C48,70 68,26 138,18 C196,12 254,32 252,74 C248,94 228,88 212,84 C182,76 138,76 96,94 C80,102 70,112 62,124 Z" fill="#f4c430" stroke="#111" stroke-width="6" stroke-linejoin="round"/>
      <path d="M88,42 C134,24 196,26 234,54 C202,48 156,48 106,58 Z" fill="#fef08a" opacity="0.75"/>`,
    "biden": `
      <path d="M72,122 C68,84 82,50 114,44 C128,54 176,54 190,44 C222,50 236,84 232,122 C220,96 208,80 190,74 C166,68 138,68 114,74 C96,80 84,96 72,122 Z" fill="#e2e8f0" stroke="#111" stroke-width="5.5" stroke-linejoin="round"/>
      <path d="M112,48 C138,40 166,40 192,48 C176,58 128,58 112,48 Z" fill="#f8fafc" opacity="0.85"/>`,
    "obama": `
      <path d="M76,114 C74,56 108,36 152,36 C196,36 230,56 228,114 C214,88 188,78 152,78 C116,78 90,88 76,114 Z" fill="#27272a" stroke="#111" stroke-width="5.5"/>
      <path d="M98,52 C128,42 176,42 206,52 C182,60 122,60 98,52 Z" fill="#52525b" opacity="0.5"/>`,
    "putin": `
      <path d="M72,124 C70,92 80,70 96,64 C92,86 90,104 82,124 Z" fill="#d6c5a3" stroke="#111" stroke-width="5"/>
      <path d="M232,124 C234,92 224,70 208,64 C212,86 214,104 222,124 Z" fill="#d6c5a3" stroke="#111" stroke-width="5"/>
      <path d="M112,48 C134,38 170,38 192,48 C172,54 132,54 112,48 Z" fill="#d6c5a3" opacity="0.7"/>`,
    "xi": `
      <path d="M68,120 C66,54 106,32 152,32 C198,32 238,54 236,120 C216,86 188,76 152,76 C116,76 88,86 68,120 Z" fill="#18181b" stroke="#111" stroke-width="5.5"/>
      <path d="M106,46 C136,38 176,38 206,52 C176,56 136,56 106,46 Z" fill="#3f3f46" opacity="0.55"/>`,
    "kim": `
      <path d="M84,96 L94,28 C126,20 178,20 210,28 L220,96 C198,80 176,76 152,76 C128,76 106,80 84,96 Z" fill="#111113" stroke="#111" stroke-width="5.5" stroke-linejoin="round"/>
      <path d="M108,36 C136,30 168,30 196,36 C176,46 128,46 108,36 Z" fill="#3f3f46" opacity="0.55"/>`,
    "zelensky": `
      <path d="M74,116 C72,56 108,36 152,36 C196,36 232,56 230,116 C210,88 184,78 152,78 C120,78 94,88 74,116 Z" fill="#3b281c" stroke="#111" stroke-width="5.5"/>
      <path d="M100,50 C130,40 174,40 204,50 C180,58 124,58 100,50 Z" fill="#634431" opacity="0.55"/>`,
    "macron": `
      <path d="M74,116 C70,48 112,28 156,28 C202,28 234,54 230,116 C210,84 182,74 148,74 C116,74 92,86 74,116 Z" fill="#5c3d28" stroke="#111" stroke-width="5.5"/>
      <path d="M104,42 C136,32 180,34 210,50 C180,54 134,54 104,42 Z" fill="#855b3e" opacity="0.55"/>`,
    "netanyahu": `
      <path d="M68,120 C64,52 106,30 156,30 C206,30 238,54 234,120 C212,88 184,78 148,78 C116,78 88,88 68,120 Z" fill="#94a3b8" stroke="#111" stroke-width="5.5"/>
      <path d="M98,44 C132,34 182,36 212,52 C180,58 130,58 98,44 Z" fill="#e2e8f0" opacity="0.7"/>`,
    "modi": `
      <path d="M70,118 C68,54 106,34 152,34 C198,34 236,54 234,118 C214,88 186,78 152,78 C118,78 90,88 70,118 Z" fill="#e2e8f0" stroke="#111" stroke-width="5.5"/>
      <path d="M102,48 C134,38 170,38 202,48 C178,56 126,56 102,48 Z" fill="#ffffff" opacity="0.8"/>`,
    "melania": `
      <path d="M54,230 C44,112 74,26 152,26 C230,26 260,112 250,230 L216,232 C222,152 212,84 152,84 C92,84 82,152 88,232 Z" fill="#6b4423" stroke="#111" stroke-width="5.5" stroke-linejoin="round"/>
      <path d="M96,44 C134,32 174,34 210,50 C180,58 124,58 96,44 Z" fill="#b4834c" opacity="0.65"/>`,
    "kamala": `
      <path d="M58,218 C48,112 76,28 152,28 C228,28 256,112 246,218 C232,226 218,218 214,206 C218,144 208,84 152,84 C96,84 86,144 90,206 C86,218 72,226 58,218 Z" fill="#271c19" stroke="#111" stroke-width="5.5"/>
      <path d="M96,46 C134,34 174,36 208,52 C178,58 124,58 96,46 Z" fill="#574039" opacity="0.55"/>`,
    "elon": `
      <path d="M72,118 C68,50 112,28 156,28 C200,28 234,54 232,118 C214,88 190,78 158,76 C126,74 96,86 72,118 Z" fill="#4a3121" stroke="#111" stroke-width="5.5"/>
      <path d="M106,42 C138,32 182,34 210,50 C180,54 134,54 106,42 Z" fill="#785239" opacity="0.55"/>`,
    "vance": `
      <path d="M72,118 C68,52 108,30 154,30 C200,30 234,54 232,118 C212,86 184,78 152,78 C120,78 92,88 72,118 Z" fill="#3f2718" stroke="#111" stroke-width="5.5"/>
      <path d="M102,44 C134,34 176,34 206,48 C178,54 128,54 102,44 Z" fill="#6b442a" opacity="0.55"/>`,
    "merkel": `
      <path d="M62,172 C54,94 82,32 152,32 C222,32 250,94 242,172 C228,176 218,166 216,154 C216,112 204,80 152,80 C100,80 88,112 88,154 C86,166 76,176 62,172 Z" fill="#b0895a" stroke="#111" stroke-width="5.5"/>
      <path d="M98,46 C134,36 174,36 208,50 C178,56 126,56 98,46 Z" fill="#dec095" opacity="0.65"/>`,
    "tech-grey": `<path d="M68,118 C66,50 112,28 152,28 C192,28 236,50 234,118 C212,84 184,76 152,76 C120,76 92,84 68,118 Z" fill="#cbd5e1" stroke="#111" stroke-width="5.5"/>`,
    "ceo-brown": `<path d="M70,116 C68,54 108,30 152,30 C196,30 234,54 232,116 C212,86 182,78 152,78 C122,78 92,86 70,116 Z" fill="#6b4226" stroke="#111" stroke-width="5.5"/>`,
    "security-cap": `<path d="M68,94 C78,40 226,40 236,94 Z" fill="#1e3a8a" stroke="#111" stroke-width="5.5"/><rect x="64" y="88" width="176" height="16" rx="6" fill="#0f172a" stroke="#111" stroke-width="4.5"/>`,
    "bald": ""
  };

  const BEARDS = {
    stubble: `<path d="M80,164 C84,212 114,228 152,228 C190,228 220,212 224,164 C210,188 186,204 152,204 C118,204 94,188 80,164 Z" fill="#3b281c" opacity="0.55"/>`,
    fullBrown: `<path d="M78,158 C80,214 112,232 152,232 C192,232 224,214 226,158 C214,178 192,188 152,188 C112,188 90,178 78,158 Z" fill="#3f2718" stroke="#111" stroke-width="4.5"/>`,
    modiWhite: `<path d="M74,154 C76,222 110,248 152,248 C194,248 228,222 230,154 C214,178 190,186 152,186 C114,186 90,178 74,154 Z" fill="#f1f5f9" stroke="#111" stroke-width="5"/>`
  };

  const OUTFITS = {
    "trump-suit": `
      <path d="M92,246 C92,224 212,224 212,246 L224,382 C224,398 80,398 80,382 Z" fill="#172554" stroke="#111" stroke-width="6"/>
      <polygon points="124,236 180,236 152,310" fill="#ffffff" stroke="#111" stroke-width="4"/>
      <polygon points="144,240 160,240 166,364 152,384 138,364" fill="#dc2626" stroke="#111" stroke-width="3.5"/>
      <rect x="180" y="272" width="24" height="15" rx="2" fill="#dc2626" stroke="#111" stroke-width="2"/><rect x="180" y="272" width="11" height="8" fill="#1d4ed8"/>`,
    "suit-us-blue": `
      <path d="M96,246 C96,224 208,224 208,246 L218,382 C218,398 86,398 86,382 Z" fill="#1e3a5f" stroke="#111" stroke-width="6"/>
      <polygon points="126,236 178,236 152,306" fill="#ffffff" stroke="#111" stroke-width="4"/>
      <polygon points="146,240 158,240 162,334 152,350 142,334" fill="#2563eb" stroke="#111" stroke-width="3"/>
      <rect x="176" y="272" width="22" height="14" rx="2" fill="#dc2626" stroke="#111" stroke-width="2"/><rect x="176" y="272" width="10" height="7" fill="#1d4ed8"/>`,
    "suit-black-red": `
      <path d="M94,246 C94,224 210,224 210,246 L220,382 C220,398 84,398 84,382 Z" fill="#18181b" stroke="#111" stroke-width="6"/>
      <polygon points="126,236 178,236 152,306" fill="#f8fafc" stroke="#111" stroke-width="4"/>
      <polygon points="146,240 158,240 162,334 152,350 142,334" fill="#991b1b" stroke="#111" stroke-width="3"/>`,
    "mao-suit": `
      <path d="M92,246 C92,224 212,224 212,246 L222,382 C222,398 82,398 82,382 Z" fill="#1f2937" stroke="#111" stroke-width="6"/>
      <rect x="132" y="226" width="40" height="24" rx="6" fill="#111827" stroke="#111" stroke-width="4"/>
      <line x1="152" y1="250" x2="152" y2="386" stroke="#111" stroke-width="4"/>
      <circle cx="152" cy="276" r="5" fill="#4b5563"/><circle cx="152" cy="312" r="5" fill="#4b5563"/><circle cx="152" cy="348" r="5" fill="#4b5563"/>`,
    "olive-tee": `
      <path d="M96,246 C96,226 208,226 208,246 L218,382 C218,398 86,398 86,382 Z" fill="#4d5d3b" stroke="#111" stroke-width="6"/>
      <path d="M126,234 Q152,258 178,234" fill="none" stroke="#2f3a23" stroke-width="6"/>
      <rect x="172" y="274" width="26" height="16" rx="2" fill="#facc15" stroke="#111" stroke-width="2"/><rect x="172" y="274" width="26" height="8" fill="#2563eb"/>`,
    "modi-kurta": `
      <path d="M94,246 C94,224 210,224 210,246 L220,382 C220,398 84,398 84,382 Z" fill="#f8fafc" stroke="#111" stroke-width="6"/>
      <path d="M102,242 L138,242 L138,388 L92,388 Z" fill="#f59e0b" stroke="#111" stroke-width="4.5"/>
      <path d="M166,242 L202,242 L212,388 L166,388 Z" fill="#f59e0b" stroke="#111" stroke-width="4.5"/>`,
    "red-dress": `
      <path d="M98,246 C98,226 206,226 206,246 L222,384 C222,398 82,398 82,384 Z" fill="#b91c1c" stroke="#111" stroke-width="6"/>
      <path d="M124,238 Q152,262 180,238" fill="none" stroke="#7f1d1d" stroke-width="5"/>`,
    "kamala-suit": `
      <path d="M96,246 C96,226 208,226 208,246 L218,382 C218,398 86,398 86,382 Z" fill="#1e293b" stroke="#111" stroke-width="6"/>
      <path d="M126,238 Q152,272 178,238" fill="#f8fafc" stroke="#111" stroke-width="4"/>
      <g fill="#ffffff" stroke="#64748b" stroke-width="2"><circle cx="132" cy="248" r="5"/><circle cx="142" cy="254" r="5"/><circle cx="152" cy="256" r="5"/><circle cx="162" cy="254" r="5"/><circle cx="172" cy="248" r="5"/></g>`,
    "merkel-blazer": `
      <path d="M94,246 C94,224 210,224 210,246 L220,382 C220,398 84,398 84,382 Z" fill="#e11d48" stroke="#111" stroke-width="6"/>
      <line x1="152" y1="242" x2="152" y2="386" stroke="#111" stroke-width="4"/>
      <circle cx="152" cy="276" r="5" fill="#111"/><circle cx="152" cy="312" r="5" fill="#111"/><circle cx="152" cy="348" r="5" fill="#111"/>`,
    "black-jacket": `
      <path d="M96,246 C96,224 208,224 208,246 L218,382 C218,398 86,398 86,382 Z" fill="#1c1e24" stroke="#111" stroke-width="6"/>
      <path d="M130,236 L152,282 L174,236 Z" fill="#2e3340" stroke="#111" stroke-width="4"/>`,
    "hoodie-dark": `
      <path d="M96,246 C96,224 208,224 208,246 L218,382 C218,398 86,398 86,382 Z" fill="#18181b" stroke="#111" stroke-width="6"/>
      <line x1="138" y1="252" x2="138" y2="298" stroke="#e4e4e7" stroke-width="4" stroke-linecap="round"/>
      <line x1="166" y1="252" x2="166" y2="298" stroke="#e4e4e7" stroke-width="4" stroke-linecap="round"/>`,
    "suit-grey": `
      <path d="M94,246 C94,224 210,224 210,246 L220,382 C220,398 84,398 84,382 Z" fill="#374151" stroke="#111" stroke-width="6"/>
      <polygon points="126,236 178,236 152,306" fill="#f8fafc" stroke="#111" stroke-width="4"/>
      <polygon points="146,240 158,240 162,334 152,350 142,334" fill="#dc2626" stroke="#111" stroke-width="3"/>`,
    "suit-navy": `
      <path d="M96,246 C96,224 208,224 208,246 L218,382 C218,398 86,398 86,382 Z" fill="#1e3a5f" stroke="#111" stroke-width="6"/>
      <polygon points="126,236 178,236 152,306" fill="#fff" stroke="#111" stroke-width="4"/>
      <polygon points="146,240 158,240 162,334 152,350 142,334" fill="#eab308" stroke="#111" stroke-width="3"/>`,
    "white-shirt": `
      <path d="M96,246 C96,224 208,224 208,246 L218,382 C218,398 86,398 86,382 Z" fill="#f8fafc" stroke="#111" stroke-width="6"/>
      <polygon points="146,240 158,240 162,326 152,340 142,326" fill="#6366f1" stroke="#111" stroke-width="3"/>`
  };

  // Đợt 1: 15 Chính trị gia + Archetypes phổ thông
  const CAST = {
    trump:      { name: "Donald Trump",       face: "square", hair: "trump",     outfit: "trump-suit",     skin: "#f9b572", skinDark: "#c96b2b", brows: "#c98a1e", eyeColor: "#1d4ed8", goggle: true,  jowl: true,  point: true },
    biden:      { name: "Joe Biden",          face: "slim",   hair: "biden",     outfit: "suit-us-blue",   skin: "#f4cbb0", skinDark: "#c99778", brows: "#cbd5e1", eyeColor: "#2563eb", wrinkles: true },
    obama:      { name: "Barack Obama",       face: "slim",   hair: "obama",     outfit: "suit-us-blue",   skin: "#b87a52", skinDark: "#7d4d2f", brows: "#18181b", bigEars: true },
    putin:      { name: "Vladimir Putin",     face: "oval",   hair: "putin",     outfit: "suit-black-red", skin: "#f2cfb4", skinDark: "#c6997a", brows: "#94846b", eyeColor: "#64748b", narrowEyes: true },
    xi:         { name: "Tập Cận Bình",       face: "round",  hair: "xi",        outfit: "mao-suit",       skin: "#f3c79e", skinDark: "#cb9567", brows: "#18181b", narrowEyes: true },
    kim:        { name: "Kim Jong Un",        face: "round",  hair: "kim",       outfit: "mao-suit",       skin: "#f4ccaa", skinDark: "#ce9d74", brows: "#111111", jowl: true, narrowEyes: true },
    zelensky:   { name: "Volodymyr Zelensky", face: "oval",   hair: "zelensky",  outfit: "olive-tee",      skin: "#f0c29c", skinDark: "#c48f68", brows: "#3b281c", beard: "stubble" },
    macron:     { name: "Emmanuel Macron",    face: "slim",   hair: "macron",    outfit: "suit-us-blue",   skin: "#f5ccb0", skinDark: "#ca9978", brows: "#5c3d28", eyeColor: "#2563eb" },
    netanyahu:  { name: "Benjamin Netanyahu", face: "square", hair: "netanyahu", outfit: "suit-us-blue",   skin: "#efc2a0", skinDark: "#c48d68", brows: "#64748b", jowl: true },
    modi:       { name: "Narendra Modi",      face: "oval",   hair: "modi",      outfit: "modi-kurta",     skin: "#d89c6f", skinDark: "#a66c42", brows: "#cbd5e1", beard: "modiWhite", glasses: true },
    melania:    { name: "Melania Trump",      face: "heart",  hair: "melania",   outfit: "red-dress",      skin: "#f4cca8", skinDark: "#d09b72", brows: "#5c3a1e", lashes: true },
    kamala:     { name: "Kamala Harris",      face: "heart",  hair: "kamala",    outfit: "kamala-suit",    skin: "#c98b5e", skinDark: "#965d37", brows: "#1f1614", lashes: true },
    elon:       { name: "Elon Musk",          face: "square", hair: "elon",      outfit: "black-jacket",   skin: "#f3c79e", skinDark: "#cc966b", brows: "#4a3121" },
    vance:      { name: "JD Vance",           face: "square", hair: "vance",     outfit: "trump-suit",     skin: "#f4cbb0", skinDark: "#c99575", brows: "#3f2718", eyeColor: "#2563eb", beard: "fullBrown" },
    merkel:     { name: "Angela Merkel",      face: "round",  hair: "merkel",    outfit: "merkel-blazer",  skin: "#f5cfb4", skinDark: "#ce9e7d", brows: "#8c6943", jowl: true },
    // Archetypes & Tech
    jensen:     { name: "Jensen Huang",       face: "oval",   hair: "tech-grey", outfit: "black-jacket",   skin: "#f2c69c", skinDark: "#c89368", glasses: true },
    trader:     { name: "Trader Crypto",      face: "oval",   hair: "ceo-brown", outfit: "hoodie-dark",    skin: "#f3c79e", skinDark: "#d0986c", headphones: true },
    ceo:        { name: "CEO",                face: "oval",   hair: "ceo-brown", outfit: "suit-navy",      skin: "#f3c79e", skinDark: "#d0986c" },
    politician: { name: "Chính trị gia",      face: "square", hair: "biden",     outfit: "suit-grey",      skin: "#f3c79e", skinDark: "#d0986c", glasses: true },
    security:   { name: "Bảo vệ",             face: "square", hair: "security-cap", outfit: "suit-navy",   skin: "#e8b992", skinDark: "#bd8b63" },
    robot:      { name: "Robot AI",           type: "robot" }
  };

  let uid = 0;
  function renderCastCharacter(containerId, raw) {
    uid++;
    const el = document.getElementById(containerId);
    if (!el) return;
    const base = raw.cast ? (CAST[raw.cast] || {}) : {};
    const o = Object.assign({}, base, raw);

    if (o.type === "robot") {
      const price = o.price || "$0.00";
      el.innerHTML = `<svg viewBox="0 0 320 440" width="100%" height="100%">
        <g stroke="#111" stroke-width="6">
          <line x1="160" y1="36" x2="160" y2="70"/><circle cx="160" cy="28" r="10" fill="#ef4444"/>
          <rect x="88" y="70" width="144" height="114" rx="24" fill="#f1f5f9"/>
          <rect x="106" y="88" width="108" height="78" rx="12" fill="#0f172a"/>
          <path d="M122,130 Q136,112 150,130" fill="none" stroke="#4ade80" stroke-width="5" stroke-linecap="round"/>
          <path d="M170,130 Q184,112 198,130" fill="none" stroke="#4ade80" stroke-width="5" stroke-linecap="round"/>
          <rect x="106" y="200" width="108" height="145" rx="18" fill="#e2e8f0"/>
          <rect x="118" y="236" width="84" height="44" rx="6" fill="#18181b"/>
          <text x="160" y="268" text-anchor="middle" font-family="IBM Plex Mono" font-size="22" font-weight="700" fill="#ef4444" stroke="none">${price}</text>
          <line x1="136" y1="345" x2="132" y2="418" stroke-linecap="round"/><line x1="184" y1="345" x2="188" y2="418" stroke-linecap="round"/>
        </g></svg>`;
      return;
    }

    const skin = o.skin || "#f3c79e", skinDark = o.skinDark || "#c99266";
    const brow = o.brows || "#18181b";
    const eyeC = o.eyeColor || "#18181b";
    const flip = o.flip ? "scale(-1,1) translate(-304,0)" : "";
    const facePath = FACE_SHAPES[o.face] || FACE_SHAPES.oval;
    const earRx = o.bigEars ? 18 : 11, earRy = o.bigEars ? 26 : 18;
    const goggle = o.goggle ? `<ellipse cx="120" cy="144" rx="24" ry="16" fill="#fde3c8" opacity="0.52"/><ellipse cx="184" cy="144" rx="24" ry="16" fill="#fde3c8" opacity="0.52"/>` : "";
    const jowl = o.jowl ? `<path d="M116,216 C118,240 186,240 188,216 Z" fill="${skinDark}" stroke="#111" stroke-width="4.5"/>` : "";
    const wrinkles = o.wrinkles ? `<path d="M118,96 Q152,90 186,96" fill="none" stroke="${skinDark}" stroke-width="3" opacity="0.65"/>` : "";
    const beard = o.beard ? (BEARDS[o.beard] || "") : "";
    const gl = o.glasses ? `<g stroke="#111" stroke-width="4" fill="rgba(255,255,255,0.2)"><rect x="96" y="126" width="46" height="30" rx="8"/><rect x="162" y="126" width="46" height="30" rx="8"/><line x1="142" y1="140" x2="162" y2="140"/></g>` : "";
    const hp = o.headphones ? `<g stroke="#111" stroke-width="5"><path d="M62,132 C62,48 242,48 242,132" fill="none" stroke="#334155" stroke-width="10"/><rect x="46" y="112" width="22" height="52" rx="10" fill="#ef4444"/><rect x="236" y="112" width="22" height="52" rx="10" fill="#ef4444"/></g>` : "";
    const rightArm = o.point
      ? `<g class="arm-r"><path d="M206,266 Q252,282 270,248" fill="none" stroke="#111" stroke-width="8" stroke-linecap="round"/><circle cx="272" cy="242" r="12" fill="${skin}" stroke="#111" stroke-width="4"/><line x1="274" y1="230" x2="282" y2="208" stroke="#111" stroke-width="6" stroke-linecap="round"/></g>`
      : `<g class="arm-r"><path d="M206,266 Q246,300 254,344" fill="none" stroke="#111" stroke-width="7.5" stroke-linecap="round"/><circle cx="254" cy="348" r="11" fill="${skin}" stroke="#111" stroke-width="4"/></g>`;
    const eyRy = o.narrowEyes ? 7.5 : 10.5;

    el.innerHTML = `<svg viewBox="0 0 304 440" width="100%" height="100%">
      <defs><radialGradient id="csk${uid}" cx="38%" cy="34%" r="68%"><stop offset="0%" stop-color="${skin}"/><stop offset="70%" stop-color="${skin}"/><stop offset="100%" stop-color="${skinDark}"/></radialGradient></defs>
      <g class="char-flip"><g transform="${flip}">
        <g class="leg-l"><line x1="130" y1="382" x2="126" y2="430" stroke="#111" stroke-width="8" stroke-linecap="round"/></g>
        <g class="leg-r"><line x1="174" y1="382" x2="178" y2="430" stroke="#111" stroke-width="8" stroke-linecap="round"/></g>
        <g class="arm-l"><path d="M98,266 Q58,300 50,344" fill="none" stroke="#111" stroke-width="7.5" stroke-linecap="round"/><circle cx="50" cy="348" r="11" fill="${skin}" stroke="#111" stroke-width="4"/></g>
        ${rightArm}
        ${OUTFITS[o.outfit] || OUTFITS["suit-navy"]}
        <g class="head-group">
          <ellipse cx="68" cy="148" rx="${earRx}" ry="${earRy}" fill="${skin}" stroke="#111" stroke-width="5"/>
          <ellipse cx="236" cy="148" rx="${earRx}" ry="${earRy}" fill="${skin}" stroke="#111" stroke-width="5"/>
          ${jowl}
          <path d="${facePath}" fill="url(#csk${uid})" stroke="#111" stroke-width="6"/>
          ${goggle}${wrinkles}${beard}
          <path d="M150,144 L145,166 Q153,172 160,166" fill="none" stroke="#111" stroke-width="4" stroke-linecap="round"/>
          <!-- Expressions -->
          <g class="expr expr-neutral">
            <ellipse cx="120" cy="142" rx="14" ry="${eyRy}" fill="#fff" stroke="#111" stroke-width="3.8"/><circle cx="121" cy="142" r="4.5" fill="${eyeC}"/><circle cx="121" cy="142" r="2.2" fill="#111"/>
            <ellipse cx="184" cy="142" rx="14" ry="${eyRy}" fill="#fff" stroke="#111" stroke-width="3.8"/><circle cx="185" cy="142" r="4.5" fill="${eyeC}"/><circle cx="185" cy="142" r="2.2" fill="#111"/>
            <path d="M102,124 Q120,118 138,124" fill="none" stroke="${brow}" stroke-width="7" stroke-linecap="round"/>
            <path d="M166,124 Q184,118 202,124" fill="none" stroke="${brow}" stroke-width="7" stroke-linecap="round"/>
          </g>
          <g class="expr expr-happy" style="opacity:0;">
            <path d="M106,144 Q120,126 134,144" fill="none" stroke="#111" stroke-width="5" stroke-linecap="round"/>
            <path d="M170,144 Q184,126 198,144" fill="none" stroke="#111" stroke-width="5" stroke-linecap="round"/>
            <path d="M104,120 Q120,112 136,120" fill="none" stroke="${brow}" stroke-width="6.5" stroke-linecap="round"/>
            <path d="M168,120 Q184,112 200,120" fill="none" stroke="${brow}" stroke-width="6.5" stroke-linecap="round"/>
          </g>
          <g class="expr expr-smug" style="opacity:0;">
            <ellipse cx="120" cy="142" rx="15" ry="8" fill="#fff" stroke="#111" stroke-width="3.8"/><circle cx="122" cy="142" r="4.5" fill="${eyeC}"/><circle cx="122" cy="142" r="2.2" fill="#111"/>
            <ellipse cx="184" cy="142" rx="15" ry="8" fill="#fff" stroke="#111" stroke-width="3.8"/><circle cx="186" cy="142" r="4.5" fill="${eyeC}"/><circle cx="186" cy="142" r="2.2" fill="#111"/>
            <path d="M100,124 Q120,118 140,128" fill="none" stroke="${brow}" stroke-width="8" stroke-linecap="round"/>
            <path d="M164,128 Q184,118 204,124" fill="none" stroke="${brow}" stroke-width="8" stroke-linecap="round"/>
          </g>
          <g class="expr expr-shocked" style="opacity:0;">
            <circle cx="120" cy="140" r="16" fill="#fff" stroke="#111" stroke-width="4.2"/><circle cx="120" cy="140" r="4" fill="#111"/>
            <circle cx="184" cy="140" r="16" fill="#fff" stroke="#111" stroke-width="4.2"/><circle cx="184" cy="140" r="4" fill="#111"/>
            <path d="M100,114 Q120,104 140,116" fill="none" stroke="${brow}" stroke-width="7.5" stroke-linecap="round"/>
            <path d="M164,116 Q184,104 204,114" fill="none" stroke="${brow}" stroke-width="7.5" stroke-linecap="round"/>
          </g>
          <g class="expr expr-angry" style="opacity:0;">
            <path d="M104,138 L136,144 C134,154 108,154 104,138 Z" fill="#fff" stroke="#111" stroke-width="3.8"/><circle cx="121" cy="144" r="4" fill="#111"/>
            <path d="M200,138 L168,144 C170,154 196,154 200,138 Z" fill="#fff" stroke="#111" stroke-width="3.8"/><circle cx="183" cy="144" r="4" fill="#111"/>
            <line x1="100" y1="120" x2="140" y2="134" stroke="${brow}" stroke-width="9" stroke-linecap="round"/>
            <line x1="204" y1="120" x2="164" y2="134" stroke="${brow}" stroke-width="9" stroke-linecap="round"/>
          </g>
          ${gl}
          <!-- Mouths -->
          <g class="mouth mouth-smile"><path d="M134,190 Q152,202 170,190" fill="none" stroke="#111" stroke-width="4.8" stroke-linecap="round"/></g>
          <g class="mouth mouth-talk" style="opacity:0;"><ellipse cx="152" cy="193" rx="16" ry="13" fill="#7f1d1d" stroke="#111" stroke-width="4"/><rect x="140" y="182" width="24" height="7" rx="3" fill="#fff" stroke="#111" stroke-width="2"/></g>
          <g class="mouth mouth-open" style="opacity:0;"><ellipse cx="152" cy="194" rx="15" ry="18" fill="#7f1d1d" stroke="#111" stroke-width="4.5"/></g>
          <g class="mouth mouth-frown" style="opacity:0;"><path d="M132,198 Q152,182 172,198" fill="none" stroke="#111" stroke-width="5" stroke-linecap="round"/></g>
          ${HAIRS[o.hair] ?? ""}
          ${hp}
        </g>
      </g></g></svg>`;
  }

  global.CARTOON_CAST = CAST;
  global.renderCastCharacter = renderCastCharacter;
})(window);
