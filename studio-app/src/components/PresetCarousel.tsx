import { useEffect, useMemo, useRef, useState } from "react";
import { PRESETS, type Preset, type ThemeOption } from "../data/catalog";

export type PresetSelection = {
  preset: Preset;
  theme: ThemeOption | null;
};

type Props = {
  selectedId: string | null;
  themeId: string | null;
  onSelect: (p: Preset, theme: ThemeOption | null) => void;
  onThemeChange: (theme: ThemeOption | null) => void;
  /** Đẩy câu lệnh dựng sẵn (preset + giọng + thời lượng + theme) vào ô chat. */
  onPushToChat: () => void;
  canPush: boolean;
};

const THEMED_PRESETS = PRESETS.filter((p) => (p.themes?.length ?? 0) > 0);
const FIXED_PRESETS = PRESETS.filter((p) => (p.themes?.length ?? 0) === 0);

/**
 * Tầng 1 — thanh preset.
 * Duyệt ngang bằng ◀ ▶ (hoặc phím mũi tên), mỗi preset là một card.
 * Chọn theme bên dưới card (chỉ preset có theme).
 */
export default function PresetCarousel({
  selectedId,
  themeId,
  onSelect,
  onThemeChange,
  onPushToChat,
  canPush,
}: Props) {
  const [offset, setOffset] = useState(0);
  const stripRef = useRef<HTMLDivElement>(null);
  const [count, setCount] = useState(3);

  // Số card hiển thị co theo bề rộng cửa sổ (tối thiểu 1)
  useEffect(() => {
    const calc = () => {
      const w = window.innerWidth;
      setCount(w < 1000 ? 1 : w < 1300 ? 2 : w < 1700 ? 3 : 4);
    };
    calc();
    window.addEventListener("resize", calc);
    return () => window.removeEventListener("resize", calc);
  }, []);

  // Chuẩn hoá offset khi số preset thay đổi
  useEffect(() => {
    setOffset((o) => ((o % PRESETS.length) + PRESETS.length) % PRESETS.length);
  }, [PRESETS.length]);

  const visible = useMemo(() => {
    const n = PRESETS.length;
    return Array.from({ length: Math.min(count, n) }, (_, i) => PRESETS[(offset + i) % n]);
  }, [offset, count]);

  const step = (dir: number) =>
    setOffset((o) => ((o + dir) % PRESETS.length + PRESETS.length) % PRESETS.length);

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowLeft") {
      e.preventDefault();
      step(-1);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      step(1);
    }
  };

  return (
    <section className="preset-bar" aria-label="Chọn preset">
      <div className="preset-bar-head">
        <h2>Preset</h2>
        <span className="hint">
          {PRESETS.length} preset · {THEMED_PRESETS.length} có theme · {FIXED_PRESETS.length} màu cố định
        </span>
        <span className="spacer" />
        <span className="hint">
          <kbd>←</kbd> <kbd>→</kbd> để lướt
        </span>
        <button className="primary" onClick={onPushToChat} disabled={!canPush}>
          ➜ Đưa vào chat
        </button>
      </div>

      <div className="preset-carousel" ref={stripRef} tabIndex={0} onKeyDown={onKey}>
        <button className="nav" onClick={() => step(-1)} title="Preset trước (←)" aria-label="Preset trước">
          ◀
        </button>

        {visible.map((p) => {
          const active = p.id === selectedId;
          const activeTheme = active ? p.themes?.find((t) => t.id === themeId) ?? p.themes?.[0] ?? null : null;
          return (
            <article
              key={p.id}
              className={`preset-card${active ? " selected" : ""}`}
              onClick={() => onSelect(p, activeTheme)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(p, activeTheme);
                }
              }}
            >
              <div className="row-1">
                <span className="name" title={p.name}>
                  {p.name}
                </span>
                {p.badge ? <span className="badge">{p.badge}</span> : null}
                <span className="ratio">{p.ratio}</span>
              </div>

              <p className="desc" title={p.desc}>
                {p.desc}
              </p>

              <div className="meta">
                <span>{p.category.join(" · ")}</span>
                <span>{p.bestFor}</span>
              </div>

              {p.themes?.length ? (
                <div className="theme-row" onClick={(e) => e.stopPropagation()}>
                  <label>Theme</label>
                  <div className="chips">
                    {p.themes.map((t) => (
                      <button
                        key={t.id}
                        className={`chip${active && (themeId ?? p.themes?.[0]?.id) === t.id ? " active" : ""}`}
                        title={`${t.name} — ${t.note}`}
                        onClick={() => {
                          onSelect(p, t);
                          onThemeChange(t);
                        }}
                      >
                        <span className="sw" style={{ background: t.accent }} />
                        {t.name}
                      </button>
                    ))}
                  </div>
                </div>
              ) : p.fixedColors?.length ? (
                <div className="theme-row">
                  <label>Màu</label>
                  <div className="fixed-colors">
                    {p.fixedColors.map((c) => (
                      <span className="fc" key={c.hex}>
                        <span className="sw" style={{ background: c.hex }} />
                        {c.label}
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}
            </article>
          );
        })}

        <button className="nav" onClick={() => step(1)} title="Preset sau (→)" aria-label="Preset sau">
          ▶
        </button>
      </div>
    </section>
  );
}
