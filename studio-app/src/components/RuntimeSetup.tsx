import { useEffect, useRef, useState, type ReactNode } from "react";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import { api, isTauri, type RuntimeStatus } from "../lib/api";

type Progress = { component: string; phase: string; message: string };

/**
 * Cổng chuẩn bị môi trường lần đầu: nếu runtime (venv/models/node_modules/
 * bin) chưa đủ, hiện màn hình chuẩn bị và tự chạy `runtime_setup` một lần.
 * Xem catalog/server không cần runtime — nút "Vào xem trước" cho qua.
 */
export default function RuntimeGate({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<RuntimeStatus | null>(null);
  const [skipped, setSkipped] = useState(false);

  useEffect(() => {
    let alive = true;
    api
      .runtimeStatus()
      .then((s) => {
        if (alive) setStatus(s);
      })
      .catch(() => {
        if (alive) setSkipped(true);
      });
    return () => {
      alive = false;
    };
  }, []);

  if (skipped) return <>{children}</>;
  if (!status) {
    return (
      <div className="app-shell">
        <p className="hint" style={{ padding: 24 }}>
          Đang kiểm tra môi trường…
        </p>
      </div>
    );
  }
  if (status.ready) return <>{children}</>;
  return (
    <RuntimeSetupScreen
      initial={status}
      onReady={() => setStatus({ ...status, ready: true })}
      onSkip={() => setSkipped(true)}
    />
  );
}

function RuntimeSetupScreen({
  initial,
  onReady,
  onSkip,
}: {
  initial: RuntimeStatus;
  onReady: () => void;
  onSkip: () => void;
}) {
  const [components, setComponents] = useState(initial.components);
  const [log, setLog] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const [failed, setFailed] = useState(false);
  const startedRef = useRef(false);

  useEffect(() => {
    let un: UnlistenFn | undefined;
    if (isTauri()) {
      listen<Progress>("runtime:progress", (e) => {
        setLog((prev) => [...prev.slice(-200), e.payload.message]);
      })
        .then((u) => {
          un = u;
        })
        .catch(() => undefined);
    }
    return () => {
      un?.();
    };
  }, []);

  const run = async () => {
    setRunning(true);
    setFailed(false);
    try {
      const st = await api.runtimeSetup();
      setComponents(st.components);
      if (st.ready) {
        onReady();
      } else {
        setFailed(true);
      }
    } catch (e) {
      setLog((prev) => [...prev, `Lỗi: ${String(e)}`]);
      setFailed(true);
    } finally {
      setRunning(false);
    }
  };

  useEffect(() => {
    if (!startedRef.current) {
      startedRef.current = true;
      void run();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="app-shell" style={{ padding: 32, maxWidth: 760, margin: "0 auto" }}>
      <h2 style={{ marginTop: 0 }}>Đang chuẩn bị môi trường lần đầu…</h2>
      <p className="hint">
        App đang dựng các thành phần chạy video (Python giọng đọc, model, thư viện render,
        Node/ffmpeg) vào thư mục runtime của máy. Bước này chỉ chạy một lần; các lần mở sau
        sẽ vào thẳng. Thư mục: {initial.runtime_dir}
      </p>
      <ul style={{ listStyle: "none", padding: 0, lineHeight: 1.9 }}>
        {components.map((c) => (
          <li key={c.id}>
            <span>{c.ok ? "✓" : running ? "…" : "✗"}</span> {c.label}
            <span className="hint" style={{ marginLeft: 8 }}>
              {c.detail}
            </span>
          </li>
        ))}
      </ul>
      <div
        style={{
          background: "var(--panel-2, #111)",
          border: "1px solid var(--border, #333)",
          borderRadius: 8,
          padding: 12,
          height: 180,
          overflowY: "auto",
          fontFamily: "monospace",
          fontSize: 12,
          whiteSpace: "pre-wrap",
        }}
      >
        {log.length === 0 ? "…" : log.join("\n")}
      </div>
      <div style={{ display: "flex", gap: 12, marginTop: 16 }}>
        {failed && !running && (
          <button className="primary" onClick={() => void run()}>
            Thử lại
          </button>
        )}
        <button onClick={onSkip} disabled={running}>
          Vào xem trước (chưa dựng được video)
        </button>
      </div>
    </div>
  );
}
