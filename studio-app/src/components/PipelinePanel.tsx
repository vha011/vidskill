import { useEffect, useMemo, useState } from "react";
import type { EnvReport, PipelineStep } from "../lib/api";
import { fmtElapsed, runSummaryText, type RunSummary, type StepState } from "../lib/pipeline";

type Props = {
  steps: PipelineStep[];
  state: Record<string, StepState>;
  env: EnvReport | null;
  busy: boolean;
  /** Mốc bắt đầu lượt chạy hiện tại (null khi không chạy) — đồng hồ trực tiếp ở header. */
  runStartedAt: number | null;
  /** Tổng kết lượt chạy gần nhất của dự án đang mở (null khi chưa có). */
  runSummary: RunSummary | null;
  /** Bước đang chọn để chạy (mặc định lấy bước running đầu tiên). */
  onRun: (stepId: string, chain: boolean) => void;
  onCancel: () => void;
  /** Không còn dùng (nút "Dựng toàn bộ" đã bỏ khỏi giao diện) — giữ optional để tương thích nơi gọi cũ. */
  onToast?: (msg: string, kind?: "ok" | "err") => void;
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
/** Đồng hồ thời gian đã trôi của lượt chạy hiện tại — cập nhật mỗi giây. */
function LiveElapsed({ startedAt }: { startedAt: number }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  return <span className="ph-elapsed">Đang dựng… {fmtElapsed(now - startedAt)}</span>;
}

export default function PipelinePanel({ steps, state, env, busy, runStartedAt, runSummary, onRun, onCancel, onToast }: Props) {
  const [open, setOpen] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);

  /** Chép toàn bộ log của một bước (nút 📋 ở góc trên bên phải khung log) —
   * cùng cơ chế navigator.clipboard như nút chép Device ID trong ServerSettings. */
  const copyLog = async (stepId: string, log: string[]) => {
    try {
      await navigator.clipboard.writeText(log.join("\n"));
      setCopied(stepId);
      setTimeout(() => setCopied((c) => (c === stepId ? null : c)), 1500);
    } catch {
      onToast?.("Không chép được log của bước này", "err");
    }
  };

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
        {busy && runStartedAt != null ? <LiveElapsed startedAt={runStartedAt} /> : null}
        <span className="spacer" />
        {busy ? (
          <button className="ghost icon-btn" onClick={onCancel} title="Huỷ tiến trình đang chạy">
            ✕ Huỷ
          </button>
        ) : null}
      </div>

      {!busy && runSummary ? <div className="pipeline-summary">⏱ {runSummaryText(runSummary)}</div> : null}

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
                <div className="ps-log-wrap">
                  <button
                    className="ghost icon-btn ps-copy"
                    onClick={() => void copyLog(s.id, st.log)}
                    title="Chép toàn bộ log của bước này"
                  >
                    {copied === s.id ? "✓ Đã chép" : "📋 Chép"}
                  </button>
                  <pre className="ps-log">{st.log.join("\n")}</pre>
                </div>
              ) : null}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
