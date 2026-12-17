import { useMemo, useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, useStore } from "../core/store";
import { invokeCmd, isDesktop } from "../core/bridge";
import { moduleDef } from "./registry";
import type { CmdKind } from "../core/types";

const KIND_LABEL: Record<CmdKind, string> = { app: "应用", url: "网址", dir: "目录", shell: "命令" };
const KIND_TONE: Record<CmdKind, "dai" | "shi" | "huang" | "zhu" | undefined> = {
  app: "dai",
  url: "shi",
  dir: undefined,
  shell: "huang",
};

export function CmdModule() {
  const commands = useStore((s) => s.commands);
  const [q, setQ] = useState("");
  const [adding, setAdding] = useState(false);
  const [name, setName] = useState("");
  const [target, setTarget] = useState("");
  const [kind, setKind] = useState<CmdKind>("shell");

  const list = useMemo(() => {
    const key = q.trim().toLowerCase();
    const filtered = commands.filter(
      (c) => !key || c.name.toLowerCase().includes(key) || c.keywords.toLowerCase().includes(key)
    );
    return filtered.sort((a, b) => Number(b.pinned) - Number(a.pinned) || b.uses - a.uses);
  }, [commands, q]);

  const run = async (id: string, k: CmdKind, t: string) => {
    if (k === "url") {
      window.open(t, "_blank", "noopener,noreferrer");
      actions.bumpCommand(id);
      return;
    }
    // FR-CMD-04：命令类首次执行需确认完整命令行
    if (k === "shell" && !window.confirm(`将执行以下命令：\n\n${t}\n\n确认执行？`)) return;
    if (!isDesktop) {
      actions.toast("浏览器预览不能启动本地程序或命令");
      return;
    }
    try {
      await invokeCmd("run_command", { kind: k, target: t });
      actions.bumpCommand(id);
      actions.toast("已执行");
    } catch (e) {
      actions.toast(`执行失败：${String(e).replace("Error: ", "")}`);
    }
  };

  const submit = () => {
    if (!name.trim() || !target.trim()) {
      actions.toast("名称与目标都要填");
      return;
    }
    actions.addCommand({ name: name.trim(), keywords: name.trim(), kind, target: target.trim(), pinned: false });
    setName("");
    setTarget("");
    setAdding(false);
    actions.toast("已加入指令");
  };

  return (
    <ModuleShell def={moduleDef("cmd")} badge={`${commands.length} 条`}>
      <div className="row" style={{ gap: 6 }}>
        <div className="quickcap-box" style={{ height: 28 }}>
          <Icon name="search" size={13} />
          <input
            placeholder="搜索名称或关键词"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            aria-label="搜索快捷指令"
          />
        </div>
        <button type="button" className="btn btn-sm" onClick={() => setAdding((v) => !v)} aria-label="新增指令">
          <Icon name="plus" size={12} />
        </button>
      </div>

      <div className="stack-tight" style={{ marginTop: 6 }}>
        {list.length === 0 ? (
          <div className="empty" style={{ padding: "10px 0" }}>没有匹配的指令</div>
        ) : (
          list.map((c) => (
            <div className="list-row" key={c.id}>
              <span className="tag" data-tone={KIND_TONE[c.kind]}>{KIND_LABEL[c.kind]}</span>
              <div className="grow" style={{ minWidth: 0 }}>
                <div style={{ fontSize: 12, color: "var(--ink)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {c.name}
                </div>
                <div className="mini muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={c.target}>
                  {c.target}
                </div>
              </div>
              <span className="num muted" style={{ fontSize: 10 }}>{c.uses}</span>
              <button
                type="button"
                className="pin-btn"
                aria-label="置顶到快捷区"
                aria-pressed={c.pinned}
                onClick={() => actions.togglePinCommand(c.id)}
                title="固定到顶部"
              >
                <Icon name="up" size={11} />
              </button>
              <button type="button" className="pin-btn" aria-label={`执行 ${c.name}`} onClick={() => void run(c.id, c.kind, c.target)}>
                <Icon name={c.kind === "url" ? "external" : "play"} size={12} />
              </button>
              <button type="button" className="row-del" aria-label="删除指令" onClick={() => actions.removeCommand(c.id)} style={{ opacity: 1 }}>
                <Icon name="trash" size={11} />
              </button>
            </div>
          ))
        )}
      </div>

      {adding ? (
        <div className="stack-tight" style={{ marginTop: 8 }}>
          <input className="input" placeholder="名称，例如 TensorBoard" value={name} onChange={(e) => setName(e.target.value)} />
          <input className="input" placeholder="目标，例如 tensorboard --logdir runs" value={target} onChange={(e) => setTarget(e.target.value)} />
          <div className="row-between">
            <div className="seg">
              {(["shell", "app", "dir", "url"] as CmdKind[]).map((k) => (
                <button key={k} type="button" aria-pressed={kind === k} onClick={() => setKind(k)}>
                  {KIND_LABEL[k]}
                </button>
              ))}
            </div>
            <button type="button" className="btn btn-sm btn-primary" onClick={submit}>加入</button>
          </div>
        </div>
      ) : null}
    </ModuleShell>
  );
}
