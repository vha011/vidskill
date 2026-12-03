import { useEffect, useMemo, useRef, useState } from "react";
import { listen } from "@tauri-apps/api/event";
import { getCurrentWebview } from "@tauri-apps/api/webview";
import { VOICES, type Voice } from "../data/catalog";
import { api, isTauri } from "../lib/api";
import CloneVoicePage from "./CloneVoicePage";

type ClonedVoice = { id: string; gender: string; description: string };

/** File kéo-thả được bàn giao sang tab Clone giọng qua state của VoiceStudio:
 *  CloneVoicePage luôn được giữ mounted nên nhận file qua prop `incomingFiles`. */

type Props = {
  selectedVoice: string | null;
  onChoose: (v: Voice) => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
  collapsed: boolean;
  onToggle: () => void;
  /** Chiều cao panel khi mở (px) — kéo cạnh trên để đổi, App lưu localStorage. */
  height: number;
  onHeightChange: (h: number) => void;
  /** Gọi lại khi giọng đổi để câu lệnh trong ô chat cập nhật theo. */
  onVoiceChanged?: (v: Voice) => void;
};

/**
 * Tầng 3 — Voice Studio: 25 giọng Việt Nam.
 * Lọc theo giới tính / vùng miền / sao / tìm kiếm tên.
 * Nghe thử bằng cách phát file .wav mẫu trong voice_samples/.
 */
