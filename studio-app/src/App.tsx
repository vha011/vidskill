import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import PresetCarousel from "./components/PresetCarousel";
import VideoPlayerPanel from "./components/VideoPlayerPanel";
import ChatPanel, { newMsg, type ChatMsg, type ProgressLine } from "./components/ChatPanel";
import VoiceStudio from "./components/VoiceStudio";
import MuseConnect from "./components/MuseConnect";
import ServerSettings from "./components/ServerSettings";
import { mergeServerPresets, PRESETS, VOICES, type Preset, type ThemeOption, type Voice } from "./data/catalog";
import { api, displayPath, fmtSize, type FolderScanResult, type PathsInfo, type VideoItem } from "./lib/api";
import RuntimeGate from "./components/RuntimeSetup";
import { runSummaryText, usePipeline, type RunSummary } from "./lib/pipeline";

type Toast = { id: string; msg: string; kind: "ok" | "err" };

const LS_SPLIT = "vidskill.split";
const LS_SWAP = "vidskill.swapped";
const LS_PRESET = "vidskill.preset";
const LS_VOICE = "vidskill.voice";
const LS_THEME = "vidskill.theme";
// v2: cache lưu RESPONSE THÔ của server (không lưu kết quả đã gộp) để mỗi lần
// mở app merge lại từ catalog đóng gói — cache cũ lưu danh sách đã gộp (tụt còn
// 3 preset + chip theme rỗng) không khóa được danh mục nữa.
const LS_PRESETS_CACHE = "vidskill.presetsCache.v3";
// v2: đổi key để chiều cao lớn đã lưu ở bản cũ không áp sang mặc định mới (chỉ hiện 1 dòng giọng)
const LS_VOICE_H = "vidskill.voiceHeight.v2";
/** Tiền tố key localStorage lưu tổng kết lượt chạy gần nhất, theo đường dẫn thư mục dự án. */
const LS_RUN_PREFIX = "vidskill.lastRun.v1::";
const runSummaryKey = (projectDir: string) => `${LS_RUN_PREFIX}${projectDir}`;
/** Chiều cao mặc định của Voice Studio: header/lọc (~46) + padding lưới (10+14) + đúng 1 dòng card giọng (~52) + biên. */
const VOICE_ONE_ROW_H = 132;

const readLS = (k: string): string | null => {
  try {
    return localStorage.getItem(k);
  } catch {
    return null;
  }
};
const writeLS = (k: string, v: string) => {
  try {
    localStorage.setItem(k, v);
  } catch {
    /* bỏ qua */
  }
};

