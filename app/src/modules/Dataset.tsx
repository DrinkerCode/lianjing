import { useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, useStore } from "../core/store";
import { invokeCmd, isDesktop } from "../core/bridge";
import { moduleDef } from "./registry";
import { fmtBytes, fmtMinute } from "../core/format";
import type { DatasetReport } from "../core/types";

export function DatasetModule() {
  const report = useStore((s) => s.dataset);
  const [path, setPath] = useState(report?.path ?? "");
  const [busy, setBusy] = useState(false);

  const scan = async () => {
    if (!path.trim()) {
      actions.toast("先填一个目录");
      return;
    }
    if (!isDesktop) {
      actions.toast("浏览器预览不能读本地目录，桌面端可用");
      return;
    }
    setBusy(true);
    try {
      const r = await invokeCmd<DatasetReport>("scan_dataset", { path: path.trim() });
      actions.setDataset(r.path, r);
      actions.toast(`已扫描 ${r.files} 个文件`);
    } catch (e) {
      actions.toast(`扫描失败：${String(e).replace("Error: ", "")}`);
    } finally {
      setBusy(false);
    }
  };

  const maxCount = report ? Math.max(1, ...report.exts.map((e) => e.count)) : 1;

  return (
    <ModuleShell def={moduleDef("dataset")} badge={report ? `${report.files} 文件` : "未扫描"}>
      <div className="row" style={{ gap: 6 }}>
        <input
          className="input grow"
          placeholder="D:\\datasets\\battery"
          value={path}
          onChange={(e) => setPath(e.target.value)}
          aria-label="数据集目录"
        />
        <button type="button" className="btn btn-sm" onClick={() => void scan()} disabled={busy}>
          {busy ? "扫描中" : "体检"}
        </button>
      </div>

      {!report ? (
        <div className="empty" style={{ marginTop: 8 }}>
          填目录后点「体检」，只读扫描，不移动、不修改任何文件。
        </div>
      ) : (
        <div style={{ marginTop: 8 }}>
          <div className="row-between mini muted" style={{ marginBottom: 6 }}>
            <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 200 }} title={report.path}>
              {report.path}
            </span>
            <span>
              {fmtMinute(report.scannedAt)} 扫描{!isDesktop ? " · 示例" : ""}
            </span>
          </div>

          <div className="metric-grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
            <div className="metric-cell">
              <span>文件数</span>
              <b>{report.files}</b>
            </div>
            <div className="metric-cell">
              <span>总大小</span>
              <b>{fmtBytes(report.bytes)}</b>
            </div>
            <div className="metric-cell">
              <span>空文件</span>
              <b data-tone={report.empty > 0 ? "warn" : "ok"}>{report.empty}</b>
            </div>
            <div className="metric-cell">
              <span>重复率（抽样）</span>
              <b data-tone={report.dupRate > 0.02 ? "warn" : "ok"}>{(report.dupRate * 100).toFixed(1)}%</b>
            </div>
          </div>

          <div style={{ marginTop: 8 }}>
            {report.exts.map((e) => (
              <div key={e.ext} style={{ marginBottom: 5 }}>
                <div className="row-between mini muted">
                  <span className="num">.{e.ext}</span>
                  <span className="num">{e.count}</span>
                </div>
                <div className="meter">
                  <i style={{ width: `${(e.count / maxCount) * 100}%` }} data-tone="ok" />
                </div>
              </div>
            ))}
          </div>

          <div className="hint" style={{ marginTop: 4 }}>
            图像边长 {report.minEdge}–{report.maxEdge}px；重复率按抽样哈希估算，不读文件内容。
          </div>
        </div>
      )}

      <div className="row" style={{ marginTop: 8, justifyContent: "flex-end" }}>
        <button type="button" className="btn btn-sm btn-quiet" onClick={() => void scan()} disabled={busy}>
          <Icon name="refresh" size={12} /> 重新体检
        </button>
      </div>
    </ModuleShell>
  );
}
