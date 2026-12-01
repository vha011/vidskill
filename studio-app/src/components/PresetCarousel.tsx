import { useEffect, useMemo, useRef, useState } from "react";
import { type Preset, type ThemeOption } from "../data/catalog";

export type PresetSelection = {
  preset: Preset;
  theme: ThemeOption | null;
};

type Props = {
  /** Danh sách preset hiệu lực (server showreels đã gộp với catalog local). */
  presets: Preset[];
  selectedId: string | null;
  themeId: string | null;
  onSelect: (p: Preset, theme: ThemeOption | null) => void;
  onThemeChange: (theme: ThemeOption | null) => void;
  /** Đẩy câu lệnh dựng sẵn (preset + giọng + thời lượng + theme) vào ô chat. */
  onPushToChat: () => void;
  canPush: boolean;
};


/**
 * Tầng 1 — thanh preset.
 * Duyệt ngang bằng ◀ ▶ (hoặc phím mũi tên), mỗi preset là một card.
 * Chọn theme bên dưới card (chỉ preset có theme).
 */
export default function PresetCarousel({
  presets,
  selectedId,
  themeId,
  onSelect,
  onThemeChange,
  onPushToChat,
  canPush,
}: Props) {
  const themedCount = useMemo(() => presets.filter((p) => (p.themes?.length ?? 0) > 0).length, [presets]);
  const fixedCount = presets.length - themedCount;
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
    setOffset((o) => (presets.length ? ((o % presets.length) + presets.length) % presets.length : 0));
  }, [presets.length]);

  const visible = useMemo(() => {
    const n = presets.length;
    if (!n) return [];
    return Array.from({ length: Math.min(count, n) }, (_, i) => presets[(offset + i) % n]);
  }, [offset, count, presets]);

  const step = (dir: number) =>
    setOffset((o) => (presets.length ? ((o + dir) % presets.length + presets.length) % presets.length : 0));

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
          {presets.length} preset · {themedCount} có theme · {fixedCount} màu cố định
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
