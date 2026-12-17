/** 帘镜 · 数据契约
 *  前后端共享的运行时类型。Rust 侧 serde 结构以此为准（见 src-tauri/src/model.rs）。
 */

export type Priority = "high" | "mid" | "low";
export type ThemeName = "paper" | "ink";
export type ThemePref = ThemeName | "auto";

export interface Todo {
  id: string;
  text: string;
  done: boolean;
  priority: Priority;
  sort: number;
  archived: boolean;
  createdAt: number;
}

export interface Note {
  id: string;
  title: string;
  body: string;
  font: "serif" | "mono";
  updatedAt: number;
}

export type TimerKind = "pomodoro" | "stopwatch";

export interface TimerState {
  kind: TimerKind;
  running: boolean;
  /** 绝对时间戳：剩余时间以 startedAt + 总时长 重算，避免休眠漂移（FR-TMR-05） */
  startedAt: number | null;
  /** 已累计秒数（暂停时冻结） */
  baseSec: number;
  presetMin: number;
  phase: "work" | "rest";
}

export interface TimerRec {
  id: string;
  kind: TimerKind;
  presetMin: number;
  actualSec: number;
  startedAt: number;
  endedAt: number;
}

export type ClipType = "text" | "image" | "formula";

export interface Clip {
  id: string;
  type: ClipType;
  text: string;
  hash: string;
  pinned: boolean;
  createdAt: number;
  chars: number;
}

export type CmdKind = "app" | "url" | "dir" | "shell";

export interface Command {
  id: string;
  name: string;
  keywords: string;
  kind: CmdKind;
  target: string;
  uses: number;
  pinned: boolean;
  valid: boolean;
}

export type RunStatus = "running" | "done" | "failed";

export interface Run {
  id: string;
  name: string;
  model: string;
  dataset: string;
  lr: string;
  batch: string;
  epochs: string;
  metric: string;
  best: string;
  status: RunStatus;
  note: string;
  startedAt: number;
}

export interface DatasetReport {
  path: string;
  files: number;
  bytes: number;
  exts: { ext: string; count: number }[];
  empty: number;
  minEdge: number;
  maxEdge: number;
  dupRate: number;
  scannedAt: number;
}

export interface EnvInfo {
  python: string;
  torch: string;
  cuda: string;
  driver: string;
  gpu: string;
  vram: string;
  os: string;
  capturedAt: number;
}

export interface FormulaJob {
  id: string;
  png: string;
  note: string;
  dpi: number;
  at: number;
  ok: boolean;
}

export type NoticeKind = "timer" | "gpu" | "ok" | "info";

export interface Notice {
  id: string;
  kind: NoticeKind;
  title: string;
  text: string;
}

export interface Settings {
  theme: ThemePref;
  opacity: number;
  bubbleSize: 64 | 72 | 80;
  ringMetric: "todo" | "timer" | "gpu";
  carousel: boolean;
  passthroughDelay: number;
  yieldFullscreen: boolean;
  autostart: boolean;
  hotkey: string;
  clipLimit: number;
  recordImage: boolean;
  sound: boolean;
}

export interface UiState {
  open: boolean;
  settingsOpen: boolean;
  pin: boolean;
  openModules: Record<string, boolean>;
  activeNote: string;
  toast: { id: string; text: string } | null;
}

export interface AppState {
  settings: Settings;
  todos: Todo[];
  notes: Note[];
  clips: Clip[];
  commands: Command[];
  runs: Run[];
  dataset: DatasetReport | null;
  env: EnvInfo | null;
  formulaJobs: FormulaJob[];
  timer: TimerState;
  timerRecords: TimerRec[];
  notices: Notice[];
  /** 气泡状态环用的最新算力快照（只在内存，不落盘） */
  gpu: { util: number; memRatio: number; temp: number } | null;
  ui: UiState;
  meta: { createdAt: number; sessionClean: boolean; version: number };
}

/** 模块契约（宿主只读这一份声明） */
export interface ModuleContract {
  id: string;
  title: string;
  domain: "core" | "dl";
  priority: number;
  defaultOpen: boolean;
  minSize: { w: number; h: number };
  idealSize: { w: number; h: number };
  data: string[];
  actions: string[];
}
