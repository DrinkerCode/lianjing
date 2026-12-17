import type { Character } from './bearScene';
import { invoke } from '@tauri-apps/api/core';
import { getCurrentWindow } from '@tauri-apps/api/window';

/* 帘镜接入说明
 * 原版 YIERBUBU 用 withGlobalTauri 暴露的 window.__TAURI__。
 * 帘镜主进程没有开 withGlobalTauri，这里改成直接引 @tauri-apps/api，
 * 接口形状保持不变，main.ts / petMenu.ts / settings.ts 无需改动。
 * 浏览器里直接预览 pet.html 时 __TAURI_INTERNALS__ 不存在，tauri 为 undefined，
 * 前端会自动降级成网页演示模式。
 */

interface PetWindow {
  startDragging(): Promise<void>;
  listen<T>(event: string, callback: (event: { payload: T }) => void): Promise<() => void>;
}

export interface PetPreferences {
  character: Character;
  scale: number;
  opacity: number;
  alwaysOnTop: boolean;
  keyProjection: boolean;
  devicesFacePet: boolean;
}

export type PreferenceChange =
  | {
      [Name in keyof PetPreferences]: { kind: Name; value: PetPreferences[Name] };
    }[keyof PetPreferences]
  | { kind: 'autostart'; value: boolean };

export interface PetSettings {
  preferences: PetPreferences;
  inputEnabled: boolean;
  autostart: boolean;
  macosInput?: MacosInputStatus;
}

export type MacosInputStatus = 'running' | 'paused' | 'needsPermission' | 'unavailable' | 'unsupported';

interface PetTauri {
  window: { getCurrentWindow(): PetWindow };
  core: { invoke<T>(command: string, args?: Record<string, unknown>): Promise<T> };
}

const desktopHost = typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window;

export const tauri: PetTauri | undefined = desktopHost
  ? {
      window: { getCurrentWindow: () => getCurrentWindow() as unknown as PetWindow },
      core: { invoke },
    }
  : undefined;
