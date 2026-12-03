import { useEffect, useRef, useState } from "react";
import PipelinePanel from "./PipelinePanel";
import type { EnvReport, PipelineStep } from "../lib/api";
import type { StepState } from "../lib/pipeline";

export type ChatMsg = {
  id: string;
  role: "user" | "assistant" | "system";
  text: string;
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
          onRun={onRunStep}
          onCancel={onCancelRun}
        />
      ) : null}

      {showLog && progress.length > 0 ? (
        <div className="progress-log">
          {progress.map((p) => (
            <span key={p.id} className={`ln ${p.kind}`}>
              {p.text}
            </span>
          ))}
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
          <div key={m.id} className={`msg ${m.role}`}>
            {m.role !== "system" ? <div className="who">{m.role === "user" ? "Bạn" : "Studio"}</div> : null}
            {m.text}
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
            <svg viewBox="0 0 36 36" width="40" height="40" aria-hidden="true" focusable="false">
              {/* translate: căn hộp bao mực (x 5–30.5, y 7.7–29.2) vào tâm ô 46px —
                  đo trên render composer thật, xem ss đợt S. */}
              <path
                d="M30.5 7.7 L23 26.2 L16.5 21.7 L5 29.2 L9.5 15.2 Z"
                transform="translate(0.25 -0.45)"
                fill="currentColor"
              />
            </svg>
          )}
        </button>
      </div>
    </section>
  );
}

export const newMsg = (role: ChatMsg["role"], text: string): ChatMsg => ({
  id: uid(),
  role,
  text,
});
