import { useEffect, useState } from "react";
import type { AppState, Clip, Command, Note, Priority, Run, Settings, Todo } from "./types";
import { clamp, hashText, uid } from "./format";
import { invokeCmd, isDesktop } from "./bridge";

const STORAGE_KEY = "lianjing.state.v1";
const T0 = Date.now();
const MIN = 60_000;

function seed(): AppState {
  const notes: Note[] = [
    {
      id: "n1",
      title: "组会要点",
      body:
        "1. 基线补齐 ECM + GRU，指标统一用 MAE / RMSE，别混用百分比。\n" +
        "2. PI-DeepONet 的算子分支输入维度要对齐 128，否则显存会多占 0.4G。\n" +
        "3. 老师要求下周给出三分支掩码的对照图，Visio 里公式用透明 PNG 贴。",
      font: "serif",
      updatedAt: T0 - 26 * MIN,
    },
    {
      id: "n2",
      title: "公式草稿",
      body:
        "SOH_t = f_θ( V_t, I_t, T_t )\n" +
        "L = λ1·MSE + λ2·‖∇_x u - ∇_x u_ref‖²\n" +
        "\n待验证：扩散采样步数 20 → 50 时，RMSE 是否线性下降。",
      font: "mono",
      updatedAt: T0 - 3 * 60 * MIN,
    },
    {
      id: "n3",
      title: "数据备忘",
      body:
        "MIT-Stanford 电池老化集：124 个电芯，截止 80% SOH。\n" +
        "EV 实车集：采样间隔不齐，需要重采样到 1Hz 再进模型。\n" +
        "注意：XJTU 集的温度通道单位是摄氏度，不是开尔文。",
      font: "serif",
      updatedAt: T0 - 30 * 60 * MIN,
    },
  ];

  const todos: Todo[] = [
    { id: "t1", text: "跑通 ECM + GRU 基线，三项指标对齐", done: true, priority: "high", sort: 0, archived: false, createdAt: T0 - 2 * 60 * MIN },
    { id: "t2", text: "导出 PI-DeepONet 消融的 MAE / RMSE 对比表", done: false, priority: "high", sort: 1, archived: false, createdAt: T0 - 90 * MIN },
    { id: "t3", text: "组会 PPT 第 4 页换三分支掩码图", done: false, priority: "mid", sort: 2, archived: false, createdAt: T0 - 70 * MIN },
    { id: "t4", text: "把 Visio 拓扑里的公式重新出一遍透明 PNG", done: false, priority: "low", sort: 3, archived: false, createdAt: T0 - 40 * MIN },
    { id: "t5", text: "读条件扩散在 RUL 上的采样步数消融", done: true, priority: "low", sort: 4, archived: false, createdAt: T0 - 3 * 60 * MIN },
    { id: "t6", text: "给导师回邮件，附本周实验记录", done: false, priority: "mid", sort: 5, archived: false, createdAt: T0 - 20 * MIN },
  ];

  const commands: Command[] = [
    { id: "c1", name: "TensorBoard", keywords: "tb 日志 可视化", kind: "shell", target: "tensorboard --logdir runs", uses: 23, pinned: true, valid: true },
    { id: "c2", name: "激活环境", keywords: "conda env 环境", kind: "shell", target: "conda activate soh", uses: 41, pinned: true, valid: true },
    { id: "c3", name: "数据集目录", keywords: "data mit ev xjtu", kind: "dir", target: "D:\\datasets\\battery", uses: 12, pinned: false, valid: true },
    { id: "c4", name: "论文目录", keywords: "paper 文献 zotero", kind: "dir", target: "E:\\01_项目\\paper", uses: 8, pinned: false, valid: true },
    { id: "c5", name: "Visio 拓扑", keywords: "visio 图 架构", kind: "app", target: "visio.exe", uses: 6, pinned: false, valid: true },
    { id: "c6", name: "组会看板", keywords: "github 项目 主页", kind: "url", target: "https://github.com", uses: 3, pinned: false, valid: true },
  ];

  const clips: Clip[] = [
    { id: "p1", type: "text", text: "mse=0.0134 mae=0.0871 rmse=0.1158 | PI-DeepONet seed=42", hash: "a1", pinned: false, createdAt: T0 - 12 * MIN, chars: 56 },
    { id: "p2", type: "formula", text: "SOH 估计式（EMF 矢量）", hash: "a2", pinned: true, createdAt: T0 - 40 * MIN, chars: 24 },
    { id: "p3", type: "text", text: "D:\\datasets\\battery\\MIT\\batch_07", hash: "a3", pinned: false, createdAt: T0 - 65 * MIN, chars: 31 },
    { id: "p4", type: "text", text: "nvidia-smi --query-gpu=memory.used --format=csv", hash: "a4", pinned: false, createdAt: T0 - 88 * MIN, chars: 52 },
  ];

  const runs: Run[] = [
    { id: "r1", name: "pi-deeponet-v3", model: "PI-DeepONet", dataset: "MIT", lr: "1e-3", batch: "64", epochs: "300", metric: "RMSE", best: "0.0118", status: "done", note: "算子分支 128 维，seed 42", startedAt: T0 - 6 * 60 * MIN },
    { id: "r2", name: "ecm-gru-base", model: "ECM+GRU", dataset: "MIT", lr: "5e-4", batch: "128", epochs: "200", metric: "RMSE", best: "0.0164", status: "done", note: "基线", startedAt: T0 - 9 * 60 * MIN },
    { id: "r3", name: "trifuse-abl", model: "TriFuse", dataset: "XJTU", lr: "1e-3", batch: "32", epochs: "400", metric: "MAE", best: "0.0071", status: "running", note: "消融第三分支", startedAt: T0 - 20 * MIN },
    { id: "r4", name: "ssm-scan-l20", model: "SSM", dataset: "EV", lr: "2e-4", batch: "16", epochs: "150", metric: "RMSE", best: "—", status: "failed", note: "OOM，显存 3.8G", startedAt: T0 - 150 * MIN },
  ];

  return {
    settings: {
      theme: "paper",
      opacity: 0.96,
      bubbleSize: 64,
      ringMetric: "todo",
      carousel: false,
      passthroughDelay: 3000,
      yieldFullscreen: true,
      autostart: false,
      hotkey: "Alt+Shift+Space",
      clipLimit: 50,
      recordImage: false,
      sound: false,
    },
    todos,
    notes,
    clips,
    commands,
    runs,
    dataset: {
      path: "D:\\datasets\\battery\\MIT",
      files: 1284,
      bytes: 4_612_000_000,
      exts: [
        { ext: "mat", count: 986 },
        { ext: "csv", count: 214 },
        { ext: "png", count: 72 },
        { ext: "json", count: 12 },
      ],
      empty: 3,
      minEdge: 0,
      maxEdge: 4096,
      dupRate: 0.008,
      scannedAt: T0 - 55 * MIN,
    },
    env: {
      python: "3.11.9",
      torch: "2.5.1+cu121",
      cuda: "12.1",
      driver: "616.56",
      gpu: "RTX 3050 Laptop 4GB",
      vram: "4096 MiB",
      os: "Windows 10 19045",
      capturedAt: T0 - 8 * MIN,
    },
    formulaJobs: [
      { id: "f1", png: "samples/f1.png", note: "已自动转黑", dpi: 600, at: T0 - 35 * MIN, ok: true },
      { id: "f2", png: "samples/f2.png", note: "彩色保持", dpi: 1200, at: T0 - 120 * MIN, ok: true },
    ],
    timer: { kind: "pomodoro", running: false, startedAt: null, baseSec: 0, presetMin: 25, phase: "work" },
    timerRecords: [
      { id: "tr1", kind: "pomodoro", presetMin: 25, actualSec: 1500, startedAt: T0 - 5 * 60 * MIN, endedAt: T0 - 4.6 * 60 * MIN },
      { id: "tr2", kind: "stopwatch", presetMin: 0, actualSec: 2352, startedAt: T0 - 3 * 60 * MIN, endedAt: T0 - 2.6 * 60 * MIN },
    ],
    notices: [],
    gpu: null,
    ui: {
      open: false,
      settingsOpen: false,
      pin: true,
      openModules: { todo: true },
      activeNote: "n1",
      toast: null,
    },
    meta: { createdAt: T0, sessionClean: true, version: 1 },
  };
}

