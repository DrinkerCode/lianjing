import { useEffect, useRef, useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { Sparkline } from "../components/Sparkline";
import { actions } from "../core/store";
import { invokeCmd, isDesktop } from "../core/bridge";
import { moduleDef } from "./registry";

export interface GpuProc {
  pid: number;
  mem: number | null;
  name: string;
  cmd: string;
}

export interface GpuSample {
  name: string;
  driver: string;
  memTotal: number;
  memUsed: number;
  util: number;
  temp: number;
  hot: number;
  power: number;
  clk: number;
  cpuTemp: number | null;
  cpuLoad: number;
  ramUsed: number;
  ramTotal: number;
  procs: GpuProc[];
}

const DEMO_BASE: GpuSample = {
  name: "RTX 3050 Laptop 4GB",
  driver: "616.56",
  memTotal: 4096,
  memUsed: 2140,
  util: 46,
  temp: 63,
  hot: 71,
  power: 52.4,
  clk: 1420,
  cpuTemp: 58,
  cpuLoad: 34,
  ramUsed: 11.2,
  ramTotal: 16,
  procs: [
    { pid: 18472, mem: 1480, name: "python.exe", cmd: "python train_pi_deeponet.py --cfg confs/pi_v3.yaml" },
    { pid: 20916, mem: 512, name: "python.exe", cmd: "python -m tensorboard.main --logdir runs" },
  ],
};

export function GpuModule() {
  const [sample, setSample] = useState<GpuSample>(DEMO_BASE);
  const [series, setSeries] = useState<number[]>([38, 41, 44, 40, 46, 52, 48, 43, 45, 46]);
  const [plan, setPlan] = useState<"高性能" | "平衡">("平衡");
  const [sec, setSec] = useState(2);
  const [err, setErr] = useState<string | null>(null);
  const walk = useRef(0);

  useEffect(() => {
    let alive = true;

    const pull = async () => {
      if (!isDesktop) {
        walk.current += 1;
        const w = walk.current;
        const util = Math.max(12, Math.min(99, DEMO_BASE.util + Math.sin(w / 3) * 14 + (Math.random() - 0.5) * 6));
        const mem = Math.max(600, DEMO_BASE.memUsed + Math.sin(w / 5) * 240);
        const temp = Math.round(DEMO_BASE.temp + Math.sin(w / 4) * 4);
        const next: GpuSample = {
          ...DEMO_BASE,
          util: Math.round(util),
          memUsed: Math.round(mem),
          temp,
          hot: temp + 8,
          power: Math.round((DEMO_BASE.power + Math.sin(w / 3) * 8) * 10) / 10,
          clk: Math.round(1180 + Math.sin(w / 3) * 260),
          cpuLoad: Math.round(28 + Math.random() * 14),
        };
        if (!alive) return;
        setSample(next);
        setSeries((prev) => [...prev.slice(-59), next.util]);
        actions.setGpuSnapshot({ util: next.util, memRatio: next.memUsed / next.memTotal, temp: next.temp });
        return;
      }
      try {
        const data = await invokeCmd<GpuSample>("gpu_probe");
        if (!alive) return;
        setSample(data);
        setErr(null);
        setSeries((prev) => [...prev.slice(-59), data.util]);
        actions.setGpuSnapshot({ util: data.util, memRatio: data.memUsed / Math.max(1, data.memTotal), temp: data.temp });
      } catch (e) {
        if (alive) setErr(`采集失败：${String(e)}`);
      }
    };

    void pull();
    const id = window.setInterval(() => void pull(), sec * 1000);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, [sec]);

  const vram = sample.memUsed / Math.max(1, sample.memTotal);
  const overheat = sample.temp >= 85;
  const vramHot = vram >= 0.9;
  const tone = overheat || vramHot ? "warn" : undefined;

  const kill = async (pid: number) => {
    if (!window.confirm(`结束 PID ${pid}？未保存的训练状态将丢失。`)) return;
    if (!isDesktop) {
      setSample((s) => ({ ...s, procs: s.procs.filter((p) => p.pid !== pid) }));
      actions.toast(`演示：已结束 PID ${pid}`);
      return;
    }
    try {
      await invokeCmd("kill_process", { pid });
      actions.toast(`PID ${pid} 已结束`);
    } catch (e) {
      actions.toast(`结束失败：${String(e)}`);
    }
  };

  const switchPlan = async () => {
    const target = plan === "平衡" ? "高性能" : "平衡";
    if (!isDesktop) {
      setPlan(target);
      actions.toast(`演示：已切到${target}`);
      return;
    }
    try {
      const r = await invokeCmd<{ active: string }>("power_plan_set", { plan: target });
      setPlan(r.active === "high" ? "高性能" : "平衡");
    } catch (e) {
      actions.toast(`计划切换失败：${String(e)}`);
    }
  };

  return (
    <ModuleShell
      def={moduleDef("gpu")}
      badge={`${Math.round(sample.util)}% · ${Math.round(sample.temp)}°`}
      tone={tone}
    >
      <div className="row-between" style={{ marginBottom: 6 }}>
        <span className="mini muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
          {sample.name}
        </span>
        {!isDesktop ? <span className="tag">演示数据</span> : <span className="tag" data-tone="shi">实时</span>}
      </div>

      <div className="row-between" style={{ marginBottom: 4 }}>
        <span className="mini muted">显存</span>
        <span className="mini num">
          {Math.round(sample.memUsed)} / {Math.round(sample.memTotal)} MiB
        </span>
      </div>
      <div className="meter" aria-label="显存占用">
        <i style={{ width: `${Math.min(100, vram * 100)}%` }} data-tone={vramHot ? "warn" : "ok"} />
      </div>

      <div className="metric-grid" style={{ marginTop: 8 }}>
        <div className="metric-cell">
          <span>利用率</span>
          <b data-tone={sample.util >= 95 ? "warn" : undefined}>{Math.round(sample.util)}%</b>
        </div>
        <div className="metric-cell">
          <span>功耗</span>
          <b>{sample.power.toFixed(1)}<small style={{ fontSize: 9 }}> W</small></b>
        </div>
        <div className="metric-cell">
          <span>SM 频率</span>
          <b>{sample.clk}<small style={{ fontSize: 9 }}> M</small></b>
        </div>
        <div className="metric-cell">
          <span>核心温度</span>
          <b data-tone={overheat ? "warn" : undefined}>{Math.round(sample.temp)}°</b>
        </div>
        <div className="metric-cell">
          <span>热点温度</span>
          <b data-tone={sample.hot >= 95 ? "warn" : undefined}>{Math.round(sample.hot)}°</b>
        </div>
        <div className="metric-cell">
          <span>CPU</span>
          <b>{sample.cpuTemp ? `${Math.round(sample.cpuTemp)}°` : "--"}</b>
        </div>
      </div>

      <div style={{ marginTop: 6 }}>
        <div className="row-between mini muted">
          <span>利用率 · 近 60 次采样</span>
          <span className="num">CPU {Math.round(sample.cpuLoad)}%</span>
        </div>
        <Sparkline data={series} max={100} height={34} tone={overheat ? "zhu" : "dai"} />
      </div>

      <div className="divider" />
      <div className="row-between" style={{ marginBottom: 4 }}>
        <span className="mini" style={{ color: "var(--ink-2)" }}>
          GPU 上的进程 · {sample.procs.length}
        </span>
        <span className="mini muted">驱动 {sample.driver}</span>
      </div>

      <div className="stack-tight">
        {sample.procs.length === 0 ? (
          <div className="empty" style={{ padding: "10px 0" }}>当前无 Python 进程占用 GPU</div>
        ) : (
          sample.procs.map((p) => (
            <div className="proc" key={p.pid}>
              <div className="row-between">
                <span className="num" style={{ fontSize: 11 }}>
                  PID {p.pid}
                  <span className="muted"> · {p.mem ?? "—"} MiB</span>
                </span>
                <button type="button" className="btn btn-sm btn-quiet" onClick={() => void kill(p.pid)}>
                  结束
                </button>
              </div>
              <div className="mini muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={p.cmd}>
                {p.cmd || p.name}
              </div>
            </div>
          ))
        )}
      </div>

      {err ? <div className="hint" style={{ color: "var(--zhu)", marginTop: 6 }}>{err}</div> : null}

      <div className="row-between" style={{ marginTop: 8 }}>
        <div className="seg">
          {[1, 2, 5].map((s) => (
            <button key={s} type="button" aria-pressed={sec === s} onClick={() => setSec(s)}>
              {s}s
            </button>
          ))}
        </div>
        <button type="button" className="btn btn-sm" onClick={() => void switchPlan()}>
          电源：{plan}
        </button>
      </div>
    </ModuleShell>
  );
}
