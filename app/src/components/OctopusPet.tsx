/** 桌面小章鱼：气泡本体用位图（手绘细节比矢量耐看），动效全部走 CSS。
 *  位图来自 768px 高清稿，白色底已按“连通背景”泛洪抠掉，96px 显示时是 2x 采样。 */
import petUrl from "../assets/octopus-pet-192.png";

interface Props {
  /** 0–1，计时/显存/完成率，用于徽章底部的细进度条 */
  value?: number;
  /** 主数字，如 25 */
  text?: string;
  /** 数字后面小字，如 分 */
  label?: string;
  /** 计时进行中：右上角一颗会呼吸的水泡 */
  live?: boolean;
  /** 只当徽标用：不显示数字和标签 */
  plain?: boolean;
}

export function OctopusPet({ value = 0, text, label, live = false, plain = false }: Props) {
  const v = Math.max(0, Math.min(1, value));
  const pillText = text ? `${text}${label ? ` ${label}` : ""}` : "";

  return (
    <div className={`pet${plain ? " is-plain" : ""}`}>
      <i className="pet-bub pb1" />
      <i className="pet-bub pb2" />
      <i className="pet-bub pb3" />
      <img className="pet-img" src={petUrl} alt="" draggable={false} />
      {live ? <i className="pet-live" /> : null}
      {!plain && text ? (
        <span className="pet-pill">
          <span className="pet-pill-text">{pillText}</span>
          <span className="pet-pill-bar">
            <i style={{ width: `${Math.round(v * 100)}%` }} />
          </span>
        </span>
      ) : null}
    </div>
  );
}