function load(): AppState {
  const base = seed();
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return base;
    const parsed = JSON.parse(raw) as Partial<AppState>;
    return {
      ...base,
      ...parsed,
      settings: { ...base.settings, ...(parsed.settings ?? {}) },
      ui: { ...base.ui, ...(parsed.ui ?? {}), open: false, settingsOpen: false, toast: null },
      timer: { ...base.timer, ...(parsed.timer ?? {}), running: false, startedAt: null },
      meta: { ...base.meta, ...(parsed.meta ?? {}) },
    };
  } catch {
    return base;
  }
}

let state: AppState = load();
const listeners = new Set<() => void>();

function emit(): void {
  listeners.forEach((l) => l());
}

export function getState(): AppState {
  return state;
}

export function subscribe(fn: () => void): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function useStore<T>(selector: (s: AppState) => T): T {
  const [, setTick] = useState(0);
  useEffect(() => subscribe(() => setTick((v) => v + 1)), []);
  return selector(state);
}

export function mutate(fn: (draft: AppState) => void): void {
  const draft = structuredClone(state) as AppState;
  fn(draft);
  state = draft;
  emit();
  schedulePersist();
}

// ── 持久化：前端节流 500ms 合并写；桌面态同节奏落 SQLite ────────────────
let persistTimer: number | null = null;
let lastDbWrite = 0;

