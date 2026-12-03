import { useEffect, useRef, useState } from "react";
import PipelinePanel from "./PipelinePanel";
import type { EnvReport, PipelineStep } from "../lib/api";
import type { RunSummary, StepState } from "../lib/pipeline";

export type ChatMsg = {
  id: string;
  role: "user" | "assistant" | "system";
  text: string;
  /** Tin báo lỗi (vd "Không chạy được: …") — hiện nút chép ở góc bong bóng. */
  err?: boolean;
};

export type ProgressLine = {
  id: string;
  text: string;
  kind: "step" | "ok" | "err" | "warn" | "dim" | "plain";
};

type Props = {
  messages: ChatMsg[];
  progress: ProgressLine[];
  draft: string;
  onDraft: (v: string) => void;
  onSend: () => void;
  onNewSession: () => void;
  busy: boolean;
  /** Nhãn việc đang chạy (soạn/dựng) — thanh trạng thái trong khung chat. */
  workLabel: string | null;
  /** Lỗi gần nhất của dây chuyền — hiện ở thanh trạng thái khi không bận. */
  workError: string | null;
  // ---------- Phase 2: dây chuyền Python ----------
  steps: PipelineStep[];
  stepState: Record<string, StepState>;
  env: EnvReport | null;
  /** Mốc bắt đầu lượt chạy hiện tại — đồng hồ trực tiếp trong panel dây chuyền. */
  runStartedAt: number | null;
  /** Tổng kết lượt chạy gần nhất của dự án đang mở. */
  runSummary: RunSummary | null;
  onRunStep: (stepId: string, chain: boolean) => void;
  onCancelRun: () => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
};

const uid = () => Math.random().toString(36).slice(2, 10);

// v2: mặc định ẨN khối dây chuyền (bản v1 mặc định hiện và trạng thái đã lưu của
// người dùng cũ là hiện) — chỉ hiện khi người dùng đã bấm mở ở bản này.
const LS_PIPELINE = "vidskill.pipelineHidden.v2";

/**
 * Tầng 2B — ô chat đa lượt + bảng dây chuyền.
 *
 * Phase 2: gửi tin sẽ chạy pipeline Python thật (`run_step`), log đổ về
 * `pipeline-panel` theo từng bước. "Phiên mới" xoá hội thoại và trạng thái bước.
 */