export default function VoiceStudio({
  selectedVoice,
  onChoose,
  onToast,
  collapsed,
  onToggle,
  height,
  onHeightChange,
  onVoiceChanged,
}: Props) {
  const [gender, setGender] = useState<"Tất cả" | "Nam" | "Nữ">("Tất cả");
  const [region, setRegion] = useState<"Tất cả" | "Bắc" | "Trung" | "Nam">("Tất cả");
  const [starOnly, setStarOnly] = useState(false);
  const [q, setQ] = useState("");
  const audioRef = useRef<HTMLAudioElement>(null);
  const [playingId, setPlayingId] = useState<string | null>(null);

  // ---------- Giọng đã clone (qua clone_voice.py) ----------
  const [clones, setClones] = useState<ClonedVoice[]>([]);
  const [cloneOnly, setCloneOnly] = useState(false);
  const [sayingId, setSayingId] = useState<string | null>(null);
  const pathsRef = useRef<{ output: string } | null>(null);

  const loadClones = async () => {
    try {
      const r = await api.cloneVoice({ action: "list" });
      if (!r.ok) return;
      const data = JSON.parse(r.raw) as { voices?: ClonedVoice[] };
      setClones(Array.isArray(data.voices) ? data.voices : []);
    } catch {
      /* clone_voice.py chưa sẵn sàng — danh sách preset vẫn dùng được. */
    }
  };

  // Tab trong panel: "list" = lưới giọng, "clone" = form Upload Giọng Riêng.
  const [tab, setTab] = useState<"list" | "clone">("list");
  // File audio kéo-thả chờ bàn giao cho form clone (n tăng mỗi lần thả).
  const [dropFiles, setDropFiles] = useState<{ paths: string[]; n: number }>({ paths: [], n: 0 });
  // Job gen clone đang chạy (CloneVoicePage báo lên) — hiện chấm báo trên nút tab.
  const [cloneBusy, setCloneBusy] = useState(false);
  const tabRef = useRef(tab);
  tabRef.current = tab;
  const heightRef = useRef(height);
  heightRef.current = height;
  const collapsedRef = useRef(collapsed);
  collapsedRef.current = collapsed;

  /** Chuyển sang tab Clone giọng: mở panel nếu đang thu gọn và nới chiều cao cho vừa form. */
  const enterClone = () => {
    setTab("clone");
    if (collapsedRef.current) onToggle();
    if (heightRef.current < 500) onHeightChange(500);
  };

  useEffect(() => {
    void loadClones();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Cửa sổ clone giọng báo có giọng mới → nạp lại danh sách.
  useEffect(() => {
    if (!isTauri()) return;
    let un: (() => void) | undefined;
    let alive = true;
    listen("clone:changed", () => void loadClones())
      .then((u) => {
        if (alive) un = u;
        else u();
      })
      .catch(() => {});
    return () => {
      alive = false;
      un?.();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Kéo thả file audio vào cửa sổ app → bàn giao sang cửa sổ clone giọng và mở nó.
  useEffect(() => {
    if (!isTauri()) return;
    let un: (() => void) | undefined;
    let alive = true;
    getCurrentWebview()
      .onDragDropEvent((ev) => {
        if (ev.payload.type !== "drop") return;
        const audio = ev.payload.paths.filter((p) => /\.(wav|mp3|m4a|flac|ogg|webm)$/i.test(p));
        if (audio.length) {
          // Form clone luôn mounted: bàn giao qua prop, nó tự cộng file (kể cả
          // khi đang ở chính tab Clone). Đang ở tab khác thì chuyển sang Clone.
          setDropFiles((prev) => ({ paths: audio, n: prev.n + 1 }));
          if (tabRef.current === "clone") return;
          enterClone();
          onToast(`Đã nhận ${audio.length} file audio mẫu — tiếp tục ở tab Clone giọng.`);
        }
      })
      .then((u) => {
        if (alive) un = u;
        else u();
      })
      .catch(() => {});
    return () => {
      alive = false;
      un?.();
    };
  }, [onToast]);

  const cloneAsVoices: Voice[] = useMemo(
    () =>
      clones.map((c) => {
        // Metadata do trang Upload Giọng ghi vào description:
        // "{Giới tính} · Miền {vùng} · {Phong cách} · Mẫu:{…}→Đọc:{…} · {tốc độ}x"
        const parts = (c.description || "").split(" · ").map((s) => s.trim());
        const regionPart = parts.find((x) => x.startsWith("Miền "))?.replace("Miền ", "");
        const region = regionPart === "Bắc" || regionPart === "Trung" ? regionPart : "Nam";
        return {
          id: c.id,
          file: "",
          gender: c.gender === "Nam" || parts[0] === "Nam" ? "Nam" : "Nữ",
          region,
          style: c.description || "Giọng clone",
          star: false,
          num: 0,
          cloned: true,
        } as Voice;
      }),
    [clones],
  );

  /** Nghe thử giọng clone: phát file preview đã cache; chưa có mới sinh bằng `say` (chậm, nạp engine) rồi cache lại. */
  const previewClone = async (v: Voice) => {
    const a = audioRef.current;
    if (!a) return;
    if (playingId === v.id) {
      a.pause();
      setPlayingId(null);
      return;
    }
    try {
      if (!pathsRef.current) {
        const p = await api.getPaths();
        pathsRef.current = { output: p.output };
      }
      const safe = v.id.replace(/[^\p{L}\p{N}-]+/gu, "-");
      const out = `${pathsRef.current.output}\\clone-preview\\${safe}.wav`;
      // Cache: file nghe thử đã có sẵn (bản gen lúc clone ghi đúng đường này,
      // hoặc lần Play trước đã tạo) thì phát ngay — không tổng hợp lại.
      // Tổng hợp một lần tốn ~16 giây vì phải nạp engine + model từ đầu.
      let url: string | null = null;
      try {
        url = await api.videoUrl(out);
      } catch {
        url = null;
      }
      if (!url) {
        setSayingId(v.id);
        onToast("Đang tạo bản nghe thử… lần đầu hơi lâu, từ lần sau sẽ phát ngay.");
        const r = await api.cloneVoice({
          action: "say",
          name: v.id,
          text: "Xin chào, đây là giọng nói đã nhân bản của tôi.",
          outPath: out,
        });
        if (!r.ok) {
          onToast("Không tạo được bản nghe thử cho giọng clone.", "err");
          return;
        }
        url = await api.videoUrl(out);
      }
      a.src = url;
      await a.play();
      setPlayingId(v.id);
    } catch (e) {
      onToast(String(e), "err");
    } finally {
      setSayingId(null);
    }
  };

  const removeClone = async (v: Voice) => {
    if (!window.confirm(`Xoá giọng clone “${v.id}”?`)) return;
    try {
      const r = await api.cloneVoice({ action: "remove", name: v.id });
      if (!r.ok) {
        onToast("Không xoá được giọng clone.", "err");
        return;
      }
      onToast(`Đã xoá giọng clone “${v.id}”.`);
      await loadClones();
    } catch (e) {
      onToast(String(e), "err");
    }
  };

  const list = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return [...VOICES, ...cloneAsVoices].filter((v) => {
      if (v.cloned) {
        // Giọng clone không có vùng/giới tính tin cậy — chỉ lọc theo ô tìm kiếm.
        if (needle) {
          const hay = `${v.id} ${v.style}`.toLowerCase();
          if (!hay.includes(needle)) return false;
        }
        return true;
      }
      if (cloneOnly) return false;
      if (gender !== "Tất cả" && v.gender !== gender) return false;
      if (region !== "Tất cả" && v.region !== region) return false;
      if (starOnly && !v.star) return false;
      if (needle) {
        const hay = `${v.id} ${v.style} ${v.region} ${v.gender}`.toLowerCase();
        if (!hay.includes(needle)) return false;
      }
      return true;
    });
  }, [gender, region, starOnly, q, cloneOnly, cloneAsVoices]);

  // Dừng audio khi unmount
  useEffect(() => {
    return () => {
      audioRef.current?.pause();
    };
  }, []);

  const preview = async (v: Voice) => {
    const a = audioRef.current;
    if (!a) return;
    if (playingId === v.id) {
      a.pause();
      setPlayingId(null);
      return;
    }
    try {
      const url = await api.voiceUrl(v.file);
      if (!url) {
        onToast(`Không tìm thấy file mẫu: ${v.file}`, "err");
        return;
      }
      a.src = url;
      a.playbackRate = 1;
      await a.play();
      setPlayingId(v.id);
    } catch (e) {
      onToast(String(e), "err");
    }
  };

  const onAudioEnd = () => setPlayingId(null);

  // Kéo cạnh trên để đổi chiều cao panel (kéo lên = cao hơn); sàn 132 = đúng 1 dòng giọng
  const onResizeDown = (e: React.MouseEvent) => {
    e.preventDefault();
    const startY = e.clientY;
    const startH = height;
    const onMove = (ev: MouseEvent) =>
      onHeightChange(Math.max(132, Math.min(560, startH + startY - ev.clientY)));
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  };

  return (
    <section
      className={`voice-drawer${collapsed ? " collapsed" : ""}`}
      style={{ height: collapsed ? 40 : height }}
    >
      {!collapsed ? (
        <div
          className="panel-resize-h top"
          onMouseDown={onResizeDown}
          title="Kéo để đổi chiều cao panel giọng"
          role="separator"
          aria-orientation="horizontal"
        />
      ) : null}
      <div className="voice-head">
        <h3>Voice Studio</h3>
        <span className="count">
          {list.length}/{VOICES.length + clones.length} giọng
        </span>

        <span className="spacer" />

        <label className="voice-filter">
          <span>Giọng</span>
          <select
            value={gender}
            onChange={(e) => setGender(e.target.value as typeof gender)}
            title="Lọc giọng theo giới tính"
          >
            <option>Tất cả</option>
            <option>Nam</option>
            <option>Nữ</option>
          </select>
        </label>
        <label className="voice-filter">
          <span>Miền</span>
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value as typeof region)}
            title="Lọc giọng theo vùng miền"
          >
            <option>Tất cả</option>
            <option>Bắc</option>
            <option>Trung</option>
            <option>Nam</option>
          </select>
        </label>
        <button
          className={starOnly ? "primary" : "ghost"}
          onClick={() => setStarOnly((v) => !v)}
          title="Chỉ hiện giọng nổi bật"
        >
          ★ Sao
        </button>
        <button
          className={cloneOnly ? "primary" : "ghost"}
          onClick={() => setCloneOnly((v) => !v)}
          title="Chỉ hiện giọng đã clone"
        >
          Clone ({clones.length})
        </button>
        <button
          className="ghost"
          onClick={enterClone}
          title="Chuyển sang tab Clone giọng (Upload Giọng Riêng)"
        >
          ＋ Clone giọng
        </button>
        <input
          type="search"
          placeholder="Tìm giọng…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <button className="ghost icon-btn" onClick={onToggle} title="Thu gọn / mở rộng">
          {collapsed ? "▲" : "▼"}
        </button>
      </div>

      <div className="voice-body" style={{ display: collapsed ? "none" : undefined }}>
        <div className="voice-tabs" role="tablist" aria-label="Voice Studio">
          <button
            role="tab"
            aria-selected={tab === "list"}
            className={tab === "list" ? "active" : ""}
            onClick={() => setTab("list")}
          >
            Danh sách giọng
          </button>
          <button
            role="tab"
            aria-selected={tab === "clone"}
            className={tab === "clone" ? "active" : ""}
            onClick={enterClone}
          >
            🎙 Clone giọng
            {cloneBusy ? (
              <span className="clone-busy-dot" title="Đang gen giọng…">
                ●
              </span>
            ) : null}
          </button>
        </div>
        <div className="voice-clone-wrap" style={{ display: tab === "clone" ? undefined : "none" }}>
          <CloneVoicePage
            inPanel
            incomingFiles={dropFiles}
            onJobState={setCloneBusy}
            onDone={(voiceName) => {
              void loadClones();
              onToast(`Đã tạo giọng clone “${voiceName}” — đã có trong danh sách giọng.`);
            }}
          />
        </div>
        <div className="voice-grid" style={{ display: tab === "list" ? undefined : "none" }}>
          {list.length === 0 ? (
            <div className="dim" style={{ gridColumn: "1 / -1", padding: 14 }}>
              Không có giọng nào khớp bộ lọc. Bấm ★ Sao để bỏ lọc, hoặc xoá ô tìm kiếm.
            </div>
          ) : null}
          {list.map((v) => (
            <div key={v.id} className={`voice-item${selectedVoice === v.id ? " active" : ""}`}>
              <div className="v-main">
                <div className="v-name">
                  {v.star ? <span className="star">★</span> : null}
                  {v.id}
                </div>
                <div className="v-sub">
                  {v.cloned ? (
                    <>
                      <span className="g">Clone</span> · {v.style}
                    </>
                  ) : (
                    <>
                      <span className="g">{v.gender}</span> · {v.region} · {v.style}
                    </>
                  )}
                </div>
              </div>
              <div className="v-actions">
                <button
                  onClick={() => (v.cloned ? previewClone(v) : preview(v))}
                  title={`Nghe thử ${v.id}`}
                  disabled={sayingId === v.id}
                >
                  {sayingId === v.id ? "…" : playingId === v.id ? "⏸" : "▶"}
                </button>
                {v.cloned ? (
                  <button onClick={() => removeClone(v)} title={`Xoá giọng clone ${v.id}`}>
                    ✕
                  </button>
                ) : null}
                <button
                  className="primary"
                  onClick={() => {
                    onChoose(v);
                    onVoiceChanged?.(v);
                  }}
                  title="Chọn giọng này"
                >
                  Chọn
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      <audio ref={audioRef} onEnded={onAudioEnd} onPause={onAudioEnd} style={{ display: "none" }} />
    </section>
  );
}
