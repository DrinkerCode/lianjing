/** 蓝色小章鱼：气泡本体 + 面板徽标共用一套矢量图。
 *  96×96 视图坐标，外面只靠 CSS 缩放，任何尺寸都不糊。
 *  造型按卡通贴纸路子：深蓝厚描边 + 扁平两段色 + 压低的圆眼 + 八条带吸盘的内卷触手，
 *  缩到 96px 也一眼认得出是章鱼。动效都交给 CSS：浮沉、触手摆、眨眼、吐泡泡。 */
interface Props {
  /** 0–1，计时/显存/完成率，用于徽章里的细进度条 */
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

/* 半边触手（左），右侧整组镜像：向外张开、末端向内卷成小钩，末端再点两颗吸盘 */
const ARMS: string[] = [
  "M30 52 C16 55 5 63 7 71 C8.4 77 16 76 12.5 67.5",
  "M38 55 C26 59 16.5 66 19 74 C20.5 80 28 79 24 71",
  "M45.5 57 C36 61 29 68 32 76 C33.5 81.5 41 80 37 72",
  "M51 58 C48 65 46 71 49 77 C51 81.5 56.5 80 53 73",
];

const SUCKERS: [number, number][] = [
  [12, 70.5],
  [21, 73],
  [31, 75],
  [48, 76],
];

export function Octopus({ value = 0, text, label, live = false, plain = false }: Props) {
  const v = Math.max(0, Math.min(1, value));
  const pillText = text ? `${text}${label ? ` ${label}` : ""}` : "";
  const pillW = Math.min(64, Math.max(33, pillText.length * 6.2 + 13));

  return (
    <svg className="octo" viewBox="0 0 96 96" width="100%" height="100%" aria-hidden="true">
      <defs>
        <linearGradient id="octoBody" x1="0" y1="0" x2="0.35" y2="1">
          <stop offset="0%" stopColor="#8ec9fb" />
          <stop offset="55%" stopColor="#5095ec" />
          <stop offset="100%" stopColor="#3a7ce0" />
        </linearGradient>
      </defs>

      <g className="octo-float">
        {/* 触手：先用深色描边铺一层，再叠亮蓝，等于给触手描了边 */}
        <g className="octo-arms">
          {ARMS.map((d, i) => (
            <g key={i} className="octo-arm-pair">
              <path className="octo-arm-line" d={d} />
              <path className={`octo-arm a${i}`} d={d} />
            </g>
          ))}
          <g transform="translate(96 0) scale(-1 1)">
            {ARMS.map((d, i) => (
              <g key={`m${i}`} className="octo-arm-pair">
                <path className="octo-arm-line" d={d} />
                <path className={`octo-arm a${i}`} d={d} />
              </g>
            ))}
          </g>
          {SUCKERS.map(([cx, cy], i) => (
            <circle key={`s${i}`} className="octo-sucker" cx={cx} cy={cy} r="1.25" />
          ))}
          {SUCKERS.map(([cx, cy], i) => (
            <circle key={`ms${i}`} className="octo-sucker" cx={96 - cx} cy={cy} r="1.25" />
          ))}
        </g>

        <path
          className="octo-body"
          d="M48 5 C30 5 16.5 15.5 15.5 32.5 C14.6 46 23 55.5 34.5 56 L61.5 56 C73 55.5 81.4 46 80.5 32.5 C79.5 15.5 66 5 48 5 Z"
        />
        <ellipse className="octo-gloss" cx="36" cy="16" rx="11" ry="4.4" transform="rotate(-20 36 16)" />

        <g className="octo-face">
          <g className="octo-eyes">
            <ellipse cx="37" cy="36.5" rx="6.6" ry="7.2" />
            <ellipse cx="59" cy="36.5" rx="6.6" ry="7.2" />
            <circle className="octo-pupil" cx="37.6" cy="37.6" r="3.4" />
            <circle className="octo-pupil" cx="59.6" cy="37.6" r="3.4" />
            <circle className="octo-spark" cx="35.6" cy="34.4" r="1.6" />
            <circle className="octo-spark" cx="57.6" cy="34.4" r="1.6" />
            <circle className="octo-spark2" cx="40.4" cy="41" r="1" />
            <circle className="octo-spark2" cx="62.4" cy="41" r="1" />
          </g>
          <ellipse className="octo-blush" cx="25.5" cy="47" rx="4.4" ry="2.5" />
          <ellipse className="octo-blush" cx="70.5" cy="47" rx="4.4" ry="2.5" />
        </g>

        <path className="octo-mouth" d="M44 48 Q48 52 52 48" />

        {live ? (
          <g className="octo-live">
            <circle cx="78" cy="14" r="4.5" />
            <circle className="octo-live-dot" cx="78" cy="14" r="2.2" />
          </g>
        ) : null}

        {text ? (
          <g className="octo-pill">
            <rect x={48 - pillW / 2} y="77" width={pillW} height="15" rx="7.5" />
            <text className="octo-pill-text" x="48" y="87.5" textAnchor="middle">
              {pillText}
            </text>
            {v > 0.02 ? (
              <rect
                className="octo-pill-fill"
                x={48 - pillW / 2 + 1.4}
                y="86.6"
                width={(pillW - 2.8) * v}
                height="2"
                rx="1"
              />
            ) : null}
          </g>
        ) : null}
      </g>

      <g className="octo-drops">
        <circle className="d0" cx="10" cy="26" r="2.2" />
        <circle className="d1" cx="86" cy="30" r="1.8" />
        <circle className="d2" cx="70" cy="6" r="1.5" />
        <circle className="d3" cx="26" cy="4" r="1.7" />
      </g>
    </svg>
  );
}
