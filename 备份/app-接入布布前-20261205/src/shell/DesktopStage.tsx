import { actions, useStore } from "../core/store";
import { Bubble } from "./Bubble";
import { Panel } from "./Panel";
import { NoticeStack } from "./Notice";
import { Icon } from "../components/Icon";

const STORAGE_KEY = "lianjing.state.v1";

export function DesktopStage() {
  const open = useStore((s) => s.ui.open);
  const theme = useStore((s) => s.settings.theme);
  const toast = useStore((s) => s.ui.toast);

  const isInk =
    theme === "ink" ||
    (theme === "auto" && window.matchMedia?.("(prefers-color-scheme: dark)").matches);

  return (
    <div
      className={`stage${open ? " is-open" : ""}`}
      onClick={(e) => {
        if (e.target === e.currentTarget && open) actions.toggleOpen(false);
      }}
    >
      <div className="stage-toolbar">
        <div className="stage-card">
          <div className="stage-eyebrow">帘镜 · 蓝色小章鱼</div>
          <p className="stage-desc">
            PC 端悬浮式个人工作台。收起是一枚八爪鱼小气泡，展开是 360px 面板；
            不抢焦点、不进任务栏、全屏自动让位。当前为浏览器预览台，桌面壳见 app/src-tauri。
          </p>
          <div className="stage-actions">
            <button type="button" className="btn btn-sm" onClick={() => actions.toggleOpen()}>
              <Icon name={open ? "close" : "external"} size={12} />
              {open ? "收起面板" : "展开面板"}
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => actions.setSettings({ theme: isInk ? "paper" : "ink" })}
            >
              <Icon name={isInk ? "sun" : "moon"} size={12} />
              {isInk ? "晴海" : "深海"}
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                actions.pushNotice("timer", "专注结束", "完成 25 分钟，已记入计时记录");
                actions.toggleOpen(true);
              }}
            >
              <Icon name="timer" size={12} />
              触发通知
            </button>
            <button
              type="button"
              className="btn btn-sm btn-quiet"
              onClick={() => {
                localStorage.removeItem(STORAGE_KEY);
                window.location.reload();
              }}
            >
              <Icon name="refresh" size={12} />
              重置演示
            </button>
          </div>
        </div>
        <div className="stage-card">
          <div className="row-between" style={{ marginBottom: 6 }}>
            <span className="mini" style={{ color: "var(--ink-2)", letterSpacing: "0.08em" }}>深度学习工作流</span>
            <span className="mini muted">跑之前 · 跑之中 · 跑之后</span>
          </div>
          <div className="mini muted" style={{ lineHeight: "18px" }}>
            数据体检 → 算力监视 → 实验台账 → 公式出图 → 环境快照。
            五个模块共用同一外壳与同一套数据层，不需要另开窗口。
          </div>
        </div>
      </div>

      <div className="stage-anchor" style={{ opacity: open ? 0 : 1, pointerEvents: open ? "none" : "auto" }}>
        <Bubble onOpen={() => actions.toggleOpen(true)} />
      </div>

      {open ? (
        <div className="stage-panel">
          <Panel inStage />
        </div>
      ) : null}

      <NoticeStack />
      {toast ? <div className="toast">{toast.text}</div> : null}

      <div className="stage-hint">
        点气泡展开 · Esc 收起 · Alt+Shift+Space 全局唤出（桌面端）· 拖动标题区可移动
      </div>
      <div className="stage-signature">蓝 色 小 章 鱼</div>
    </div>
  );
}
