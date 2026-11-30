import { useEffect, useMemo, useRef, useState } from "react";
import { VOICES, type Voice } from "../data/catalog";
import { api } from "../lib/api";

type Props = {
  selectedVoice: string | null;
  onChoose: (v: Voice) => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
  collapsed: boolean;
  onToggle: () => void;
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
  onVoiceChanged,
}: Props) {
  const [gender, setGender] = useState<"Tất cả" | "Nam" | "Nữ">("Tất cả");
  const [region, setRegion] = useState<"Tất cả" | "Bắc" | "Trung" | "Nam">("Tất cả");
  const [starOnly, setStarOnly] = useState(false);
  const [q, setQ] = useState("");
  const audioRef = useRef<HTMLAudioElement>(null);
  const [playingId, setPlayingId] = useState<string | null>(null);

  const list = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return VOICES.filter((v) => {
      if (gender !== "Tất cả" && v.gender !== gender) return false;
      if (region !== "Tất cả" && v.region !== region) return false;
      if (starOnly && !v.star) return false;
      if (needle) {
        const hay = `${v.id} ${v.style} ${v.region} ${v.gender}`.toLowerCase();
        if (!hay.includes(needle)) return false;
      }
      return true;
    });
  }, [gender, region, starOnly, q]);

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

  return (
    <section className={`voice-drawer${collapsed ? " collapsed" : ""}`}>
      <div className="voice-head">
        <h3>Voice Studio</h3>
        <span className="count">
          {list.length}/{VOICES.length} giọng
        </span>

        <span className="spacer" />

        <select
          value={gender}
          onChange={(e) => setGender(e.target.value as typeof gender)}
          title="Lọc theo giới tính"
        >
          <option>Tất cả</option>
          <option>Nam</option>
          <option>Nữ</option>
        </select>
        <select
          value={region}
          onChange={(e) => setRegion(e.target.value as typeof region)}
          title="Lọc theo vùng miền"
        >
          <option>Tất cả</option>
          <option>Bắc</option>
          <option>Trung</option>
          <option>Nam</option>
        </select>
        <button
          className={starOnly ? "primary" : "ghost"}
          onClick={() => setStarOnly((v) => !v)}
          title="Chỉ hiện giọng nổi bật"
        >
          ★ Sao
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
                  <span className="g">{v.gender}</span> · {v.region} · {v.style}
                </div>
              </div>
              <div className="v-actions">
                <button onClick={() => preview(v)} title={`Nghe thử ${v.id}`}>
                  {playingId === v.id ? "⏸" : "▶"}
                </button>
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
      ) : null}

      <audio ref={audioRef} onEnded={onAudioEnd} onPause={onAudioEnd} style={{ display: "none" }} />
    </section>
  );
}
