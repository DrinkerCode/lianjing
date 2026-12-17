interface RingProps {
  /** 0–1 */
  value: number;
  size?: number;
  stroke?: number;
}

export function Ring({ value, size = 56, stroke = 3 }: RingProps) {
  const r = (size - stroke) / 2 - 1;
  const c = 2 * Math.PI * r;
  const v = Math.max(0, Math.min(1, value));
  const dash = c * v;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="var(--line)"
        strokeWidth={stroke}
      />
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="var(--dai)"
        strokeWidth={stroke}
        strokeDasharray={`${dash} ${c - dash}`}
        strokeDashoffset={c * 0.25}
        strokeLinecap="butt"
        style={{ transition: "stroke-dasharray 400ms var(--ease)" }}
      />
    </svg>
  );
}

/** 气泡专用：外环 + 内值，环宽不小于 3px（FR-STA-01） */
export function BubbleRing({ value, size }: { value: number; size: number }) {
  return <Ring value={value} size={size} stroke={4} />;
}
