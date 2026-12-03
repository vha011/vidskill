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

export type RunOutcome = "success" | "error" | "cancelled";

/** Tổng kết một lượt chạy dây chuyền: mốc bắt đầu/kết thúc + kết quả. */
export type RunSummary = {
  startedAt: number;
  endedAt: number;
  outcome: RunOutcome;
};

const pad2 = (n: number) => String(n).padStart(2, "0");

/** Giờ dạng HH:MM:SS theo giờ máy. */
export function fmtClock(ts: number): string {
  const d = new Date(ts);
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`;
}

/** Thời lượng dạng "7 phút 32 giây"; từ 1 giờ trở lên rút gọn "1 giờ 5 phút". */
export function fmtDuration(ms: number): string {
  const totalSec = Math.max(0, Math.round(ms / 1000));
  const h = Math.floor(totalSec / 3600);
  const m = Math.floor((totalSec % 3600) / 60);
  const s = totalSec % 60;
  if (h > 0) return `${h} giờ ${m} phút`;
  if (m > 0) return `${m} phút ${s} giây`;
  return `${s} giây`;
}

/** Đồng hồ đã trôi qua dạng MM:SS (từ 1 giờ: H:MM:SS) cho hiển thị trực tiếp. */
export function fmtElapsed(ms: number): string {
  const totalSec = Math.max(0, Math.floor(ms / 1000));
  const h = Math.floor(totalSec / 3600);
  const m = Math.floor((totalSec % 3600) / 60);
  const s = totalSec % 60;
  return h > 0 ? `${h}:${pad2(m)}:${pad2(s)}` : `${pad2(m)}:${pad2(s)}`;
}

/** Dòng tổng kết một lượt chạy: "Bắt đầu … · Kết thúc … · Tổng thời gian: …". */
export function runSummaryText(s: RunSummary): string {
  return `Bắt đầu ${fmtClock(s.startedAt)} · Kết thúc ${fmtClock(s.endedAt)} · Tổng thời gian: ${fmtDuration(s.endedAt - s.startedAt)}`;
}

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

  // ----- Tính thời gian một lượt chạy -----
  const [runStartedAt, setRunStartedAt] = useState<number | null>(null);
  const [lastRun, setLastRun] = useState<RunSummary | null>(null);
  const startedAtRef = useRef<number | null>(null);
  /** Người dùng đã bấm Huỷ ở lượt hiện tại — sự kiện kết thúc tới sau đó là "cancelled". */
  const cancelRef = useRef(false);

  /** Chốt tổng kết lượt chạy (chỉ khi đã ghi mốc bắt đầu) và tắt đồng hồ trực tiếp. */
  const finishRun = useCallback((outcome: RunOutcome) => {
    const s = startedAtRef.current;
    startedAtRef.current = null;
    setRunStartedAt(null);
    if (s != null) {
      setLastRun({ startedAt: s, endedAt: Date.now(), outcome });
    }
  }, []);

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

  /**
   * Nạp lại danh sách bước theo họ của một dự án (stickman thay cụm
   * cards/lint/render bằng bước engine). Trả danh sách mới, hoặc `null`
   * khi nạp lỗi — nơi gọi giữ danh sách hiện tại.
   */
  const loadSteps = useCallback(async (slug: string | null): Promise<PipelineStep[] | null> => {
    try {
      const s = await api.pipelineSteps(slug);
      if (s && s.length) {
        setSteps(s);
        return s;
      }
    } catch {
      // Giữ danh sách hiện tại.
    }
    return null;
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
          finishRun(cancelRef.current ? "cancelled" : "error");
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
          finishRun("error");
          setRunId(null);
        }),
        listen<string>("pipeline:complete", (ev) => {
          if (ev.payload !== runRef.current) return;
          finishRun(cancelRef.current ? "cancelled" : "success");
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
      // Bước theo họ của chính dự án sắp chạy — nạp lại cho chắc, vì
      // storyboard có thể vừa được soạn lại sang họ khác.
      const fresh = args.slug ? await loadSteps(args.slug) : null;
      const ids = (fresh ?? steps).map((s) => s.id);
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
        cancelRef.current = false;
        startedAtRef.current = Date.now();
        setRunStartedAt(startedAtRef.current);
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
    [steps, loadSteps],
  );

  const cancel = useCallback(async () => {
    if (!runId) return;
    cancelRef.current = true;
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
    startedAtRef.current = null;
    cancelRef.current = false;
    setRunStartedAt(null);
    setLastRun(null);
  }, []);

  const busy = runId !== null;

  return { steps, state, env, timing, error, runId, busy, run, cancel, loadSteps, loadTiming, reset, runStartedAt, lastRun };
}

export type PipelineApi = ReturnType<typeof usePipeline>;

/** Gom log của một bước thành chuỗi để hiển thị/copy. */
export function stepLogText(s: StepState | undefined): string {
  return s ? s.log.join("\n") : "";
}