function snapshotForDisk(): string {
  // gpu 是纯运行态，不落盘；ui.toast 等瞬时态同样不持久化
  const { gpu: _gpu, ...rest } = state;
  const persisted = {
    ...rest,
    ui: { ...state.ui, toast: null, open: false, settingsOpen: false },
    timer: { ...state.timer, running: false, startedAt: null },
  };
  return JSON.stringify(persisted);
}

function schedulePersist(): void {
  if (persistTimer !== null) return;
  persistTimer = window.setTimeout(() => {
    persistTimer = null;
    try {
      localStorage.setItem(STORAGE_KEY, snapshotForDisk());
    } catch {
      /* 配额不足时保持内存态，不阻塞交互 */
    }
    const now = Date.now();
    if (isDesktop && now - lastDbWrite > 500) {
      lastDbWrite = now;
      void invokeCmd("db_save_state", { json: snapshotForDisk() }).catch(() => undefined);
    }
    notifyWallpaper();
  }, 500);
}

// ── 壁纸：内容一变就通知原生重绘（事件驱动，不再轮询数据库）────────────
let lastWallSig = "";

function wallpaperSig(s: AppState): string {
  return JSON.stringify([
    s.todos.map((t) => [t.id, t.text, t.done, t.priority, t.sort, t.archived]),
    s.notes.map((n) => [n.id, n.title, n.body, n.updatedAt]),
    s.clips.map((c) => [c.id, c.text, c.pinned]),
    s.timerRecords.map((r) => [r.id, r.actualSec, r.endedAt]),
  ]);
}

/** 只有待办 / 便签 / 剪贴 / 专注记录真的变了才画；计时器每秒的 tick 不会触发 */
function notifyWallpaper(): void {
  if (!isDesktop) return;
  const sig = wallpaperSig(state);
  if (sig === lastWallSig) return;
  lastWallSig = sig;
  void invokeCmd("refresh_wallpaper", {}).catch(() => undefined);
}

if (isDesktop) {
  // 启动对齐一次（开机后桌面可能还是旧图），之后每 20 分钟刷一次时钟 / GPU / 进度条
  window.setTimeout(notifyWallpaper, 1200);
  window.setInterval(() => {
    lastWallSig = "";
    notifyWallpaper();
  }, 20 * MIN);
}

/** 退出前强制落盘（宿主在 beforeunload 调用） */
export function flushPersist(): void {
  try {
    localStorage.setItem(STORAGE_KEY, snapshotForDisk());
  } catch {
    /* noop */
  }
  if (isDesktop) void invokeCmd("db_save_state", { json: snapshotForDisk() }).catch(() => undefined);
}

