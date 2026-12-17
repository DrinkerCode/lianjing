import { useEffect, useRef, useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Ring } from "../components/Ring";
import { Icon } from "../components/Icon";
import { actions, timerElapsedSec, timerRemainSec, useStore } from "../core/store";
import { fmtClock } from "../core/format";
import { moduleDef } from "./registry";

export function TimerModule() {
  const timer = useStore((s) => s.timer);
  const records = useStore((s) => s.timerRecords);
  const [, force] = useState(0);
  const fired = useRef(false);

  useEffect(() => {
    const id = window.setInterval(() => force((v) => v + 1), 500);
    return () => window.clearInterval(id);
  }, []);

  const elapsed = timerElapsedSec(timer);
  const remain = timerRemainSec(timer);
  const total = timer.presetMin * 60;
  const value =
    timer.kind === "pomodoro" && total > 0 ? remain / total : (elapsed % 3600) / 3600;

  useEffect(() => {
    if (timer.running && timer.kind === "pomodoro" && remain <= 0 && !fired.current) {
      fired.current = true;
      actions.completeTimer();
    }
    if (!timer.running) fired.current = false;
  }, [remain, timer.running, timer.kind]);

  const display = timer.kind === "pomodoro" ? remain : elapsed;
  const idle = !timer.running && elapsed < 1;

  return (
    <ModuleShell
      def={moduleDef("timer")}
      badge={timer.running ? fmtClock(display) : timer.phase === "rest" ? "休息 5:00" : `${timer.presetMin} 分`}
      tone={timer.running ? "live" : undefined}
    >
      <div className="timer-wrap">
        <div className="timer-ring">
          <Ring value={value} size={68} stroke={4} />
        </div>
        <div className="grow">
          <div className="timer-digits">{fmtClock(display)}</div>
          <div className="timer-phase">
            {timer.phase === "work" ? "专注" : "休息"} · {timer.kind === "pomodoro" ? "番茄" : "正计时"}
          </div>
        </div>
        <div className="stack-tight" style={{ alignItems: "flex-end" }}>
          {timer.running ? (
            <button type="button" className="btn btn-sm" onClick={() => actions.pauseTimer()}>
              <Icon name="pause" size={12} /> 暂停
            </button>
          ) : (
            <button
              type="button"
              className="btn btn-sm btn-primary"
              onClick={() =>
                idle
                  ? actions.startTimer(timer.kind, timer.presetMin)
                  : actions.resumeTimer()
              }
            >
              <Icon name="play" size={12} /> {idle ? "开始" : "继续"}
            </button>
          )}
          <button type="button" className="btn btn-sm btn-quiet" onClick={() => actions.stopTimer()} disabled={elapsed < 1}>
            <Icon name="stop" size={12} /> 结束
          </button>
        </div>
      </div>

      <div className="row-between" style={{ marginTop: 10 }}>
        <div className="seg">
          <button
            type="button"
            aria-pressed={timer.kind === "pomodoro"}
            onClick={() => actions.setTimerPreset(timer.presetMin)}
          >
            番茄
          </button>
          <button
            type="button"
            aria-pressed={timer.kind === "stopwatch"}
            onClick={() => actions.setTimerKind("stopwatch")}
          >
            正计时
          </button>
        </div>
        <div className="seg">
          {[25, 45, 50].map((m) => (
            <button
              key={m}
              type="button"
              aria-pressed={timer.presetMin === m}
              onClick={() => {
                if (timer.running || elapsed > 0) return;
                actions.setTimerPreset(m);
              }}
            >
              {m}
            </button>
          ))}
        </div>
      </div>

      {records.length > 0 ? (
        <div style={{ marginTop: 8 }}>
          <div className="divider" />
          <div className="stack-tight">
            {records.slice(0, 2).map((r) => (
              <div className="row-between mini muted" key={r.id}>
                <span>
                  {r.kind === "pomodoro" ? "番茄" : "正计时"} · {new Date(r.endedAt).getMonth() + 1}/
                  {new Date(r.endedAt).getDate()}
                </span>
                <span className="num">{fmtClock(r.actualSec)}</span>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </ModuleShell>
  );
}
