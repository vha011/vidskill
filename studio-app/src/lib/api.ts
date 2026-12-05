/**
 * Lớp bọc mỏng quanh Tauri `invoke`.
 * Khi chạy trong trình duyệt thuần (vite dev không kèm Tauri) các lệnh sẽ trả về
 * dữ liệu giả lập để UI vẫn render được — thuận tiện khi phát triển giao diện.
 */
import { invoke as tauriInvoke } from "@tauri-apps/api/core";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";

export type VideoItem = {
  slug: string;
  name: string;
  path: string;
  size: number;
  modified: number;
  has_qa: boolean;
  qa_path: string | null;
};

export type VoiceFile = { name: string; path: string };

export type PathsInfo = {
  root: string;
  repo: string;
  kit: string;
  output: string;
  voice_samples: string;
  muse2api: string;
  voices: VoiceFile[];
};

// ---------------------------------------------------------------------------
// Phase 2 — pipeline
// ---------------------------------------------------------------------------

export type PipelineStep = { id: string; label: string };

export type RunStepArgs = {
  step: string;
  slug: string;
  quality?: string;
  acts?: string | null;
  chain?: boolean;
  /** Bảng màu Vox cho `cards.py build --theme`. */
  theme?: string | null;
};

export type StepPlan = {
  step: string;
  program: string;
  args: string[];
  cwd: string;
  ok: boolean;
  problem: string | null;
};

export type EnvReport = {
  venv_python: string | null;
  node: string | null;
  npx: string | null;
  ffmpeg: string | null;
  kit_dir: string;
  kit_ok: boolean;
  scripts_ok: boolean;
  problems: string[];
};

export type ParsedCommand = {
  preset: string | null;
  voice: string | null;
  seconds: number | null;
  theme: string | null;
  topic: string;
};

export type ScaffoldResult = {
  slug: string;
  project: string;
  output: string;
  log: string[];
};

export type TimingSentence = {
  i: number;
  text: string;
  voice?: string | null;
  start: number;
  end: number;
  pause_after: number;
  kind: string;
  scene_end: number;
};

export type Timing = { total: number; sentences: TimingSentence[] };

export type CloneVoiceArgs = {
  action: "list" | "add" | "remove" | "say" | "gen";
  name?: string | null;
  audio?: string[] | null;
  text?: string | null;
  outPath?: string | null;
  noDenoise?: boolean | null;
  /** Metadata giọng clone (giới tính · miền · phong cách · ngôn ngữ · tốc độ) — lưu vào description của VieNeu. */
  desc?: string | null;
  /** Tốc độ đọc (0.8–1.5) — áp bằng atempo lên bản gen thử, đồng thời lưu trong desc. */
  speed?: number | null;
  /** Tự cắt khoảng lặng đầu/cuối + chuẩn hoá âm lượng khi convert mẫu (mặc định bật). */
  trimSilence?: boolean | null;
  /** Tự cắt 45s tối ưu nếu file mẫu dài hơn 60 giây (mặc định bật). */
  trimLong?: boolean | null;
};

export type CloneResult = { ok: boolean; raw: string; log: string[] };

export type CloneLineEvent = { run_id: string; stream: string; text: string };

export type CloneDoneEvent = { run_id: string; result: CloneResult };

/** Một câu trong `script.json` (khớp `build_voiceover.py`). */
export type ScriptSentence = { text: string; pause: "sentence" | "scene" | "question" };

export type ScriptFile = {
  voice: string;
  pauses: { sentence: number; scene: number; question: number };
  lead: number;
  tail: number;
  sentences: ScriptSentence[];
};

/** Beat trong `storyboard.json` (khớp `cards.py build`). */
export type StoryBeat = {
  card: string;
  from: number;
  to: number;
  slots?: Record<string, string>;
  images?: Record<string, string>;
  config?: Record<string, unknown>;
};

export type Storyboard = {
  style: string;
  theme: string;
  lang: string;
  beats: StoryBeat[];
};

export type DraftResult = {
  script: ScriptFile;
  storyboard: Storyboard;
  title: string;
  selected: string;
  project: string;
  notes: string[];
  script_path: string;
  storyboard_path: string;
  estimate_seconds: number;
};

