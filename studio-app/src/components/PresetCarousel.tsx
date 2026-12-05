import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { filterPresetsByName, PRESETS, type Preset, type ThemeOption } from "../data/catalog";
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
  /** Tăng mỗi lần người dùng bấm tải lại hình thẻ — ép PresetThumb remount để xin lại hình. */
  thumbVersion?: number;
  /** Gọi khi người dùng mở panel từ trạng thái thu gọn — App dùng để fetch lại showreels. */
  onExpand?: () => void;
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
 * Mỗi slot có danh sách ứng viên theo thứ tự ưu tiên: hình hiệu lực của preset
 * (URL từ Media Server khi server có hình — nạp thẳng, không qua lệnh local)
 * trước, hình local của chính preset đó sau. Hình local nạp qua `image_url`
 * (Paths đã dò lúc app khởi động), lỗi thì lùi về `video_url` theo đường dẫn
 * tuyệt đối. Ảnh lỗi lúc hiển thị thì slot tự lùi xuống ứng viên kế; hết ứng
 * viên mới hiện placeholder. Chỉ có 1 ảnh duy nhất thì lặp ở 2 slot với 2
 * điểm crop khác nhau (trên/dưới) để khung không trống phía dưới.
 */
function PresetThumb({ preset, repoPath }: { preset: Preset; repoPath: string | null }) {
  const local = PRESETS.find((p) => p.id === preset.id);
  const slotSources = useMemo(() => {
    const uniq = (xs: (string | undefined)[]) =>
      [...new Set(xs.map((s) => s?.trim()).filter((s): s is string => !!s))];
    return [
      uniq([preset.img, local?.img]),
      uniq([preset.img2 ?? preset.img, local?.img2 ?? local?.img]),
    ] as [string[], string[]];
  }, [preset.id, preset.img, preset.img2, local?.img, local?.img2]);
  const counts: [number, number] = [slotSources[0].length, slotSources[1].length];
  const rels = [...slotSources[0], ...slotSources[1]];
  const [slotUrls, setSlotUrls] = useState<string[][]>([[], []]);
  const [slotIdx, setSlotIdx] = useState<[number, number]>([0, 0]);

  useEffect(() => {
    let cancelled = false;
    setSlotUrls([[], []]);
    setSlotIdx([0, 0]);
    if (!rels.length) return;
    void (async () => {
      const out: (string | null)[] = [];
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
        out.push(u);
      }
      if (!cancelled) {
        const per = (list: (string | null)[]) => list.filter((u): u is string => !!u);
        setSlotUrls([per(out.slice(0, counts[0])), per(out.slice(counts[0]))]);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [slotSources, repoPath]);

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

  const singleImage = new Set(slotSources.flat()).size === 1;
  const renderSlot = (slot: 0 | 1) => {
    const url = slotUrls[slot][slotIdx[slot]];
    return (
      <div className="thumb-slot">
        {url ? (
          <img
            src={url}
            alt=""
            className={singleImage ? (slot === 0 ? "pos-top" : "pos-bottom") : undefined}
            onError={() =>
              setSlotIdx((cur) => {
                const next: [number, number] = [...cur];
                next[slot] += 1;
                return next;
              })
            }
          />
        ) : (
          <span
            className="thumb-fallback"
            style={{
              height: "100%",
              background: `linear-gradient(135deg, ${accent}40, ${accent}12)`,
              color: accent,
            }}
          >
            {initials}
          </span>
        )}
      </div>
    );
  };

  if (!rels.length) {
    return (
      <div className="preset-thumb" aria-hidden>
        <span
          className="thumb-fallback"
          style={{ background: `linear-gradient(135deg, ${accent}40, ${accent}12)`, color: accent }}
        >
          {initials}
        </span>
      </div>
    );
  }
  return (
    <div className="preset-thumb" aria-hidden>
      {renderSlot(0)}
      {renderSlot(1)}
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
  thumbVersion = 0,
  onExpand,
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

  // Ô tìm kiếm theo TÊN card: lọc trực tiếp khi gõ (khớp một phần, không
  // phân biệt hoa thường); xoá hết chữ thì hiện lại toàn bộ. Lọc giữ
  // nguyên thứ tự của danh sách gốc.
  const [query, setQuery] = useState("");
  const shown = useMemo(() => filterPresetsByName(presets, query), [presets, query]);
  useEffect(() => {
    setOffset(0);
  }, [query]);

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

  // Chuẩn hoá offset khi số preset (sau lọc) thay đổi
  useEffect(() => {
    setOffset((o) => (shown.length ? ((o % shown.length) + shown.length) % shown.length : 0));
  }, [shown.length]);

  const visible = useMemo(() => {
    const n = shown.length;
    if (!n) return [];
    return Array.from({ length: Math.min(count, n) }, (_, i) => shown[(offset + i) % n]);
  }, [offset, count, shown]);

  const step = useCallback(
    (dir: number) =>
      setOffset((o) => (shown.length ? (((o + dir) % shown.length) + shown.length) % shown.length : 0)),
    [shown.length],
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

  const toggleCollapsed = () => {
    // Mở panel (đang thu gọn -> mở): báo App fetch lại showreels để card
    // khớp dữ liệu server mới nhất, không chỉ nạp lúc khởi động.
    if (collapsed) onExpand?.();
    setCollapsed((c) => {
      writeLS(LS_COLLAPSED, c ? "0" : "1");
      return !c;
    });
  };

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
          {query.trim()
            ? `${shown.length}/${presets.length} preset khớp “${query.trim()}”`
            : `${presets.length} preset · ${themedCount} có theme · ${fixedCount} màu cố định`}
        </span>
        <span className="preset-search">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Tìm preset theo tên…"
            aria-label="Tìm preset theo tên"
          />
          {query ? (
            <button className="ghost icon-btn" onClick={() => setQuery("")} title="Xoá bộ lọc" aria-label="Xoá bộ lọc">
              ✕
            </button>
          ) : null}
        </span>
        <span className="spacer" />
        <span className="count-picker" role="group" aria-label="Số card hiển thị cùng lúc">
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
            {visible.length === 0 ? (
              <p className="hint" style={{ padding: "18px 6px" }}>
                Không có preset nào khớp “{query.trim()}” — xoá chữ trong ô tìm kiếm để hiện lại toàn bộ.
              </p>
            ) : null}
            {visible.map((p) => {
              const active = p.id === selectedId;
              const activeTheme = active ? p.themes?.find((t) => t.id === themeId) ?? null : null;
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
                  <PresetThumb key={`${p.id}|${p.img}|${p.img2 ?? ""}|${thumbVersion}`} preset={p} repoPath={repoPath} />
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
                          <button
                            key="__auto__"
                            className={`chip${active && !themeId ? " active" : ""}`}
                            title="Tự động xoay màu/vỏ chống trùng lặp giữa các video"
                            onClick={() => {
                              onSelect(p, null);
                              onThemeChange(null);
                            }}
                          >
                            ✦ Tự động
                          </button>
                          {p.themes.map((t) => (
                            <button
                              key={t.id}
                              className={`chip${active && themeId === t.id ? " active" : ""}`}
                              title={t.note ? `${t.name || t.id} — ${t.note}` : t.name || t.id}
                              onClick={() => {
                                onSelect(p, t);
                                onThemeChange(t);
                              }}
                            >
                              <span className="sw" style={{ background: t.accent || t.bg || "#8a8f98" }} />
                              {t.name || t.id}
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
