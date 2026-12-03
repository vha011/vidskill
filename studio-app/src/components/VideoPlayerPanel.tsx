import { useCallback, useEffect, useRef, useState } from "react";
import { api, fmtSize, fmtTime, fmtTimeAgo, type VideoItem } from "../lib/api";

const SPEEDS = [0.75, 1, 1.25, 1.5];

type Props = {
  videos: VideoItem[];
  /** Đường dẫn tuyệt đối của video đang phát — dùng làm khoá (vì slug có thể trùng giữa 2 layout). */
  activePath: string | null;
  onActivePath: (path: string | null) => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
};

/**
 * Tầng 2A — trình phát video có sẵn trong `<ROOT>/output/`.
 * Phím tắt: Space (play/pause), S (stop về 00:00), F (fullscreen), M (mute);
 * ← / → tua ∓5s chỉ khi focus đang nằm trong panel video (ngoài panel, 2 phím
 * này lướt preset ở tầng 1).
 */
export default function VideoPlayerPanel({
  videos,
  activePath,
  onActivePath,
  onToast,
}: Props) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);

  const [url, setUrl] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [current, setCurrent] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  const [muted, setMuted] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [qaImg, setQaImg] = useState<string | null>(null);
  const [showQa, setShowQa] = useState(true);
  const [loading, setLoading] = useState(false);

  const active = videos.find((v) => v.path === activePath) ?? null;
  const activeRef = useRef<VideoItem | null>(null);
  activeRef.current = active;

  // Nạp URL video — khoá theo CHUỖI activePath, không theo object `active`:
  // mỗi lần danh sách được nạp lại, backend trả object mới cho cùng một file,
  // nếu khoá theo object thì effect chạy lại, reset vị trí phát và nạp lại
  // video dù người dùng vẫn đang xem đúng file đó.
  useEffect(() => {
    let cancelled = false;
    if (!activePath || !activeRef.current) {
      setUrl(null);
      return;
    }
    setLoading(true);
    setPlaying(false);
    setCurrent(0);
    setDuration(0);
    (async () => {
      try {
        const u = await api.videoUrl(activePath);
        if (cancelled) return;
        setUrl(u || null);
        if (!u) onToast("Không mở được video (file không nằm trong <ROOT>)", "err");
      } catch (e) {
        if (!cancelled) onToast(String(e), "err");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [activePath, onToast]);

  // Ảnh QA đi kèm — nạp theo qa_path/slug của video đang chọn, tách khỏi
  // effect video để ảnh xuất hiện sau bước qa không đụng vào playback.
  const qaPath = active?.qa_path ?? null;
  const activeSlug = active?.slug ?? null;
  useEffect(() => {
    let cancelled = false;
    if (!activePath) {
      setQaImg(null);
      return;
    }
    (async () => {
      try {
        // Ảnh QA: list_videos đã biết đường dẫn chính xác → dùng luôn, khỏi dò lại
        if (qaPath) {
          const q = await api.videoUrl(qaPath);
          if (!cancelled) setQaImg(q);
        } else if (activeSlug) {
          const q = await api.qaUrl(activeSlug);
          if (!cancelled) setQaImg(q);
        }
      } catch {
        /* ảnh QA lỗi thì bỏ qua — không chặn video */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [activePath, qaPath, activeSlug]);

  const toggle = useCallback(() => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) {
      void v.play();
    } else {
      v.pause();
    }
  }, []);

  const seekBy = useCallback((delta: number) => {
    const v = videoRef.current;
    if (!v) return;
    v.currentTime = Math.max(0, Math.min(v.duration || Infinity, v.currentTime + delta));
    setCurrent(v.currentTime);
  }, []);

  const stop = useCallback(() => {
    const v = videoRef.current;
    if (!v) return;
    v.pause();
    v.currentTime = 0;
    setCurrent(0);
  }, []);

  const fullscreen = useCallback(() => {
    const el = wrapRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen();
    } else {
      void el.requestFullscreen?.();
    }
  }, []);

  // Bàn phím
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      const typing =
        el &&
        (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" ||
          el.isContentEditable);
      if (typing) return;
      if (e.code === "Space") {
        e.preventDefault();
        toggle();
      } else if (e.code === "ArrowLeft" || e.code === "ArrowRight") {
        if (!el?.closest(".video-panel")) return;
        e.preventDefault();
        seekBy(e.code === "ArrowLeft" ? -5 : 5);
      } else if (e.key.toLowerCase() === "s") {
        stop();
      } else if (e.key.toLowerCase() === "f") {
        fullscreen();
      } else if (e.key.toLowerCase() === "m") {
        setMuted((m) => !m);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [toggle, seekBy, stop, fullscreen]);

  // Áp dụng volume/speed/mute lên element
  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    v.volume = volume;
    v.muted = muted;
    v.playbackRate = speed;
  }, [volume, muted, speed, url]);

  const openFolder = async () => {
    if (!active) return;
    try {
      await api.reveal(active.path);
    } catch (e) {
      onToast(String(e), "err");
    }
  };

  const openQa = async () => {
    if (!active?.qa_path) return;
    try {
      await api.reveal(active.qa_path);
    } catch (e) {
      onToast(String(e), "err");
    }
  };

  return (
    <section className="panel video-panel">
      <div className="panel-head">
        <h3>Video</h3>
        <span className="dim" style={{ fontSize: 11.5 }}>
          {videos.length} bản ghi trong output/
        </span>
        <div className="video-picker">
          <select
            value={activePath ?? ""}
            onChange={(e) => onActivePath(e.target.value || null)}
            aria-label="Lịch sử video"
          >
            <option value="">— Chọn video trong output/ —</option>
            {videos.map((v) => (
              <option key={v.path} value={v.path}>
                {v.name} · {fmtSize(v.size)} · {fmtTimeAgo(v.modified)}
              </option>
            ))}
          </select>
          <button
            className="ghost"
            onClick={() => window.dispatchEvent(new CustomEvent("vidskill:refresh"))}
            title="Quét lại thư mục output/"
          >
            ⟳ Làm mới
          </button>
        </div>
        {active ? (
          <>
            <span className="dim" style={{ fontSize: 11.5 }}>
              {fmtSize(active.size)} · {fmtTimeAgo(active.modified)}
            </span>
            <button className="ghost icon-btn" onClick={openFolder} title="Mở thư mục chứa video">
              📂
            </button>
            <button
              className={showQa && qaImg ? "primary icon-btn" : "ghost icon-btn"}
              onClick={() => setShowQa((v) => !v)}
              disabled={!active.has_qa}
              title={active.has_qa ? "Ẩn/hiện ảnh QA (-qa.jpg)" : "Chưa có ảnh QA"}
            >
              🖼
            </button>
            <button
              className="ghost icon-btn"
              onClick={openQa}
              disabled={!active.has_qa}
              title="Mở thư mục chứa ảnh QA"
            >
              ↗
            </button>
          </>
        ) : null}
      </div>

      <div className="panel-body" style={{ display: "flex", flexDirection: "column" }}>
        <div className="stage-box" ref={wrapRef}>
          {url ? (
            <video
              ref={videoRef}
              src={url}
              onPlay={() => setPlaying(true)}
              onPause={() => setPlaying(false)}
              onTimeUpdate={(e) => setCurrent(e.currentTarget.currentTime)}
              onLoadedMetadata={(e) => setDuration(e.currentTarget.duration)}
              onDurationChange={(e) => {
                const d = e.currentTarget.duration;
                if (Number.isFinite(d)) setDuration(d);
              }}
              onEnded={() => setPlaying(false)}
              onError={(e) => {
                const el = e.currentTarget;
                onToast(
                  `Không phát được video: ${el.currentSrc || url} (code=${el.error?.code ?? "?"}, msg=${el.error?.message ?? "?"})`,
                  "err",
                );
              }}
              controls={false}
            />
          ) : (
            <div className="empty-state">
              {loading ? "Đang tải video…" : videos.length === 0 ? (
                <>
                  <b>Chưa có video nào trong output/</b>
                  <br />
                  Chạy 1 preset trong repo để tạo video, rồi bấm <b>Làm mới</b>.
                </>
              ) : (
                <>
                  <b>Chọn 1 video</b>
                  <br />
                  Dùng dropdown ở thanh tiêu đề phía trên, hoặc bấm <b>Làm mới</b> để quét lại output/.
                </>
              )}
            </div>
          )}
          {qaImg && showQa ? (
            <img
              className="qa-shot"
              src={qaImg}
              alt="Ảnh QA"
              title="Ảnh QA (-qa.jpg) — bấm để ẩn"
              onClick={() => setShowQa(false)}
              onError={(e) =>
                onToast(`Ảnh QA lỗi: ${e.currentTarget.currentSrc || qaImg}`, "err")
              }
            />
          ) : null}
        </div>

        <div className="controls">
          <button className="play-btn" onClick={toggle} disabled={!url} title="Space">
            {playing ? "❚❚" : "▶"}
          </button>
          <button className="icon-btn" onClick={() => seekBy(-5)} disabled={!url} title="Lùi 5s (←)">
            ⟨ 5s
          </button>
          <button className="icon-btn" onClick={() => seekBy(5)} disabled={!url} title="Tiến 5s (→)">
            5s ⟩
          </button>
          <button className="icon-btn" onClick={stop} disabled={!url} title="Dừng & về 00:00 (S)">
            ■
          </button>
          <div className="seekbar">
            <input
              type="range"
              min={0}
              max={Math.max(duration, 0.01)}
              step={0.05}
              value={current}
              onChange={(e) => {
                const t = Number(e.target.value);
                setCurrent(t);
                if (videoRef.current) videoRef.current.currentTime = t;
              }}
              disabled={!url}
              title="Thanh tua"
            />
          </div>
          <span className="v-divider" aria-hidden />
          <span className="time">
            {fmtTime(current)} / {fmtTime(duration)}
          </span>
          <span className="v-divider" aria-hidden />
          <label className="dim" style={{ fontSize: 11.5 }}>
            Tốc độ
          </label>
          <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))} title="Tốc độ phát">
            {SPEEDS.map((s) => (
              <option key={s} value={s}>
                {s}×
              </option>
            ))}
          </select>
          <button
            className="icon-btn"
            onClick={() => setMuted((m) => !m)}
            disabled={!url}
            title={muted ? "Bật tiếng (M)" : "Tắt tiếng (M)"}
          >
            {muted ? "🔇" : "🔊"}
          </button>
          <input
            type="range"
            min={0}
            max={1}
            step={0.02}
            value={muted ? 0 : volume}
            onChange={(e) => {
              setVolume(Number(e.target.value));
              setMuted(false);
            }}
            style={{ width: 78 }}
            title="Âm lượng"
            disabled={!url}
          />
          <button className="icon-btn" onClick={fullscreen} disabled={!url} title="Toàn màn hình (F)">
            ⛶
          </button>
        </div>

      </div>
    </section>
  );
}
