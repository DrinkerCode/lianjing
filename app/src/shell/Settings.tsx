import { actions, useStore } from "../core/store";
import { Icon } from "../components/Icon";
import { OctoSticker } from "../components/OctoSticker";

export function SettingsSheet() {
  const s = useStore((x) => x.settings);
  const open = useStore((x) => x.ui.settingsOpen);
  if (!open) return null;

  const exportJson = () => {
    const raw = localStorage.getItem("lianjing.state.v1") ?? "{}";
    const blob = new Blob([raw], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `lianjing-export-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    actions.toast("已导出业务数据");
  };

  return (
    <div className="sheet" role="dialog" aria-label="设置">
      <div className="sheet-head">
        <span className="brand-seal" />
        <span className="serif" style={{ letterSpacing: "0.14em" }}>设置</span>
        <span className="mini muted">即时生效 · 无保存按钮</span>
        <button
          type="button"
          className="icon-btn"
          style={{ marginLeft: "auto" }}
          aria-label="关闭设置"
          onClick={() => actions.setUi({ settingsOpen: false })}
        >
          <Icon name="close" size={14} />
          <OctoSticker size={10} className="stk stk-btn" />
        </button>
      </div>

      <div className="sheet-body">
        <section className="sheet-sec">
          <h4>外观</h4>
          <div className="set-row">
            <label>主题</label>
            <div className="seg">
              {([["paper", "晴海"], ["ink", "深海"], ["auto", "跟随"]] as const).map(([v, t]) => (
                <button key={v} type="button" aria-pressed={s.theme === v} onClick={() => actions.setSettings({ theme: v })}>
                  {t}
                </button>
              ))}
            </div>
          </div>
          <div className="set-row">
            <label>不透明度</label>
            <div className="row" style={{ gap: 6 }}>
              <input
                type="range"
                min={85}
                max={100}
                value={Math.round(s.opacity * 100)}
                onChange={(e) => actions.clampOpacity(Number(e.target.value) / 100)}
                aria-label="气泡不透明度"
                style={{ width: 92 }}
              />
              <span className="num mini">{Math.round(s.opacity * 100)}%</span>
            </div>
          </div>
          <div className="set-row">
            <label>气泡尺寸</label>
            <div className="seg">
              {([64, 72, 80] as const).map((v) => (
                <button key={v} type="button" aria-pressed={s.bubbleSize === v} onClick={() => actions.setSettings({ bubbleSize: v })}>
                  {v}
                </button>
              ))}
            </div>
          </div>
          <div className="set-row">
            <label>状态环指标</label>
            <div className="seg">
              {([["todo", "今日"], ["timer", "计时"], ["gpu", "算力"]] as const).map(([v, t]) => (
                <button key={v} type="button" aria-pressed={s.ringMetric === v} onClick={() => actions.setSettings({ ringMetric: v })}>
                  {t}
                </button>
              ))}
            </div>
          </div>
          <div className="set-row">
            <label>轮播指标（5 秒）</label>
            <button type="button" className="switch" aria-pressed={s.carousel} onClick={() => actions.setSettings({ carousel: !s.carousel })} aria-label="轮播状态环指标">
              <i />
            </button>
          </div>
        </section>

        <section className="sheet-sec">
          <h4>行为</h4>
          <div className="set-row">
            <label>空闲穿透延迟</label>
            <div className="seg">
              {[1000, 3000, 5000].map((v) => (
                <button key={v} type="button" aria-pressed={s.passthroughDelay === v} onClick={() => actions.setSettings({ passthroughDelay: v })}>
                  {v / 1000}s
                </button>
              ))}
            </div>
          </div>
          <div className="set-row">
            <label>全屏应用自动让位</label>
            <button type="button" className="switch" aria-pressed={s.yieldFullscreen} onClick={() => actions.setSettings({ yieldFullscreen: !s.yieldFullscreen })} aria-label="全屏让位">
              <i />
            </button>
          </div>
          <div className="set-row">
            <label>开机自启</label>
            <button type="button" className="switch" aria-pressed={s.autostart} onClick={() => actions.setSettings({ autostart: !s.autostart })} aria-label="开机自启">
              <i />
            </button>
          </div>
          <div className="set-row">
            <label>计时结束提示音</label>
            <button type="button" className="switch" aria-pressed={s.sound} onClick={() => actions.setSettings({ sound: !s.sound })} aria-label="提示音">
              <i />
            </button>
          </div>
        </section>

        <section className="sheet-sec">
          <h4>数据与隐私</h4>
          <div className="set-row">
            <label>剪贴板保留条数</label>
            <div className="seg">
              {[30, 50, 100].map((v) => (
                <button key={v} type="button" aria-pressed={s.clipLimit === v} onClick={() => actions.setSettings({ clipLimit: v })}>
                  {v}
                </button>
              ))}
            </div>
          </div>
          <div className="set-row">
            <label>记录图像缩略</label>
            <button type="button" className="switch" aria-pressed={s.recordImage} onClick={() => actions.setSettings({ recordImage: !s.recordImage })} aria-label="记录图像">
              <i />
            </button>
          </div>
          <div className="set-row">
            <label>导出业务数据</label>
            <button type="button" className="btn btn-sm" onClick={exportJson}>
              <Icon name="download" size={12} /> 导出 JSON
            </button>
          </div>
          <div className="set-row">
            <label>清除全部数据</label>
            <button
              type="button"
              className="btn btn-sm"
              style={{ borderColor: "var(--zhu)", color: "var(--zhu)" }}
              onClick={() => {
                if (window.confirm("清除全部待办、便签、剪贴板、实验台账与公式历史？不可撤销。")) {
                  actions.clearAll();
                  actions.toast("已清除");
                }
              }}
            >
              <Icon name="trash" size={12} /> 清除
            </button>
          </div>
        </section>

        <section className="sheet-sec">
          <h4>快捷键</h4>
          <div className="set-row">
            <label>唤出面板</label>
            <span className="num mini" style={{ color: "var(--dai)" }}>{s.hotkey}</span>
          </div>
          <div className="hint">
            冲突时桌面端会给出候选组合并允许一键更换，不静默失败。面板内：Esc 收起，Tab / Enter 遍历模块。
          </div>
        </section>
      </div>
    </div>
  );
}
