import { useCallback, useEffect, useRef, useState } from "react";
import { emit } from "@tauri-apps/api/event";
import { getCurrentWebview } from "@tauri-apps/api/webview";
import { api, isTauri } from "../lib/api";

const SAMPLE_TEXT =
  "Xin chào, đây là giọng đọc thử nghiệm dùng cho video giải thích của bạn. Hôm nay chúng ta sẽ cùng khám phá câu chuyện đằng sau những con số thú vị này.";

const LANGUAGES = [
  { code: "vi", label: "Tiếng Việt" },
  { code: "en", label: "Tiếng Anh" },
  { code: "fr", label: "Tiếng Pháp" },
  { code: "ja", label: "Tiếng Nhật" },
  { code: "ko", label: "Tiếng Hàn" },
  { code: "zh", label: "Tiếng Trung" },
  { code: "ru", label: "Tiếng Nga" },
  { code: "de", label: "Tiếng Đức" },
  { code: "it", label: "Tiếng Ý" },
  { code: "tr", label: "Tiếng Thổ Nhĩ Kỳ" },
];

const SPEEDS = [0.9, 1.0, 1.1, 1.15, 1.25, 1.4];

/** Key bàn giao file kéo-thả từ VoiceStudio sang tab clone (đọc khi mount). */
const LS_DROP = "vidskill.cloneDropFiles";

const baseName = (p: string) => p.split(/[\\/]/).pop() ?? p;
const speedLabel = (s: number) => `${s.toFixed(2).replace(/0$/, "")}x`;

/**
 * Trang "🎙 Upload Giọng Riêng Của Bạn" — render trong tab "Clone giọng" của
 * panel Voice Studio (trước đây là cửa sổ Tauri riêng, đã gỡ bỏ).
 *
 * Nút Gen chạy action `gen` của clone_voice.py: convert mẫu về WAV 48 kHz mono
 * 16-bit PCM bằng ffmpeg → enroll vào kho giọng VieNeu (metadata nằm trong
 * description) → gen câu mẫu nghe thử ngay (tốc độ áp bằng atempo).
 */
