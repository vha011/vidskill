/* OverSimplified Chibi Modern Cast Library (18 Modern Professions + 7 Expressions + Stick Arms) */
(function () {
  const INK = '#1D1916';

  function handSvg(x, y, rot, skin) {
    return `<g transform="translate(${x},${y}) rotate(${rot || 0})">
      <ellipse cx="0" cy="0" rx="8.5" ry="7" fill="${skin || '#FFFFFF'}" stroke="${INK}" stroke-width="2.4"/>
      <circle cx="-5" cy="-4.5" r="3" fill="${skin || '#FFFFFF'}" stroke="${INK}" stroke-width="2"/>
    </g>`;
  }

  function stickArmSvg(pathD, hx, hy, rot, handColor) {
    return `<g class="arm-group">
      <path d="${pathD}" fill="none" stroke="${INK}" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/>
      ${handSvg(hx, hy, rot, handColor)}
    </g>`;
  }

  function baseBody(fill, shade) {
    return `
      <ellipse class="ground-shadow" cx="120" cy="216" rx="54" ry="11" fill="rgba(18,14,10,0.28)"/>
      <g class="body-group">
        <path d="M 84 114 C 74 140, 68 182, 70 206 C 72 215, 168 215, 170 206 C 172 182, 166 140, 156 114 Z"
              fill="${fill}" stroke="${INK}" stroke-width="3.6" stroke-linejoin="round"/>
        <path d="M 134 116 C 146 142, 150 182, 148 210 C 160 210, 168 208, 168 204 C 170 182, 164 140, 154 115 Z"
              fill="${shade || 'rgba(20,14,10,0.16)'}"/>
    `;
  }

  function allExpressionsSvg() {
    return `
      <g class="expr expr-happy" style="opacity:0">
        <ellipse cx="102" cy="84" rx="4.2" ry="4.8" fill="${INK}"/>
        <ellipse cx="138" cy="84" rx="4.2" ry="4.8" fill="${INK}"/>
        <path d="M 110 97 Q 120 105 130 97" fill="none" stroke="${INK}" stroke-width="3" stroke-linecap="round"/>
      </g>
      <g class="expr expr-neutral" style="opacity:0">
        <ellipse cx="102" cy="84" rx="4.2" ry="4.8" fill="${INK}"/>
        <ellipse cx="138" cy="84" rx="4.2" ry="4.8" fill="${INK}"/>
        <line x1="111" y1="99" x2="129" y2="99" stroke="${INK}" stroke-width="3" stroke-linecap="round"/>
      </g>
      <g class="expr expr-talk" style="opacity:0">
        <ellipse cx="102" cy="84" rx="4.2" ry="4.8" fill="${INK}"/>
        <ellipse cx="138" cy="84" rx="4.2" ry="4.8" fill="${INK}"/>
        <ellipse cx="120" cy="100" rx="7.5" ry="6.2" fill="#5A1515" stroke="${INK}" stroke-width="2.6"/>
        <ellipse cx="120" cy="103" rx="4.2" ry="2.4" fill="#F87171"/>
      </g>
      <g class="expr expr-smug" style="opacity:0">
        <ellipse cx="102" cy="85" rx="4.2" ry="4.6" fill="${INK}"/>
        <ellipse cx="138" cy="85" rx="4.2" ry="4.6" fill="${INK}"/>
        <path d="M 94 76 L 109 78" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>
        <path d="M 131 78 L 146 75" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>
        <path d="M 112 98 Q 123 103 132 95" fill="none" stroke="${INK}" stroke-width="3" stroke-linecap="round"/>
      </g>
      <g class="expr expr-angry" style="opacity:0">
        <ellipse cx="102" cy="86" rx="4.2" ry="4.6" fill="${INK}"/>
        <ellipse cx="138" cy="86" rx="4.2" ry="4.6" fill="${INK}"/>
        <path d="M 93 75 L 110 81" stroke="${INK}" stroke-width="3.2" stroke-linecap="round"/>
        <path d="M 147 75 L 130 81" stroke="${INK}" stroke-width="3.2" stroke-linecap="round"/>
        <path d="M 111 102 Q 120 95 129 102" fill="none" stroke="${INK}" stroke-width="3" stroke-linecap="round"/>
      </g>
      <g class="expr expr-worried" style="opacity:0">
        <ellipse cx="102" cy="85" rx="4.4" ry="5" fill="${INK}"/>
        <ellipse cx="138" cy="85" rx="4.4" ry="5" fill="${INK}"/>
        <path d="M 93 79 Q 102 74 110 76" fill="none" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>
        <path d="M 147 79 Q 138 74 130 76" fill="none" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>
        <path d="M 112 101 Q 120 96 128 101" fill="none" stroke="${INK}" stroke-width="2.8" stroke-linecap="round"/>
        <path d="M 155 68 Q 162 78 155 83 Q 148 78 155 68 Z" fill="#38BDF8" stroke="${INK}" stroke-width="2"/>
      </g>
      <g class="expr expr-shock_jaw" style="opacity:0">
        <ellipse cx="101" cy="78" rx="4.6" ry="5.4" fill="${INK}"/>
        <ellipse cx="139" cy="78" rx="4.6" ry="5.4" fill="${INK}"/>
        <path d="M 103 94 C 100 132, 102 162, 120 162 C 138 162, 140 132, 137 94 Z" fill="#450A0A" stroke="${INK}" stroke-width="3.2"/>
        <ellipse cx="120" cy="150" rx="11" ry="8" fill="#F87171"/>
      </g>
    `;
  }

  function headShell(skin, hairAndHatSvg) {
    return `
      <g class="head-group">
        <ellipse cx="120" cy="82" rx="47" ry="40" fill="${skin || '#FCE1C8'}" stroke="${INK}" stroke-width="3.6"/>
        <path d="M 142 46 A 47 40 0 0 1 142 118 A 34 38 0 0 0 142 46 Z" fill="rgba(130,75,45,0.14)"/>
        <ellipse cx="94" cy="94" rx="6" ry="3.5" fill="rgba(235,115,100,0.22)"/>
        <ellipse cx="146" cy="94" rx="6" ry="3.5" fill="rgba(235,115,100,0.22)"/>
        ${allExpressionsSvg()}
        ${hairAndHatSvg || ''}
      </g>
    `;
  }

  const ROLES = {
    ceo: {
      body: () => `
        ${baseBody('#1E2F4D')}
        <polygon points="106,118 134,118 120,164" fill="#FFFFFF" stroke="${INK}" stroke-width="2.4"/>
        <polygon points="116,120 124,120 126,158 120,168 114,158" fill="#D9383A" stroke="${INK}" stroke-width="2.2"/>
        <path d="M 104 118 L 94 140 L 106 146 L 118 166" fill="#2A4066" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/>
        <path d="M 136 118 L 146 140 L 134 146 L 122 166" fill="#2A4066" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/>
        <circle cx="120" cy="178" r="2.6" fill="#D4AF37"/><circle cx="120" cy="192" r="2.6" fill="#D4AF37"/>
        <g transform="translate(172,162)">
          <rect x="0" y="10" width="44" height="32" rx="5" fill="#6E4427" stroke="${INK}" stroke-width="2.8"/>
          <path d="M 14 10 L 14 4 Q 22 0 30 4 L 30 10" fill="none" stroke="${INK}" stroke-width="2.8"/>
          <rect x="18" y="22" width="8" height="6" rx="1" fill="#F2C94C" stroke="${INK}" stroke-width="1.8"/>
        </g>
        ${stickArmSvg('M 158 152 Q 178 156 192 166', 193, 168, 15)}
        </g>`,
      head: () => headShell('#FCE1C8', `<path d="M 73 78 C 72 44, 102 32, 134 36 C 156 38, 168 54, 167 78 C 156 60, 140 54, 118 56 C 98 58, 86 64, 73 78 Z" fill="#3B2B23" stroke="${INK}" stroke-width="3.2" stroke-linejoin="round"/>`)
    },
    'exec-woman': {
      body: () => `
        <path d="M 68 82 C 64 112, 72 128, 86 126 L 154 126 C 168 128, 176 112, 172 82 Z" fill="#4A2E20" stroke="${INK}" stroke-width="3.2"/>
        ${baseBody('#8E2438')}
        <polygon points="105,118 135,118 120,162" fill="#FFF8EE" stroke="${INK}" stroke-width="2.2"/>
        <g fill="#FFFFFF" stroke="${INK}" stroke-width="1.4">
          <circle cx="109" cy="123" r="3"/><circle cx="116" cy="126" r="3"/><circle cx="124" cy="126" r="3"/><circle cx="131" cy="123" r="3"/>
        </g>
        <path d="M 103 119 L 94 144 L 118 164" fill="#A62E45" stroke="${INK}" stroke-width="2.2"/>
        <path d="M 137 119 L 146 144 L 122 164" fill="#A62E45" stroke="${INK}" stroke-width="2.2"/>
        <rect x="26" y="132" width="32" height="42" rx="4" fill="#2D3748" stroke="${INK}" stroke-width="2.6"/>
        <rect x="30" y="137" width="24" height="30" rx="2" fill="#63B3ED"/>
        ${stickArmSvg('M 78 156 Q 60 162 48 154', 47, 154, -20)}
        </g>`,
      head: () => headShell('#FDE5CE', `<path d="M 72 78 C 72 44, 100 34, 124 35 C 152 36, 168 50, 168 78 C 154 62, 142 54, 128 54 C 110 54, 92 64, 72 78 Z" fill="#4A2E20" stroke="${INK}" stroke-width="3.2" stroke-linejoin="round"/>`)
    },
    dev: {
      body: () => `
        ${baseBody('#2B303A')}
        <path d="M 96 118 Q 120 132 144 118" fill="none" stroke="#454E5E" stroke-width="6" stroke-linecap="round"/>
        <line x1="110" y1="126" x2="108" y2="150" stroke="#E2E8F0" stroke-width="2.6" stroke-linecap="round"/>
        <line x1="130" y1="126" x2="132" y2="150" stroke="#E2E8F0" stroke-width="2.6" stroke-linecap="round"/>
        <text x="120" y="176" text-anchor="middle" font-family="monospace" font-weight="700" font-size="18" fill="#38BDF8">&lt;/&gt;</text>
        <rect x="86" y="114" width="14" height="18" rx="6" fill="#38BDF8" stroke="${INK}" stroke-width="2.4"/>
        <rect x="140" y="114" width="14" height="18" rx="6" fill="#38BDF8" stroke="${INK}" stroke-width="2.4"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <g fill="rgba(255,255,255,0.28)" stroke="${INK}" stroke-width="2.6">
          <circle cx="102" cy="84" r="12"/><circle cx="138" cy="84" r="12"/><line x1="114" y1="84" x2="126" y2="84"/>
        </g>
        <path d="M 73 74 C 70 46, 92 34, 118 35 C 142 32, 168 46, 167 74 C 154 58, 138 56, 128 60 L 122 52 L 112 60 C 96 54, 84 62, 73 74 Z" fill="#231F20" stroke="${INK}" stroke-width="3.2" stroke-linejoin="round"/>`)
    },
    doctor: {
      body: () => `
        ${baseBody('#FFFFFF', 'rgba(30,50,70,0.1)')}
        <polygon points="104,116 136,116 120,168" fill="#14B8A6" stroke="${INK}" stroke-width="2.2"/>
        <line x1="120" y1="168" x2="120" y2="210" stroke="${INK}" stroke-width="2.2"/>
        <path d="M 96 118 C 90 144, 100 162, 114 162" fill="none" stroke="#334155" stroke-width="3.4" stroke-linecap="round"/>
        <path d="M 144 118 C 150 144, 140 162, 126 162" fill="none" stroke="#334155" stroke-width="3.4" stroke-linecap="round"/>
        <circle cx="138" cy="176" r="7" fill="#94A3B8" stroke="${INK}" stroke-width="2.4"/>
        <rect x="84" y="156" width="22" height="18" rx="3" fill="#F1F5F9" stroke="${INK}" stroke-width="2"/>
        <path d="M 95 160 L 95 170 M 90 165 L 100 165" stroke="#EF4444" stroke-width="3"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 74 74 C 76 42, 102 36, 120 36 C 142 36, 164 46, 166 74 C 150 58, 134 54, 120 54 C 102 54, 88 58, 74 74 Z" fill="#5C4033" stroke="${INK}" stroke-width="3.2"/>
        <line x1="76" y1="62" x2="164" y2="62" stroke="#475569" stroke-width="3.2"/>
        <circle cx="120" cy="60" r="9" fill="#E2E8F0" stroke="${INK}" stroke-width="2.4"/>`)
    },
    engineer: {
      body: () => `
        ${baseBody('#F97316')}
        <polygon points="104,116 136,116 134,211 106,211" fill="#3B6EA5" stroke="${INK}" stroke-width="2.2"/>
        <rect x="74" y="164" width="32" height="10" fill="#D9F99D" stroke="${INK}" stroke-width="1.8"/>
        <rect x="134" y="164" width="32" height="10" fill="#D9F99D" stroke="${INK}" stroke-width="1.8"/>
        <rect x="72" y="186" width="34" height="10" fill="#D9F99D" stroke="${INK}" stroke-width="1.8"/>
        <rect x="134" y="186" width="34" height="10" fill="#D9F99D" stroke="${INK}" stroke-width="1.8"/>
        </g>`,
      head: () => headShell('#F5CFA8', `
        <path d="M 70 68 C 72 34, 96 24, 120 24 C 144 24, 168 34, 170 68 Z" fill="#FACC15" stroke="${INK}" stroke-width="3.4"/>
        <path d="M 62 68 Q 120 75 178 68 Q 178 60 168 62 Q 120 66 72 62 Q 62 60 62 68 Z" fill="#EAB308" stroke="${INK}" stroke-width="3"/>`)
    },
    police: {
      body: () => `
        ${baseBody('#1E3A5F')}
        <polygon points="108,116 132,116 120,148" fill="#1E293B" stroke="${INK}" stroke-width="2"/>
        <polygon points="96,144 102,148 100,156 92,156 90,148" fill="#FACC15" stroke="${INK}" stroke-width="2"/>
        <rect x="70" y="182" width="100" height="12" fill="#1F2937" stroke="${INK}" stroke-width="2.4"/>
        <rect x="113" y="181" width="14" height="14" rx="2" fill="#FACC15" stroke="${INK}" stroke-width="2"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 74 60 L 68 38 Q 120 24 172 38 L 166 60 Z" fill="#1E3A5F" stroke="${INK}" stroke-width="3.2"/>
        <rect x="74" y="54" width="92" height="10" fill="#0F172A" stroke="${INK}" stroke-width="2.6"/>
        <polygon points="120,38 125,44 123,51 117,51 115,44" fill="#FACC15" stroke="${INK}" stroke-width="1.8"/>`)
    },
    judge: {
      body: () => `
        ${baseBody('#222226')}
        <rect x="110" y="118" width="9" height="34" rx="2" fill="#FFFFFF" stroke="${INK}" stroke-width="2.2"/>
        <rect x="121" y="118" width="9" height="34" rx="2" fill="#FFFFFF" stroke="${INK}" stroke-width="2.2"/>
        </g>`,
      head: () => headShell('#FDE2C8', `
        <rect x="91" y="77" width="22" height="13" rx="3" fill="rgba(255,255,255,0.25)" stroke="${INK}" stroke-width="2.2"/>
        <rect x="127" y="77" width="22" height="13" rx="3" fill="rgba(255,255,255,0.25)" stroke="${INK}" stroke-width="2.2"/>
        <line x1="113" y1="83" x2="127" y2="83" stroke="${INK}" stroke-width="2.2"/>
        <path d="M 73 78 C 72 44, 96 34, 120 35 C 144 34, 168 44, 167 78 C 156 58, 142 54, 120 54 C 98 54, 84 58, 73 78 Z" fill="#9CA3AF" stroke="${INK}" stroke-width="3.2"/>`)
    },
    trader: {
      body: () => `
        ${baseBody('#374151')}
        <polygon points="102,116 138,116 120,154" fill="#FFFFFF" stroke="${INK}" stroke-width="2.2"/>
        <polygon points="116,118 124,118 125,152 120,160 115,152" fill="#16A34A" stroke="${INK}" stroke-width="2"/>
        <circle cx="120" cy="170" r="2.6" fill="#E5E7EB"/><circle cx="120" cy="186" r="2.6" fill="#E5E7EB"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 74 74 C 74 44, 100 34, 128 36 C 152 38, 168 50, 166 74 C 150 56, 126 52, 102 58 C 88 62, 80 68, 74 74 Z" fill="#4B3621" stroke="${INK}" stroke-width="3.2"/>
        <path d="M 164 80 Q 160 98 134 99" fill="none" stroke="#1F2937" stroke-width="2.6"/>`)
    },
    scientist: {
      body: () => `
        ${baseBody('#F8FAFC', 'rgba(30,50,70,0.1)')}
        <polygon points="106,116 134,116 120,152" fill="#7C3AED" stroke="${INK}" stroke-width="2.2"/>
        <line x1="120" y1="152" x2="120" y2="210" stroke="${INK}" stroke-width="2.2"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 70 76 L 64 56 L 80 54 L 84 36 L 104 42 L 120 26 L 136 42 L 156 36 L 160 54 L 176 56 L 170 76 C 154 60, 138 56, 120 56 C 102 56, 86 60, 70 76 Z" fill="#D1D5DB" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>
        <rect x="88" y="52" width="26" height="16" rx="7" fill="#38BDF8" stroke="${INK}" stroke-width="2.4"/>
        <rect x="126" y="52" width="26" height="16" rx="7" fill="#38BDF8" stroke="${INK}" stroke-width="2.4"/>
        <line x1="114" y1="60" x2="126" y2="60" stroke="${INK}" stroke-width="2.6"/>`)
    },
    chef: {
      body: () => `
        ${baseBody('#FFFFFF', 'rgba(30,25,20,0.1)')}
        <g fill="#334155">
          <circle cx="106" cy="146" r="3"/><circle cx="134" cy="146" r="3"/>
          <circle cx="106" cy="164" r="3"/><circle cx="134" cy="164" r="3"/>
          <circle cx="106" cy="182" r="3"/><circle cx="134" cy="182" r="3"/>
        </g>
        <path d="M 96 116 Q 120 132 144 116 L 132 134 L 120 128 L 108 134 Z" fill="#DC2626" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>
        <g transform="translate(178,118) rotate(12)">
          <rect x="6" y="18" width="5" height="38" rx="2" fill="#94A3B8" stroke="${INK}" stroke-width="2"/>
          <rect x="0" y="0" width="17" height="20" rx="3" fill="#CBD5E1" stroke="${INK}" stroke-width="2.2"/>
          <line x1="5" y1="5" x2="5" y2="15" stroke="${INK}" stroke-width="1.6"/>
          <line x1="12" y1="5" x2="12" y2="15" stroke="${INK}" stroke-width="1.6"/>
        </g>
        ${stickArmSvg('M 158 156 Q 172 158 182 152', 182, 152, 10)}
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 80 56 C 68 42, 78 24, 96 26 C 104 14, 136 14, 144 26 C 162 24, 172 42, 160 56 Z" fill="#FFFFFF" stroke="${INK}" stroke-width="3.2" stroke-linejoin="round"/>
        <rect x="80" y="50" width="80" height="14" rx="3" fill="#F8FAFC" stroke="${INK}" stroke-width="3"/>`)
    },
    pilot: {
      body: () => `
        ${baseBody('#172554')}
        <polygon points="106,116 134,116 120,158" fill="#FFFFFF" stroke="${INK}" stroke-width="2.2"/>
        <polygon points="116,118 124,118 125,152 120,158 115,152" fill="#0F172A" stroke="${INK}" stroke-width="2"/>
        <rect x="78" y="120" width="22" height="9" rx="2" fill="#1E293B" stroke="#FACC15" stroke-width="2.2"/>
        <rect x="140" y="120" width="22" height="9" rx="2" fill="#1E293B" stroke="#FACC15" stroke-width="2.2"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 88 76 Q 102 74 114 78 Q 112 94 98 94 Q 88 92 88 76 Z" fill="#0F172A" stroke="${INK}" stroke-width="2.4"/>
        <path d="M 152 76 Q 138 74 126 78 Q 128 94 142 94 Q 152 92 152 76 Z" fill="#0F172A" stroke="${INK}" stroke-width="2.4"/>
        <line x1="114" y1="79" x2="126" y2="79" stroke="${INK}" stroke-width="2.6"/>
        <path d="M 74 60 L 66 38 Q 120 24 174 38 L 166 60 Z" fill="#172554" stroke="${INK}" stroke-width="3.2"/>
        <rect x="74" y="54" width="92" height="9" fill="#FACC15" stroke="${INK}" stroke-width="2.4"/>`)
    },
    journalist: {
      body: () => `
        ${baseBody('#C2A378')}
        <polygon points="104,116 136,116 120,162" fill="#334155" stroke="${INK}" stroke-width="2.2"/>
        <rect x="108" y="152" width="24" height="16" rx="2" fill="#FFFFFF" stroke="${INK}" stroke-width="2"/>
        <rect x="111" y="155" width="18" height="5" fill="#EF4444"/>
        <g transform="translate(174,124)">
          <rect x="8" y="20" width="6" height="32" rx="2" fill="#334155" stroke="${INK}" stroke-width="2.2"/>
          <rect x="2" y="8" width="18" height="14" rx="2" fill="#EF4444" stroke="${INK}" stroke-width="2.2"/>
          <circle cx="11" cy="6" r="7" fill="#1E293B" stroke="${INK}" stroke-width="2.2"/>
        </g>
        ${stickArmSvg('M 158 156 Q 172 162 184 156', 184, 156, 5)}
        </g>`,
      head: () => headShell('#FCE1C8', `<path d="M 73 78 C 72 44, 100 34, 128 36 C 154 38, 168 52, 167 78 C 152 60, 134 52, 108 58 C 90 62, 82 70, 73 78 Z" fill="#6B3E26" stroke="${INK}" stroke-width="3.2"/>`)
    },
    farmer: {
      body: () => `
        ${baseBody('#D9483B')}
        <line x1="80" y1="140" x2="160" y2="140" stroke="#991B1B" stroke-width="2.5"/>
        <path d="M 86 144 L 154 144 L 166 208 C 166 213, 74 213, 74 208 Z" fill="#2563EB" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/>
        <rect x="92" y="118" width="12" height="30" fill="#2563EB" stroke="${INK}" stroke-width="2.2"/>
        <rect x="136" y="118" width="12" height="30" fill="#2563EB" stroke="${INK}" stroke-width="2.2"/>
        <circle cx="98" cy="146" r="3" fill="#FACC15" stroke="${INK}" stroke-width="1.4"/>
        <circle cx="142" cy="146" r="3" fill="#FACC15" stroke="${INK}" stroke-width="1.4"/>
        <rect x="106" y="160" width="28" height="20" rx="3" fill="#1D4ED8" stroke="${INK}" stroke-width="2"/>
        </g>`,
      head: () => headShell('#F3C69F', `
        <ellipse cx="120" cy="58" rx="64" ry="12" fill="#EAB308" stroke="${INK}" stroke-width="3.2"/>
        <path d="M 84 56 C 86 28, 154 28, 156 56 Z" fill="#FDE047" stroke="${INK}" stroke-width="3.2"/>
        <rect x="85" y="48" width="70" height="8" fill="#DC2626" stroke="${INK}" stroke-width="2"/>`)
    },
    shipper: {
      body: () => `
        ${baseBody('#EA580C')}
        <polygon points="108,116 132,116 120,136" fill="#FFFFFF" stroke="${INK}" stroke-width="2"/>
        <rect x="74" y="170" width="92" height="10" fill="#1E293B" stroke="${INK}" stroke-width="2"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 74 64 C 76 34, 164 34, 166 64 Z" fill="#EA580C" stroke="${INK}" stroke-width="3.2"/>
        <path d="M 116 62 L 182 62 Q 186 70 164 70 L 116 68 Z" fill="#C2410C" stroke="${INK}" stroke-width="2.8" stroke-linejoin="round"/>`)
    },
    professor: {
      body: () => `
        ${baseBody('#785A40')}
        <polygon points="106,116 134,116 120,158" fill="#FEF3C7" stroke="${INK}" stroke-width="2.2"/>
        <polygon points="108,120 120,126 108,132" fill="#B91C1C" stroke="${INK}" stroke-width="2"/>
        <polygon points="132,120 120,126 132,132" fill="#B91C1C" stroke="${INK}" stroke-width="2"/>
        <line x1="184" y1="146" x2="226" y2="82" stroke="#78350F" stroke-width="4" stroke-linecap="round"/>
        ${stickArmSvg('M 158 156 Q 174 154 184 146', 184, 146, -20)}
        </g>`,
      head: () => headShell('#FCE1C8', `
        <circle cx="102" cy="84" r="11" fill="rgba(255,255,255,0.28)" stroke="${INK}" stroke-width="2.4"/>
        <circle cx="138" cy="84" r="11" fill="rgba(255,255,255,0.28)" stroke="${INK}" stroke-width="2.4"/>
        <line x1="113" y1="84" x2="127" y2="84" stroke="${INK}" stroke-width="2.4"/>
        <path d="M 70 84 C 66 66, 76 58, 84 68 C 80 76, 78 82, 74 88 Z" fill="#9CA3AF" stroke="${INK}" stroke-width="2.6"/>
        <path d="M 170 84 C 174 66, 164 58, 156 68 C 160 76, 162 82, 166 88 Z" fill="#9CA3AF" stroke="${INK}" stroke-width="2.6"/>`)
    },
    citizen: {
      body: () => `
        ${baseBody('#0D9488')}
        <rect x="110" y="116" width="20" height="94" fill="#F8FAFC" stroke="${INK}" stroke-width="2"/>
        <path d="M 88 122 Q 84 162 90 198" fill="none" stroke="#1E293B" stroke-width="6" stroke-linecap="round"/>
        <path d="M 152 122 Q 156 162 150 198" fill="none" stroke="#1E293B" stroke-width="6" stroke-linecap="round"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <path d="M 74 64 C 76 34, 164 34, 166 64 Z" fill="#2563EB" stroke="${INK}" stroke-width="3.2"/>
        <path d="M 54 62 L 94 62 L 94 69 L 60 69 Q 52 69 54 62 Z" fill="#1D4ED8" stroke="${INK}" stroke-width="2.6"/>`)
    },
    worker: {
      body: () => `
        ${baseBody('#1D4ED8')}
        <line x1="120" y1="116" x2="120" y2="210" stroke="${INK}" stroke-width="2.4"/>
        <rect x="86" y="142" width="22" height="16" rx="2" fill="#1E40AF" stroke="${INK}" stroke-width="2"/>
        <rect x="132" y="142" width="22" height="16" rx="2" fill="#1E40AF" stroke="${INK}" stroke-width="2"/>
        <rect x="70" y="180" width="100" height="10" fill="#334155" stroke="${INK}" stroke-width="2.2"/>
        </g>`,
      head: () => headShell('#F5CFA8', `
        <path d="M 74 64 C 76 36, 164 36, 166 64 Z" fill="#334155" stroke="${INK}" stroke-width="3.2"/>
        <path d="M 118 62 L 178 62 Q 182 69 162 69 L 118 68 Z" fill="#1E293B" stroke="${INK}" stroke-width="2.6"/>`)
    },
    banker: {
      body: () => `
        ${baseBody('#18181B')}
        <polygon points="105,116 135,116 120,160" fill="#FFFFFF" stroke="${INK}" stroke-width="2.2"/>
        <polygon points="116,118 124,118 126,154 120,162 114,154" fill="#EAB308" stroke="${INK}" stroke-width="2"/>
        <path d="M 92 178 Q 106 190 120 178" fill="none" stroke="#FACC15" stroke-width="2.4"/>
        </g>`,
      head: () => headShell('#FCE1C8', `
        <circle cx="138" cy="84" r="11" fill="rgba(255,255,255,0.3)" stroke="#EAB308" stroke-width="2.6"/>
        <line x1="149" y1="88" x2="152" y2="112" stroke="#EAB308" stroke-width="1.8"/>
        <path d="M 74 76 C 74 42, 100 34, 126 36 C 152 38, 166 50, 166 76 C 150 58, 132 54, 110 56 C 92 58, 82 64, 74 76 Z" fill="#E5E7EB" stroke="${INK}" stroke-width="3.2"/>`)
    }
  };

  function extraPropArm(propName) {
    if (propName === 'steak') {
      return `
        <g transform="translate(168,128) rotate(-10)">
          <ellipse cx="26" cy="24" rx="28" ry="18" fill="#8B3A2B" stroke="${INK}" stroke-width="2.8"/>
          <ellipse cx="25" cy="21" rx="22" ry="13" fill="#B54834"/>
          <circle cx="38" cy="20" r="6" fill="#FEF3C7" stroke="${INK}" stroke-width="2"/>
          <path d="M 10 18 L 24 28 M 18 13 L 32 23" stroke="#4A1A10" stroke-width="2.8" stroke-linecap="round"/>
        </g>
        ${stickArmSvg('M 158 156 Q 174 160 184 152', 184, 152, 8)}
      `;
    }
    if (propName === 'burger') {
      return `
        <g transform="translate(166,126)">
          <path d="M 4 22 C 4 4, 46 4, 46 22 Z" fill="#E69A3A" stroke="${INK}" stroke-width="2.6"/>
          <rect x="2" y="21" width="46" height="6" rx="3" fill="#4ADE80" stroke="${INK}" stroke-width="2"/>
          <rect x="3" y="26" width="44" height="8" rx="3" fill="#6E351B" stroke="${INK}" stroke-width="2.2"/>
          <polygon points="8,26 42,26 34,34 16,34" fill="#FACC15"/>
          <rect x="4" y="34" width="42" height="9" rx="4" fill="#D98829" stroke="${INK}" stroke-width="2.4"/>
        </g>
        ${stickArmSvg('M 158 158 Q 172 164 184 158', 184, 158, 0)}
      `;
    }
    if (propName === 'pointer') {
      return `
        <line x1="184" y1="146" x2="232" y2="76" stroke="#78350F" stroke-width="4.2" stroke-linecap="round"/>
        ${stickArmSvg('M 158 156 Q 174 154 184 146', 184, 146, -20)}
      `;
    }
    if (propName === 'cash') {
      return `
        <g transform="translate(168,140) rotate(-8)">
          <rect x="0" y="8" width="42" height="22" rx="3" fill="#22C55E" stroke="${INK}" stroke-width="2.4"/>
          <rect x="0" y="0" width="42" height="22" rx="3" fill="#4ADE80" stroke="${INK}" stroke-width="2.4"/>
          <rect x="16" y="0" width="10" height="22" fill="#FEF08A" stroke="${INK}" stroke-width="1.8"/>
          <text x="21" y="16" text-anchor="middle" font-size="13" font-weight="700" fill="#14532D">$</text>
        </g>
        ${stickArmSvg('M 158 156 Q 172 162 184 158', 184, 158, 5)}
      `;
    }
    if (propName === 'wave') {
      return stickArmSvg('M 158 152 Q 182 132 192 104', 192, 104, -35);
    }
    return '';
  }

  window.renderChibiChar = function (containerId, cfg) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const role = ROLES[cfg.role] || ROLES.citizen;
    const flip = cfg.flip ? 'transform="translate(240,0) scale(-1,1)"' : '';
    el.innerHTML = `
      <svg viewBox="0 0 240 232" width="100%" height="100%" style="overflow:visible">
        <g class="char-root" ${flip}>
          ${role.body()}
          ${extraPropArm(cfg.hold)}
          ${role.head()}
        </g>
      </svg>
    `;
    const initExpr = cfg.expr || 'happy';
    const ex = el.querySelector('.expr-' + initExpr);
    if (ex) ex.style.opacity = '1';
  };
})();
