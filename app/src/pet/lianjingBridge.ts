import { listen } from '@tauri-apps/api/event';
import type { Character } from './bearScene';
import type { IdleKind } from './idleActions';
import { tauri } from './desktopApi';

/* 帘镜 × 一二布布 · 状态桥（宠侧）
 *
 * 工作台把「现在该表现什么」推成一份 mood，这里把它翻译成布布已有的待机演出：
 *   work      专注中      → 唤醒回工位（番茄钟在跑，人在敲键）
 *   rest      休息        → 端起热茶
 *   celebrate 清空待办    → 吸一杯珍珠奶茶
 *   sleep     深夜/久坐   → 趴桌打瞌睡
 *   alert     算力告警    → 不打断动作，只把头顶徽标点亮
 *
 * 动画本身一个都没改，全部复用 idleActions 里现成的帧。
 */

export interface LianjingPetControl {
  idle(kind: IdleKind): void;
  wake(): void;
  character(): Character;
}

declare global {
  interface Window {
    __lianjingPet?: LianjingPetControl;
  }
}

export type PetMood = 'idle' | 'work' | 'rest' | 'celebrate' | 'sleep' | 'alert';

export interface PetStatePayload {
  mood: PetMood;
  badge?: string | null;
  kind?: 'info' | 'ok' | 'alert' | 'timer';
  /** 同一条状态重复推送时靠它去重，避免动画被反复重启 */
  seq?: number;
}

const badge = document.querySelector<HTMLDivElement>('#pet-badge');

function renderBadge(text: string | null | undefined, kind: string | undefined): void {
  if (!badge) return;
  if (!text) {
    badge.hidden = true;
    badge.textContent = '';
    return;
  }
  if (badge.textContent !== text) badge.textContent = text;
  badge.dataset.kind = kind ?? 'info';
  badge.hidden = false;
}

function applyMood(mood: PetMood): void {
  const control = window.__lianjingPet;
  if (!control) return;
  switch (mood) {
    case 'work':
      control.wake();
      break;
    case 'rest':
      control.idle('tea');
      break;
    case 'celebrate':
      control.idle('boba');
      break;
    case 'sleep':
      control.idle('sleep');
      break;
    case 'alert':
    case 'idle':
    default:
      break;
  }
}

let lastSeq = -1;
let lastMood: PetMood | null = null;

export function startLianjingBridge(): void {
  if (!tauri) return;
  const petWindow = tauri.window.getCurrentWindow();
  void petWindow.listen<PetStatePayload>('pet-state', ({ payload }) => {
    if (!payload) return;
    renderBadge(payload.badge, payload.kind);
    const repeated = typeof payload.seq === 'number' && payload.seq === lastSeq;
    if (repeated) return;
    if (typeof payload.seq === 'number') lastSeq = payload.seq;
    // mood 没变就只更新徽标，别把正在播的演出打断
    if (payload.mood === lastMood) return;
    lastMood = payload.mood;
    applyMood(payload.mood);
  });
}