export type Cleaned = { kept: string[]; removed: string[] };

// ---------- Phase 3B: Thin Server + cầu AI ----------

export type ServerSettingsView = {
  base_url: string;
  has_key: boolean;
  device_id: string;
  connected: boolean;
  expires_at: string | null;
  ai_base_url: string;
  ai_has_key: boolean;
  ai_model: string;
};

export type KeyLockView = { locked: boolean; locked_at: number | null };

export type ShowreelsData = { version: number; presets: Record<string, unknown>[] };

export type AiDraftResult = {
  project: string;
  script_path: string;
  storyboard_path: string;
  sentences: number;
  beats: number;
  notes: string[];
  used_server_skill: boolean;
  /** Họ Bds: trạng thái hỏi–đáp sau khâu soạn (chỉ preset bds-review-sales). */
  bds?: BdsStatus | null;
};
/** Trạng thái hỏi–đáp dữ liệu thiếu của preset bds-review-sales (runner trả). */
export type BdsStatus = {
  ok?: boolean;
  is_bds: boolean;
  awaiting: boolean;
  filled: Record<string, boolean>;
  missing_required: string[];
  missing_groups: string[];
  questions: string[];
  site: string;
  site_coords: [number, number] | null;
  voice: string;
  analysis_lines: string[];
};

export type BdsAnswerResult = BdsStatus & {
  filled_fields: Record<string, string>;
  places_added: string[];
  extras_noted: number;
};


export type AiEditResult = { summary: string[]; rerun?: boolean };

/** Kết quả chat hội thoại tự do qua AI router (runner mode `chat`). */
export type ChatIntent = {
  type: "none" | "create" | "edit";
  preset: string;
  voice: string;
  seconds: number;
  topic: string;
  instruction: string;
};
export type ChatResult = { reply: string; intent: ChatIntent; refused?: boolean };
/** Một dòng trong bảng quét thư mục video (runner mode `folder_scan`). */
export type FolderScanFile = {
  index: number;
  name: string;
  path: string;
  duration: number;
  resolution: string;
  has_audio: boolean;
  size_bytes: number;
  probe_ok: boolean;
  vision_ok: boolean;
  vision_text: string;
  vision_scenes: string[];
};
export type FolderScanResult = {
  folder: string;
  total: number;
  scanned: number;
  remaining: number;
  files: FolderScanFile[];
};


export type MuseStatus = {
  installed: boolean;
  dir: string;
  running: boolean;
  accounts: unknown;
  connected: boolean;
  extension_dir: string;
};

/** Event do backend phát ra khi chạy pipeline. */
export type PipelineLineEvent = {
  run_id: string;
  step: string;
  stream: "stdout" | "stderr";
  text: string;
};

export type PipelineDoneEvent = {
  run_id: string;
  step: string;
  code: number | null;
  cancelled: boolean;
  secs: number;
};

export const isTauri = (): boolean =>
  typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;

const DEMO_VIDEOS: VideoItem[] = [
  {
    slug: "china-ai-chip-war-vox",
    name: "china-ai-chip-war-vox.mp4",
    path: "D:\\Downloads\\git\\output\\china-ai-chip-war-vox.mp4",
    size: 251_885_764,
    modified: Date.now(),
    has_qa: true,
    qa_path: "D:\\Downloads\\git\\output\\china-ai-chip-war-vox-qa.jpg",
  },
  {
    slug: "chipwar-chronicle",
    name: "chipwar-chronicle.mp4",
    path: "D:\\Downloads\\git\\output\\chipwar-chronicle.mp4",
    size: 58_159_316,
    modified: Date.now() - 3_600_000,
    has_qa: true,
    qa_path: "D:\\Downloads\\git\\output\\chipwar-chronicle-qa.jpg",
  },
];

const DEMO_PATHS: PathsInfo = {
  root: "D:\\Downloads\\git",
  repo: "D:\\Downloads\\git\\vidskill",
  kit: "D:\\Downloads\\git\\herk-edit-kit",
  output: "D:\\Downloads\\git\\output",
  voice_samples: "D:\\Downloads\\git\\vidskill\\voice_samples",
  muse2api: "D:\\Downloads\\git\\muse2api",
  voices: [],
};

