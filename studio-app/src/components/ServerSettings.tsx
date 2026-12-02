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
  const [aiBaseUrl, setAiBaseUrl] = useState("");
  const [aiKey, setAiKey] = useState("");
  const [aiModel, setAiModel] = useState("");
  const [aiModels, setAiModels] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const v = await api.serverGetSettings();
      setView(v);
      setBaseUrl(v.base_url);
      setAiBaseUrl(v.ai_base_url);
      setAiModel(v.ai_model);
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
      await api.serverSetSettings(baseUrl, key.trim() ? key : null);
      const v = await api.serverSetAiSettings(aiBaseUrl, aiKey.trim() ? aiKey : null, aiModel);
      setView(v);
      setKey("");
      setAiKey("");
      onToast("Đã lưu cấu hình");
    } catch (e) {
      onToast(String(e), "err");
    } finally {
      setBusy(false);
    }
  };

  const testRouter = async () => {
    setBusy(true);
    try {
      // Lưu trước để phía Rust dùng đúng địa chỉ + key vừa nhập.
      const v = await api.serverSetAiSettings(aiBaseUrl, aiKey.trim() ? aiKey : null, aiModel);
      setView(v);
      setAiKey("");
      const r = await api.serverAiTest();
      const models = (r.data ?? []).map((m) => m.id).filter(Boolean);
      setAiModels(models);
      onToast(models.length ? `Router OK — ${models.length} model` : "Router OK");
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
              <li>AI router: {view.ai_has_key ? "✓ đã có key" : "✗ chưa có key"}{view.ai_base_url ? ` — ${view.ai_base_url}` : ""}</li>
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
            <h4>AI qua router cục bộ (OnlyDEVS Antigravity)</h4>
            <p className="hint">
              Có địa chỉ router thì app gửi yêu cầu AI qua router này (quota theo pool tài khoản
              Antigravity), không dùng Gemini API key. Để trống địa chỉ = dùng đường API key như cũ.
            </p>
            <label className="field">
              <span>Địa chỉ router</span>
              <input value={aiBaseUrl} onChange={(e) => setAiBaseUrl(e.target.value)} placeholder="http://127.0.0.1:57120/v1" />
            </label>
            <label className="field">
              <span>API key của router (để trống = giữ nguyên key cũ)</span>
              <input
                type="password"
                value={aiKey}
                onChange={(e) => setAiKey(e.target.value)}
                placeholder="agt_…"
                autoComplete="off"
              />
            </label>
            <label className="field">
              <span>Model</span>
              <input value={aiModel} onChange={(e) => setAiModel(e.target.value)} placeholder="gemini-3.8-flash" list="ai-models" />
              {aiModels.length > 0 && (
                <datalist id="ai-models">
                  {aiModels.map((m) => (
                    <option key={m} value={m} />
                  ))}
                </datalist>
              )}
            </label>
            <div className="modal-actions">
              <button className="primary" disabled={busy} onClick={() => void testRouter()}>
                Kiểm tra router
              </button>
            </div>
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