export default function CloneVoicePage({
  inPanel = false,
  onDone,
}: {
  inPanel?: boolean;
  /** Gọi khi gen thành công trong panel: VoiceStudio nạp lại danh sách + về tab giọng. */
  onDone?: (name: string) => void;
}) {
  const [files, setFiles] = useState<string[]>(() => {
    try {
      const raw = localStorage.getItem(LS_DROP);
      localStorage.removeItem(LS_DROP);
      const arr = raw ? (JSON.parse(raw) as string[]) : [];
      return Array.isArray(arr) ? arr.filter((x) => typeof x === "string") : [];
    } catch {
      return [];
    }
  });
  const [name, setName] = useState("");
  const [gender, setGender] = useState("Nữ");
  const [region, setRegion] = useState("Miền Bắc");
  const [style, setStyle] = useState("Tự nhiên");
  const [refLang, setRefLang] = useState("vi");
  const [outLang, setOutLang] = useState("vi");
  const [speed, setSpeed] = useState(1);
  const [text, setText] = useState(SAMPLE_TEXT);
  const [trimSilence, setTrimSilence] = useState(true);
  const [trimLong, setTrimLong] = useState(true);
  const [busy, setBusy] = useState(false);
  const [log, setLog] = useState("");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement>(null);

  const addFiles = useCallback((paths: string[]) => {
    const audio = paths.filter((p) => /\.(wav|mp3|m4a|flac|ogg|webm)$/i.test(p));
    if (audio.length) setFiles((prev) => [...prev, ...audio.filter((p) => !prev.includes(p))]);
  }, []);

  // Kéo-thả file audio thẳng vào cửa sổ này.
  useEffect(() => {
    if (!isTauri()) return;
    let un: (() => void) | undefined;
    let alive = true;
    getCurrentWebview()
      .onDragDropEvent((ev) => {
        if (ev.payload.type === "drop") addFiles(ev.payload.paths);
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
  }, [addFiles]);

  const pick = async () => {
    try {
      addFiles(await api.pickAudioFiles());
    } catch (e) {
      setError(String(e));
    }
  };

  const gen = async () => {
    const voiceName = name.trim();
    if (!voiceName) {
      setError("Hãy nhập tên giọng mới.");
      return;
    }
    if (voiceName.length > 40) {
      setError("Tên giọng tối đa 40 ký tự.");
      return;
    }
    if (files.length === 0) {
      setError("Hãy chọn hoặc kéo thả ít nhất 1 file giọng mẫu.");
      return;
    }
    if (!text.trim()) {
      setError("Hãy nhập câu đọc mẫu.");
      return;
    }
    setBusy(true);
    setError(null);
    setDone(null);
    setPreviewUrl(null);
    setLog("Đang convert & gen giọng mới…");
    try {
      const paths = await api.getPaths();
      const safe = voiceName.replace(/[^\p{L}\p{N}-]+/gu, "-");
      const out = `${paths.output}\\clone-preview\\${safe}.wav`;
      const refLabel = LANGUAGES.find((l) => l.code === refLang)?.label ?? refLang;
      const outLabel = LANGUAGES.find((l) => l.code === outLang)?.label ?? outLang;
      // Metadata của giọng clone — lưu vào description trong kho giọng VieNeu,
      // đúng quy ước của voice_studio_server.py để Voice Studio đọc lại được.
      const desc = `${gender} · ${region} · ${style} · Mẫu:${refLabel}→Đọc:${outLabel} · ${speed.toFixed(2)}x`;
      const r = await api.cloneVoice(
        {
          action: "gen",
          name: voiceName,
          audio: files,
          desc,
          text: text.trim(),
          outPath: out,
          speed,
          trimSilence,
          trimLong,
        },
        (_stream, line) => setLog(line),
      );
      if (!r.ok) {
        let msg = "Convert & Gen thất bại.";
        try {
          msg = (JSON.parse(r.raw) as { error?: string }).error || msg;
        } catch {
          /* giữ thông báo mặc định */
        }
        setError(msg);
        return;
      }
      const data = JSON.parse(r.raw) as { preview?: string; ref_seconds?: number };
      if (onDone) {
        // Trong panel: báo nạp lại danh sách giọng rồi nhường VoiceStudio
        // chuyển về tab danh sách (toast của VoiceStudio xác nhận kết quả).
        void emit("clone:changed", { name: voiceName }).catch(() => {});
        onDone(voiceName);
        return;
      }
      setDone(
        `Đã tạo giọng “${voiceName}”${data.ref_seconds ? ` (mẫu ${data.ref_seconds}s sau convert)` : ""}. ` +
          "Nghe thử bản gen bên dưới — đóng cửa sổ này, giọng mới đã có trong Voice Studio để chọn dùng cho video.",
      );
      if (data.preview) {
        const url = await api.videoUrl(data.preview);
        setPreviewUrl(url);
        if (audioRef.current && url) {
          audioRef.current.src = url;
          void audioRef.current.play().catch(() => {});
        }
      }
      // Báo cửa sổ chính nạp lại danh sách giọng clone.
      void emit("clone:changed", { name: voiceName }).catch(() => {});
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={inPanel ? "clone-page in-panel" : "clone-page"}>
      <header className="clone-head">
        <h1>🎙 Upload Giọng Riêng Của Bạn</h1>
        <div className="clone-badges">
          <span className="clone-badge">● Engine VieNeu local · chạy ngay khi bấm Gen</span>
          <span className="clone-badge">Tự động convert → WAV · 48 kHz · Mono · 16-bit PCM</span>
        </div>
      </header>

      <div className="clone-cols">
        <div
          className="clone-drop"
          onClick={() => void pick()}
          role="button"
          tabIndex={0}
          title="Bấm để chọn file giọng đọc"
        >
          <div className="clone-drop-icon">🎙</div>
          <div className="clone-drop-title">Kéo thả hoặc bấm để chọn file giọng đọc</div>
          {files.length ? (
            <ul className="clone-files" onClick={(e) => e.stopPropagation()}>
              {files.map((f) => (
                <li key={f}>
                  <span>{baseName(f)}</span>
                  <button
                    className="ghost"
                    onClick={() => setFiles((prev) => prev.filter((x) => x !== f))}
                    title="Bỏ file này"
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
          ) : null}
          <p className="hint">
            Hỗ trợ MP3, WAV, M4A, FLAC, WebM (khuyên dùng 15–60 giây giọng rõ, không nhạc nền)
          </p>
        </div>

        <div className="clone-form">
          <label className="clone-field">
            <span>Tên giọng mới (ID dùng cho video)</span>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Ví dụ: Giong_Cua_Toi"
              maxLength={40}
            />
          </label>

          <div className="clone-row3">
            <label className="clone-field">
              <span>Giới tính</span>
              <select value={gender} onChange={(e) => setGender(e.target.value)}>
                <option>Nam</option>
                <option>Nữ</option>
              </select>
            </label>
            <label className="clone-field">
              <span>Vùng miền</span>
              <select value={region} onChange={(e) => setRegion(e.target.value)}>
                <option>Miền Bắc</option>
                <option>Miền Trung</option>
                <option>Miền Nam</option>
              </select>
            </label>
            <label className="clone-field">
              <span>Phong cách</span>
              <select value={style} onChange={(e) => setStyle(e.target.value)}>
                <option>Tự nhiên</option>
                <option>Truyền cảm</option>
                <option>Năng động</option>
                <option>Trầm ấm</option>
                <option>Tin tức</option>
                <option>Kể chuyện</option>
              </select>
            </label>
          </div>

          <div className="clone-row2">
            <label className="clone-field">
              <span>Ngôn ngữ giọng mẫu (upload)</span>
              <select value={refLang} onChange={(e) => setRefLang(e.target.value)}>
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="clone-field">
              <span>Ngôn ngữ đọc khi clone</span>
              <select value={outLang} onChange={(e) => setOutLang(e.target.value)}>
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    Đọc {l.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="clone-field">
            <span>
              Tốc độ đọc khi gen giọng mới: <strong>{speed.toFixed(2)}x</strong>
            </span>
            <div className="clone-speed">
              <input
                type="range"
                min={0.8}
                max={1.5}
                step={0.05}
                value={speed}
                onChange={(e) => setSpeed(Number(e.target.value))}
              />
              <div className="clone-speed-presets">
                {SPEEDS.map((s) => (
                  <button
                    key={s}
                    className={Math.abs(speed - s) < 0.001 ? "primary" : "ghost"}
                    onClick={() => setSpeed(s)}
                  >
                    {speedLabel(s)}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <label className="clone-field">
            <span>Câu đọc mẫu để gen giọng mới</span>
            <textarea rows={3} value={text} onChange={(e) => setText(e.target.value)} />
          </label>

          <label className="clone-check">
            <input
              type="checkbox"
              checked={trimSilence}
              onChange={(e) => setTrimSilence(e.target.checked)}
            />
            Tự cắt khoảng lặng đầu/cuối &amp; chuẩn hóa âm lượng
          </label>
          <label className="clone-check">
            <input type="checkbox" checked={trimLong} onChange={(e) => setTrimLong(e.target.checked)} />
            Tự cắt 45s tối ưu nếu file dài hơn 60 giây
          </label>

          <button className="primary clone-gen" onClick={() => void gen()} disabled={busy}>
            {busy ? "Đang convert & gen…" : "🚀 Convert & Gen giọng mới"}
          </button>

          <p className="hint">
            Engine hiện tại (VieNeu-TTS v3 Turbo chạy local) đọc tiếng Việt; các ngôn ngữ khác được
            lưu vào thông tin giọng và sẽ dùng được khi có engine hỗ trợ. Tốc độ được áp lên bản
            nghe thử bằng ffmpeg và lưu kèm thông tin giọng.
          </p>

          {busy && log ? <div className="dim clone-log">{log}</div> : null}
          {error ? <div className="clone-error">{error}</div> : null}
          {done ? <div className="clone-done">{done}</div> : null}
          {previewUrl ? (
            <audio ref={audioRef} controls src={previewUrl} className="clone-audio" />
          ) : (
            <audio ref={audioRef} style={{ display: "none" }} />
          )}
        </div>
      </div>
    </div>
  );
}
