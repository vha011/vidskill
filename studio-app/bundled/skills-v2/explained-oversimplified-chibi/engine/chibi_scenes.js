/* OverSimplified Chibi Scene & Prop Renderer (9:16 & 16:9) */
(function () {
  const INK = '#1D1916';

  function mapDefs() {
    return `
      <defs>
        <radialGradient id="oceanGrad" cx="50%" cy="38%" r="72%">
          <stop offset="0%" stop-color="#6E9E9F"/>
          <stop offset="100%" stop-color="#436A6F"/>
        </radialGradient>
        <linearGradient id="skyDay" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#4A90D9"/>
          <stop offset="65%" stop-color="#9CD1F5"/>
          <stop offset="100%" stop-color="#F5E6C8"/>
        </linearGradient>
        <linearGradient id="skySunset" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#2B3A67"/>
          <stop offset="48%" stop-color="#D96B43"/>
          <stop offset="100%" stop-color="#F7C572"/>
        </linearGradient>
        <filter id="dropShadow" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="8" stdDeviation="8" flood-color="#000000" flood-opacity="0.34"/>
        </filter>
        <filter id="glowYellow" x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="8" result="blur"/>
          <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <pattern id="paperDots" width="28" height="28" patternUnits="userSpaceOnUse">
          <circle cx="4" cy="4" r="1.2" fill="rgba(255,255,255,0.08)"/>
          <circle cx="18" cy="18" r="1.0" fill="rgba(0,0,0,0.06)"/>
        </pattern>
      </defs>
    `;
  }

  function bgMapUsa(W, H, opts) {
    const cx = W / 2, cy = W < H ? H * 0.485 : H * 0.46;
    const sc = W < H ? 1.0 : 1.15;
    const hlColor = (opts && opts.highlight_color) || '#2563EB';
    const label = (opts && opts.map_label) || 'U.S.A.';
    return `
      <rect width="${W}" height="${H}" fill="url(#oceanGrad)"/>
      <rect width="${W}" height="${H}" fill="url(#paperDots)"/>
      <!-- Latitude / Longitude subtle vintage grid -->
      <g stroke="rgba(255,255,255,0.07)" stroke-width="1.5">
        ${Array.from({length: 8}, (_, i) => `<line x1="0" y1="${(i+1)*(H/8)}" x2="${W}" y2="${(i+1)*(H/8)}"/>`).join('')}
        ${Array.from({length: 6}, (_, i) => `<line x1="${(i+1)*(W/6)}" y1="0" x2="${(i+1)*(W/6)}" y2="${H}"/>`).join('')}
      </g>
      <!-- Surrounding North America context (Canada & Mexico) -->
      <g transform="translate(${cx},${cy}) scale(${sc})">
        <!-- Canada north -->
        <path d="M -520 -520 L 520 -520 L 520 -190 L 380 -150 L 210 -195 L 40 -185 L -260 -190 L -420 -220 L -520 -180 Z"
              fill="#B3AA84" stroke="#6E6648" stroke-width="2.5" opacity="0.88"/>
        <!-- Mexico south -->
        <path d="M -290 130 L -150 185 L -40 245 L 40 380 L 180 460 L -20 520 L -240 420 L -360 250 Z"
              fill="#AEA57E" stroke="#6E6648" stroke-width="2.5" opacity="0.88"/>
        <!-- Iconic USA Silhouette -->
        <g filter="url(#dropShadow)">
          <path class="usa-shape" d="M -420 -195 L -240 -190 L 35 -188 L 165 -165 L 255 -130 L 365 -165 L 435 -205 L 468 -145 L 415 -65 L 365 25 L 320 95 L 335 185 L 285 205 L 245 125 L 155 125 L 95 165 L 45 155 L -25 235 L -88 228 L -145 150 L -265 135 L -375 95 L -435 -25 L -445 -125 Z"
                fill="${hlColor}" stroke="#141414" stroke-width="4.5" stroke-linejoin="round"/>
          <!-- Internal subtle state lines -->
          <g stroke="rgba(255,255,255,0.22)" stroke-width="2" fill="none">
            <line x1="-240" y1="-190" x2="-230" y2="135"/>
            <line x1="-80" y1="-188" x2="-70" y2="215"/>
            <line x1="90" y1="-175" x2="95" y2="160"/>
            <line x1="230" y1="-135" x2="235" y2="125"/>
            <line x1="-425" y1="-45" x2="385" y2="-35"/>
            <line x1="-380" y1="65" x2="325" y2="75"/>
          </g>
          <!-- Highlighted Texas / Cattle Belt Glow -->
          ${opts && opts.cattle_belt ? `
          <path d="M -145 150 L -88 228 L -25 235 L 45 155 L 70 65 L -75 65 L -140 90 Z"
                fill="#DC2626" stroke="#141414" stroke-width="3.5" opacity="0.92"/>
          <text class="map-label" x="-40" y="155" text-anchor="middle" font-family="Georgia, serif" font-weight="700" font-size="30" fill="#FEF08A">TEXAS</text>
          ` : ''}
          <text class="map-label" x="15" y="-12" text-anchor="middle" font-family="Georgia, serif" font-weight="700" font-size="78" fill="rgba(255,255,255,0.82)" letter-spacing="8">${label}</text>
        </g>
      </g>
    `;
  }

  function bgRanchTexas(W, H) {
    const horizon = Math.round(H * 0.48);
    return `
      <rect width="${W}" height="${horizon}" fill="url(#skyDay)"/>
      <!-- Fluffy stylized clouds -->
      <g fill="#FFFFFF" opacity="0.88">
        <ellipse cx="${W*0.22}" cy="${H*0.14}" rx="120" ry="38"/>
        <ellipse cx="${W*0.28}" cy="${H*0.12}" rx="85" ry="36"/>
        <ellipse cx="${W*0.76}" cy="${H*0.20}" rx="140" ry="42"/>
        <ellipse cx="${W*0.82}" cy="${H*0.18}" rx="90" ry="36"/>
      </g>
      <!-- Distant rolling plains -->
      <path d="M 0 ${horizon} Q ${W*0.28} ${horizon-75} ${W*0.58} ${horizon-18} T ${W} ${horizon-42} L ${W} ${H} L 0 ${H} Z" fill="#6E9E49"/>
      <!-- Mid pasture -->
      <path d="M 0 ${horizon+60} Q ${W*0.35} ${horizon+10} ${W*0.7} ${horizon+70} T ${W} ${horizon+35} L ${W} ${H} L 0 ${H} Z" fill="#82B356"/>
      <!-- Red American Barn on horizon -->
      <g transform="translate(${W*0.66}, ${horizon-98}) scale(1.1)" filter="url(#dropShadow)">
        <polygon points="0,48 55,0 110,48 110,120 0,120" fill="#B91C1C" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>
        <polygon points="0,48 55,0 110,48 96,52 55,14 14,52" fill="#7F1D1D" stroke="${INK}" stroke-width="2.5"/>
        <rect x="34" y="68" width="42" height="52" fill="#991B1B" stroke="#FFFFFF" stroke-width="3.5"/>
        <line x1="34" y1="68" x2="76" y2="120" stroke="#FFFFFF" stroke-width="3"/>
        <line x1="76" y1="68" x2="34" y2="120" stroke="#FFFFFF" stroke-width="3"/>
      </g>
      <!-- Foreground dirt/grass ground -->
      <rect x="0" y="${H*0.62}" width="${W}" height="${H*0.38}" fill="#C7A678"/>
      <path d="M 0 ${H*0.62} Q ${W*0.5} ${H*0.59} ${W} ${H*0.62} L ${W} ${H*0.66} Q ${W*0.5} ${H*0.63} 0 ${H*0.66} Z" fill="#6D9B45"/>
      <!-- Wooden ranch fence -->
      <g stroke="#5C3A21" stroke-width="8" stroke-linecap="round">
        <line x1="0" y1="${H*0.56}" x2="${W}" y2="${H*0.56}"/>
        <line x1="0" y1="${H*0.595}" x2="${W}" y2="${H*0.595}"/>
        ${Array.from({length: 9}, (_, i) => `<line x1="${i*(W/8)+20}" y1="${H*0.535}" x2="${i*(W/8)+20}" y2="${H*0.625}" stroke-width="11"/>`).join('')}
      </g>
    `;
  }

  function bgBbqDiner(W, H) {
    const horizon = Math.round(H * 0.52);
    return `
      <rect width="${W}" height="${horizon}" fill="url(#skySunset)"/>
      <!-- Sun glow -->
      <circle cx="${W*0.5}" cy="${horizon-40}" r="140" fill="#FEF08A" opacity="0.35"/>
      <circle cx="${W*0.5}" cy="${horizon-40}" r="88" fill="#FDE047" opacity="0.72"/>
      <!-- Warm wooden backyard deck -->
      <rect x="0" y="${horizon}" width="${W}" height="${H-horizon}" fill="#8C5A3C"/>
      <g stroke="#6B4128" stroke-width="3">
        ${Array.from({length: 12}, (_, i) => `<line x1="0" y1="${horizon + i*75}" x2="${W}" y2="${horizon + i*75}"/>`).join('')}
      </g>
      <!-- American Flag Bunting at top -->
      <g transform="translate(0, 42)">
        <path d="M 0 0 Q ${W*0.25} 90 ${W*0.5} 18 Q ${W*0.75} 90 ${W} 0" fill="none" stroke="${INK}" stroke-width="4"/>
        ${[0.12, 0.25, 0.38, 0.62, 0.75, 0.88].map((f, idx) => `
          <polygon points="${W*f-32},28 ${W*f+32},28 ${W*f},96" fill="${idx%3===0?'#DC2626':idx%3===1?'#FFFFFF':'#2563EB'}" stroke="${INK}" stroke-width="3"/>
        `).join('')}
      </g>
      <!-- Classic Black Kettle BBQ Grill in center-back -->
      <g transform="translate(${W*0.5-110}, ${horizon-65})" filter="url(#dropShadow)">
        <!-- Smoke puffs -->
        <g class="bbq-smoke" fill="#FFFFFF" opacity="0.55">
          <circle cx="85" cy="-35" r="24"/><circle cx="115" cy="-65" r="32"/><circle cx="145" cy="-98" r="26"/>
        </g>
        <!-- Legs -->
        <line x1="65" y1="115" x2="45" y2="215" stroke="#1E293B" stroke-width="10" stroke-linecap="round"/>
        <line x1="155" y1="115" x2="175" y2="215" stroke="#1E293B" stroke-width="10" stroke-linecap="round"/>
        <circle cx="45" cy="215" r="14" fill="#334155" stroke="${INK}" stroke-width="3"/>
        <!-- Grill bowl -->
        <path d="M 22 45 L 198 45 C 194 122, 155 142, 110 142 C 65 142, 26 122, 22 45 Z" fill="#1F2937" stroke="${INK}" stroke-width="4"/>
        <!-- Glowing grill top & sizzling steaks -->
        <ellipse cx="110" cy="45" rx="88" ry="18" fill="#DC2626" stroke="${INK}" stroke-width="4"/>
        <ellipse cx="82" cy="42" rx="28" ry="11" fill="#7C2D12" stroke="${INK}" stroke-width="2.5"/>
        <ellipse cx="136" cy="44" rx="26" ry="10" fill="#9A3412" stroke="${INK}" stroke-width="2.5"/>
      </g>
    `;
  }

  function renderPropSvg(p) {
    const id = p.id;
    const x = p.x || 540, y = p.y || 900, sc = p.scale || 1;
    let inner = '';
    if (id === 'cow') {
      inner = `
        <ellipse cx="0" cy="54" rx="56" ry="12" fill="rgba(0,0,0,0.22)"/>
        <rect x="-48" y="-12" width="96" height="54" rx="22" fill="#FFFFFF" stroke="${INK}" stroke-width="3.6"/>
        <ellipse cx="-16" cy="8" rx="18" ry="13" fill="#292524"/>
        <ellipse cx="22" cy="22" rx="15" ry="11" fill="#292524"/>
        <rect x="-36" y="34" width="12" height="22" rx="4" fill="#FFFFFF" stroke="${INK}" stroke-width="3"/>
        <rect x="24" y="34" width="12" height="22" rx="4" fill="#FFFFFF" stroke="${INK}" stroke-width="3"/>
        <!-- Chibi cow head -->
        <ellipse cx="-52" cy="4" rx="28" ry="24" fill="#FFFFFF" stroke="${INK}" stroke-width="3.4"/>
        <ellipse cx="-52" cy="14" rx="20" ry="12" fill="#FBCFE8" stroke="${INK}" stroke-width="2.4"/>
        <circle cx="-60" cy="0" r="3.4" fill="${INK}"/><circle cx="-44" cy="0" r="3.4" fill="${INK}"/>
        <circle cx="-58" cy="14" r="2.2" fill="${INK}"/><circle cx="-46" cy="14" r="2.2" fill="${INK}"/>
        <path d="M -72 -12 Q -82 -26 -64 -20" fill="#FEF3C7" stroke="${INK}" stroke-width="2.6"/>
        <path d="M -32 -12 Q -22 -26 -40 -20" fill="#FEF3C7" stroke="${INK}" stroke-width="2.6"/>
      `;
    } else if (id === 'steak') {
      inner = `
        <g filter="url(#dropShadow)">
          <ellipse cx="0" cy="0" rx="68" ry="44" fill="#8B2E1E" stroke="${INK}" stroke-width="4.5"/>
          <ellipse cx="-4" cy="-5" rx="54" ry="33" fill="#B9412C"/>
          <circle cx="28" cy="-4" r="14" fill="#FEF3C7" stroke="${INK}" stroke-width="3"/>
          <path d="M -34 -14 L -6 14 M -14 -24 L 14 4 M -44 4 L -22 24" stroke="#45120A" stroke-width="5.5" stroke-linecap="round"/>
        </g>
      `;
    } else if (id === 'burger') {
      inner = `
        <g filter="url(#dropShadow)">
          <path d="M -52 0 C -52 -46, 52 -46, 52 0 Z" fill="#E69A3A" stroke="${INK}" stroke-width="4"/>
          <circle cx="-18" cy="-22" r="3.5" fill="#FEF3C7"/><circle cx="6" cy="-26" r="3.5" fill="#FEF3C7"/><circle cx="24" cy="-16" r="3.5" fill="#FEF3C7"/>
          <rect x="-56" y="-2" width="112" height="14" rx="7" fill="#4ADE80" stroke="${INK}" stroke-width="3"/>
          <rect x="-54" y="10" width="108" height="20" rx="8" fill="#6E351B" stroke="${INK}" stroke-width="3.5"/>
          <polygon points="-46,10 46,10 24,30 -16,30" fill="#FACC15" stroke="${INK}" stroke-width="2.5"/>
          <rect x="-50" y="28" width="100" height="20" rx="8" fill="#D98829" stroke="${INK}" stroke-width="4"/>
        </g>
      `;
    } else if (id === 'easel-board') {
      const txt = p.text || '124 KG / NĂM';
      const sub = p.sub || 'THỊT / NGƯỜI MỸ';
      const innerW = 396;
      const maxTxtW = innerW - 44; // >= 22px padding each side
      const txtSize = Math.max(28, Math.min(44, Math.floor(maxTxtW / Math.max(1, txt.length * 0.68))));
      const subSize = Math.max(18, Math.min(26, Math.floor(maxTxtW / Math.max(1, sub.length * 0.62))));
      inner = `
        <g filter="url(#dropShadow)" class="qa-box">
          <line x1="-145" y1="120" x2="-170" y2="275" stroke="#5C3D28" stroke-width="14" stroke-linecap="round"/>
          <line x1="145" y1="120" x2="170" y2="275" stroke="#5C3D28" stroke-width="14" stroke-linecap="round"/>
          <rect x="-170" y="135" width="340" height="16" fill="#4A301F"/>
          <rect x="-215" y="-125" width="430" height="255" rx="10" fill="#6E4930" stroke="#2D1C11" stroke-width="6"/>
          <rect class="qa-frame" x="-198" y="-108" width="${innerW}" height="221" fill="#EFE7D6"/>
          <text x="0" y="-42" text-anchor="middle" font-family="BeVietnamPro, sans-serif" font-weight="800" font-size="${subSize}" fill="#574E44">${sub}</text>
          <text x="0" y="32" text-anchor="middle" font-family="BeVietnamPro, sans-serif" font-weight="800" font-size="${txtSize}" fill="#DC2626">${txt}</text>
          <line x1="-130" y1="68" x2="130" y2="68" stroke="#DC2626" stroke-width="5" stroke-linecap="round"/>
        </g>
      `;
    } else if (id === 'stat-bars') {
      inner = `
        <g filter="url(#dropShadow)" class="qa-box">
          <rect class="qa-frame" x="-250" y="-170" width="500" height="340" rx="22" fill="rgba(20,24,30,0.88)" stroke="#FACC15" stroke-width="4"/>
          <text x="0" y="-120" text-anchor="middle" font-family="BeVietnamPro, sans-serif" font-weight="800" font-size="27" fill="#FACC15">TIÊU THỤ THỊT / NGƯỜI / NĂM</text>
          <!-- USA bar -->
          <text x="-215" y="-50" font-family="BeVietnamPro, sans-serif" font-weight="700" font-size="25" fill="#FFFFFF">Mỹ (USA)</text>
          <rect x="-215" y="-34" width="410" height="44" rx="10" fill="#EF4444" stroke="${INK}" stroke-width="3"/>
          <text x="175" y="-4" text-anchor="end" font-family="BeVietnamPro, sans-serif" font-weight="800" font-size="25" fill="#FFFFFF">~124 kg</text>
          <!-- World avg bar -->
          <text x="-215" y="52" font-family="BeVietnamPro, sans-serif" font-weight="700" font-size="25" fill="#CBD5E1">Trung bình Thế giới</text>
          <rect x="-215" y="68" width="150" height="44" rx="10" fill="#38BDF8" stroke="${INK}" stroke-width="3"/>
          <text x="-50" y="98" font-family="BeVietnamPro, sans-serif" font-weight="800" font-size="25" fill="#38BDF8">~43 kg</text>
          <text x="0" y="146" text-anchor="middle" font-family="BeVietnamPro, sans-serif" font-weight="700" font-size="21" fill="#FDE047">GẤP GẦN 3 LẦN MỨC TRUNG BÌNH!</text>
        </g>
      `;
    } else if (id === 'thought-bubble') {
      const txt = p.text || 'BBQ!!';
      const bSize = Math.max(22, Math.min(34, Math.floor(155 / Math.max(1, txt.length * 0.65))));
      inner = `
        <g filter="url(#dropShadow)" class="qa-box">
          <path class="qa-frame" d="M -85 40 C -122 40, -130 0, -98 -16 C -106 -52, -56 -70, -24 -48 C 4 -74, 72 -66, 80 -30 C 118 -24, 122 28, 82 40 Z"
                fill="#FFFFFF" stroke="${INK}" stroke-width="4"/>
          <circle cx="-16" cy="66" r="11" fill="#FFFFFF" stroke="${INK}" stroke-width="3.2"/>
          <circle cx="-32" cy="90" r="7" fill="#FFFFFF" stroke="${INK}" stroke-width="2.6"/>
          <text x="0" y="6" text-anchor="middle" font-family="BeVietnamPro, sans-serif" font-weight="800" font-size="${bSize}" fill="#DC2626">${txt}</text>
        </g>
      `;
    } else if (id === 'flag-usa') {
      inner = `
        <g filter="url(#dropShadow)">
          <line x1="-45" y1="-55" x2="-45" y2="65" stroke="#475569" stroke-width="7" stroke-linecap="round"/>
          <rect x="-42" y="-52" width="110" height="68" rx="4" fill="#FFFFFF" stroke="${INK}" stroke-width="3"/>
          <rect x="-42" y="-52" width="110" height="10" fill="#DC2626"/>
          <rect x="-42" y="-32" width="110" height="10" fill="#DC2626"/>
          <rect x="-42" y="-12" width="110" height="10" fill="#DC2626"/>
          <rect x="-42" y="6" width="110" height="10" fill="#DC2626"/>
          <rect x="-42" y="-52" width="48" height="38" fill="#1D4ED8"/>
          <circle cx="-28" cy="-40" r="2.5" fill="#FFFFFF"/><circle cx="-12" cy="-40" r="2.5" fill="#FFFFFF"/>
          <circle cx="-20" cy="-26" r="2.5" fill="#FFFFFF"/>
        </g>
      `;
    }
    return `<g transform="translate(${x},${y}) scale(${sc})"><g class="chibi-prop" data-prop-idx="${p._idx || 0}">${inner}</g></g>`;
  }

  window.renderChibiBackdrop = function (svgId, cfg, W, H) {
    const svg = document.getElementById(svgId);
    if (!svg) return;
    let bgHtml = '';
    const bg = cfg.bg || 'map-usa';
    if (bg === 'map-usa') bgHtml = bgMapUsa(W, H, cfg);
    else if (bg === 'ranch-texas') bgHtml = bgRanchTexas(W, H);
    else if (bg === 'bbq-diner') bgHtml = bgBbqDiner(W, H);
    else bgHtml = bgMapUsa(W, H, cfg);

    const propsHtml = (cfg.props || []).map((p, idx) => renderPropSvg({ ...p, _idx: idx })).join('');
    svg.innerHTML = `${mapDefs()}${bgHtml}<g class="props-layer">${propsHtml}</g>`;
  };
})();
