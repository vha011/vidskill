import { useCallback, useEffect, useState } from "react";
import { api, type MuseStatus } from "../lib/api";

type Props = {
  open: boolean;
  onClose: () => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
};

/**
 * Modal "Kết nối tài khoản Muse" (Phase 3B mục 6).
 * Luồng chính: mở cửa sổ WebView2 đăng nhập muse.ai → Rust đọc cookie →
 * import vào muse2api local (127.0.0.1:18610). Dự phòng: extension Chrome
 * của muse2api. Trạng thái tài khoản được poll mỗi 3 giây khi modal mở.
 */
export default function MuseConnect({ open, onClose, onToast }: Props) {
  const [status, setStatus] = useState<MuseStatus | null>(null);
  const [busy, setBusy] = useState(false);
  const [showFallback, setShowFallback] = useState(false);

  const refresh = useCallback(async () => {
    try {
      setStatus(await api.museStatus());
    } catch {
      /* muse2api chưa sẵn sàng — giữ trạng thái cũ */
    }
  }, []);

  useEffect(() => {
    if (!open) return;
    void refresh();
    const t = setInterval(() => void refresh(), 3000);
    return () => clearInterval(t);
  }, [open, refresh]);

  if (!open) return null;

  const act = async (fn: () => Promise<unknown>, okMsg?: string) => {
    setBusy(true);
    try {
      await fn();
      if (okMsg) onToast(okMsg);
      await refresh();
    } catch (e) {
      onToast(String(e), "err");
    } finally {
      setBusy(false);
    }
  };

  const copyExtPath = async () => {
    if (!status) return;
    try {
      await navigator.clipboard.writeText(status.extension_dir);
      onToast("Đã copy đường dẫn extension");
    } catch {
      onToast("Không copy được — hãy copy thủ công", "err");
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Kết nối tài khoản Muse">
        <div className="modal-head">
          <h3>Kết nối tài khoản Muse</h3>
          <button className="ghost" onClick={onClose} aria-label="Đóng">
            ✕
          </button>
        </div>

        {!status ? (
          <p className="hint">Đang kiểm tra muse2api…</p>
        ) : status.connected ? (
          <p className="ok-line">✓ Đã kết nối Muse</p>
        ) : (
          <>
            <p className="hint">
              muse2api chạy ngay tại máy này (127.0.0.1:18610) để sinh clip AI bằng tài khoản Muse của bạn ở bước
              assets.
            </p>
            <ul className="status-list">
              <li>Thư mục muse2api: {status.installed ? `✓ ${status.dir}` : "✗ chưa có (runtime chưa được tải)"}</li>
              <li>Tiến trình: {status.running ? "✓ đang chạy" : "✗ chưa chạy"}</li>
              <li>Tài khoản: ✗ chưa kết nối</li>
            </ul>

            <div className="modal-actions">
              {status.installed && !status.running ? (
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => void act(() => api.museStart(), "Đã khởi động muse2api")}
                >
                  Khởi động muse2api
                </button>
              ) : null}
              <button
                className="primary"
                disabled={busy || !status.running}
                onClick={() => void act(() => api.museOpenLogin())}
              >
                1 · Mở đăng nhập Muse
              </button>
              <button
                className="primary"
                disabled={busy || !status.running}
                onClick={() => void act(() => api.museImportCookies(), "Đã nhập tài khoản vào muse2api")}
              >
                2 · Đã đăng nhập — nhập vào muse2api
              </button>
            </div>

            <button className="ghost linklike" onClick={() => setShowFallback((v) => !v)}>
              {showFallback ? "▾" : "▸"} Không đăng nhập được? Dùng extension Chrome
            </button>
            {showFallback ? (
              <div className="fallback-box">
                <ol>
                  <li>
                    Bấm "Mở chrome://extensions" rồi bật <b>Developer mode</b>.
                  </li>
                  <li>
                    Copy đường dẫn extension bên dưới, bấm <b>Load unpacked</b> và chọn thư mục đó.
                  </li>
                  <li>Mở muse.ai trong Chrome, đăng nhập, rồi bấm icon extension để đồng bộ tài khoản.</li>
                </ol>
                <code className="ext-path">{status.extension_dir}</code>
                <div className="modal-actions">
                  <button onClick={() => void copyExtPath()}>Copy đường dẫn extension</button>
                  <button onClick={() => void act(() => api.museOpenExtensions())}>Mở chrome://extensions</button>
                </div>
              </div>
            ) : null}
          </>
        )}
      </div>
    </div>
  );
}
