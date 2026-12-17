/** 前端与原生层之间的唯一通道。
 *  桌面态走 Tauri invoke；浏览器预览态返回明确的「不可用」或演示数据，
 *  不允许用假成功掩盖缺失能力。
 */

export const isDesktop: boolean =
  typeof window !== "undefined" &&
  Boolean(
    (window as unknown as { __TAURI_INTERNALS__?: unknown }).__TAURI_INTERNALS__ ||
      (window as unknown as { __TAURI__?: unknown }).__TAURI__
  );

export async function invokeCmd<T>(cmd: string, args: Record<string, unknown> = {}): Promise<T> {
  if (!isDesktop) throw new Error("NOT_DESKTOP");
  const core = await import("@tauri-apps/api/core");
  return core.invoke<T>(cmd, args);
}

/** 桌面能力是否可用；不可用时由模块展示降级态。 */
export function requireDesktop(): void {
  if (!isDesktop) throw new Error("NOT_DESKTOP");
}
