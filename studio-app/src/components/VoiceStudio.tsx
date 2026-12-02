import { useEffect, useMemo, useRef, useState } from "react";
import { getCurrentWebview } from "@tauri-apps/api/webview";
import { VOICES, type Voice } from "../data/catalog";
import { api, isTauri } from "../lib/api";

type ClonedVoice = { id: string; gender: string; description: string };

const baseName = (p: string) => p.split(/[\\/]/).pop() ?? p;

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
  const [showCloneForm, setShowCloneForm] = useState(false);
  const [cloneName, setCloneName] = useState("");
  const [cloneFiles, setCloneFiles] = useState<string[]>([]);
  const [cloning, setCloning] = useState(false);
  const [cloneLog, setCloneLog] = useState("");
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

  useEffect(() => {
    void loadClones();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Kéo thả file audio vào cửa sổ app → thêm vào danh sách file mẫu clone.
  useEffect(() => {
    if (!isTauri()) return;
    let un: (() => void) | undefined;
    let alive = true;
    getCurrentWebview()
      .onDragDropEvent((ev) => {
        if (ev.payload.type !== "drop") return;
        const audio = ev.payload.paths.filter((p) => /\.(wav|mp3|m4a|flac|ogg)$/i.test(p));
        if (audio.length) {
          setCloneFiles((prev) => [...prev, ...audio.filter((p) => !prev.includes(p))]);
          setShowCloneForm(true);
          onToast(`Đã nhận ${audio.length} file audio mẫu cho giọng clone.`);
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
      clones.map((c) => ({
        id: c.id,
        file: "",
        gender: c.gender === "Nam" ? "Nam" : "Nữ",
        region: "Nam",
        style: c.description || "Giọng clone",
        star: false,
        num: 0,
        cloned: true,
      })),
    [clones],
  );

  const pickFiles = async () => {
    try {
      const picked = await api.pickAudioFiles();
      if (picked.length) {
        setCloneFiles((prev) => [...prev, ...picked.filter((p) => !prev.includes(p))]);
      }
    } catch (e) {
      onToast(String(e), "err");
    }
  };

  const doClone = async () => {
    const name = cloneName.trim();
    if (!name) {
      onToast("Hãy đặt tên cho giọng clone.", "err");
      return;
    }
    if (cloneFiles.length === 0) {
      onToast("Hãy chọn ít nhất 1 file audio mẫu.", "err");
      return;
    }
    setCloning(true);
    setCloneLog("Đang nhân bản giọng…");
    try {
      const r = await api.cloneVoice(
        { action: "add", name, audio: cloneFiles },
        (_stream, text) => setCloneLog(text),
      );
      if (!r.ok) {
        let msg = "Clone thất bại.";
        try {
          msg = (JSON.parse(r.raw) as { error?: string }).error || msg;
        } catch {
          /* giữ thông báo mặc định */
        }
        onToast(msg, "err");
        return;
      }
      onToast(`Đã clone giọng “${name}”.`);
      setCloneName("");
      setCloneFiles([]);
      setCloneLog("");
      await loadClones();
    } catch (e) {
      onToast(String(e), "err");
    } finally {
      setCloning(false);
    }
  };

  /** Nghe thử giọng clone: sinh preview.wav bằng `say` rồi phát qua audio element. */
  const previewClone = async (v: Voice) => {
    const a = audioRef.current;
    if (!a) return;
    if (playingId === v.id) {
      a.pause();
      setPlayingId(null);
      return;
    }
    setSayingId(v.id);
    try {
      if (!pathsRef.current) {
        const p = await api.getPaths();
        pathsRef.current = { output: p.output };
      }
      const safe = v.id.replace(/[^\p{L}\p{N}-]+/gu, "-");
      const out = `${pathsRef.current.output}\\clone-preview\\${safe}.wav`;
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
      const url = await api.videoUrl(out);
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

  // Mở form clone: bảo đảm panel đủ cao để điền form (mặc định 1 dòng giọng thì form bị cắt)
  useEffect(() => {
    if (!showCloneForm) return;
    if (collapsed) onToggle();
    else if (height < 320) onHeightChange(340);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [showCloneForm]);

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
          className={showCloneForm ? "primary" : "ghost"}
          onClick={() => setShowCloneForm((v) => !v)}
          title="Mở/đóng form clone giọng mới"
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

      {!collapsed ? (
        <>
        {showCloneForm ? (
        <div className="clone-box">
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            <strong>Clone giọng mới</strong>
            <input
              type="text"
              placeholder="Tên giọng (vd: Giọng của tôi)"
              value={cloneName}
              onChange={(e) => setCloneName(e.target.value)}
              style={{ flex: "1 1 180px" }}
            />
            <button className="ghost" onClick={pickFiles}>
              Chọn file mẫu…
            </button>
            <button className="primary" onClick={doClone} disabled={cloning}>
              {cloning ? "Đang clone…" : "Clone giọng"}
            </button>
          </div>
          <div className="dim" style={{ marginTop: 6 }}>
            {cloneFiles.length
              ? cloneFiles.map(baseName).join(" · ")
              : "Chưa chọn file — bấm “Chọn file mẫu…” hoặc kéo thả file .wav/.mp3 vào cửa sổ app (20–60 giây giọng rõ, không nhạc nền)."}
          </div>
          {cloneLog ? (
            <div className="dim" style={{ marginTop: 4 }}>
              {cloneLog}
            </div>
          ) : null}
        </div>
        ) : null}
        <div className="voice-grid">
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
        </>
      ) : null}

      <audio ref={audioRef} onEnded={onAudioEnd} onPause={onAudioEnd} style={{ display: "none" }} />
    </section>
  );
}
