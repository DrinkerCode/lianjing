/**
 * 小章鱼贴纸：用于给每一个图标配上品牌角色（趴在图标右下角）。
 * 纯矢量，24 视框，可任意缩放；形状与气泡态的大章鱼同源（大头、圆眼、腮红、三条触手）。
 */
interface Props {
  size?: number;
  className?: string;
  tone?: "blue" | "sky";
}

const TONES = {
  blue: { body: "#3b86e8", arm: "#3b86e8", shade: "#2f6fd0", blush: "#f79fb0" },
  sky: { body: "#6fb2f6", arm: "#6fb2f6", shade: "#4a90ec", blush: "#f9b6c4" },
};

export function OctoSticker({ size = 14, className, tone = "blue" }: Props) {
  const c = TONES[tone];
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      focusable="false"
    >
      {/* 三条触手 */}
      <path
        d="M8.3 14.1c-1.7 1.2-2.7 2.6-2.1 3.9.6 1.3 2.2 1.1 1.4-.5"
        stroke={c.arm}
        strokeWidth="2.1"
        strokeLinecap="round"
      />
      <path
        d="M12 14.6c-.8 1.4-1 3 0 4 .8.9 2.1.3 1.3-1"
        stroke={c.arm}
        strokeWidth="2.1"
        strokeLinecap="round"
      />
      <path
        d="M15.7 14.1c1.7 1.2 2.7 2.6 2.1 3.9-.6 1.3-2.2 1.1-1.4-.5"
        stroke={c.arm}
        strokeWidth="2.1"
        strokeLinecap="round"
      />
      {/* 头 */}
      <path
        d="M12 2.3c-4.8 0-8.1 2.9-8.1 6.9 0 3 2.1 4.9 5 4.9h6.2c2.9 0 5-1.9 5-4.9 0-4-3.3-6.9-8.1-6.9z"
        fill={c.body}
      />
      {/* 高光 + 腮红 */}
      <ellipse cx="9.1" cy="5.6" rx="2.4" ry="1.5" fill="#ffffff" opacity="0.42" />
      <circle cx="7.9" cy="10.7" r="1.15" fill={c.blush} opacity="0.75" />
      <circle cx="16.1" cy="10.7" r="1.15" fill={c.blush} opacity="0.75" />
      {/* 眼睛 */}
      <circle cx="9.3" cy="8.2" r="1.95" fill="#ffffff" />
      <circle cx="14.7" cy="8.2" r="1.95" fill="#ffffff" />
      <circle cx="9.6" cy="8.5" r="1.05" fill="#0f3355" />
      <circle cx="15" cy="8.5" r="1.05" fill="#0f3355" />
      <circle cx="9.2" cy="7.9" r="0.42" fill="#ffffff" opacity="0.9" />
      <circle cx="14.6" cy="7.9" r="0.42" fill="#ffffff" opacity="0.9" />
      {/* 额顶的深色分界，压住扁平感 */}
      <path
        d="M12 2.3c-4.8 0-8.1 2.9-8.1 6.9 0 3 2.1 4.9 5 4.9h6.2c2.9 0 5-1.9 5-4.9 0-4-3.3-6.9-8.1-6.9z"
        stroke={c.shade}
        strokeWidth="0.9"
        opacity="0.5"
      />
    </svg>
  );
}
