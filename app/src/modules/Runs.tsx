import { useMemo, useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, useStore } from "../core/store";
import { moduleDef } from "./registry";
import type { Run, RunStatus } from "../core/types";

const STATUS: Record<RunStatus, { label: string; color: string }> = {
  running: { label: "运行中", color: "var(--shi)" },
  done: { label: "完成", color: "var(--dai)" },
  failed: { label: "失败", color: "var(--zhu)" },
};

const FIELDS: { key: keyof Run; label: string; ph: string }[] = [
  { key: "name", label: "名称", ph: "pi-deeponet-v4" },
  { key: "model", label: "模型", ph: "PI-DeepONet" },
  { key: "dataset", label: "数据集", ph: "MIT" },
  { key: "lr", label: "学习率", ph: "1e-3" },
  { key: "batch", label: "批大小", ph: "64" },
  { key: "epochs", label: "轮数", ph: "300" },
  { key: "metric", label: "指标名", ph: "RMSE" },
  { key: "best", label: "最优值", ph: "0.0118" },
];

export function RunsModule() {
  const runs = useStore((s) => s.runs);
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});
  const [picked, setPicked] = useState<string[]>([]);

  const compare = useMemo(() => {
    if (picked.length !== 2) return null;
    const a = runs.find((r) => r.id === picked[0]);
    const b = runs.find((r) => r.id === picked[1]);
    if (!a || !b) return null;
    const na = Number.parseFloat(a.best);
    const nb = Number.parseFloat(b.best);
    if (!Number.isFinite(na) || !Number.isFinite(nb) || na === 0) return { a, b, delta: null as number | null };
    return { a, b, delta: ((nb - na) / na) * 100 };
  }, [picked, runs]);

  const submit = () => {
    const name = (form.name ?? "").trim();
    if (!name) {
      actions.toast("请先填写实验名称");
      return;
    }
    actions.addRun({
      name,
      model: form.model ?? "—",
      dataset: form.dataset ?? "—",
      lr: form.lr ?? "—",
      batch: form.batch ?? "—",
      epochs: form.epochs ?? "—",
      metric: form.metric ?? "RMSE",
      best: form.best ?? "—",
      status: "running",
      note: "",
    });
    setForm({});
    setAdding(false);
    actions.toast("已记入台账");
  };

  const exportCsv = () => {
    const head = "name,model,dataset,lr,batch,epochs,metric,best,status,startedAt";
    const rows = runs.map((r) =>
      [r.name, r.model, r.dataset, r.lr, r.batch, r.epochs, r.metric, r.best, r.status, new Date(r.startedAt).toISOString()]
        .map((v) => `"${String(v).replace(/"/g, '""')}"`)
        .join(",")
    );
    const blob = new Blob([[head, ...rows].join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `lianjing-runs-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    actions.toast("已导出 CSV");
  };

  return (
    <ModuleShell def={moduleDef("runs")} badge={`${runs.length} 条`}>
      {runs.length === 0 ? (
        <div className="empty">还没有实验记录。点下方「新增」记一条。</div>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th style={{ width: 14 }} />
              <th>名称</th>
              <th>模型</th>
              <th>最优</th>
              <th style={{ width: 42 }}>状态</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((r) => {
              const on = picked.includes(r.id);
              return (
                <tr
                  key={r.id}
                  onClick={() =>
                    setPicked((prev) =>
                      prev.includes(r.id) ? prev.filter((x) => x !== r.id) : [...prev.slice(-1), r.id]
                    )
                  }
                  style={{ cursor: "pointer", background: on ? "var(--dai-wash)" : undefined }}
                  title="选中两条可对比"
                >
                  <td>
                    {on ? <span style={{ color: "var(--dai)" }}>●</span> : <span className="muted">○</span>}
                  </td>
                  <td style={{ maxWidth: 96, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{r.name}</td>
                  <td>{r.model}</td>
                  <td className="num">{r.best}</td>
                  <td style={{ color: STATUS[r.status].color, fontSize: 10 }}>{STATUS[r.status].label}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      {compare ? (
        <div className="row-between" style={{ marginTop: 8, borderTop: "1px solid var(--line)", paddingTop: 6 }}>
          <span className="mini muted">
            对比 {compare.a.name} → {compare.b.name}
          </span>
          <span className="mini num" style={{ color: compare.delta === null ? "var(--ink-3)" : compare.delta < 0 ? "var(--shi)" : "var(--zhu)" }}>
            {compare.delta === null ? "数值不可比" : `${compare.delta > 0 ? "+" : ""}${compare.delta.toFixed(2)}%`}
          </span>
        </div>
      ) : null}

      {adding ? (
        <div style={{ marginTop: 8 }}>
          <div className="form-grid">
            {FIELDS.map((f) => (
              <label key={String(f.key)}>
                {f.label}
                <input
                  className="input"
                  placeholder={f.ph}
                  value={form[String(f.key)] ?? ""}
                  onChange={(e) => setForm((prev) => ({ ...prev, [String(f.key)]: e.target.value }))}
                />
              </label>
            ))}
          </div>
          <div className="row" style={{ marginTop: 6, justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-sm btn-quiet" onClick={() => setAdding(false)}>取消</button>
            <button type="button" className="btn btn-sm btn-primary" onClick={submit}>记入</button>
          </div>
        </div>
      ) : null}

      <div className="row-between" style={{ marginTop: 8 }}>
        <button type="button" className="btn btn-sm" onClick={() => setAdding((v) => !v)}>
          <Icon name="plus" size={12} /> 新增
        </button>
        <button type="button" className="btn btn-sm btn-quiet" onClick={exportCsv} disabled={runs.length === 0}>
          <Icon name="download" size={12} /> 导出 CSV
        </button>
      </div>
    </ModuleShell>
  );
}