// ── 选择器与派生 ───────────────────────────────────────────────────────
export function openTodos(s: AppState): Todo[] {
  return s.todos
    .filter((t) => !t.archived)
    .slice()
    .sort((a, b) => a.sort - b.sort || b.createdAt - a.createdAt);
}

export function todayStats(s: AppState): { done: number; total: number; rate: number } {
  const list = s.todos.filter((t) => !t.archived);
  const done = list.filter((t) => t.done).length;
  return { done, total: list.length, rate: list.length ? done / list.length : 0 };
}

export function timerElapsedSec(t: AppState["timer"], now = Date.now()): number {
  const runningPart = t.running && t.startedAt ? (now - t.startedAt) / 1000 : 0;
  return t.baseSec + runningPart;
}

export function timerRemainSec(t: AppState["timer"], now = Date.now()): number {
  if (t.kind === "stopwatch") return timerElapsedSec(t, now);
  return Math.max(0, t.presetMin * 60 - timerElapsedSec(t, now));
}

// ── 动作 ───────────────────────────────────────────────────────────────
export const actions = {
  setSettings(patch: Partial<Settings>) {
    mutate((d) => {
      d.settings = { ...d.settings, ...patch };
    });
  },

  setUi(patch: Partial<AppState["ui"]>) {
    mutate((d) => {
      d.ui = { ...d.ui, ...patch };
    });
  },

  toggleOpen(force?: boolean) {
    mutate((d) => {
      d.ui.open = force ?? !d.ui.open;
      if (!d.ui.open) d.ui.settingsOpen = false;
    });
  },

  toggleModule(id: string) {
    mutate((d) => {
      d.ui.openModules[id] = !d.ui.openModules[id];
    });
  },

  addTodo(text: string, priority: Priority) {
    const body = text.trim();
    if (!body) return;
    mutate((d) => {
      const minSort = d.todos.length ? Math.min(...d.todos.map((t) => t.sort)) : 0;
      d.todos.unshift({
        id: uid("t"),
        text: body.slice(0, 120),
        done: false,
        priority,
        sort: minSort - 1,
        archived: false,
        createdAt: Date.now(),
      });
    });
  },

  toggleTodo(id: string) {
    mutate((d) => {
      const t = d.todos.find((x) => x.id === id);
      if (t) t.done = !t.done;
    });
  },

  editTodo(id: string, text: string) {
    const body = text.trim();
    if (!body) return;
    mutate((d) => {
      const t = d.todos.find((x) => x.id === id);
      if (t) t.text = body.slice(0, 120);
    });
  },

  removeTodo(id: string) {
    mutate((d) => {
      d.todos = d.todos.filter((t) => t.id !== id);
    });
  },

  setTodoPriority(id: string, priority: Priority) {
    mutate((d) => {
      const t = d.todos.find((x) => x.id === id);
      if (t) t.priority = priority;
    });
  },

  /** 拖拽排序：把 fromId 插到 toId 之前，然后重排 sort 字段（FR-TODO-04） */
  reorderTodos(fromId: string, toId: string) {
    if (fromId === toId) return;
    mutate((d) => {
      const list = d.todos.filter((t) => !t.archived).sort((a, b) => a.sort - b.sort);
      const from = list.findIndex((t) => t.id === fromId);
      const to = list.findIndex((t) => t.id === toId);
      if (from < 0 || to < 0) return;
      const [moved] = list.splice(from, 1);
      list.splice(to, 0, moved);
      list.forEach((t, i) => {
        t.sort = i;
      });
    });
  },

  archiveDone() {
    mutate((d) => {
      d.todos.forEach((t) => {
        if (t.done) t.archived = true;
      });
    });
  },

  moveTodo(id: string, dir: -1 | 1) {
    mutate((d) => {
      const list = d.todos.filter((t) => !t.archived).sort((a, b) => a.sort - b.sort);
      const i = list.findIndex((t) => t.id === id);
      const j = i + dir;
      if (i < 0 || j < 0 || j >= list.length) return;
      const a = list[i];
      const b = list[j];
      const tmp = a.sort;
      a.sort = b.sort;
      b.sort = tmp;
    });
  },

  setTimerKind(kind: "pomodoro" | "stopwatch") {
    mutate((d) => {
      if (d.timer.running) return;
      d.timer = { ...d.timer, kind, running: false, startedAt: null, baseSec: 0 };
    });
  },

  setTimerPreset(min: number) {
    mutate((d) => {
      if (d.timer.running) return;
      d.timer = {
        kind: "pomodoro",
        running: false,
        startedAt: null,
        baseSec: 0,
        presetMin: min,
        phase: "work",
      };
    });
  },

  startTimer(kind: "pomodoro" | "stopwatch", presetMin?: number) {
    mutate((d) => {
      d.timer = {
        kind,
        running: true,
        startedAt: Date.now(),
        baseSec: 0,
        presetMin: kind === "pomodoro" ? presetMin ?? d.timer.presetMin ?? 25 : 0,
        phase: "work",
      };
    });
  },

  pauseTimer() {
    mutate((d) => {
      if (!d.timer.running) return;
      d.timer.baseSec = timerElapsedSec(d.timer);
      d.timer.running = false;
      d.timer.startedAt = null;
    });
  },

  resumeTimer() {
    mutate((d) => {
      if (d.timer.running) return;
      d.timer.running = true;
      d.timer.startedAt = Date.now();
    });
  },

  stopTimer() {
    mutate((d) => {
      const actual = Math.round(timerElapsedSec(d.timer));
      if (actual >= 5) {
        d.timerRecords.unshift({
          id: uid("tr"),
          kind: d.timer.kind,
          presetMin: d.timer.presetMin,
          actualSec: actual,
          startedAt: Date.now() - actual * 1000,
          endedAt: Date.now(),
        });
        d.timerRecords = d.timerRecords.slice(0, 60);
      }
      d.timer = { ...d.timer, running: false, startedAt: null, baseSec: 0, phase: "work" };
    });
  },

  completeTimer() {
    mutate((d) => {
      const now = Date.now();
      const elapsed = Math.round(timerElapsedSec(d.timer, now));
      d.timerRecords.unshift({
        id: uid("tr"),
        kind: d.timer.kind,
        presetMin: d.timer.presetMin,
        actualSec: elapsed,
        startedAt: d.timer.startedAt ?? now - elapsed * 1000,
        endedAt: now,
      });
      d.timerRecords = d.timerRecords.slice(0, 60);
      const note = {
        id: uid("no"),
        kind: "timer" as const,
        title: "专注结束",
        text: `完成 ${Math.round(elapsed / 60)} 分钟，已记入计时记录`,
      };
      d.notices.unshift(note);
      d.notices = d.notices.slice(0, 3);
      d.timer = { ...d.timer, running: false, startedAt: null, baseSec: 0, presetMin: 5, phase: "rest" };
    });
  },

  saveNote(id: string, body: string) {
    mutate((d) => {
      const n = d.notes.find((x) => x.id === id);
      if (n) {
        n.body = body.slice(0, 6000);
        n.updatedAt = Date.now();
      }
    });
  },

  addNote() {
    mutate((d) => {
      const n: Note = { id: uid("n"), title: `便签 ${d.notes.length + 1}`, body: "", font: "serif", updatedAt: Date.now() };
      d.notes.unshift(n);
      d.ui.activeNote = n.id;
    });
  },

  setNoteFont(id: string, font: "serif" | "mono") {
    mutate((d) => {
      const n = d.notes.find((x) => x.id === id);
      if (n) n.font = font;
    });
  },

  removeNote(id: string) {
    mutate((d) => {
      d.notes = d.notes.filter((n) => n.id !== id);
      if (d.ui.activeNote === id) d.ui.activeNote = d.notes[0]?.id ?? "";
    });
  },

  addClip(text: string) {
    const body = text.trim();
    if (!body) return;
    mutate((d) => {
      const h = hashText(body);
      const exist = d.clips.find((c) => c.hash === h);
      if (exist) {
        exist.createdAt = Date.now();
        return;
      }
      d.clips.unshift({
        id: uid("p"),
        type: /\\frac|\\sum|\\int|\\alpha|\\beta|\\lambda/.test(body) ? "formula" : "text",
        text: body.slice(0, 400),
        hash: h,
        pinned: false,
        createdAt: Date.now(),
        chars: body.length,
      });
      const pinned = d.clips.filter((c) => c.pinned);
      const rest = d.clips.filter((c) => !c.pinned).slice(0, d.settings.clipLimit);
      d.clips = [...pinned, ...rest];
    });
  },

  togglePinClip(id: string) {
    mutate((d) => {
      const c = d.clips.find((x) => x.id === id);
      if (c) c.pinned = !c.pinned;
    });
  },

  removeClip(id: string) {
    mutate((d) => {
      d.clips = d.clips.filter((c) => c.id !== id);
    });
  },

  clearClips() {
    mutate((d) => {
      d.clips = d.clips.filter((c) => c.pinned);
    });
  },

  addCommand(cmd: Omit<Command, "id" | "uses" | "valid">) {
    mutate((d) => {
      d.commands.unshift({ ...cmd, id: uid("c"), uses: 0, valid: true });
    });
  },

  bumpCommand(id: string) {
    mutate((d) => {
      const c = d.commands.find((x) => x.id === id);
      if (c) c.uses += 1;
    });
  },

  removeCommand(id: string) {
    mutate((d) => {
      d.commands = d.commands.filter((c) => c.id !== id);
    });
  },

  togglePinCommand(id: string) {
    mutate((d) => {
      const c = d.commands.find((x) => x.id === id);
      if (c) c.pinned = !c.pinned;
    });
  },

  setGpuSnapshot(snap: { util: number; memRatio: number; temp: number } ) {
    mutate((d) => {
      d.gpu = snap;
    });
  },

  addRun(run: Omit<Run, "id" | "startedAt">) {
    mutate((d) => {
      d.runs.unshift({ ...run, id: uid("r"), startedAt: Date.now() });
    });
  },

  setRunStatus(id: string, status: Run["status"]) {
    mutate((d) => {
      const r = d.runs.find((x) => x.id === id);
      if (r) r.status = status;
    });
  },

  removeRun(id: string) {
    mutate((d) => {
      d.runs = d.runs.filter((r) => r.id !== id);
    });
  },

  setDataset(path: string, patch: Partial<NonNullable<AppState["dataset"]>>) {
    mutate((d) => {
      d.dataset = {
        path,
        files: 0,
        bytes: 0,
        exts: [],
        empty: 0,
        minEdge: 0,
        maxEdge: 0,
        dupRate: 0,
        scannedAt: Date.now(),
        ...patch,
      };
    });
  },

  setEnv(patch: NonNullable<AppState["env"]>) {
    mutate((d) => {
      d.env = patch;
    });
  },

  addFormulaJob(job: Omit<AppState["formulaJobs"][number], "id" | "at">) {
    mutate((d) => {
      d.formulaJobs.unshift({ ...job, id: uid("f"), at: Date.now() });
      d.formulaJobs = d.formulaJobs.slice(0, 20);
    });
  },

  pushNotice(kind: AppState["notices"][number]["kind"], title: string, text: string) {
    mutate((d) => {
      d.notices.unshift({ id: uid("no"), kind, title, text });
      d.notices = d.notices.slice(0, 3);
    });
  },

  dismissNotice(id: string) {
    mutate((d) => {
      d.notices = d.notices.filter((n) => n.id !== id);
    });
  },

  toast(text: string) {
    const id = uid("ts");
    mutate((d) => {
      d.ui.toast = { id, text };
    });
    window.setTimeout(() => {
      mutate((d) => {
        if (d.ui.toast?.id === id) d.ui.toast = null;
      });
    }, 1800);
  },

  clearAll() {
    mutate((d) => {
      d.todos = [];
      d.notes = [];
      d.clips = [];
      d.runs = [];
      d.dataset = null;
      d.formulaJobs = [];
      d.timerRecords = [];
      d.notices = [];
      d.timer = seed().timer;
    });
  },

  clampOpacity(v: number) {
    actions.setSettings({ opacity: clamp(v, 0.85, 1) });
  },
};