async function call<T>(cmd: string, args?: Record<string, unknown>): Promise<T> {
  if (!isTauri()) {
    return demo<T>(cmd, args);
  }
  return tauriInvoke<T>(cmd, args);
}

function demo<T>(cmd: string, args?: Record<string, unknown>): Promise<T> {
  switch (cmd) {
    case "get_paths":
      return Promise.resolve(DEMO_PATHS as unknown as T);
    case "list_videos":
      return Promise.resolve(DEMO_VIDEOS as unknown as T);
    case "video_url":
      return Promise.resolve("" as unknown as T);
    case "read_voice_choice":
      return Promise.resolve(null as unknown as T);
    case "pipeline_steps":
      return Promise.resolve(DEMO_STEPS as unknown as T);
    case "check_env":
      return Promise.resolve({
        venv_python: "D:\\Downloads\\git\\VieNeu-TTS\\.venv\\Scripts\\python.exe",
        node: "v20.11.0",
        npx: "10.2.4",
        ffmpeg: "ffmpeg version 7.0",
        kit_dir: DEMO_PATHS.kit,
        kit_ok: true,
        scripts_ok: true,
        problems: [],
      } as unknown as T);
    case "server_get_settings":
      return Promise.resolve({
        base_url: "http://127.0.0.1:8642",
        has_key: false,
        device_id: "dev-demo",
        connected: false,
        expires_at: null,
      } as unknown as T);
    case "server_showreels":
      return Promise.resolve(null as unknown as T);
    case "server_key_lock":
      return Promise.resolve({ locked: false, locked_at: null } as unknown as T);
    case "runtime_status":
    case "runtime_setup":
      return Promise.resolve({ ready: true, runtime_dir: "", components: [] } as unknown as T);
    case "app_exit":
      return Promise.resolve(undefined as unknown as T);
    case "ai_draft_script":
    case "ai_edit_project":
    case "ai_folder_scan":
    case "ai_folder_pick":
      return Promise.reject(new Error("Tính năng AI chỉ chạy trong app Tauri"));
    case "muse_open_dashboard":
      return Promise.resolve(undefined as unknown as T);
    case "muse_status":
      return Promise.resolve({
        installed: false,
        dir: DEMO_PATHS.muse2api,
        running: false,
        accounts: null,
        connected: false,
        extension_dir: DEMO_PATHS.muse2api + "\\src\\muse2api\\web\\extension",
      } as unknown as T);
    case "make_slug":
      return Promise.resolve(
        String(args?.topic ?? "")
          .normalize("NFD")
          .replace(/[\u0300-\u036f]/g, "")
          .replace(/đ/g, "d")
          .replace(/Đ/g, "D")
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, "-")
          .replace(/^-|-$/g, "") as unknown as T,
      );
    case "plan_step":
      return Promise.resolve({
        step: String(args?.args ?? ""),
        program: "python",
        args: [],
        cwd: DEMO_PATHS.kit,
        ok: true,
        problem: null,
      } as unknown as T);
    case "run_step":
      return Promise.resolve("demo-run" as unknown as T);
    case "cancel_step":
      return Promise.resolve(false as unknown as T);
    case "read_timing":
      return Promise.resolve(null as unknown as T);
    case "parse_command":
      return Promise.resolve({
        preset: null,
        voice: null,
        seconds: null,
        theme: null,
        topic: "",
      } as unknown as T);
    case "clone_voice":
      return Promise.resolve("demo-run" as unknown as T);
    case "pick_audio_files":
      return Promise.resolve([] as unknown as T);
    case "pick_output_dir":
      return Promise.resolve(null as unknown as T);
    case "set_output_dir":
      return Promise.resolve(String(args?.dir ?? "") as unknown as T);
    case "pick_folder":
      return Promise.resolve(null as unknown as T);
    case "set_custom_dir":
      return Promise.resolve(String(args?.dir ?? "") as unknown as T);
    case "draft_script": {
      const topic = String(args?.topic ?? "chủ đề mẫu");
      const sentences: ScriptSentence[] = [
        { text: `${topic} — và đây là điều đáng chú ý nhất.`, pause: "sentence" },
        { text: "Để hiểu rõ, hãy nhìn vào bối cảnh phía sau.", pause: "scene" },
        { text: "Điểm thứ nhất: tác động trực tiếp tới người trong cuộc.", pause: "sentence" },
        { text: "Vậy câu hỏi đặt ra là: mọi thứ sẽ đi về đâu?", pause: "question" },
      ];
      return Promise.resolve({
        script: {
          voice: "Hải Đăng",
          pauses: { sentence: 0.7, scene: 1.3, question: 1.5 },
          lead: 0.5,
          tail: 1.5,
          sentences,
        },
        storyboard: {
          style: "vox-explainer",
          theme: "vox-yellow",
          lang: "vi",
          beats: [
            { card: "vox-explainer.t1.section.markerbox", from: 1, to: 2, slots: {} },
            { card: "vox-explainer.t1.section.stacked", from: 3, to: 4, slots: {} },
          ],
        },
        title: topic,
        selected: topic,
        project: `${DEMO_PATHS.kit}/video-projects/demo`,
        notes: ["Chế độ xem trước: chưa gọi backend."],
        script_path: `${DEMO_PATHS.kit}/video-projects/demo/script.json`,
        storyboard_path: `${DEMO_PATHS.kit}/video-projects/demo/storyboard.json`,
        estimate_seconds: 24,
      } as unknown as T);
    }
    case "read_script":
      return Promise.resolve(null as unknown as T);
    case "clean_project":
      return Promise.resolve({ kept: [], removed: [] } as unknown as T);
    default:
      return Promise.resolve(undefined as unknown as T);
  }
}

