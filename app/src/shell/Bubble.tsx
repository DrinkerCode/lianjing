import { useRef } from "react";

import { OctopusPet } from "../components/OctopusPet";
import { actions, timerRemainSec, todayStats, useStore } from "../core/store";
import { invokeCmd, isDesktop } from "../core/bridge";

export function Bubble({ onOpen }: { onOpen?: () => void }) {
  const settings = useStore((s) => s.settings);
  const stats = useStore(todayStats);
  const timer = useStore((s) => s.timer);
  const gpu = useStore((s) => s.gpu);

  let value = 0;
  let text = "0";
  let label = "%";

  if (settings.ringMetric === "timer") {
    const remain = timerRemainSec(timer);
    const total = timer.kind === "pomodoro" ? timer.presetMin * 60 || 1 : 1500;
    value = timer.running ? remain / total : 0;
    text = String(Math.ceil(remain / 60));
    label = "分";
  } else if (settings.ringMetric === "gpu") {
    value = gpu?.memRatio ?? 0;
    text = String(Math.round((gpu?.memRatio ?? 0) * 100));
    label = "% 显存";
  } else {
    value = stats.rate;
    text = stats.total ? String(Math.round(stats.rate * 100)) : "0";
    label = "% 今日";
  }

  const live = timer.running;

  // 拖拽：按住即发起（Rust 侧按光标位移搬窗口），拖过 4px 就不再当单击
  const press = useRef<{ x: number; y: number; moved: boolean } | null>(null);

  // 独立气泡窗口：按下即交给 Rust（拖得动就搬窗口，拖不动就当点击切面板）
  const standalone = isDesktop && new URLSearchParams(window.location.search).get("win") === "bubble";

  const onDown = (e: React.MouseEvent) => {
    if (e.button !== 0 || !standalone) return;
    press.current = { x: e.clientX, y: e.clientY, moved: false };
    void invokeCmd("bubble_drag_start").catch(() => undefined);
  };

  const onMove = (e: React.MouseEvent) => {
    const p = press.current;
    if (!p || p.moved) return;
    if (Math.abs(e.clientX - p.x) + Math.abs(e.clientY - p.y) > 4) p.moved = true;
  };

  const open = () => {
    if (standalone) return;
    if (press.current?.moved) {
      press.current = null;
      return;
    }
    press.current = null;
    if (onOpen) {
      onOpen();
      return;
    }
    actions.toggleOpen(true);
    if (isDesktop) void invokeCmd("window_state", { state: "focus" }).catch(() => undefined);
  };

  return (
    <button
      type="button"
      className="bubble"
      style={{ ["--bubble" as string]: `${settings.bubbleSize}px`, opacity: settings.opacity }}
      onMouseDown={onDown}
      onMouseMove={onMove}
      onClick={open}
      aria-label="展开帘镜面板"
      title="展开面板"
    >
      <OctopusPet value={value} text={text} label={label} live={live} />
    </button>
  );
}
