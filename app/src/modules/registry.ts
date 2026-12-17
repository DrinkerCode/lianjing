import type { ModuleContract } from "../core/types";

/** 模块契约清单。宿主只读这一份声明，不感知模块内部实现。 */
export const MODULE_DEFS: ModuleContract[] = [
  {
    id: "todo", title: "今日", domain: "core", priority: 1, defaultOpen: true,
    minSize: { w: 320, h: 180 }, idealSize: { w: 360, h: 240 },
    data: ["todo"], actions: ["todo.add", "todo.archive"],
  },
  {
    id: "timer", title: "专注", domain: "core", priority: 2, defaultOpen: false,
    minSize: { w: 320, h: 130 }, idealSize: { w: 360, h: 160 },
    data: ["timer_rec", "app_state"], actions: ["timer.start", "timer.stop"],
  },
  {
    id: "gpu", title: "算力", domain: "dl", priority: 3, defaultOpen: false,
    minSize: { w: 340, h: 220 }, idealSize: { w: 420, h: 300 },
    data: ["gpu_sample"], actions: ["gpu.refresh", "gpu.kill", "power.switch"],
  },
  {
    id: "runs", title: "实验台账", domain: "dl", priority: 4, defaultOpen: false,
    minSize: { w: 360, h: 200 }, idealSize: { w: 440, h: 280 },
    data: ["run"], actions: ["run.add", "run.export"],
  },
  {
    id: "formula", title: "公式出图", domain: "dl", priority: 5, defaultOpen: false,
    minSize: { w: 340, h: 200 }, idealSize: { w: 420, h: 280 },
    data: ["formula_job"], actions: ["formula.convert"],
  },
  {
    id: "note", title: "便签", domain: "core", priority: 6, defaultOpen: false,
    minSize: { w: 320, h: 160 }, idealSize: { w: 360, h: 240 },
    data: ["note"], actions: ["note.new"],
  },
  {
    id: "dataset", title: "数据体检", domain: "dl", priority: 7, defaultOpen: false,
    minSize: { w: 340, h: 180 }, idealSize: { w: 420, h: 240 },
    data: ["dataset_report"], actions: ["dataset.scan"],
  },
  {
    id: "clip", title: "剪贴板", domain: "core", priority: 8, defaultOpen: false,
    minSize: { w: 320, h: 180 }, idealSize: { w: 360, h: 240 },
    data: ["clip"], actions: ["clip.read"],
  },
  {
    id: "env", title: "环境快照", domain: "dl", priority: 9, defaultOpen: false,
    minSize: { w: 340, h: 160 }, idealSize: { w: 420, h: 220 },
    data: [], actions: ["env.snapshot"],
  },
  {
    id: "cmd", title: "快捷指令", domain: "core", priority: 10, defaultOpen: false,
    minSize: { w: 320, h: 180 }, idealSize: { w: 360, h: 240 },
    data: ["cmd"], actions: ["cmd.run"],
  },
];

export function moduleDef(id: string): ModuleContract {
  const d = MODULE_DEFS.find((m) => m.id === id);
  if (!d) throw new Error(`未注册的模块：${id}`);
  return d;
}
