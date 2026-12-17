import type { CSSProperties } from "react";

type IconName =
  | "todo" | "timer" | "note" | "clip" | "cmd" | "gpu" | "formula"
  | "runs" | "dataset" | "env"
  | "settings" | "pin" | "close" | "chevron" | "plus" | "trash"
  | "play" | "pause" | "stop" | "copy" | "refresh" | "sun" | "moon"
  | "check" | "external" | "up" | "down" | "search" | "download";

const P: Record<IconName, string[]> = {
  todo: ["M4 5.5h6.5v6.5H4z", "M11.5 6.5h9", "M11.5 11h7", "M4.5 9l1.6 1.6L8.5 7.2"],
  timer: ["M12 7v5l3 2", "M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17z", "M9.5 2.5h5"],
  note: ["M5.5 3.5h9l4 4v13h-13z", "M14.5 3.5v4h4", "M8 11h8", "M8 15h6"],
  clip: ["M8.5 5.5H18v12H8.5z", "M15 5.5V3.5H5v12h2"],
  cmd: ["M3.5 6.5l4 5.5-4 5.5", "M11 18h9"],
  gpu: ["M7.5 7.5h9v9h-9z", "M4 4h3M4 8h3M4 12h3M4 16h3M4 20h3M17 4h3M17 8h3M17 12h3M17 16h3M17 20h3", "M8 2v2M12 2v2M16 2v2M8 20v2M12 20v2M16 20v2"],
  formula: ["M5 5h7l-4 7 4 7H5", "M15 12h5", "M17.5 9.5v5"],
  runs: ["M3.5 5.5h17v13h-17z", "M3.5 9.5h17", "M9.5 9.5v9", "M14.5 9.5v9"],
  dataset: ["M3.5 7.5h6l2-2h9v13h-17z", "M3.5 9.5h17"],
  env: ["M12 3.5l8 4-8 4-8-4z", "M4 12l8 4 8-4", "M4 16l8 4 8-4"],
  settings: ["M4 7h16", "M4 12h16", "M4 17h16", "M9 5v4", "M15 10v4", "M8 15v4"],
  pin: ["M9 3.5h6l-1 5 3.5 4.5H6.5L10 8.5z", "M12 13v7.5"],
  close: ["M6 6l12 12", "M18 6L6 18"],
  chevron: ["M9 6l6 6-6 6"],
  plus: ["M12 5v14", "M5 12h14"],
  trash: ["M5 7h14", "M9 7V4.5h6V7", "M7 7l1 13h8l1-13"],
  play: ["M8 5.5l11 6.5-11 6.5z"],
  pause: ["M9 6v12", "M15 6v12"],
  stop: ["M6.5 6.5h11v11h-11z"],
  copy: ["M8.5 8.5h10v10h-10z", "M5.5 15.5v-10h10"],
  refresh: ["M20 12a8 8 0 1 1-2.4-5.7", "M20 4v4.5h-4.5"],
  sun: ["M12 5v2", "M12 17v2", "M5 12h2", "M17 12h2", "M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z", "M7 7l1.5 1.5", "M15.5 15.5L17 17", "M17 7l-1.5 1.5", "M8.5 15.5L7 17"],
  moon: ["M16.5 14.5a7 7 0 0 1-7-7 7 7 0 1 0 7 7z"],
  check: ["M5 12.5l4.5 4.5L19 7"],
  external: ["M14 4h6v6", "M20 4l-8 8", "M18 14v5h-12v-12h5"],
  up: ["M12 19V5", "M6 11l6-6 6 6"],
  down: ["M12 5v14", "M6 13l6 6 6-6"],
  search: ["M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13z", "M15.5 15.5L20 20"],
  download: ["M12 4v10", "M7 11l5 5 5-5", "M5 19h14"],
};

interface Props {
  name: IconName;
  size?: number;
  stroke?: number;
  style?: CSSProperties;
}

export function Icon({ name, size = 16, stroke = 1.5, style }: Props) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      style={style}
    >
      {P[name].map((d, i) => (
        <path
          key={i}
          d={d}
          stroke="currentColor"
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      ))}
    </svg>
  );
}

export type { IconName };