const DEMO_STEPS: PipelineStep[] = [
  { id: "voiceover", label: "Sinh giọng đọc" },
  { id: "mix", label: "Trộn nhạc + chuẩn hoá −14 LUFS" },
  { id: "assets", label: "Tải ảnh/bản đồ thật" },
  { id: "cards", label: "Ghép card Vox" },
  { id: "lint", label: "Kiểm tra HyperFrames" },
  { id: "render", label: "Render MP4" },
  { id: "package", label: "Đóng gói output" },
  { id: "qa", label: "Kiểm tra thành phẩm" },
];

export interface RuntimeComponent {
  id: string;
  label: string;
  ok: boolean;
  detail: string;
}

export interface RuntimeStatus {
  ready: boolean;
  runtime_dir: string;
  components: RuntimeComponent[];
}

export const api = {
  getPaths: () => call<PathsInfo>("get_paths"),
  listVideos: () => call<VideoItem[]>("list_videos"),
  videoUrl: (path: string) => call<string>("video_url", { path }),
  qaUrl: (slug: string) => call<string | null>("qa_url", { slug }),
  voiceUrl: (file: string) => call<string | null>("voice_url", { file }),
  imageUrl: (rel: string) => call<string | null>("image_url", { rel }),
  reveal: (path: string) => call<void>("reveal_in_explorer", { path }),
  writeVoiceChoice: (voice: string) => call<void>("write_voice_choice", { voice }),
  readVoiceChoice: () => call<string | null>("read_voice_choice"),

  // ---------- Phase 2: pipeline ----------
  pipelineSteps: (slug?: string | null) =>
    call<PipelineStep[]>("pipeline_steps", { slug: slug ?? null }),
  checkEnv: () => call<EnvReport>("check_env"),
  runtimeStatus: () => call<RuntimeStatus>("runtime_status"),
  runtimeSetup: () => call<RuntimeStatus>("runtime_setup"),
  planStep: (args: RunStepArgs) => call<StepPlan>("plan_step", { args }),
  runStep: (args: RunStepArgs) => call<string>("run_step", { args }),
  cancelStep: (runId: string) => call<boolean>("cancel_step", { runId }),
  makeSlug: (topic: string) => call<string>("make_slug", { topic }),
  parseCommand: (text: string) => call<ParsedCommand>("parse_command", { text }),
  scaffoldProject: (
    skill: string,
    slug: string,
    theme?: string | null,
    scriptJson?: string | null,
  ) =>
    call<ScaffoldResult>("scaffold_project", {
      skill,
      slug,
      theme: theme ?? null,
      scriptJson: scriptJson ?? null,
    }),
  readTiming: (slug: string) => call<Timing | null>("read_timing", { slug }),

  // ---------- Phase 3B: Thin Server + cầu AI ----------
  serverGetSettings: () => call<ServerSettingsView>("server_get_settings"),
  serverSetSettings: (baseUrl: string, activationKey?: string | null) =>
    call<ServerSettingsView>("server_set_settings", {
      baseUrl,
      activationKey: activationKey ?? null,
    }),
  serverActivate: () => call<ServerSettingsView>("server_activate"),
  serverKeyLock: () => call<KeyLockView>("server_key_lock"),
  appExit: () => call<void>("app_exit"),
  serverSetAiSettings: (
    aiBaseUrl?: string | null,
    aiApiKey?: string | null,
    aiModel?: string | null,
  ) =>
    call<ServerSettingsView>("server_set_ai_settings", {
      aiBaseUrl: aiBaseUrl ?? null,
      aiApiKey: aiApiKey ?? null,
      aiModel: aiModel ?? null,
    }),
  serverAiTest: () => call<{ data?: { id: string }[] }>("server_ai_test"),
  serverShowreels: () => call<ShowreelsData | null>("server_showreels"),
  aiDraftScript: (
    topic: string,
    slug: string,
    opts: { preset: string; theme?: string | null; voice?: string | null; seconds?: number | null },
  ) =>
    call<AiDraftResult>("ai_draft_script", {
      topic,
      slug,
      preset: opts.preset,
      theme: opts.theme ?? null,
      voice: opts.voice ?? null,
      seconds: opts.seconds ?? null,
    }),
  aiEditProject: (slug: string, instruction: string) =>
    call<AiEditResult>("ai_edit_project", { slug, instruction }),
  aiBdsStatus: (slug: string) => call<BdsStatus>("ai_bds_status", { slug }),
  aiBdsAnswer: (slug: string, text: string) =>
    call<BdsAnswerResult>("ai_bds_answer", { slug, text }),
  aiChat: (
    text: string,
    opts: {
      slug?: string | null;
      history: { role: string; content: string }[];
      preset?: string | null;
      voice?: string | null;
    },
  ) =>
    call<ChatResult>("ai_chat", {
      slug: opts.slug ?? null,
      text,
      history: opts.history,
      preset: opts.preset ?? null,
      voice: opts.voice ?? null,
    }),
  aiFolderScan: (path: string) => call<FolderScanResult>("ai_folder_scan", { path }),
  aiFolderPick: (index: number) =>
    call<{ index: number; name: string; path: string }>("ai_folder_pick", { index }),
  museStatus: () => call<MuseStatus>("muse_status"),
  museStart: () => call<string>("muse_start"),
  museOpenLogin: () => call<void>("muse_open_login"),
  museOpenDashboard: () => call<void>("muse_open_dashboard"),
  museImportCookies: () => call<unknown>("muse_import_cookies"),
  museOpenExtensions: () => call<void>("muse_open_extensions"),
  /** Backend phát `video-ready` khi watcher thấy .mp4 mới trong output/. */
  onVideoReady: async (cb: (item: VideoItem) => void): Promise<UnlistenFn> => {
    if (!isTauri()) return () => {};
    return listen<VideoItem>("video-ready", (ev) => cb(ev.payload));
  },
  /**
   * Nhân bản giọng chạy nền phía Rust: lệnh `clone_voice` trả ngay `run_id`,
   * kết quả về qua event `clone:done` / `clone:error`, log qua `clone:line`.
   * Hàm này giữ nguyên giao diện Promise<CloneResult> cho UI.
   */
  cloneVoice: async (
    args: CloneVoiceArgs,
    onLine?: (stream: string, text: string) => void,
  ): Promise<CloneResult> => {
    if (!isTauri()) {
      return { ok: true, raw: "{\"ok\":true,\"voices\":[]}", log: [] };
    }
    let runId: string | null = null;
    const result = new Promise<CloneResult>((resolve, reject) => {
      const unlisteners: UnlistenFn[] = [];
      const cleanup = () => unlisteners.forEach((u) => u());
      const subs = [
        listen<CloneDoneEvent>("clone:done", (ev) => {
          if (ev.payload.run_id !== runId) return;
          cleanup();
          resolve(ev.payload.result);
        }),
        listen<[string, string]>("clone:error", (ev) => {
          if (ev.payload[0] !== runId) return;
          cleanup();
          reject(new Error(ev.payload[1]));
        }),
        listen<CloneLineEvent>("clone:line", (ev) => {
          if (ev.payload.run_id !== runId || !onLine) return;
          onLine(ev.payload.stream, ev.payload.text);
        }),
      ];
      Promise.all(subs)
        .then((u) => unlisteners.push(...u))
        .catch(reject);
    });
    runId = await call<string>("clone_voice", { ...args });
    return result;
  },
  /** Mở hộp chọn file audio mẫu (plugin dialog phía Rust). */
  pickAudioFiles: () => call<string[]>("pick_audio_files"),
  /** Mở hộp chọn thư mục lưu video; null khi người dùng huỷ chọn. */
  pickOutputDir: () => call<string | null>("pick_output_dir"),
  /** Áp dụng + lưu bền thư mục output mới, trả về đường dẫn đã chuẩn hoá. */
  setOutputDir: (dir: string) => call<string>("set_output_dir", { dir }),
  /** Mở hộp chọn thư mục với tiêu đề tùy biến; null khi người dùng huỷ chọn. */
  pickFolder: (title: string) => call<string | null>("pick_folder", { title }),
  /** Áp dụng + lưu bền một thư mục tự chọn (root / voice_samples / muse2api). */
  setCustomDir: (kind: "root" | "voice_samples" | "muse2api", dir: string) =>
    call<string>("set_custom_dir", { kind, dir }),

  // ---------- Phase 2: soạn kịch bản ----------
  draftScript: (
    topic: string,
    slug: string,
    opts?: { seconds?: number; voice?: string; theme?: string },
  ) =>
    call<DraftResult>("draft_script", {
      topic,
      slug,
      seconds: opts?.seconds ?? null,
      voice: opts?.voice ?? null,
      theme: opts?.theme ?? null,
    }),
  readScript: (slug: string) => call<ScriptFile | null>("read_script", { slug }),
  cleanProject: (slug: string) => call<Cleaned>("clean_project", { slug }),
};

