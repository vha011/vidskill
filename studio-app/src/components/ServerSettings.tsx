import { useCallback, useEffect, useState } from "react";
import { api, type ServerSettingsView } from "../lib/api";

type Props = {
  open: boolean;
  onClose: () => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
};

/**
 * Cài đặt Thin Server (Phase 3B): nhập địa chỉ server + activation key,
 * kích hoạt để app lấy skill/showreels/compile từ server. Token + session
 * key chỉ ở RAM phía Rust; file cấu hình chỉ giữ base_url + key + device_id.
 */
export default function ServerSettings({ open, onClose, onToast }: Props) {
  const [view, setView] = useState<ServerSettingsView | null>(null);
  const [baseUrl, setBaseUrl] = useState("");
  const [key, setKey] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const v = await api.serverGetSettings();
      setView(v);
      setBaseUrl(v.base_url);
    } catch (e) {
      onToast(String(e), "err");
    }
  }, [onToast]);

  useEffect(() => {
    if (open) void load();
  }, [open, load ]);

  if (!open) return null;

  const save = async () => {
    setBusy(true);
    try {
      const v = await api.serverSetSettings(baseUrl, key.trim() ? key : null);
      setView(v);
      setKey("");
      onToast("Đã lưu cấu hình Thin Server");
    } catch (e) {
      onToast(String(e), "err");
    } finally {
      setBusy(false);
    }
  };

  const activate = async () => {
    setBusy(true);
    try {
      const v = await api.serverActivate();
      setView(v);
      onToast("Đã kích hoạt Thin Server");
    } catch (e) {
      onToast(String(e), "err");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Cài đặt Thin Server">
        <div className="modal-head">
          <h3>Thin Server</h3>
          <button className="ghost" onClick={onClose} aria-label="Đóng">
            ✕
          </button>
        </div>

        {view ? (
          <>
            <ul className="status-list">
              <li>Trạng thái: {view.connected ? `✓ đã kích hoạt (hết hạn ${view.expires_at ?? "?"})` : "chưa kích hoạt"}</li>
              <li>Activation key: {view.has_key ? "✓ đã cấu hình" : "✗ chưa có"}</li>
              <li>Device ID: {view.device_id}</li>
            </ul>
            <label className="field">
              <span>Địa chỉ server</span>
              <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="http://127.0.0.1:8642" />
            </label>
            <label className="field">
              <span>Activation key (để trống = giữ nguyên key cũ)</span>
              <input
                type="password"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                placeholder="VS1.…"
                autoComplete="off"
              />
            </label>
            <div className="modal-actions">
              <button className="primary" disabled={busy} onClick={() => void save()}>
                Lưu cấu hình
              </button>
              <button className="primary" disabled={busy || !view.has_key} onClick={() => void activate()}>
                Kích hoạt
              </button>
            </div>
          </>
        ) : (
          <p className="hint">Đang đọc cấu hình…</p>
        )}
      </div>
    </div>
  );
}
