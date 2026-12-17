import { useEffect, useState } from "react";
import { Icon } from "../components/Icon";
import { OctopusPet } from "../components/OctopusPet";
import { OctoSticker } from "../components/OctoSticker";
import { SettingsSheet } from "./Settings";
import { TodoModule } from "../modules/Todo";
import { TimerModule } from "../modules/Timer";
import { GpuModule } from "../modules/Gpu";
import { RunsModule } from "../modules/Runs";
import { FormulaModule } from "../modules/Formula";
import { NoteModule } from "../modules/Note";
import { DatasetModule } from "../modules/Dataset";
import { ClipModule } from "../modules/Clip";
import { EnvModule } from "../modules/Env";
import { CmdModule } from "../modules/Cmd";
import { MODULE_DEFS } from "../modules/registry";
import { actions, todayStats, useStore } from "../core/store";
import { invokeCmd, isDesktop } from "../core/bridge";
import { todayLabel } from "../core/format";
import type { Priority } from "../core/types";

const BODIES: Record<string, () => JSX.Element> = {
  todo: TodoModule,
  timer: TimerModule,
  gpu: GpuModule,
  runs: RunsModule,
  formula: FormulaModule,
  note: NoteModule,
  dataset: DatasetModule,
  clip: ClipModule,
  env: EnvModule,
  cmd: CmdModule,
};

const PRIOS: { v: Priority; t: string }[] = [
  { v: "high", t: "高" },
  { v: "mid", t: "中" },
  { v: "low", t: "低" },
];

export function Panel({ inStage = false }: { inStage?: boolean }) {
  const [text, setText] = useState("");
  const [prio, setPrio] = useState<Priority>("mid");
  const stats = useStore(todayStats);
  const pin = useStore((s) => s.ui.pin);
  const hotkey = useStore((s) => s.settings.hotkey);

  const close = () => {
    actions.toggleOpen(false);
    if (isDesktop && !inStage) void invokeCmd("window_state", { state: "dormant" }).catch(() => undefined);
  };

  useEffect(() => {
    if (inStage) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [inStage]);

  const submit = () => {
    if (!text.trim()) return;
    actions.addTodo(text, prio);
    setText("");
  };

  return (
    <div className="panel">
      <div className="panel-head">
        <span className="brand-mark" aria-hidden="true">
          <OctopusPet plain />
        </span>
        <span className="brand">帘镜</span>
        <span className="brand-sub">{todayLabel()}</span>
        <div className="head-actions">
          <button
            type="button"
            className={`icon-btn ${pin ? "is-on" : ""}`}
            aria-label={pin ? "取消置顶" : "置顶"}
            aria-pressed={pin}
            title="置顶"
            onClick={() => {
              const next = !pin;
              actions.setUi({ pin: next });
              if (isDesktop) void invokeCmd("set_pinned", { pinned: next }).catch(() => undefined);
            }}
          >
            <Icon name="pin" size={14} />
            <OctoSticker size={11} className="stk stk-btn" />
          </button>
          <button
            type="button"
            className="icon-btn"
            aria-label="设置"
            title="设置"
            onClick={() => actions.setUi({ settingsOpen: true })}
          >
            <Icon name="settings" size={14} />
            <OctoSticker size={11} className="stk stk-btn" />
          </button>
          <button type="button" className="icon-btn" aria-label="收起面板" title="收起" onClick={close}>
            <Icon name="close" size={14} />
            <OctoSticker size={11} className="stk stk-btn" />
          </button>
        </div>
      </div>

      <div className="quickcap">
        <div className="quickcap-box">
          <Icon name="plus" size={13} />
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") submit();
            }}
            placeholder="想到什么，写下来"
            aria-label="快速记录待办"
            maxLength={120}
          />
          <span className="mini muted">回车</span>
        </div>
        <div className="prio-select" role="group" aria-label="优先级">
          {PRIOS.map((p) => (
            <button
              key={p.v}
              type="button"
              className="prio-dot"
              data-p={p.v}
              aria-pressed={prio === p.v}
              aria-label={`优先级 ${p.t}`}
              title={`优先级 ${p.t}`}
              onClick={() => setPrio(p.v)}
            />
          ))}
        </div>
      </div>

      <div className="mod-flow">
        {MODULE_DEFS.slice()
          .sort((a, b) => a.priority - b.priority)
          .map((def) => {
            const Body = BODIES[def.id];
            return Body ? <Body key={def.id} /> : null;
          })}
      </div>

      <div className="panel-foot">
        <span>
          今日 {stats.done}/{stats.total} · 未完成 {stats.total - stats.done} 条
        </span>
        <span className="num">{hotkey}</span>
      </div>

      <SettingsSheet />
    </div>
  );
}
