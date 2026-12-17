interface Props {
  data: number[];
  max?: number;
  height?: number;
  /** 归一化上限；不传按数据最大值 1.15 倍 */
  tone?: "dai" | "zhu" | "shi";
}

export function Sparkline({ data, max, height = 34, tone = "dai" }: Props) {
  const w = 100;
  const h = height;
  const pad = 3;
  const top = max ?? Math.max(1, ...data) * 1.15;
  const pts = data.map((v, i) => {
    const x = data.length <= 1 ? 0 : (i / (data.length - 1)) * (w - pad * 2) + pad;
    const y = h - pad - (Math.max(0, Math.min(v, top)) / top) * (h - pad * 2);
    return [x, y] as const;
  });
  const line = pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const color = tone === "zhu" ? "var(--zhu)" : tone === "shi" ? "var(--shi)" : "var(--dai)";

  return (
    <svg className="spark" viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" aria-hidden="true">
      <line x1="0" y1={h - pad} x2={w} y2={h - pad} stroke="var(--line)" strokeWidth="0.6" />
      {pts.length > 1 ? (
        <polyline
          points={line}
          fill="none"
          stroke={color}
          strokeWidth="1.2"
          strokeLinejoin="round"
          vectorEffect="non-scaling-stroke"
        />
      ) : null}
      {pts.length > 0 ? (
        <circle cx={pts[pts.length - 1][0]} cy={pts[pts.length - 1][1]} r="1.6" fill={color} />
      ) : null}
    </svg>
  );
}
