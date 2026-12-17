import type { ReactNode } from "react";
import { Icon } from "./Icon";
import { OctoSticker } from "./OctoSticker";
import { actions, useStore } from "../core/store";
import type { ModuleContract } from "../core/types";

interface Props {
  def: ModuleContract;
  badge?: string;
  tone?: "live" | "warn" | "accent";
  children: ReactNode;
}

export function ModuleShell({ def, badge, tone, children }: Props) {
  const open = useStore((s) => s.ui.openModules[def.id] ?? def.defaultOpen);
  return (
    <section className="mod" data-domain={def.domain} data-open={open}>
      <button
        type="button"
        className="mod-head"
        aria-expanded={open}
        onClick={() => actions.toggleModule(def.id)}
      >
        <span className="mod-icon">
          <Icon name={def.id as never} size={16} />
          <OctoSticker size={16} className="stk stk-mod" />
        </span>
        <span className="mod-title">{def.title}</span>
        {badge ? (
          <span className="mod-badge" data-tone={tone}>
            {badge}
          </span>
        ) : null}
        <span className="mod-chev">
          <Icon name="chevron" size={12} />
        </span>
      </button>
      {open ? <div className="mod-body">{children}</div> : null}
    </section>
  );
}
