import { invoke } from "@tauri-apps/api/core";
import { getState, subscribe, timerRemainSec, todayStats } from "./store";

/* 帘镜 × 一二布布 · 状态桥（工作台侧）
 *
 * 把工作台的实时状态压成一条 mood 推给布布，让它成为工作台的状态显示器：
 *   待办清空 → 吸奶茶庆祝    番茄休息 → 喝茶
 *   专注进行 → 回工位敲键    显卡吃紧 → 头顶亮红牌
 *   深夜久坐 → 趴桌打盹
 *
 * 只在 stage 窗口（主工作台）里挂一次，避免四个窗口重复推。
 */

type PetMood = "idle" | "work" | "rest" | "celebrate" | "sleep" | "alert";
type BadgeKind = "info" | "ok" | "alert" | "timer";

interface PetStatePayload {
  mood: PetMood;
  badge: string | null;
  kind: BadgeKind;
  seq: number;
}

function two(n: number): string {
  return n < 10 ? `0${n}` : String(n);
}

function mmss(sec: number): string {
  const s = Math.max(0, Math.round(sec));
  return `${two(Math.floor(s / 60))}:${two(s % 60)}`;
}

function isLateNight(now: Date): boolean {
  const h = now.getHours();
  return h >= 23 || h < 5;
}

export function startPetBridge(): () => void {
  let seq = 0;
  let lastKey = "";
  let prevDone = -1;
  let prevTotal = -1;
  let celebrateUntil = 0;

  const push = (payload: PetStatePayload) => {
    void invoke("pet_push_state", { state: payload }).catch(() => {
      /* 布布窗口没开时推送失败是正常情况，忽略 */
    });
  };

  const tick = () => {
    const s = getState();
    const now = Date.now();
    const stats = todayStats(s);
    const nowDate = new Date(now);

    // 刚刚把今天的待办全部勾完：给它六秒钟庆祝窗口
    if (prevTotal > 0 && stats.total > 0 && stats.done >= stats.total && prevDone < prevTotal) {
      celebrateUntil = now + 6000;
    }
    prevDone = stats.done;
    prevTotal = stats.total;

    const remain = timerRemainSec(s.timer, now);
    const gpuHot = s.gpu !== null && (s.gpu.temp >= 80 || s.gpu.memRatio >= 0.9);

    let mood: PetMood = "idle";
    let badge: string | null = null;
    let kind: BadgeKind = "info";

    if (s.timer.running && s.timer.phase === "rest") {
      mood = "rest";
      badge = `歇一会儿 ${mmss(remain)}`;
      kind = "timer";
    } else if (now < celebrateUntil) {
      mood = "celebrate";
      badge = "今日清空";
      kind = "ok";
    } else if (gpuHot && s.gpu) {
      mood = "alert";
      badge = `显卡 ${Math.round(s.gpu.temp)}°C`;
      kind = "alert";
    } else if (s.timer.running) {
      mood = "work";
      badge = `专注 ${mmss(remain)}`;
      kind = "timer";
    } else if (stats.total > 0) {
      badge = `今日 ${stats.done}/${stats.total}`;
    } else if (isLateNight(nowDate)) {
      mood = "sleep";
      badge = "夜深了";
    }

    const key = `${mood}|${badge ?? ""}|${kind}`;
    if (key === lastKey) return;
    lastKey = key;
    seq += 1;
    push({ mood, badge, kind, seq });
  };

  const unsubscribe = subscribe(tick);
  // 番茄钟的倒计时每秒都在走，单独来一条心跳，避免依赖其它状态变化
  const heartbeat = window.setInterval(tick, 1000);
  tick();

  return () => {
    unsubscribe();
    window.clearInterval(heartbeat);
  };
}
