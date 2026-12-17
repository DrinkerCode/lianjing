import { useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, getState, useStore } from "../core/store";
import { moduleDef } from "./registry";
import { fmtMinute } from "../core/format";

export function ClipModule() {
  const clips = useStore((s) => s.clips);
  const limit = useStore((s) => s.settings.clipLimit);
  const [manual, setManual] = useState("");

  const readSystem = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (!text.trim()) {
        actions.toast("剪贴板里没有文本");
        return;
      }
      actions.addClip(text);
      actions.toast(`已记录 ${text.length} 字`);
    } catch {
      actions.toast("浏览器不允许读取剪贴板，可在下方手动粘贴");
    }
  };

  const copyBack = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      actions.toast("已写回剪贴板");
    } catch {
      actions.toast("写入剪贴板失败");
    }
  };

  const openFormula = () => {
    const s = getState();
    actions.setUi({ openModules: { ...s.ui.openModules, formula: true } });
    actions.toast("已展开公式出图");
  };

  return (
    <ModuleShell def={moduleDef("clip")} badge={`${clips.length}/${limit}`}>
      <div className="row" style={{ gap: 6 }}>
        <input
          className="input grow"
          placeholder="粘贴一段文本后回车登记"
          value={manual}
          onChange={(e) => setManual(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              actions.addClip(manual);
              setManual("");
            }
          }}
          aria-label="手动登记剪贴板内容"
        />
        <button type="button" className="btn btn-sm" onClick={() => void readSystem()}>
          <Icon name="clip" size={12} /> 读取
        </button>
      </div>

      <div className="stack-tight" style={{ marginTop: 6 }}>
        {clips.length === 0 ? (
          <div className="empty" style={{ padding: "10px 0" }}>暂无记录（默认不记录超长文本与图像）</div>
        ) : (
          clips.map((c) => (
            <div className="list-row" key={c.id}>
              <span className="tag" data-tone={c.type === "formula" ? "zhu" : c.type === "image" ? "dai" : undefined}>
                {c.type === "text" ? "文" : c.type === "image" ? "图" : "式"}
              </span>
              <span className="clip-text" title={c.text}>
                {c.text.replace(/\n/g, " ")}
              </span>
              {c.type === "formula" ? (
                <button type="button" className="btn btn-sm btn-quiet" onClick={openFormula} title="去公式出图">
                  出图
                </button>
              ) : null}
              <span className="num muted" style={{ fontSize: 10 }}>{c.chars}</span>
              <button
                type="button"
                className="pin-btn"
                aria-pressed={c.pinned}
                aria-label={c.pinned ? "取消固定" : "固定条目"}
                onClick={() => actions.togglePinClip(c.id)}
              >
                <Icon name="pin" size={12} />
              </button>
              <button type="button" className="pin-btn" aria-label="复制回剪贴板" onClick={() => void copyBack(c.text)}>
                <Icon name="copy" size={12} />
              </button>
              <button type="button" className="row-del" aria-label="删除条目" onClick={() => actions.removeClip(c.id)} style={{ opacity: 1 }}>
                <Icon name="trash" size={11} />
              </button>
            </div>
          ))
        )}
      </div>

      <div className="row-between" style={{ marginTop: 8 }}>
        <span className="mini muted">
          最近 {fmtMinute(clips[0]?.createdAt ?? Date.now())} · 仅本地
        </span>
        <button
          type="button"
          className="btn btn-sm btn-quiet"
          onClick={() => {
            if (window.confirm("清空全部非固定记录？固定条目保留。")) actions.clearClips();
          }}
        >
          清空非固定
        </button>
      </div>
    </ModuleShell>
  );
}
