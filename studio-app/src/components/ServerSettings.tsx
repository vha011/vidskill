import { useCallback, useEffect, useState } from "react";
import { api, type ServerSettingsView } from "../lib/api";

type Props = {
  open: boolean;
  onClose: () => void;
  onToast: (msg: string, kind?: "ok" | "err") => void;
  /** Báo lên App khi lần kích hoạt vừa rồi chạm khóa key (key đã dùng trên máy khác). */
  onLockDetected?: () => void;
};

/** Model AI qua router: nhãn hiển thị -> id thật router nhận. Cả 3 id đã đối chiếu danh sách GET /models thật của router (31 model, 2026-12-03): bản trần gemini-3.8-flash không tồn tại, chỉ có biến thể -medium/-high/-tiered. */
const MODEL_OPTIONS = [
  { label: "Neon", id: "gemini-4-neon-medium" },
  { label: "Hydrogen", id: "gemini-4-hydrogen-medium" },
  { label: "3.8 flash", id: "gemini-3.8-flash-medium" },
];
const DEFAULT_MODEL = MODEL_OPTIONS[1].id;

/**
 * Cài đặt Thin Server (Phase 3B): nhập địa chỉ server + activation key,
 * kích hoạt để app lấy skill/showreels/compile từ server. Token + session
 * key chỉ ở RAM phía Rust; file cấu hình chỉ giữ base_url + key + device_id.
 */
export default function ServerSettings({ open, onClose, onToast, onLockDetected }: Props) {
  const [view, setView] = useState<ServerSettingsView | null>(null);
  const [baseUrl, setBaseUrl] = useState("");
  const [key, setKey] = useState("");
  const [aiBaseUrl, setAiBaseUrl] = useState("");
  const [aiKey, setAiKey] = useState("");
  const [aiModel, setAiModel] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    try {
      const v = await api.serverGetSettings();
      setView(v);
      setBaseUrl(v.base_url);
      setAiBaseUrl(v.ai_base_url);
      setAiModel(v.ai_model || DEFAULT_MODEL);
    } catch (e) {
      onToast(String(e), "err");
    }
  }, [onToast]);

  useEffect(() => {
    if (open) void load();
  }, [open, load ]);

  if (!open) return null;

  // Chép Device ID để user gửi admin cấp/gỡ binding key (cùng cơ chế
  // navigator.clipboard như nút chép đường dẫn extension trong MuseConnect).
  const copyDeviceId = async () => {
    if (!view) return;
    try {
      await navigator.clipboard.writeText(view.device_id);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      onToast("Không chép được Device ID", "err");
    }
  };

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
      // Có key mới / địa chỉ mới đang gõ dở thì lưu trước để kích hoạt dùng
      // đúng giá trị vừa nhập (cùng mẫu testRouter đã dùng cho AI settings).
      if (key.trim() || (view && baseUrl !== view.base_url)) {
        await api.serverSetSettings(baseUrl, key.trim() ? key : null);
        setKey("");
      }
      const v = await api.serverActivate();
      setView(v);
      onToast("Đã kích hoạt Media Server");
    } catch (e) {
      onToast(String(e), "err");
      // Nếu lỗi vừa rồi là khóa key (403 bound) thì App chuyển sang màn hình khóa.
      try {
        const lock = await api.serverKeyLock();
        if (lock.locked) onLockDetected?.();
      } catch {
        /* bỏ qua */
      }
    } finally {
      setBusy(false);
    }
  };

  // Nút Kích hoạt chỉ mờ khi ĐÃ kích hoạt và không có thay đổi nào đang chờ
  // kích hoạt lại: gõ key mới hoặc sửa địa chỉ server là nút sáng lại ngay
  // (đường thoát khi đổi key/máy — không bao giờ tự khóa). Chưa kích hoạt
  // hoặc vừa kích hoạt lỗi thì nút luôn bấm được.
  const pendingKey = key.trim() !== "";
  const activateDirty = pendingKey || (view !== null && baseUrl !== view.base_url);
  const activateDisabled =
    busy || (!view?.has_key && !pendingKey) || (view?.connected === true && !activateDirty);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()} role="dialog" aria-label="Cài đặt Media Server">
        <div className="modal-head">
          <h3>Media Server</h3>
          <button className="ghost" onClick={onClose} aria-label="Đóng">
            ✕
          </button>
        </div>

        {view ? (
          <>
            <ul className="status-list">
              <li>Trạng thái: {view.connected ? `✓ đã kích hoạt (hết hạn ${view.expires_at ?? "?"})` : "chưa kích hoạt"}</li>
              <li>Activation key: {view.has_key ? "✓ đã cấu hình" : "✗ chưa có"}</li>
              <li>
                Device ID: {view.device_id}{" "}
                <button type="button" className="ghost" onClick={() => void copyDeviceId()} title="Chép Device ID">
                  {copied ? "Đã chép ✓" : "📋 Chép"}
                </button>
              </li>
              <li>AI router: {view.ai_has_key ? "✓ đã có key" : "✗ chưa có key"}{view.ai_base_url ? ` — ${view.ai_base_url}` : ""}</li>
            </ul>
            <label className="field">
              <span>Địa chỉ server</span>
              <input
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                placeholder="https://8642-….instabox.tech"
              />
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
              Có địa chỉ router thì AI đi qua router này; để trống thì dùng API key như cũ.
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
              <select value={aiModel} onChange={(e) => setAiModel(e.target.value)}>
                {MODEL_OPTIONS.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.label}
                  </option>
                ))}
                {aiModel && !MODEL_OPTIONS.some((o) => o.id === aiModel) ? (
                  <option value={aiModel}>{aiModel}</option>
                ) : null}
              </select>
            </label>
            <div className="modal-actions">
              <button className="primary" disabled={busy} onClick={() => void testRouter()}>
                Kiểm tra router
              </button>
              <button className="primary" disabled={busy} onClick={() => void save()}>
                Lưu cấu hình
              </button>
              <button className="primary" disabled={activateDisabled} onClick={() => void activate()}>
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
