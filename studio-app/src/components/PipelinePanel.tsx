import { useMemo, useState } from "react";
import type { EnvReport, PipelineStep } from "../lib/api";
import type { StepState } from "../lib/pipeline";

type Props = {
  steps: PipelineStep[];
  state: Record<string, StepState>;
  env: EnvReport | null;
  busy: boolean;
  /** Bước đang chọn để chạy (mặc định lấy bước running đầu tiên). */
  onRun: (stepId: string, chain: boolean) => void;
  onCancel: () => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
};

const ICON: Record<StepState["status"], string> = {
  idle: "○",
  running: "◐",
  ok: "●",
  fail: "✕",
  skip: "–",
};

/**
 * Bảng tiến trình 8 bước của dây chuyền Python.
 *
 * Mỗi dòng cho biết trạng thái + thời gian + nút chạy riêng. Nút "Chạy từ đây"
 * chạy cả dây chuyền từ bước đó trở đi — dừng ngay ở bước lỗi đầu tiên.
 */
export default function PipelinePanel({ steps, state, env, busy, onRun, onCancel, onToast }: Props) {
  const [open, setOpen] = useState<string | null>(null);

  const summary = useMemo(() => {
    let ok = 0;
    let fail = 0;
    for (const s of steps) {
      const st = state[s.id]?.status;
      if (st === "ok") ok += 1;
      else if (st === "fail") fail += 1;
    }
    return { ok, fail, total: steps.length };
  }, [steps, state]);

  const problems = env?.problems ?? [];

  return (
    <div className="pipeline-panel">
      <div className="pipeline-head">
        <span className="ph-title">Dây chuyền dựng video</span>
        <span className="ph-count">
          {summary.ok}/{summary.total} bước
          {summary.fail ? <em className="bad"> · {summary.fail} lỗi</em> : null}
        </span>
        <span className="spacer" />
        {busy ? (
          <button className="ghost icon-btn" onClick={onCancel} title="Huỷ tiến trình đang chạy">
            ✕ Huỷ
          </button>
        ) : null}
      </div>

      {problems.length > 0 ? (
        <div className="pipeline-warn" role="alert">
          <b>Môi trường chưa đủ:</b>
          <ul>
            {problems.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <ol className="pipeline-steps">
        {steps.map((s, i) => {
          const st = state[s.id] ?? { status: "idle" as const, log: [] };
          const isOpen = open === s.id;
          return (
            <li key={s.id} className={`pstep ${st.status}`}>
              <span className="ps-icon" aria-hidden>
                {ICON[st.status]}
              </span>
              <span className="ps-num">{String(i + 1).padStart(2, "0")}</span>
              <span className="ps-label" title={s.id}>
                {s.label}
              </span>
              <span className="ps-note">{st.note ?? ""}</span>
              <span className="ps-actions">
                {st.log.length > 0 ? (
                  <button
                    className="ghost icon-btn"
                    onClick={() => setOpen(isOpen ? null : s.id)}
                    title="Xem log của bước này"
                  >
                    {isOpen ? "▾" : "▸"} {st.log.length}
                  </button>
                ) : null}
                <button
                  className="ghost icon-btn"
                  disabled={busy}
                  onClick={() => onRun(s.id, i > 0)}
                  title={`Chạy từ bước ${i + 1} trở đi`}
                >
                  ▶
                </button>
              </span>
              {isOpen ? (
                <pre className="ps-log">{st.log.join("\n")}</pre>
              ) : null}
            </li>
          );
        })}
      </ol>

      <div className="pipeline-foot">
        <button
          className="primary"
          disabled={busy || steps.length === 0}
          onClick={() => {
            if (problems.length > 0) {
              onToast("Còn thiếu môi trường — xem cảnh báo phía trên.", "err");
              return;
            }
            onRun(steps[0]?.id ?? "voiceover", true);
          }}
        >
          {busy ? "Đang dựng…" : "Dựng toàn bộ"}
        </button>
        {env ? (
          <span className="dim" style={{ fontSize: 11 }}>
            {env.venv_python ? "venv ✓" : "venv ✕"} · {env.node ? `node ${env.node}` : "node ✕"} ·{" "}
            {env.ffmpeg ? "ffmpeg ✓" : "ffmpeg ✕"}
          </span>
        ) : null}
      </div>
    </div>
  );
}
