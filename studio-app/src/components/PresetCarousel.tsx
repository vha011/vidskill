import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { type Preset, type ThemeOption } from "../data/catalog";
import { api } from "../lib/api";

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
  /** Thư mục repo — dựng đường dẫn tuyệt đối cho ảnh thumbnail của preset. */
  repoPath: string | null;
};

const LS_COLLAPSED = "vidskill.presetCollapsed";
const LS_HEIGHT = "vidskill.presetHeight";
const LS_VISIBLE = "vidskill.presetVisibleCount";

const readLS = (k: string): string | null => {
  try {
    return localStorage.getItem(k);
  } catch {
    return null;
  }
};
const writeLS = (k: string, v: string) => {
  try {
    localStorage.setItem(k, v);
  } catch {
    /* bỏ qua */
  }
};

/**
 * Ảnh của card: khung cao nên xếp 2 screenshot dọc (mỗi ảnh 16:9 lấp nửa khung).
 * Preset có `img2` thì dùng 2 ảnh thật khác nhau; chỉ có 1 ảnh thì lặp chính ảnh
 * đó với 2 điểm crop khác nhau (trên/dưới) để khung không trống phía dưới.
 * Nạp ảnh qua lệnh `image_url` (dùng Paths đã dò lúc app khởi động, tương đối
 * theo repo); lỗi thì lùi về `video_url` theo đường dẫn tuyệt đối; cả hai đều
 * lỗi mới hiện placeholder chữ tắt.
 */
function PresetThumb({ preset, repoPath }: { preset: Preset; repoPath: string | null }) {
  const [urls, setUrls] = useState<string[]>([]);

  useEffect(() => {
    let cancelled = false;
    setUrls([]);
    const rels = [preset.img, preset.img2]
      .map((s) => s?.trim())
      .filter((s): s is string => !!s);
    if (!rels.length) return;
    void (async () => {
      const out: string[] = [];
      for (const rel of rels) {
        let u: string | null = null;
        if (/^https?:\/\//i.test(rel)) {
          u = rel;
        } else {
          try {
            u = await api.imageUrl(rel);
          } catch {
            u = null;
          }
          if (!u && repoPath) {
            const abs =
              /^[a-zA-Z]:[\\/]/.test(rel) || rel.startsWith("\\\\")
                ? rel
                : `${repoPath}\\${rel.replace(/\//g, "\\")}`;
            try {
              u = await api.videoUrl(abs);
            } catch {
              u = null;
            }
          }
        }
        if (u) out.push(u);
      }
      if (!cancelled && out.length) setUrls(out);
    })();
    return () => {
      cancelled = true;
    };
  }, [preset.img, preset.img2, repoPath]);

  const accent = preset.themes?.[0]?.accent ?? preset.fixedColors?.[0]?.hex ?? "#cbf73e";
  const initials =
    preset.name
      .replace(/\(.*?\)/g, "")
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((w) => w[0])
      .join("")
      .toUpperCase() || "◆";

  const repeated = urls.length === 1;
  return (
    <div className="preset-thumb" aria-hidden>
      {urls.length ? (
        <>
          <div className="thumb-slot">
            <img
              src={urls[0]}
              alt=""
              className={repeated ? "pos-top" : undefined}
              onError={() => setUrls([])}
            />
          </div>
          <div className="thumb-slot">
            <img
              src={urls[1] ?? urls[0]}
              alt=""
              className={repeated ? "pos-bottom" : undefined}
              onError={() => setUrls([])}
            />
          </div>
        </>
      ) : (
        <span
          className="thumb-fallback"
          style={{ background: `linear-gradient(135deg, ${accent}40, ${accent}12)`, color: accent }}
        >
          {initials}
        </span>
      )}
    </div>
  );
}

/**
 * Tầng 1 — thanh preset, thu gọn được và kéo đổi chiều cao được.
 * Duyệt bằng 2 nút ◀ ▶ ở góc phải trên (hoặc phím mũi tên trái/phải khi
 * không đang gõ và focus không nằm trong panel video), mỗi preset là một card
 * có ảnh bên trái, chữ bên phải. Chọn theme bên dưới card (chỉ preset có theme).
 */