export default function ChatPanel({
  messages,
  progress,
  draft,
  onDraft,
  onSend,
  onNewSession,
  busy,
  workLabel,
  workError,
  steps,
  stepState,
  env,
  runStartedAt,
  runSummary,
  onRunStep,
  onCancelRun,
  onToast,
}: Props) {
  const logRef = useRef<HTMLDivElement>(null);
  const taRef = useRef<HTMLTextAreaElement>(null);
  const [showLog, setShowLog] = useState(true);
  const [showPipeline, setShowPipeline] = useState<boolean>(() => {
    try {
      return localStorage.getItem(LS_PIPELINE) === "show";
    } catch {
      return false;
    }
  });

  const togglePipeline = () =>
    setShowPipeline((v) => {
      try {
        localStorage.setItem(LS_PIPELINE, v ? "hide" : "show");
      } catch {
        /* bỏ qua */
      }
      return !v;
    });

  // Cuộn xuống cuối khi có tin mới
  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, progress]);

  // Auto-grow textarea
  useEffect(() => {
    const ta = taRef.current;
    if (!ta) return;
    ta.style.height = "auto";
    ta.style.height = `${Math.min(ta.scrollHeight, 220)}px`;
  }, [draft]);

  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    // Enter gửi, Shift+Enter xuống dòng
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      onSend();
    }
  };

  const done = steps.filter((s) => stepState[s.id]?.status === "ok").length;

  // Nút chép theo mẫu PipelinePanel (📋 Chép → ✓ Đã chép trong 1,5s): một nút
  // cho toàn bộ nhật ký tiến trình, một nút riêng trên từng tin báo lỗi.
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const copyText = async (id: string, text: string, failMsg: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId((c) => (c === id ? null : c)), 1500);
    } catch {
      onToast(failMsg, "err");
    }
  };

  return (
    <section className="panel chat-panel">
      <div className="panel-head">
        <h3>Chat</h3>
        <span className="dim" style={{ fontSize: 11.5 }}>
          {messages.length} tin · {done}/{steps.length} bước
        </span>
        <span className="spacer" />
        <button
          className="ghost icon-btn"
          onClick={togglePipeline}
          title="Ẩn/hiện khối dây chuyền dựng video"
        >
          {showPipeline ? "▾" : "▸"} Dây chuyền
        </button>
        <button className="ghost icon-btn" onClick={() => setShowLog((v) => !v)} title="Ẩn/hiện nhật ký tiến trình">
          {showLog ? "▾" : "▸"} Log
        </button>
        <button className="ghost" onClick={onNewSession} title="Xóa log và bắt đầu phiên chat mới">
          + Phiên mới
        </button>
      </div>

      {showPipeline ? (
        <PipelinePanel
          steps={steps}
          state={stepState}
          env={env}
          busy={busy}
          runStartedAt={runStartedAt}
          runSummary={runSummary}
          onRun={onRunStep}
          onCancel={onCancelRun}
        />
      ) : null}

      {showLog && progress.length > 0 ? (
        <div className="progress-log-wrap">
          <button
            className="ghost icon-btn ps-copy"
            onClick={() =>
              void copyText("progress-log", progress.map((p) => p.text).join("\n"), "Không chép được nhật ký tiến trình")
            }
            title="Chép toàn bộ nhật ký tiến trình đang hiển thị"
          >
            {copiedId === "progress-log" ? "✓ Đã chép" : "📋 Chép"}
          </button>
          <div className="progress-log">
            {progress.map((p) => (
              <span key={p.id} className={`ln ${p.kind}`}>
                {p.text}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="chat-log" ref={logRef}>
        {messages.length === 0 ? (
          <div className="msg system">
            Chọn preset ở tầng 1 rồi bấm <b>Đưa vào chat</b> — câu lệnh sẽ được điền sẵn vào ô này.
            <br />
            Gõ chủ đề và nhấn <b>Gửi</b>: Studio tạo dự án từ template rồi chạy dây chuyền
            (giọng đọc → nhạc → ảnh → card → render → đóng gói).
          </div>
        ) : null}
        {messages.map((m) => (
          <div key={m.id} className={`msg ${m.role}${m.err ? " has-copy" : ""}`}>
            {m.role !== "system" ? <div className="who">{m.role === "user" ? "Bạn" : "Studio"}</div> : null}
            {m.text}
            {m.err ? (
              <button
                className="ghost icon-btn ps-copy"
                onClick={() => void copyText(m.id, m.text, "Không chép được nội dung tin nhắn này")}
                title="Chép nội dung tin nhắn này"
              >
                {copiedId === m.id ? "✓ Đã chép" : "📋 Chép"}
              </button>
            ) : null}
          </div>
        ))}
      </div>

      {workLabel ? (
        <div className="work-status" role="status">
          <span>{workLabel}</span>
          <span className="work-dots" aria-hidden="true">
            <span>.</span>
            <span>.</span>
            <span>.</span>
          </span>
        </div>
      ) : workError ? (
        <div className="work-status error" role="alert">
          ✗ {workError}
        </div>
      ) : null}

      <div className="composer">
        <textarea
          ref={taRef}
          value={draft}
          placeholder="Nhập chủ đề video…"
          onChange={(e) => onDraft(e.target.value)}
          onKeyDown={onKeyDown}
          disabled={busy}
        />
        <button
          className="composer-send"
          onClick={onSend}
          disabled={busy || !draft.trim()}
          aria-label="Gửi"
          title="Gửi"
        >
          {busy ? (
            <span className="composer-send-busy">…</span>
          ) : (
            <svg viewBox="0 0 24 24" width="27" height="27" aria-hidden="true" focusable="false">
              <path
                d="M21.94 4.6l-3.14 14.81c-.23 1.04-.86 1.29-1.73.81l-4.8-3.54-2.31 2.23c-.26.26-.47.47-.97.47l.35-4.96 9.03-8.16c.39-.35-.09-.55-.61-.19L7.72 13.66 2.92 12.17c-1.05-.33-1.07-1.05.22-1.55l18.79-7.25c.87-.32 1.63.2 1.01 1.16z"
                fill="#fff"
              />
            </svg>
          )}
        </button>
      </div>
    </section>
  );
}

export const newMsg = (role: ChatMsg["role"], text: string, err = false): ChatMsg => ({
  id: uid(),
  role,
  text,
  ...(err ? { err: true } : {}),
});
