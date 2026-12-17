import { useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, useStore } from "../core/store";
import { invokeCmd, isDesktop } from "../core/bridge";
import { moduleDef } from "./registry";
import { fmtDay, fmtMinute } from "../core/format";

interface ConvertResult {
  ok: boolean;
  pngPath: string;
  dataUrl: string;
  note: string;
  formats: string[];
}

export function FormulaModule() {
  const jobs = useStore((s) => s.formulaJobs);
  const [dpi, setDpi] = useState(600);
  const [lightToDark, setLightToDark] = useState(true);
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const [note, setNote] = useState<string>("");

  const convert = async () => {
    setBusy(true);
    setNote("");
    try {
      if (!isDesktop) {
        await new Promise((r) => setTimeout(r, 700));
        setPreview("samples/f1.png");
        setNote("演示：白色公式已自动转黑，PNG + CF_DIBV5 + 文件三种格式已入剪贴板");
        actions.addFormulaJob({ png: "samples/f1.png", note: "演示产物", dpi, ok: true });
        return;
      }
      const r = await invokeCmd<ConvertResult>("formula_convert", { dpi, lightToDark });
      setPreview(r.dataUrl);
      setNote(`${r.note || "转换完成"} · 已写入 ${r.formats.join(" / ")}`);
      actions.addFormulaJob({ png: r.pngPath, note: r.note || "已转换", dpi, ok: r.ok });
    } catch (e) {
      setNote(`转换失败：${String(e).replace("Error: ", "")}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <ModuleShell def={moduleDef("formula")} badge={`${jobs.length} 张`}>
      <div className="steps">
        <div className="step">
          <span className="step-no">一</span>
          <span className="step-text">在 Word 里选中公式，按 Ctrl+C（剪贴板里是矢量 EMF）</span>
        </div>
        <div className="step">
          <span className="step-no">二</span>
          <span className="step-text">点下方按钮，按 {dpi}dpi 光栅化并抠成透明底</span>
        </div>
        <div className="step">
          <span className="step-no">三</span>
          <span className="step-text">去 Visio / PPT 直接 Ctrl+V，或从输出目录插图</span>
        </div>
      </div>

      <div className="row-between" style={{ marginTop: 8 }}>
        <div className="seg">
          {[300, 600, 1200].map((d) => (
            <button key={d} type="button" aria-pressed={dpi === d} onClick={() => setDpi(d)}>
              {d}
            </button>
          ))}
        </div>
        <button
          type="button"
          className="switch"
          aria-pressed={lightToDark}
          aria-label="白色公式自动转黑"
          onClick={() => setLightToDark((v) => !v)}
        >
          <i />
        </button>
      </div>

      <button
        type="button"
        className="btn btn-primary"
        style={{ width: "100%", marginTop: 8, justifyContent: "center", height: 32 }}
        disabled={busy}
        onClick={() => void convert()}
      >
        <Icon name="formula" size={14} /> {busy ? "转换中…" : "转换剪贴板里的公式"}
      </button>

      {preview ? (
        <div style={{ marginTop: 8 }}>
          <div
            style={{
              border: "1px solid var(--line)",
              borderRadius: "var(--radius-2)",
              background: "#fff",
              padding: "10px 8px",
              display: "grid",
              placeItems: "center",
              minHeight: 56,
            }}
          >
            <img src={preview} alt="转换结果预览" style={{ maxWidth: "100%", maxHeight: 64, objectFit: "contain" }} />
          </div>
          <div className="mini muted" style={{ marginTop: 4 }}>
            透明底 · 白页预览（贴在 Visio 白底上即为最终观感）
          </div>
        </div>
      ) : null}

      {note ? (
        <div className="hint" style={{ marginTop: 6, color: note.includes("失败") ? "var(--zhu)" : "var(--ink-3)" }}>
          {note}
        </div>
      ) : null}

      <div className="divider" />
      <div className="row-between" style={{ marginBottom: 4 }}>
        <span className="mini" style={{ color: "var(--ink-2)" }}>历史产物</span>
        <span className="mini muted">旧 Visio 公式助手的输出实拍</span>
      </div>
      <div className="gallery">
        {["samples/f1.png", "samples/f2.png", "samples/f3.png"].map((src, i) => (
          <figure key={src}>
            <img src={src} alt={`公式样本 ${i + 1}`} />
            <figcaption>样本 {i + 1}</figcaption>
          </figure>
        ))}
      </div>

      {jobs.length > 0 ? (
        <div className="stack-tight" style={{ marginTop: 8 }}>
          {jobs.slice(0, 3).map((j) => (
            <div className="row-between mini muted" key={j.id}>
              <span>
                {fmtDay(j.at)} {fmtMinute(j.at)} · {j.dpi}dpi
              </span>
              <span style={{ color: j.ok ? "var(--shi)" : "var(--zhu)" }}>{j.note}</span>
            </div>
          ))}
        </div>
      ) : null}
    </ModuleShell>
  );
}