export default function PresetCarousel({
  presets,
  selectedId,
  themeId,
  onSelect,
  onThemeChange,
  onPushToChat,
  canPush,
  repoPath,
}: Props) {
  const themedCount = useMemo(() => presets.filter((p) => (p.themes?.length ?? 0) > 0).length, [presets]);
  const fixedCount = presets.length - themedCount;
  const [offset, setOffset] = useState(0);
  const [count, setCount] = useState<number>(() => {
    const v = Number(readLS(LS_VISIBLE));
    // Mức hợp lệ 2–6; chưa có lựa chọn đã lưu thì mặc định 2.
    return [2, 3, 4, 5, 6].includes(v) ? v : 2;
  });
  const [collapsed, setCollapsed] = useState<boolean>(() => readLS(LS_COLLAPSED) === "1");
  const [barHeight, setBarHeight] = useState<number | null>(() => {
    const v = Number(readLS(LS_HEIGHT));
    const cap = Math.max(150, Math.round(window.innerHeight * 0.45));
    // Mặc định 300 khi chưa từng kéo: panel luôn có chiều cao CỐ ĐỊNH, không phình/xẹp
    // theo nội dung card khi lướt (trước đây null = cao theo nội dung → panel nhảy).
    return Number.isFinite(v) && v >= 130 ? Math.min(v, 480, cap) : Math.min(300, cap);
  });
  const barRef = useRef<HTMLElement>(null);

  // Số card hiển thị do user chọn ở header panel (2–6, mặc định 2), nhớ vào localStorage;
  // bề rộng mỗi card = bề rộng panel / số card (flex: 1 1 0 ở .preset-card)
  const changeVisible = (n: number) => {
    setCount(n);
    writeLS(LS_VISIBLE, String(n));
  };

  // Màn hình thấp: chiều cao panel đã lưu không được chiếm quá 45% chiều cao cửa sổ
  useEffect(() => {
    const onResize = () =>
      setBarHeight((h) => (h ? Math.min(h, Math.max(150, Math.round(window.innerHeight * 0.45))) : h));
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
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

  const step = useCallback(
    (dir: number) =>
      setOffset((o) => (presets.length ? (((o + dir) % presets.length) + presets.length) % presets.length : 0)),
    [presets.length],
  );

  // Phím mũi tên trái/phải lướt preset — bỏ qua khi đang gõ hoặc focus trong panel video (ở đó mũi tên là tua ±5s)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      const el = e.target as HTMLElement | null;
      if (
        el &&
        (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable)
      )
        return;
      if (el?.closest(".video-panel")) return;
      e.preventDefault();
      step(e.key === "ArrowLeft" ? -1 : 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [step]);

  const toggleCollapsed = () =>
    setCollapsed((c) => {
      writeLS(LS_COLLAPSED, c ? "0" : "1");
      return !c;
    });

  // Kéo cạnh dưới để đổi chiều cao panel; chỉ ghi localStorage khi thả chuột
  const onResizeDown = (e: React.MouseEvent) => {
    e.preventDefault();
    const startY = e.clientY;
    const startH = barHeight ?? barRef.current?.offsetHeight ?? 200;
    let last = startH;
    const onMove = (ev: MouseEvent) => {
      last = Math.max(130, Math.min(480, Math.round(window.innerHeight * 0.5), startH + ev.clientY - startY));
      setBarHeight(last);
    };
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
      writeLS(LS_HEIGHT, String(Math.round(last)));
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  };

  return (
    <section
      className={`preset-bar${collapsed ? " collapsed" : ""}`}
      aria-label="Chọn preset"
      ref={barRef}
      style={!collapsed && barHeight ? { height: barHeight } : undefined}
    >
      <div className="preset-bar-head">
        <h2>Preset</h2>
        <span className="hint">
          {presets.length} preset · {themedCount} có theme · {fixedCount} màu cố định
        </span>
        <span className="spacer" />
        <span className="count-picker" role="group" aria-label="Số card hiển thị cùng lúc">
          <span className="hint">Số card:</span>
          {[2, 3, 4, 5, 6].map((n) => (
            <button
              key={n}
              className={`count-frame${n === count ? " active" : ""}`}
              onClick={() => changeVisible(n)}
              aria-pressed={n === count}
              title={`Hiện ${n} card`}
            >
              {Array.from({ length: n }, (_, k) => (
                <span key={k} className="count-cell" />
              ))}
            </button>
          ))}
        </span>
        <button className="nav-lg" onClick={() => step(-1)} title="Preset trước (←)" aria-label="Preset trước">
          ◀
        </button>
        <button className="nav-lg" onClick={() => step(1)} title="Preset sau (→)" aria-label="Preset sau">
          ▶
        </button>
        <button className="primary" onClick={onPushToChat} disabled={!canPush}>
          ➜ Đưa vào chat
        </button>
        <button
          className="ghost icon-btn"
          onClick={toggleCollapsed}
          title={collapsed ? "Mở panel preset" : "Thu gọn panel preset"}
        >
          {collapsed ? "▼" : "▲"}
        </button>
      </div>

      {!collapsed ? (
        <>
          <div className="preset-carousel">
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
                  <PresetThumb preset={p} repoPath={repoPath} />
                  <div className="preset-main">
                    <div className="row-1">
                      <span className="name" title={p.name}>
                        {p.name}
                      </span>
                    </div>

                    <div className="sub-row">
                      {p.badge ? (
                        <span className="badge" title={p.badge}>
                          {p.badge}
                        </span>
                      ) : null}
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
                  </div>
                </article>
              );
            })}
          </div>
          <div
            className="panel-resize-h"
            onMouseDown={onResizeDown}
            title="Kéo để đổi chiều cao panel preset"
            role="separator"
            aria-orientation="horizontal"
          />
        </>
      ) : null}
    </section>
  );
}