function StudioShell({ onKeyLock }: { onKeyLock: () => void }) {
  // ---------- trạng thái dữ liệu ----------
  const [paths, setPaths] = useState<PathsInfo | null>(null);
  const [pendingOutput, setPendingOutput] = useState<string | null>(null);
  const [pendingDir, setPendingDir] = useState<{
    kind: "root" | "voice_samples" | "muse2api";
    label: string;
    dir: string;
  } | null>(null);
  const [thumbVersion, setThumbVersion] = useState(0);
  const [reloadingThumbs, setReloadingThumbs] = useState(false);
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [activePath, setActivePath] = useState<string | null>(null);

  // ---------- tầng 1 ----------
  const [presetId, setPresetId] = useState<string | null>(() => readLS(LS_PRESET));
  const [presets, setPresets] = useState<Preset[]>(() => {
    try {
      const raw = readLS(LS_PRESETS_CACHE);
      const parsed = raw
        ? (JSON.parse(raw) as { presets?: unknown; baseUrl?: string })
        : null;
      return parsed && Array.isArray(parsed.presets)
        ? mergeServerPresets(parsed.presets, parsed.baseUrl)
        : PRESETS;
    } catch {
      return PRESETS;
    }
  });
  const [themeId, setThemeId] = useState<string | null>(() => readLS(LS_THEME));

  // ---------- tầng 2 ----------
  const [split, setSplit] = useState<number>(() => {
    const v = Number(readLS(LS_SPLIT));
    return Number.isFinite(v) && v >= 25 && v <= 75 ? v : 58;
  });
  const [swapped, setSwapped] = useState<boolean>(() => readLS(LS_SWAP) === "1");
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [progress, setProgress] = useState<ProgressLine[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  /** Nhãn pha đang chạy của send() — hiện ở thanh trạng thái trong khung chat. */
  const [sendPhase, setSendPhase] = useState<string | null>(null);

  // ---------- tầng 3 ----------
  const [voiceId, setVoiceId] = useState<string | null>(() => readLS(LS_VOICE));
  const [voiceCollapsed, setVoiceCollapsed] = useState(false);
  const [voiceHeight, setVoiceHeight] = useState<number>(() => {
    const v = Number(readLS(LS_VOICE_H));
    const cap = Math.max(VOICE_ONE_ROW_H, Math.round(window.innerHeight * 0.4));
    return Number.isFinite(v) && v >= VOICE_ONE_ROW_H ? Math.min(v, 560, cap) : VOICE_ONE_ROW_H;
  });

  useEffect(() => {
    writeLS(LS_VOICE_H, String(voiceHeight));
  }, [voiceHeight]);
  const [showMuse, setShowMuse] = useState(false);
  const [showServer, setShowServer] = useState(false);

  // ---------- dây chuyền Python (Phase 2) ----------
  const pipe = usePipeline();
  const [slug, setSlug] = useState<string | null>(null);
  /** Tổng kết lượt chạy gần nhất của dự án đang mở (nạp/lưu localStorage theo dự án). */
  const [savedRun, setSavedRun] = useState<RunSummary | null>(null);
  const slugRef = useRef<string | null>(null);
  slugRef.current = slug;

  // Đổi dự án → nạp lại danh sách bước theo họ của dự án đó (dự án
  // stickman dùng bước engine thay cụm cards/lint/render).
  const loadSteps = pipe.loadSteps;
  useEffect(() => {
    void loadSteps(slug);
  }, [slug, loadSteps]);
  const handledRunRef = useRef<RunSummary | null>(null);

  // ---------- hỏi–đáp dữ liệu thiếu họ Bds ----------
  /** Dự án đang chờ user trả lời dữ liệu thiếu trong chat (trạng thái bền ở
   *  bds_state.json phía runner — nạp lại mỗi khi đổi dự án). */
  const [bdsWait, setBdsWait] = useState(false);
  const bdsWaitRef = useRef(false);
  bdsWaitRef.current = bdsWait;
  const messagesRef = useRef<ChatMsg[]>([]);
  messagesRef.current = messages;
  /** Câu lệnh Create do chat tự do tổng hợp, đang chờ user xác nhận. */
  const chatCreateRef = useRef<string | null>(null);
  /** Bảng quét thư mục video gần nhất (số thứ tự → file) để "dùng file số N" tra lại. */
  const folderScanRef = useRef<{ folder: string; files: { index: number; name: string; path: string }[] } | null>(null);
  useEffect(() => {
    if (!slug) {
      setBdsWait(false);
      return;
    }
    let on = true;
    api
      .aiBdsStatus(slug)
      .then((s) => {
        if (on) setBdsWait(!!s?.awaiting);
      })
      .catch(() => {});
    return () => {
      on = false;
    };
  }, [slug]);

  /** Bắt đầu dây chuyền từ bước đầu của họ dự án (họ Bds: `engine`). */
  const startChain = useCallback(
    async (targetSlug: string, themeForRun: string | null) => {
      const famSteps = await pipe.loadSteps(targetSlug);
      const firstStep = famSteps?.[0]?.id ?? "voiceover";
      const { id: rid, error: runErr } = await pipe.run({
        step: firstStep,
        slug: targetSlug,
        chain: true,
        quality: "standard",
        theme: themeForRun,
      });
      return { rid, runErr, firstStep };
    },
    [pipe],
  );

  // Mở dự án nào thì nạp tổng kết lượt chạy gần nhất của đúng dự án đó.
  useEffect(() => {
    if (!slug || !paths) {
      setSavedRun(null);
      return;
    }
    const raw = readLS(runSummaryKey(`${paths.output}\\${slug}`));
    try {
      setSavedRun(raw ? (JSON.parse(raw) as RunSummary) : null);
    } catch {
      setSavedRun(null);
    }
  }, [slug, paths]);

  // Lượt chạy vừa kết thúc: thêm 1 dòng tổng kết vào khung chat + lưu theo dự án.
  useEffect(() => {
    const s = pipe.lastRun;
    if (!s || handledRunRef.current === s) return;
    handledRunRef.current = s;
    const outcomeLabel = s.outcome === "success" ? "Hoàn thành" : s.outcome === "cancelled" ? "Đã hủy" : "Kết thúc lỗi";
    setMessages((m) => [...m, newMsg("system", `⏱ ${runSummaryText(s)} — ${outcomeLabel}`)]);
    setSavedRun(s);
    const runSlug = slugRef.current;
    if (runSlug && paths) {
      writeLS(runSummaryKey(`${paths.output}\\${runSlug}`), JSON.stringify(s));
    }
  }, [pipe.lastRun, paths]);

  // ---------- toast ----------
  const [toasts, setToasts] = useState<Toast[]>([]);
  const toast = useCallback((msg: string, kind: "ok" | "err" = "ok") => {
    const id = Math.random().toString(36).slice(2, 9);
    setToasts((t) => [...t, { id, msg, kind }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4200);
  }, []);

  // ---------- nạp dữ liệu ----------
  const refresh = useCallback(async () => {
    try {
      const [p, v] = await Promise.all([api.getPaths(), api.listVideos()]);
      setPaths(p);
      setVideos(v);
      setActivePath((cur) => (cur && v.some((x) => x.path === cur) ? cur : v[0]?.path ?? null));
    } catch (e) {
      toast(`Không đọc được dữ liệu: ${e}`, "err");
    }
  }, [toast]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  // Nút "Làm mới" trong panel video bắn event toàn cục
  useEffect(() => {
    const h = () => void refresh();
    window.addEventListener("vidskill:refresh", h);
    return () => window.removeEventListener("vidskill:refresh", h);
  }, [refresh]);

  // Dây chuyền chạy xong → nạp lại danh sách video (file .mp4 mới xuất hiện).
  useEffect(() => {
    if (pipe.runId === null && pipe.state["qa"]?.status === "ok") {
      void refresh();
    }
  }, [pipe.runId, pipe.state, refresh]);

  // Nạp giọng đã chọn từ voice_choice.txt (nếu có) — nguồn sự thật từ repo
  useEffect(() => {
    void (async () => {
      try {
        const saved = await api.readVoiceChoice();
        if (saved && !readLS(LS_VOICE)) {
          setVoiceId(saved);
          writeLS(LS_VOICE, saved);
        }
      } catch {
        /* bỏ qua */
      }
    })();
  }, []);

  // Preset từ Media Server (GET /showreels): server là nguồn chính khi đã cấu
  // hình + có mạng; lỗi/offline thì giữ cache local hoặc catalog đóng gói.
  // `manual` = người dùng bấm nút tải lại hình thẻ: luôn báo kết quả bằng toast
  // và ép PresetThumb nạp lại hình kể cả khi payload không đổi.
  const reloadShowreels = useCallback(
    async (manual: boolean) => {
      try {
        const data = await api.serverShowreels();
        if (!data) {
          if (manual) {
            toast(
              "Media Server chưa trả danh sách preset — kiểm tra cấu hình server hoặc server đang ngủ.",
              "err",
            );
          }
          return;
        }
        const settings = await api.serverGetSettings().catch(() => null);
        const baseUrl = settings?.base_url || undefined;
        const merged = mergeServerPresets(data.presets, baseUrl);
        setPresets(merged);
        writeLS(LS_PRESETS_CACHE, JSON.stringify({ presets: data.presets, baseUrl }));
        if (manual) {
          setThumbVersion((v) => v + 1);
          toast(`Đã tải lại hình thẻ: ${merged.length} preset từ Media Server.`);
        }
      } catch (e) {
        if (manual) {
          toast(`Không tải lại được hình thẻ: ${e}`, "err");
          return;
        }
        /* offline hoặc chưa cấu hình server — giữ danh sách hiện tại */
        try {
          const lock = await api.serverKeyLock();
          if (lock.locked) onKeyLock();
        } catch {
          /* bỏ qua */
        }
      }
    },
    [onKeyLock, toast],
  );

  useEffect(() => {
    void reloadShowreels(false);
  }, [reloadShowreels]);

  const onReloadThumbs = useCallback(async () => {
    setReloadingThumbs(true);
    try {
      await reloadShowreels(true);
    } finally {
      setReloadingThumbs(false);
    }
  }, [reloadShowreels]);

  // Watcher phía Rust thấy .mp4 mới trong output/ → chỉ nạp lại danh sách,
  // KHÔNG tự chuyển video đang xem: refresh() giữ selection theo đường dẫn,
  // chỉ rơi về video đầu khi chưa chọn gì hoặc file đang chọn đã bị xoá.
  useEffect(() => {
    let un: (() => void) | undefined;
    void api
      .onVideoReady(() => {
        void refresh();
      })
      .then((u) => {
        un = u;
      });
    return () => un?.();
  }, [refresh]);

  // ---------- đổi thư mục output ----------
  const pickOutput = useCallback(async () => {
    try {
      const picked = await api.pickOutputDir();
      if (!picked || !paths) return;
      if (displayPath(picked) === displayPath(paths.output)) return;
      setPendingOutput(picked);
    } catch (e) {
      toast(`Không mở được hộp chọn thư mục: ${e}`, "err");
    }
  }, [paths, toast]);

  const confirmOutput = useCallback(async () => {
    if (!pendingOutput) return;
    try {
      await api.setOutputDir(pendingOutput);
      setPendingOutput(null);
      await refresh();
      toast("Đã đổi thư mục lưu video.");
    } catch (e) {
      toast(`Không đổi được thư mục lưu: ${e}`, "err");
    }
  }, [pendingOutput, refresh, toast]);

  // ---------- đổi thư mục root / voices / muse2api ----------
  const pickCustomDir = useCallback(
    async (
      kind: "root" | "voice_samples" | "muse2api",
      label: string,
      current: string,
      title: string,
    ) => {
      try {
        const picked = await api.pickFolder(title);
        if (!picked) return;
        if (displayPath(picked) === displayPath(current)) return;
        setPendingDir({ kind, label, dir: picked });
      } catch (e) {
        toast(`Không mở được hộp chọn thư mục: ${e}`, "err");
      }
    },
    [toast],
  );

  const confirmCustomDir = useCallback(async () => {
    if (!pendingDir) return;
    try {
      await api.setCustomDir(pendingDir.kind, pendingDir.dir);
      setPendingDir(null);
      await refresh();
      toast(`Đã đổi thư mục ${pendingDir.label}.`);
    } catch (e) {
      toast(`Không đổi được thư mục ${pendingDir.label}: ${e}`, "err");
    }
  }, [pendingDir, refresh, toast]);

  // ---------- preset ----------
  const preset: Preset | null = useMemo(
    () => presets.find((p) => p.id === presetId) ?? null,
    [presetId, presets],
  );
  const theme: ThemeOption | null = useMemo(
    () => preset?.themes?.find((t) => t.id === themeId) ?? preset?.themes?.[0] ?? null,
    [preset, themeId],
  );
  const voice: Voice | null = useMemo(() => VOICES.find((v) => v.id === voiceId) ?? null, [voiceId]);

  // ---------- chat: dựng câu lệnh cho agent ----------
  const buildCommand = useCallback(
    (topic: string): string => {
      const parts: string[] = ["A"];
      if (preset) parts.push(preset.name);
      if (voice) parts.push(voice.id);
      parts.push("60 giây");
      const themeName = theme?.name;
      if (themeName) parts.push(`[${themeName}]`);
      const cmd = parts.join(", ");
      return topic.trim() ? `${cmd}, ${topic.trim()}` : `${cmd}, `;
    },
    [preset, voice, theme],
  );

  /**
   * Khi preset / theme / giọng đổi mà ô chat đang chứa câu lệnh dựng sẵn,
   * viết lại câu lệnh đó (giữ nguyên phần chủ đề người dùng đã gõ).
   */
  const syncCommand = useCallback(
    (next: { preset?: Preset | null; theme?: ThemeOption | null; voice?: Voice | null }) => {
      setDraft((cur) => {
        if (!cur.startsWith("A,")) return cur;
        // Tách chủ đề bằng cách NHẬN DIỆN các đoạn đầu theo cấu trúc, không đếm vị trí:
        // bản cũ `slice(4)` tưởng đầu câu lệnh luôn có đúng 4 đoạn, nên khi có theme,
        // đoạn `[theme]` bị tính là chủ đề và bị dán thêm một bản sao ở mỗi lần đồng bộ.
        const segs = cur.split(", ");
        let i = 1;
        const isDuration = (s: string) => /^\d+\s*(giây|phút|s|min)$/.test(s);
        if (i < segs.length && presets.some((x) => x.name === segs[i])) i++;
        if (i + 1 < segs.length && isDuration(segs[i + 1])) i++; // đoạn giọng: đứng ngay trước thời lượng
        if (i < segs.length && isDuration(segs[i])) i++; // đoạn thời lượng
        // Mọi đoạn [theme] liên tiếp (kể cả bản sao do lỗi cũ, theme chứa ", " trong ngoặc)
        // đều thuộc đầu câu lệnh — nuốt hết để dựng lại đúng một theme từ state.
        while (i < segs.length && segs[i].startsWith("[")) {
          while (i < segs.length && !segs[i].endsWith("]")) i++;
          i++;
        }
        const topic = segs.slice(i).join(", ");
        const parts: string[] = ["A"];
        const p = next.preset !== undefined ? next.preset : preset;
        const t = next.theme !== undefined ? next.theme : theme;
        const v = next.voice !== undefined ? next.voice : voice;
        if (p) parts.push(p.name);
        if (v) parts.push(v.id);
        parts.push("60 giây");
        if (t) parts.push(`[${t.name}]`);
        const head = parts.join(", ");
        return topic ? `${head}, ${topic}` : `${head}, `;
      });
    },
    [preset, theme, voice, presets],
  );

  const selectPreset = useCallback(
    (p: Preset, t: ThemeOption | null) => {
      setPresetId(p.id);
      writeLS(LS_PRESET, p.id);
      if (t) {
        setThemeId(t.id);
        writeLS(LS_THEME, t.id);
      } else {
        setThemeId(null);
        writeLS(LS_THEME, "");
      }
      syncCommand({ preset: p, theme: t });
    },
    [syncCommand],
  );

  const changeTheme = useCallback(
    (t: ThemeOption | null) => {
      setThemeId(t?.id ?? null);
      writeLS(LS_THEME, t?.id ?? "");
      syncCommand({ theme: t });
    },
    [syncCommand],
  );

  const pushToChat = useCallback(
    (topic: string) => {
      // Chỉ điền vào ô nhập + focus: lịch sử chat chỉ thêm khi người dùng thật sự Gửi/Enter (trong send()).
      const cmd = buildCommand(topic);
      setDraft(cmd);
      // Đưa con trỏ vào cuối ô chat để gõ tiếp chủ đề
      requestAnimationFrame(() => {
        const ta = document.querySelector<HTMLTextAreaElement>(".composer textarea");
        ta?.focus();
        ta?.setSelectionRange(ta.value.length, ta.value.length);
      });
    },
    [buildCommand],
  );

  // ---------- dây chuyền Python (Phase 2) ----------
  /** Chạy một bước (hoặc cả dây chuyền) trên slug hiện tại. */
  const runStep = useCallback(
    (stepId: string, chain: boolean) => {
      if (!slug) {
        toast("Chưa có dự án — gửi câu lệnh trước để Studio tạo thư mục dự án.", "err");
        return;
      }
      if (pipe.busy) return;
      void pipe
        .run({ step: stepId, slug, chain, quality: "standard" })
        .then(({ error }) => {
          if (error) toast(`Không chạy được bước: ${error}`, "err");
        });
    },
    [pipe, slug, toast],
  );

  /**
   * Gửi tin trong chat → tạo dự án (nếu chưa có) rồi chạy dây chuyền.
   *
   * Câu lệnh có dạng `A, <preset>, <giọng>, <thời lượng>, [<theme>], <chủ đề>`.
   * `parse_command` phía Rust bóc các trường; slug lấy từ chủ đề.
   */
  const send = useCallback(async () => {
    // Chốt chặn gửi trùng: đang soạn/dựng thì ô chat khoá, send() cũng không vào.
    if (busy || pipe.busy) return;
    const text0 = draft.trim();
    if (!text0) return;
    let text = text0;
    setMessages((m) => [...m, newMsg("user", text)]);
    setDraft("");
    setBusy(true);
    setSendPhase("Đang xử lý yêu cầu");
    const addLine = (t: string, kind: ProgressLine["kind"]) =>
      setProgress((p) => [...p, { id: Math.random().toString(36).slice(2, 9), text: t, kind }]);

    // Dự án họ Bds đang chờ trả lời dữ liệu thiếu: tin nhắn này là CÂU TRẢ
    // LỜI (dán nguyên tin rao cũng được), không đẩy sang Edit Agent.
    if (slug && bdsWaitRef.current) {
      try {
        addLine("• Đang bóc tách dữ liệu anh vừa gửi vào INPUT.md…", "step");
        const res = await api.aiBdsAnswer(slug, text);
        const filledLines = Object.entries(res.filled_fields ?? {}).map(([k, v]) => `- ${k}: ${v}`);
        if (res.places_added?.length) {
          filledLines.push(`- Địa điểm xung quanh: ${res.places_added.join(", ")}`);
        }
        if (res.voice) {
          await api.writeVoiceChoice(res.voice).catch(() => {});
          filledLines.push(`- Giọng đọc: ${res.voice}`);
        }
        const filledText = filledLines.length ? filledLines.join("\n") : "(chưa bóc tách được trường nào từ câu trả lời)";
        if (res.awaiting) {
          addLine("• Còn thiếu 'Vị trí lô đất' (tọa độ đọc được) — chờ anh bổ sung trong chat.", "step");
          setMessages((m) => [
            ...m,
            newMsg(
              "assistant",
              `Đã ghi vào INPUT.md:\n\n${filledText}\n\nCòn thiếu mục bắt buộc để dựng bản đồ vệ tinh — anh bổ sung giúp em ngay trong chat:\n\n${(res.questions ?? []).join("\n")}`,
            ),
          ]);
        } else {
          setBdsWait(false);
          addLine("✓ Đã đủ dữ kiện — bắt đầu dây chuyền dựng.", "ok");
          setMessages((m) => [
            ...m,
            newMsg(
              "assistant",
              `Đã ghi vào INPUT.md:\n\n${filledText}\n\nĐã đủ dữ kiện — em bắt đầu dựng video **${slug}**, tiến độ chạy ở bảng Bước như thường lệ (tải các lớp ảnh vệ tinh, sinh giọng đọc, trộn nhạc, render).`,
            ),
          ]);
          const { rid, runErr } = await startChain(slug, theme?.id ?? null);
          if (!rid) {
            addLine(`✗ Không bắt đầu được dây chuyền: ${runErr ?? "lỗi không rõ"}`, "err");
            setMessages((m) => [
              ...m,
              newMsg("assistant", `Đã đủ dữ kiện nhưng **không bắt đầu được dây chuyền dựng**: ${runErr ?? "lỗi không rõ"}`, true),
            ]);
          }
        }
      } catch (e) {
        addLine(`✗ ${String(e)}`, "err");
        setMessages((m) => [...m, newMsg("assistant", `Không xử lý được câu trả lời: ${String(e)}`, true)]);
      } finally {
        setBusy(false);
        setSendPhase(null);
      }
      return;
    }

    // Đọc cả thư mục video: tin nhắn chứa đường dẫn thư mục (kèm ý "đọc /
    // quét thư mục" hoặc chỉ dán đúng đường dẫn) → runner quét từng file,
    // STUDIO đăng bảng tổng hợp đánh số; bảng lưu vào folderScanRef +
    // folder_scan.json phía backend để "dùng file số N" tra lại được.
    const winPath =
      text.match(/"([A-Za-z]:\\[^"\n]+?)"/)?.[1]?.trim() ??
      text.match(/([A-Za-z]:\\[^\s"\n]+)/)?.[1]?.trim();
    const isVideoPath = !!winPath && /\.(mp4|mov|mkv|webm|avi)$/i.test(winPath);
    const barePath = !!winPath && text.replace(/["']/g, "").trim() === winPath;
    if (winPath && !isVideoPath && (barePath || /(thư mục|folder|quét|đọc)/i.test(text))) {
      try {
        addLine(`• Đang đọc thư mục ${winPath}…`, "step");
        setSendPhase("Đang đọc thư mục video");
        const res: FolderScanResult = await api.aiFolderScan(winPath);
        folderScanRef.current = {
          folder: res.folder,
          files: res.files.map((f) => ({ index: f.index, name: f.name, path: f.path })),
        };
        const rows = res.files.map((f) => {
          const meta = [
            f.duration ? `${f.duration} giây` : "chưa rõ độ dài",
            f.resolution || "chưa rõ khung",
            f.has_audio ? "có tiếng" : "không có tiếng",
            fmtSize(f.size_bytes),
          ].join(" · ");
          let vis: string;
          if (!f.vision_ok) {
            vis = "chưa đọc được chữ/cảnh bằng AI thị giác lượt này";
          } else if (f.vision_text || f.vision_scenes.length) {
            vis = [
              f.vision_text ? `chữ trên video: “${f.vision_text}”` : "",
              f.vision_scenes.length ? `cảnh: ${f.vision_scenes.join("; ")}` : "",
            ]
              .filter(Boolean)
              .join(" · ");
          } else {
            vis = "AI thị giác không thấy chữ hay cảnh nổi bật";
          }
          return `${f.index}. **${f.name}** — ${meta}\n   ${vis}`;
        });
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            `Đã đọc thư mục \`${res.folder}\`: **${res.total} video**${res.remaining ? ` — lượt này em đọc trước ${res.scanned} file đầu, còn ${res.remaining} file chưa đọc (mỗi lần tối đa 20 file; anh chia nhỏ thư mục nếu cần đọc nốt)` : ""}:\n\n${rows.join("\n")}\n\nMuốn dùng file nào làm video nguồn cho preset BĐS, anh nhắn **“dùng file số N”** — em chọn sẵn preset BĐS và điền câu lệnh tạo video với file đó làm nguồn.`,
          ),
        ]);
      } catch (e) {
        addLine(`✗ ${String(e)}`, "err");
        setMessages((m) => [...m, newMsg("assistant", `Không đọc được thư mục: ${String(e)}`, true)]);
      } finally {
        setBusy(false);
        setSendPhase(null);
      }
      return;
    }

    // Chọn file theo số thứ tự trong bảng quét thư mục gần nhất: tra đúng
    // đường dẫn, chọn sẵn preset BĐS và điền câu lệnh Create (đường tạo
    // video nguồn hiện có) vào ô nhập để user kiểm tra rồi bấm Gửi.
    const pickMatch =
      text.match(/^(?:dùng|chọn|lấy)\s+(?:file\s+)?(?:số\s+)?(\d{1,2})\b/i) ||
      text.match(/^file\s+(?:số\s+)?(\d{1,2})\b/i);
    if (pickMatch) {
      const idx = parseInt(pickMatch[1], 10);
      try {
        let entry = folderScanRef.current?.files.find((f) => f.index === idx) ?? null;
        if (!entry) {
          const pk = await api.aiFolderPick(idx);
          entry = { index: pk.index, name: pk.name, path: pk.path };
        }
        const bds = presets.find((pp) => pp.id === "bds-review-sales") ?? null;
        if (bds && bds.id !== presetId) {
          setPresetId(bds.id);
          writeLS(LS_PRESET, bds.id);
        }
        const cmd = ["A", bds?.name ?? preset?.name ?? "", voice?.id ?? "Trúc Ly", "60 giây", `\"${entry.path}\"`]
          .filter((s) => s !== "")
          .join(", ");
        setDraft(cmd);
        requestAnimationFrame(() => {
          const ta = document.querySelector<HTMLTextAreaElement>(".composer textarea");
          ta?.focus();
          ta?.setSelectionRange(ta.value.length, ta.value.length);
        });
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            `Đã chọn file số ${idx}: **${entry.name}**\n\`${entry.path}\`\n\nEm đã ${bds ? "chọn sẵn preset **bds-review-sales** và " : ""}điền câu lệnh tạo video với file này làm video nguồn vào ô chat — anh kiểm tra giọng/thời lượng trong câu lệnh rồi bấm **Gửi** để dựng.`,
          ),
        ]);
      } catch (e) {
        addLine(`✗ ${String(e)}`, "err");
        setMessages((m) => [...m, newMsg("assistant", `Không chọn được file số ${idx}: ${String(e)}`, true)]);
      } finally {
        setBusy(false);
        setSendPhase(null);
      }
      return;
    }

    // Chat tự do vừa đề xuất tạo video và đang chờ xác nhận: câu này mà là
    // gật đầu thì chạy câu lệnh đã tổng hợp qua đường Create cũ; là từ chối
    // thì huỷ đề xuất; là nội dung khác thì bỏ đề xuất, xử lý như thường.
    if (chatCreateRef.current) {
      if (/^(ok|ô kê|oke|đồng ý|chạy|chạy luôn|dựng|dựng luôn|làm luôn|ừ|được)([\s.!…]|$)/i.test(text)) {
        text = chatCreateRef.current;
        chatCreateRef.current = null;
      } else if (/^(không|huỷ|hủy|thôi|đừng|khoan)/i.test(text)) {
        chatCreateRef.current = null;
        setMessages((m) => [
          ...m,
          newMsg("assistant", "Dạ, em huỷ đề xuất tạo video vừa rồi — chưa chạy gì cả. Anh cần làm video gì thì cứ nói em."),
        ]);
        setBusy(false);
        setSendPhase(null);
        return;
      } else {
        chatCreateRef.current = null;
      }
    }

    // Phân biệt lệnh sửa rõ ràng với câu hỏi/thảo luận: có động từ sửa và
    // không mang dạng câu hỏi → Edit Agent; còn lại → chat hội thoại tự do.
    const isQuestion =
      /(\?\s*$|^(sao|tại sao|vì sao|gì|nào|bao nhiêu|bao lâu|như thế nào|thế nào|khi nào|ở đâu|ai)\b|cho (em|anh) hỏi|giải thích|hướng dẫn)/i.test(text);
    const isEditIntent =
      !isQuestion && /(sửa|đổi|thay|thêm|bớt|xóa|xoá|cắt|chỉnh|tăng|giảm|zoom|phóng to|thu nhỏ)/i.test(text);
    // Câu nêu trường + giá trị, không có động từ sửa — vd "giá 19 tỷ",
    // "giá đúng là 19,5 tỷ", "đọc giá sai, 19 tỷ mới đúng" — cũng là yêu
    // cầu sửa: đi đường Edit Agent tất định như lệnh sửa rõ ràng, không rơi
    // xuống chat tự do (ở đó AI chỉ hứa sửa mà đường sửa không hề nhận).
    const isFieldStatement =
      /(giá|gia)\b[^.!?\n]{0,60}\d[\d.,]*\s*(tỷ|tỉ|triệu)/i.test(text) ||
      /^\s*\d[\d.,]*\s*(tỷ|tỉ|triệu)(\s*đồng)?\s*[.!]?\s*$/i.test(text) ||
      /(số lô|diện tích|số điện thoại)\b[^.!?\n]{0,30}\d/i.test(text);

    // Chat hội thoại tự do qua AI router (mode `chat` của runner): hỏi đáp
    // trả lời trực tiếp; ý định tạo video → đăng tóm tắt + chờ xác nhận;
    // ý định sửa rõ ràng (intent.edit) → đi đường Edit Agent ngay.
    const runChat = async () => {
      try {
        addLine("• Đang trò chuyện với AI qua router…", "step");
        const history = messagesRef.current
          .filter((mm) => mm.role === "user" || mm.role === "assistant")
          .slice(-12)
          .map((mm) => ({ role: mm.role, content: mm.text }));
        const res = await api.aiChat(text, {
          slug,
          history,
          preset: preset?.id ?? null,
          voice: voice?.id ?? null,
        });
        if (res.intent?.type === "create") {
          const it = res.intent;
          const target = presets.find((pp) => pp.id === it.preset || pp.name === it.preset);
          if (target && target.id !== presetId) {
            setPresetId(target.id);
            writeLS(LS_PRESET, target.id);
          }
          const presetSeg = target?.name ?? preset?.name ?? it.preset ?? "";
          chatCreateRef.current = ["A", presetSeg, it.voice || voice?.id || "", it.seconds ? `${it.seconds} giây` : "", it.topic]
            .filter((s) => s !== "")
            .join(", ");
          setMessages((m) => [
            ...m,
            newMsg(
              "assistant",
              `${res.reply}\n\n**Tóm tắt yêu cầu tạo video:**\n- Preset: ${presetSeg || "—"}\n- Giọng: ${it.voice || voice?.id || "—"}\n- Thời lượng: ${it.seconds ? `${it.seconds} giây` : "—"}\n- Chủ đề/nguồn: ${it.topic}\n\nAnh trả lời **"chạy"** để em bắt đầu dựng, hoặc **"huỷ"** để bỏ — em chưa chạy gì cho tới khi anh xác nhận.`,
            ),
          ]);
        } else if (res.intent?.type === "edit" && slug) {
          // Chỉ đăng MỘT phản hồi theo kết quả sửa thật: không đăng trước
          // câu trả lời hội thoại của AI (nó chỉ là lời hứa "để em sửa"),
          // vì nếu đường sửa áp không được sẽ thành hai câu mâu thuẫn.
          try {
            const er = await api.aiEditProject(slug, res.intent.instruction || text);
            er.summary.forEach((line) => addLine(line, "ok"));
            setMessages((m) => [
              ...m,
              newMsg(
                "assistant",
                `Đã sửa **${slug}**:\n\n${er.summary.map((l) => `- ${l}`).join("\n")}${er.rerun !== false ? "\n\nĐang dựng lại video…" : ""}`,
              ),
            ]);
            if (er.rerun !== false) {
              const { rid, runErr } = await startChain(slug, theme?.id ?? null);
              if (!rid) {
                addLine(`✗ Không bắt đầu được dây chuyền: ${runErr ?? "lỗi không rõ"}`, "err");
              }
            }
          } catch (e) {
            addLine(`✗ ${String(e)}`, "err");
            setMessages((m) => [...m, newMsg("assistant", String(e), true)]);
          }
        } else {
          setMessages((m) => [...m, newMsg("assistant", res.reply)]);
        }
      } catch (e) {
        addLine(`✗ ${String(e)}`, "err");
        setMessages((m) => [...m, newMsg("assistant", `Em chưa trò chuyện được lúc này: ${String(e)}`, true)]);
      } finally {
        setBusy(false);
        setSendPhase(null);
      }
    };

    // Đã có dự án + tin nhắn không mở đầu bằng tiền tố tạo "A," → yêu cầu sửa
    // qua Edit Agent (chỉ nạp storyboard hiện tại, không nạp SKILL.md).
    if (slug && !/^a\s*,/i.test(text) && (isEditIntent || isFieldStatement)) {
      try {
        addLine("• Gửi yêu cầu sửa cho Edit Agent…", "step");
        const res = await api.aiEditProject(slug, text);
        res.summary.forEach((line) => addLine(line, "ok"));
        const willRerun = res.rerun !== false;
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            willRerun
              ? `Đã sửa **${slug}**:\n\n${res.summary.map((l) => `- ${l}`).join("\n")}\n\nĐang dựng lại video…`
              : `Về yêu cầu sửa **${slug}**:\n\n${res.summary.map((l) => `- ${l}`).join("\n")}`,
          ),
        ]);
        if (!willRerun) {
          // Runner báo không có thay đổi cần dựng lại (vd yêu cầu engine
          // chưa hỗ trợ) — summary đã nói rõ lý do, không chạy dây chuyền.
          return;
        }
        // Bước bắt đầu = bước đầu của họ dự án (họ Bds chỉ có `engine`,
        // không có `voiceover`) — backend từ chối bước ngoài danh sách họ.
        const editSteps = await pipe.loadSteps(slug);
        const { id: rid, error: runErr } = await pipe.run({
          step: editSteps?.[0]?.id ?? "voiceover",
          slug,
          chain: true,
          quality: "standard",
          theme: theme?.id ?? null,
        });
        if (rid) {
          addLine("• Đã bắt đầu dựng lại — theo dõi ở bảng Bước.", "step");
        } else {
          addLine(`✗ Không bắt đầu được dây chuyền: ${runErr ?? "lỗi không rõ"}`, "err");
          setMessages((m) => [
            ...m,
            newMsg("assistant", `Đã sửa kịch bản nhưng **không dựng lại được**: ${runErr ?? "lỗi không rõ"}`, true),
          ]);
        }
      } catch (e) {
        addLine(`✗ ${String(e)}`, "err");
        setMessages((m) => [...m, newMsg("assistant", `Không sửa được: ${String(e)}`, true)]);
      } finally {
        setBusy(false);
        setSendPhase(null);
      }
      return;
    }

    // Có dự án nhưng không phải lệnh sửa rõ ràng → chat hội thoại tự do.
    if (slug && !/^a\s*,/i.test(text)) {
      await runChat();
      return;
    }
    // Chưa có dự án + không phải câu lệnh "A," → chat hội thoại tự do.
    if (!slug && !/^a\s*,/i.test(text)) {
      await runChat();
      return;
    }

    try {
      const parsed = await api.parseCommand(text);
      // Preset hiệu lực của lượt tạo này = preset CÂU LỆNH nêu tên (theo id
      // hoặc tên hiển thị), không phải presetId đang giữ trong state: state
      // đó sống qua các phiên (localStorage) và bị luồng khác ghi đè (vd
      // chọn file sau khi quét thư mục tự chọn preset BĐS), nên đã có ca
      // user đang xem card Finpath mà Create lại scaffold bds-review-sales.
      // Câu lệnh nêu preset không tra được → dừng và báo rõ, không lùi về
      // preset đang chọn một cách im lặng.
      let effPreset: Preset | null = preset;
      if (parsed.preset) {
        const wanted = parsed.preset.trim().toLowerCase();
        const found =
          presets.find((pp) => pp.id.toLowerCase() === wanted || pp.name.toLowerCase() === wanted) ?? null;
        if (!found) {
          addLine(`✗ Không tra được preset “${parsed.preset}” trong danh sách preset.`, "err");
          setMessages((m) => [
            ...m,
            newMsg(
              "assistant",
              `Câu lệnh nêu preset **${parsed.preset}** nhưng em không tra được preset này trong danh sách hiện có — em dừng ở đây, không tự thay bằng preset khác. Anh chọn lại card preset rồi gửi lại giúp em.`,
              true,
            ),
          ]);
          setBusy(false);
          setSendPhase(null);
          return;
        }
        effPreset = found;
        if (found.id !== presetId) {
          setPresetId(found.id);
          writeLS(LS_PRESET, found.id);
        }
      }
      const effTheme: ThemeOption | null =
        effPreset && preset && effPreset.id === preset.id ? theme : effPreset?.themes?.[0] ?? null;
      const isBds = (effPreset?.id ?? "") === "bds-review-sales";
      let topic = parsed.topic || "";
      // Lệnh ngắn họ Bds kiểu `A, bds, 2 phút, "F:\\...\\video.mp4"`:
      // parse_command không tách được chủ đề (đường dẫn bị gán nhầm vào ô
      // giọng) — lấy cả câu lệnh làm chủ đề để runner tìm thấy video nguồn.
      if (isBds && !topic) topic = text;
      if (!topic) {
        addLine("✗ Chưa có chủ đề — gõ chủ đề sau dấu phẩy cuối cùng.", "err");
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            "Câu lệnh chưa có **chủ đề**. Ví dụ: `A, Vox Cards (v2 Chống lặp), Adam bựa, 60 giây, [Vox Cổ Điển], Elon Musk mua lại Twitter`.",
          ),
        ]);
        setBusy(false);
        setSendPhase(null);
        return;
      }

      const targetSlug = slug ?? (await api.makeSlug(topic));
      addLine(`• Chủ đề: ${topic}`, "step");
      addLine(`• Dự án: ${targetSlug}`, "dim");
      if (isBds) {
        const vm = text.match(/[A-Za-z]:\\[^\s"']+?\.(?:mp4|mov|mkv|webm)/i);
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            `Em đã nhận lựa chọn: **Cách A**, preset **bds-review-sales** (9:16), thời lượng ~${parsed.seconds ?? 60} giây${vm ? `, nguồn \`${vm[0]}\`` : ""}.`,
          ),
        ]);
      }

      // Tạo thư mục dự án từ template của preset (nếu chưa có).
      if (!slug) {
        setSendPhase("Đang tạo dự án");
        const skill = effPreset?.id ?? "explained-vox-cards";
        addLine(`• Tạo dự án từ preset “${skill}”…`, "dim");
        // `new-project` chỉ nhận theme khi preset có thư mục themes/; theme Vox là của
        // cards.py nên để backend tự bỏ qua (skill_has_themes) và truyền ở bước cards.
        const sc = await api.scaffoldProject(skill, targetSlug, null);
        setSlug(sc.slug);
        addLine(`✓ Đã tạo ${sc.project}`, "ok");
      }

      // Giọng đọc của dự án (họ Bds ghi vào INPUT.md; họ khác dùng ở bước voiceover).
      // parse_command có thể gán nhầm đường dẫn file vào ô giọng (lệnh ngắn họ Bds) — bỏ qua giá trị trông như đường dẫn.
      const parsedVoice = parsed.voice && !/[\\/:]/.test(parsed.voice) ? parsed.voice : undefined;
      const voiceId = parsedVoice ?? voice?.id ?? "Trúc Ly";
      addLine(`• Giọng đọc: ${voiceId}`, "dim");

      // Soạn script.json + storyboard.json TRƯỚC khi sinh giọng: build_voiceover.py
      // cần script.json, còn cards.py cần storyboard.json trỏ đúng số câu.
      setSendPhase("Đang soạn kịch bản");
      addLine("• Soạn kịch bản (script.json + storyboard.json)…", "step");
      // Đã cấu hình Thin Server → Create Agent soạn từ skill tối giản của
      // server; chưa cấu hình → khuôn tất định local như trước (Phase 3B).
      const srv = await api.serverGetSettings().catch(() => null);
      let nCau = 0;
      let nBeat = 0;
      let estSeconds = 0;
      let usedTheme = effTheme?.id ?? "vox-yellow";
      let bdsAwaiting = false;
      let bdsQuestions: string[] = [];
      let bdsAnalysisLines: string[] = [];
      if (srv?.has_key) {
        const ai = await api.aiDraftScript(topic, targetSlug, {
          preset: effPreset?.id ?? "explained-vox-cards",
          theme: usedTheme,
          voice: voiceId,
          seconds: parsed.seconds ?? 60,
        });
        nCau = ai.sentences;
        nBeat = ai.beats;
        estSeconds = Math.round(nCau * 4.5);
        ai.notes.forEach((n) => addLine(`• ${n}`, "dim"));
        if (ai.bds) {
          bdsAwaiting = !!ai.bds.awaiting;
          bdsQuestions = ai.bds.questions ?? [];
          bdsAnalysisLines = ai.bds.analysis_lines ?? [];
        }
      } else {
        const dr = await api.draftScript(topic, targetSlug, {
          seconds: parsed.seconds ?? 60,
          voice: voiceId,
          theme: usedTheme,
        });
        nCau = dr.script.sentences.length;
        nBeat = dr.storyboard.beats.length;
        estSeconds = Math.round(dr.estimate_seconds);
        usedTheme = dr.storyboard.theme;
      }
      addLine(`✓ ${nCau} câu · ~${estSeconds}s · ${nBeat} beat · theme ${usedTheme}`, "ok");
      // Họ Bds còn thiếu trường bắt buộc (tọa độ lô đất): KHÔNG khởi động dây
      // chuyền (trước đây vẫn bấm chạy → engine chết ở bước kiểm tra sau ~2
      // giây) — STUDIO đăng câu hỏi 6 mục trong chat và chờ trả lời.
      if (bdsAwaiting) {
        setBdsWait(true);
        addLine("• Còn thiếu dữ liệu bắt buộc — STUDIO hỏi trong chat, chưa khởi động dây chuyền.", "step");
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            `${bdsAnalysisLines.length ? bdsAnalysisLines.join("\n") + "\n\n" : ""}Để dựng được bản đồ vệ tinh và nội dung chuẩn (không bịa số liệu), anh gửi giúp em các thông tin còn thiếu (thiếu mục nào em sẽ bỏ phần đó):\n\n${bdsQuestions.join("\n")}\n\nAnh cứ trả lời tự do ngay trong ô chat này — dán nguyên văn tin rao bán cũng được, em tự bóc tách vào bảng nhập liệu.`,
          ),
        ]);
      } else {
      // Video cũ dùng cùng slug: xoá vo.wav/timing/mix/index.html để không trộn câu cũ.
      if (slug) {
        const cl = await api.cleanProject(targetSlug);
        if (cl.removed.length) {
          addLine(`• Dọn lần dựng trước: ${cl.removed.join(", ")}`, "dim");
        }
      }

      // Bước bắt đầu = bước đầu tiên trong danh sách bước của họ dự án:
      // họ cards/stickman/blueprint bắt đầu ở `voiceover`, họ Bds
      // (bds-review-sales) chỉ có một bước `engine` — gửi `voiceover`
      // cho họ Bds bị backend từ chối "Bước không hợp lệ: voiceover".
      const famSteps = await pipe.loadSteps(targetSlug);
      const firstStep = famSteps?.[0]?.id ?? "voiceover";
      const draftDesc =
        firstStep === "engine" && nCau === 0
          ? "Bảng nhập liệu INPUT.md đã soạn xong"
          : `Kịch bản đã soạn xong (${nCau} câu)`;
      const { id: rid, error: runErr } = await pipe.run({
        step: firstStep,
        slug: targetSlug,
        chain: true,
        quality: "standard",
        theme: usedTheme,
      });
      if (!rid) {
        addLine(`✗ Không bắt đầu được dây chuyền: ${runErr ?? "lỗi không rõ"}`, "err");
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            `${draftDesc} nhưng **không bắt đầu được dây chuyền dựng**: ${runErr ?? "lỗi không rõ"}`,
            true,
          ),
        ]);
      }
      if (rid) {
        addLine("• Đã bắt đầu dây chuyền — theo dõi ở bảng Bước.", "step");
        setMessages((m) => [
          ...m,
          newMsg(
            "assistant",
            `Đang dựng **${targetSlug}** với preset *${effPreset?.name ?? "Vox Cards"}*` +
              `${effTheme ? ` (theme ${effTheme.name})` : ""}, giọng **${voiceId}**.\n\n` +
              `Kịch bản: **${nCau} câu** · ~${estSeconds}s · ` +
              `**${nBeat} beat** (${usedTheme}).\n\n` +
              "Dây chuyền chạy các bước ở bảng Bước; bấm ▸ ở từng bước để xem log, ✕ Huỷ để dừng.\n\n" +
              (srv?.has_key
                ? "_Kịch bản do Create Agent soạn từ skill tối giản trên Media Server._"
                : "_Kịch bản do app soạn theo khuôn tất định — sửa `script.json` rồi chạy lại bước voiceover nếu muốn nội dung khác._"),
          ),
        ]);
      }
      }
    } catch (e) {
      addLine(`✗ ${String(e)}`, "err");
      setMessages((m) => [...m, newMsg("assistant", `Không chạy được: ${String(e)}`, true)]);
    } finally {
      setBusy(false);
      setSendPhase(null);
    }
  }, [busy, draft, pipe, preset, slug, theme, voice, toast, startChain]);

  const newSession = useCallback(() => {
    setMessages([]);
    setProgress([]);
    setDraft("");
    chatCreateRef.current = null;
    folderScanRef.current = null;
    bdsWaitRef.current = false;
    setBdsWait(false);
    setSlug(null);
    pipe.reset();
    toast("Đã mở phiên chat mới");
  }, [pipe, toast]);

  const chooseVoice = useCallback(
    async (v: Voice) => {
      setVoiceId(v.id);
      writeLS(LS_VOICE, v.id);
      syncCommand({ voice: v });
      try {
        await api.writeVoiceChoice(v.id);
        toast(`Đã chọn giọng "${v.id}" và ghi vào voice_choice.txt`);
      } catch (e) {
        toast(`Không ghi được voice_choice.txt: ${e}`, "err");
      }
    },
    [toast, syncCommand],
  );

  // ---------- splitter ----------
  const stageRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef(false);

  const onSplitMouseDown = (e: React.MouseEvent) => {
    e.preventDefault();
    dragRef.current = true;
    (e.target as HTMLElement).classList.add("dragging");
  };

  useEffect(() => {
    const onMove = (e: MouseEvent) => {
      if (!dragRef.current) return;
      const el = stageRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      let pct = ((e.clientX - rect.left) / rect.width) * 100;
      // tính theo panel đang ở bên trái
      const left = swapped ? 100 - pct : pct;
      pct = Math.max(25, Math.min(75, left));
      setSplit(pct);
    };
    const onUp = () => {
      if (!dragRef.current) return;
      dragRef.current = false;
      document.querySelectorAll(".splitter.dragging").forEach((n) => n.classList.remove("dragging"));
      writeLS(LS_SPLIT, String(split));
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
  }, [split, swapped]);

  // Lưu split khi thay đổi (debounce nhẹ qua effect)
  useEffect(() => {
    writeLS(LS_SPLIT, String(split));
  }, [split]);

  const swap = () => {
    setSwapped((s) => {
      writeLS(LS_SWAP, s ? "0" : "1");
      return !s;
    });
  };

  // ---------- render ----------
  const videoPanel = (
    <VideoPlayerPanel
      videos={videos}
      activePath={activePath}
      onActivePath={setActivePath}
      onToast={toast}
    />
  );
  const runningStep = pipe.steps.find((s) => pipe.state[s.id]?.status === "running");
  const workLabel = busy
    ? (sendPhase ?? "Đang xử lý yêu cầu")
    : pipe.busy
      ? runningStep
        ? `Đang chạy bước: ${runningStep.label.replace(/\s*\(.*\)\s*$/, "")}`
        : "Đang khởi động dây chuyền"
      : null;
  const chatPanel = (
    <ChatPanel
      messages={messages}
      progress={progress}
      draft={draft}
      onDraft={setDraft}
      onSend={() => void send()}
      onNewSession={newSession}
      busy={busy || pipe.busy}
      workLabel={workLabel}
      workError={busy || pipe.busy ? null : pipe.error}
      steps={pipe.steps}
      stepState={pipe.state}
      env={pipe.env}
      runStartedAt={pipe.runStartedAt}
      runSummary={savedRun}
      onRunStep={runStep}
      onCancelRun={() => void pipe.cancel()}
      onToast={toast}
    />
  );

  return (
    <div className="app-shell">
      <header className="titlebar" data-tauri-drag-region>
        <div className="brand">
          <span className="dot" />
          Vidskill Studio
        </div>
        <div className="paths">
          {paths ? (
            <>
              <button
                className="path-link"
                onClick={() => void pickCustomDir("root", "ROOT", paths.root, "Chọn thư mục gốc (ROOT)")}
                title="Bấm để đổi thư mục gốc (ROOT)"
              >
                ROOT <b>{displayPath(paths.root)}</b>
              </button>
              <button
                className="path-link"
                onClick={() => void pickOutput()}
                title="Bấm để đổi thư mục lưu video (OUTPUT)"
              >
                OUTPUT <b>{displayPath(paths.output)}</b>
              </button>
              <button
                className="path-link"
                onClick={() =>
                  void pickCustomDir("voice_samples", "VOICES", paths.voice_samples, "Chọn thư mục giọng mẫu (VOICES)")
                }
                title="Bấm để đổi thư mục giọng mẫu (VOICES)"
              >
                VOICES <b>{displayPath(paths.voice_samples)}</b>
              </button>
              <button
                className="path-link"
                onClick={() => void pickCustomDir("muse2api", "MUSE2API", paths.muse2api, "Chọn thư mục muse2api")}
                title="Bấm để đổi thư mục muse2api"
              >
                MUSE2API <b>{displayPath(paths.muse2api)}</b>
              </button>
            </>
          ) : (
            <span>Đang dò đường dẫn repo…</span>
          )}
        </div>
        <button
          className={`ghost icon-btn thumb-reload${reloadingThumbs ? " loading" : ""}`}
          onClick={() => void onReloadThumbs()}
          disabled={reloadingThumbs}
          title="Tải lại hình thẻ"
          aria-label="Tải lại hình thẻ"
        >
          <svg
            width="15"
            height="15"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <polyline points="23 4 23 10 17 10" />
            <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
          </svg>
        </button>
        <button className="ghost" onClick={() => setShowServer(true)}>
          Media Server
        </button>
        <button className="ghost" onClick={() => setShowMuse(true)}>
          Kết nối Muse
        </button>
      </header>

      {pendingOutput ? (
        <div className="output-confirm" role="alertdialog" aria-label="Xác nhận đổi thư mục lưu video">
          <span>
            Thư mục lưu mới: <b>{displayPath(pendingOutput)}</b>
          </span>
          <span className="spacer" />
          <button className="primary" onClick={() => void confirmOutput()}>
            Chọn thư mục lưu
          </button>
          <button className="ghost" onClick={() => setPendingOutput(null)}>
            Hủy thay đổi
          </button>
        </div>
      ) : null}

      {pendingDir ? (
        <div className="output-confirm" role="alertdialog" aria-label={`Xác nhận đổi thư mục ${pendingDir.label}`}>
          <span>
            Đổi thư mục {pendingDir.label} thành: <b>{displayPath(pendingDir.dir)}</b>
          </span>
          <span className="spacer" />
          <button className="primary" onClick={() => void confirmCustomDir()}>
            Áp dụng
          </button>
          <button className="ghost" onClick={() => setPendingDir(null)}>
            Hủy thay đổi
          </button>
        </div>
      ) : null}

      <div className="stage" ref={stageRef}>
        <PresetCarousel
          presets={presets}
          selectedId={presetId}
          themeId={theme?.id ?? null}
          onSelect={selectPreset}
          onThemeChange={changeTheme}
          onPushToChat={() => {
            newSession();
            pushToChat("");
          }}
          canPush={!!preset}
          repoPath={paths?.repo ?? null}
          thumbVersion={thumbVersion}
          onExpand={() => void reloadShowreels(false)}
        />

        <div className="panels" style={{ ["--split" as string]: `${split}fr`, ["--split-b" as string]: `${100 - split}fr` }}>
          {swapped ? chatPanel : videoPanel}

          <div
            className="splitter"
            onMouseDown={onSplitMouseDown}
            title="Kéo để đổi tỉ lệ · Bấm để đảo 2 panel"
            onDoubleClick={swap}
            role="separator"
            aria-orientation="vertical"
          />

          {swapped ? videoPanel : chatPanel}
        </div>
      </div>

      <VoiceStudio
        selectedVoice={voiceId}
        onChoose={chooseVoice}
        onToast={toast}
        collapsed={voiceCollapsed}
        onToggle={() => setVoiceCollapsed((v) => !v)}
        height={voiceHeight}
        onHeightChange={setVoiceHeight}
      />
      <footer className="statusbar">
        <span>
          Preset: <b>{preset?.name ?? "—"}</b>
          {theme ? <> · Theme: <b>{theme.name}</b></> : null}
        </span>
        <span>
          Giọng: <b>{voice?.id ?? "—"}</b>
        </span>
        <span className="spacer" />
        <button className="ghost icon-btn" onClick={swap} title="Đảo vị trí 2 panel">
          ⇄ Đảo panel
        </button>
        <span>
          {videos.length} video · {VOICES.length} giọng
        </span>
      </footer>

      <MuseConnect open={showMuse} onClose={() => setShowMuse(false)} onToast={toast} />
      <ServerSettings open={showServer} onClose={() => setShowServer(false)} onToast={toast} onLockDetected={onKeyLock} />

      <div className="toast-wrap">
        {toasts.map((t) => (
          <div key={t.id} className={`toast${t.kind === "err" ? " err" : ""}`}>
            {t.msg}
          </div>
        ))}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Màn hình khóa key kích hoạt: key đang dùng đã được dùng trên một máy khác
// (server trả 403 bound, phía Rust đã ghi key-lock.json). Lối thoát duy
// nhất là kích hoạt thành công — bằng key chính chủ mới, hoặc bằng key cũ
// sau khi Admin gỡ binding phía server.
// ---------------------------------------------------------------------------

function KeyLockScreen({ onUnlocked }: { onUnlocked: () => void }) {
  const [seconds, setSeconds] = useState(20);
  const [showServer, setShowServer] = useState(false);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");

  // Không thao tác gì → tự đóng app sau 20 giây; đứng yên khi đang mở cửa sổ nhập key.
  useEffect(() => {
    if (showServer) return;
    const t = setInterval(() => setSeconds((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(t);
  }, [showServer]);
  useEffect(() => {
    if (seconds === 0) void api.appExit();
  }, [seconds]);

  const attemptActivate = useCallback(async () => {
    setBusy(true);
    try {
      await api.serverActivate();
      onUnlocked();
    } catch (e) {
      setNote(`Kích hoạt chưa thành công: ${e}`);
      setSeconds(20);
    } finally {
      setBusy(false);
    }
  }, [onUnlocked]);

  return (
    <div className="modal-backdrop key-lock-screen">
      <div className="modal-card" role="alertdialog" aria-label="Key kích hoạt đã được sử dụng trên máy khác">
        <div className="modal-head">
          <h3>Key kích hoạt đã được sử dụng trên máy khác</h3>
        </div>
        <p>
          Key kích hoạt này đã được sử dụng trên một máy khác. Vui lòng liên hệ Admin để được cấp
          key kích hoạt chính chủ. Hãy sử dụng sản phẩm chính chủ để ủng hộ nhà phát triển.
        </p>
        {note ? <p className="hint">{note}</p> : null}
        <div className="modal-actions">
          <button className="primary" disabled={busy} onClick={() => setShowServer(true)}>
            Nhập key kích hoạt khác
          </button>
          <button disabled={busy} onClick={() => void attemptActivate()}>
            Thử kích hoạt lại
          </button>
          <button className="ghost" onClick={() => void api.appExit()}>
            Đóng app
          </button>
        </div>
        <p className="hint">App sẽ tự đóng sau {seconds} giây nếu không thao tác.</p>
      </div>
      <ServerSettings
        open={showServer}
        onClose={() => {
          setShowServer(false);
          // Đóng cửa sổ nhập key là thử kích hoạt luôn: chỉ kích hoạt thành
          // công mới gỡ được khóa (đúng thiết kế phía Rust).
          void attemptActivate();
        }}
        onToast={(msg) => setNote(msg)}
      />
    </div>
  );
}

export default function App() {
  const [gate, setGate] = useState<"checking" | "locked" | "open">("checking");

  // Cổng khởi động: còn file khóa key phía Rust thì không vào giao diện
  // chính và không gọi tài nguyên server — hiện màn hình khóa trước.
  useEffect(() => {
    let alive = true;
    void (async () => {
      try {
        const v = await api.serverKeyLock();
        if (alive) setGate(v.locked ? "locked" : "open");
      } catch {
        if (alive) setGate("open");
      }
    })();
    return () => {
      alive = false;
    };
  }, []);

  if (gate === "checking") {
    return (
      <div className="app-shell">
        <p className="hint" style={{ padding: 24 }}>
          Đang kiểm tra key kích hoạt…
        </p>
      </div>
    );
  }
  if (gate === "locked") {
    return <KeyLockScreen onUnlocked={() => setGate("open")} />;
  }
  return (
    <RuntimeGate>
      <StudioShell onKeyLock={() => setGate("locked")} />
    </RuntimeGate>
  );
}

