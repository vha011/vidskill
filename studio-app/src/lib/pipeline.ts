/**
 * Điều phối pipeline Python (Phase 2).
 *
 * Backend phát event qua Tauri:
 *  - `pipeline:line`     — từng dòng log của một bước
 *  - `pipeline:done`     — một bước kết thúc (có mã thoát)
 *  - `pipeline:abort`    — dừng dây chuyền vì bước lỗi
 *  - `pipeline:error`    — không dựng/chạy được lệnh
 *  - `pipeline:complete` — cả dây chuyền xong
 *
 * Hook `usePipeline()` gói toàn bộ thành state React cho `ChatPanel`.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import {
  api,
  isTauri,
  type EnvReport,
  type PipelineDoneEvent,
  type PipelineLineEvent,
  type PipelineStep,
  type RunStepArgs,
  type Timing,
} from "./api";

export type StepStatus = "idle" | "running" | "ok" | "fail" | "skip";

export type StepState = {
  status: StepStatus;
  /** Dòng log đã thu (giới hạn 400 dòng/bước để không phình RAM). */
  log: string[];
  /** Số giây chạy (backend trả về). */
  secs?: number;
  /** Mã thoát nếu lỗi. */
  code?: number | null;
  note?: string;
};

const MAX_LOG = 400;

const emptyStep = (): StepState => ({ status: "idle", log: [] });

/** Nối chuỗi log có cắt bớt đầu để giữ tối đa MAX_LOG dòng. */
function pushLog(prev: string[], line: string): string[] {
  const next = prev.length >= MAX_LOG ? prev.slice(prev.length - MAX_LOG + 1) : prev.slice();
  next.push(line);
  return next;
}

export function usePipeline() {
  const [steps, setSteps] = useState<PipelineStep[]>([]);
  const [state, setState] = useState<Record<string, StepState>>({});
  const [runId, setRunId] = useState<string | null>(null);
  const [env, setEnv] = useState<EnvReport | null>(null);
  const [timing, setTiming] = useState<Timing | null>(null);
  const [error, setError] = useState<string | null>(null);

  const runRef = useRef<string | null>(null);
  runRef.current = runId;

  // Nạp danh sách bước + môi trường một lần.
  useEffect(() => {
    void (async () => {
      try {
        const [s, e] = await Promise.all([api.pipelineSteps(), api.checkEnv()]);
        setSteps(s ?? []);
        setEnv(e ?? null);
      } catch (err) {
        setError(String(err));
      }
    })();
  }, []);

  // Đăng ký event (chỉ khi chạy trong Tauri).
  useEffect(() => {
    if (!isTauri()) return;
    const un: UnlistenFn[] = [];
    let alive = true;

    void (async () => {
      const subs: Promise<UnlistenFn>[] = [
        listen<PipelineLineEvent>("pipeline:line", (ev) => {
          if (ev.payload.run_id !== runRef.current) return;
          const { step, text, stream } = ev.payload;
          setState((p) => {
            const cur = p[step] ?? emptyStep();
            return {
              ...p,
              [step]: {
                ...cur,
                status: "running",
                // Gắn nhãn để người đọc biết dòng nào là cảnh báo của công cụ.
                log: pushLog(cur.log, stream === "stderr" ? `! ${text}` : text),
              },
            };
          });
        }),
        listen<PipelineDoneEvent>("pipeline:done", (ev) => {
          if (ev.payload.run_id !== runRef.current) return;
          const { step, code, cancelled, secs } = ev.payload;
          setState((p) => {
            const cur = p[step] ?? emptyStep();
            const ok = code === 0;
            return {
              ...p,
              [step]: {
                ...cur,
                status: cancelled ? "fail" : ok ? "ok" : "fail",
                secs,
                code,
                note: cancelled
                  ? "Đã huỷ"
                  : ok
                    ? `${secs.toFixed(1)}s`
                    : `Lỗi (mã ${code ?? "?"})`,
              },
            };
          });
        }),
        listen<[string, string, number | null]>("pipeline:abort", (ev) => {
          const [rid, step, code] = ev.payload;
          if (rid !== runRef.current) return;
          setState((p) => ({
            ...p,
            [step]: { ...(p[step] ?? emptyStep()), status: "fail", code, note: `Dừng: mã ${code ?? "?"}` },
          }));
          setRunId(null);
        }),
        listen<[string, string, string]>("pipeline:error", (ev) => {
          const [rid, step, msg] = ev.payload;
          if (rid !== runRef.current) return;
          setState((p) => {
            const cur = p[step] ?? emptyStep();
            return {
              ...p,
              [step]: { ...cur, status: "fail", log: pushLog(cur.log, `✗ ${msg}`), note: msg },
            };
          });
          setError(msg);
          setRunId(null);
        }),
        listen<string>("pipeline:complete", (ev) => {
          if (ev.payload !== runRef.current) return;
          setRunId(null);
        }),
      ];
      const done = await Promise.all(subs.map((x) => x.catch(() => null)));
      if (!alive) {
        done.forEach((u) => u?.());
        return;
      }
      done.forEach((u) => u && un.push(u));
    })();

    return () => {
      alive = false;
      un.forEach((u) => u());
    };
  }, []);

  /**
   * Chạy từ một bước (mặc định: cả dây chuyền từ bước đó).
   * Trả `{ id, error }`: `id = null` + `error` khi backend từ chối khởi chạy
   * (tiền kiểm bước đầu hỏng, thiếu slug…) để nơi gọi báo rõ cho người dùng
   * thay vì nuốt im lặng.
   */
  const run = useCallback(
    async (args: RunStepArgs): Promise<{ id: string | null; error: string | null }> => {
      setError(null);
      const ids = steps.map((s) => s.id);
      const from = ids.indexOf(args.step);
      const affected = args.chain && from >= 0 ? ids.slice(from) : [args.step];
      // Đặt lại trạng thái các bước sắp chạy.
      setState((p) => {
        const next = { ...p };
        for (const id of affected) next[id] = emptyStep();
        return next;
      });
      try {
        const id = await api.runStep(args);
        setRunId(id);
        return { id, error: null };
      } catch (e) {
        const msg = String(e);
        setError(msg);
        setState((p) => ({
          ...p,
          [args.step]: { ...(p[args.step] ?? emptyStep()), status: "fail", note: msg },
        }));
        return { id: null, error: msg };
      }
    },
    [steps],
  );

  const cancel = useCallback(async () => {
    if (!runId) return;
    await api.cancelStep(runId).catch(() => false);
  }, [runId]);

  const loadTiming = useCallback(async (slug: string) => {
    try {
      const t = await api.readTiming(slug);
      setTiming(t ?? null);
      return t ?? null;
    } catch {
      setTiming(null);
      return null;
    }
  }, []);

  const reset = useCallback(() => {
    setState({});
    setRunId(null);
    setError(null);
    setTiming(null);
  }, []);

  const busy = runId !== null;

  return { steps, state, env, timing, error, runId, busy, run, cancel, loadTiming, reset };
}

export type PipelineApi = ReturnType<typeof usePipeline>;

/** Gom log của một bước thành chuỗi để hiển thị/copy. */
export function stepLogText(s: StepState | undefined): string {
  return s ? s.log.join("\n") : "";
}