/**
 * Bỏ tiền tố extended-length path của Windows (`\\?\`, `\\?\UNC\`) mà
 * `canonicalize()` phía Rust sinh ra — chỉ dùng khi hiển thị, đường dẫn thật
 * dùng để đọc/ghi file vẫn giữ nguyên ở tầng API.
 */
export function displayPath(p: string): string {
  if (p.startsWith("\\\\?\\UNC\\")) return "\\\\" + p.slice(8);
  if (p.startsWith("\\\\?\\")) return p.slice(4);
  return p;
}

/** Định dạng mm:ss (hoặc h:mm:ss nếu > 1 giờ). */
export function fmtTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) sec = 0;
  const s = Math.floor(sec % 60);
  const m = Math.floor((sec / 60) % 60);
  const h = Math.floor(sec / 3600);
  const pad = (n: number) => String(n).padStart(2, "0");
  return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
}

/** Định dạng kích thước file. */
export function fmtSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const u = ["KB", "MB", "GB"];
  let v = bytes / 1024;
  let i = 0;
  while (v >= 1024 && i < u.length - 1) {
    v /= 1024;
    i += 1;
  }
  return `${v.toFixed(v >= 10 ? 0 : 1)} ${u[i]}`;
}

/** Định dạng thời điểm sửa file. */
export function fmtTimeAgo(ms: number): string {
  if (!ms) return "";
  const diff = Date.now() - ms;
  const min = Math.floor(diff / 60000);
  if (min < 1) return "vừa xong";
  if (min < 60) return `${min} phút trước`;
  const h = Math.floor(min / 60);
  if (h < 24) return `${h} giờ trước`;
  return `${Math.floor(h / 24)} ngày trước`;
}
