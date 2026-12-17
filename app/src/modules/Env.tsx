import { useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, useStore } from "../core/store";
import { invokeCmd, isDesktop } from "../core/bridge";
import { moduleDef } from "./registry";
import { fmtMinute } from "../core/format";
import type { EnvInfo } from "../core/types";

const ROWS: { key: keyof EnvInfo; label: string }[] = [
  { key: "python", label: "Python" },
  { key: "torch", label: "PyTorch" },
  { key: "cuda", label: "CUDA" },
  { key: "driver", label: "驱动" },
  { key: "gpu", label: "GPU" },
  { key: "vram", label: "显存" },
  { key: "os", label: "系统" },
];

export function EnvModule() {
  const env = useStore((s) => s.env);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  const refresh = async () => {
    if (!isDesktop) {
      actions.toast("浏览器预览不能读取本机环境，桌面端可用");
      return;
    }
    setBusy(true);
    try {
      const r = await invokeCmd<EnvInfo>("env_snapshot");
      actions.setEnv(r);
      actions.toast("已刷新环境快照");
    } catch (e) {
      actions.toast(`读取失败：${String(e).replace("Error: ", "")}`);
    } finally {
      setBusy(false);
    }
  };

  const copyMd = async () => {
    if (!env) return;
    const md = [
      "## 运行环境",
      "",
      `- Python：${env.python}`,
      `- PyTorch：${env.torch}`,
      `- CUDA：${env.cuda}`,
      `- 驱动：${env.driver}`,
      `- GPU：${env.gpu}（${env.vram}）`,
      `- 系统：${env.os}`,
      `- 采集时间：${new Date(env.capturedAt).toLocaleString()}`,
    ].join("\n");
    try {
      await navigator.clipboard.writeText(md);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
      actions.toast("已复制 Markdown");
    } catch {
      actions.toast("浏览器不允许写剪贴板");
    }
  };

  return (
    <ModuleShell def={moduleDef("env")} badge={env ? `${fmtMinute(env.capturedAt)}` : "未采集"}>
      {env ? (
        <dl className="dl">
          {ROWS.map((r) => (
            <div key={String(r.key)} style={{ display: "contents" }}>
              <dt>{r.label}</dt>
              <dd className="num" style={{ fontSize: 11 }}>
                {String(env[r.key])}
              </dd>
            </div>
          ))}
        </dl>
      ) : (
        <div className="empty">还没有环境快照。</div>
      )}

      {!isDesktop ? <div className="hint" style={{ marginTop: 6 }}>预览态展示的是示例环境，桌面端读取本机。</div> : null}

      <div className="row-between" style={{ marginTop: 8 }}>
        <button type="button" className="btn btn-sm btn-quiet" onClick={() => void refresh()} disabled={busy}>
          <Icon name="refresh" size={12} /> {busy ? "采集中" : "刷新"}
        </button>
        <button type="button" className="btn btn-sm" onClick={() => void copyMd()} disabled={!env}>
          <Icon name="copy" size={12} /> {copied ? "已复制" : "复制为 Markdown"}
        </button>
      </div>
    </ModuleShell>
  );
}
