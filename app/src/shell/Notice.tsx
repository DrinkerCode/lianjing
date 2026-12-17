import { useEffect } from "react";
import { actions, useStore } from "../core/store";
import { Icon } from "../components/Icon";
import { OctoSticker } from "../components/OctoSticker";

export function NoticeStack({ floating = false }: { floating?: boolean }) {
  const notices = useStore((s) => s.notices);

  useEffect(() => {
    if (notices.length === 0) return;
    const timers = notices.map((n) =>
      window.setTimeout(() => actions.dismissNotice(n.id), 5000)
    );
    return () => timers.forEach((t) => window.clearTimeout(t));
  }, [notices.map((n) => n.id).join("|")]);

  if (notices.length === 0) return null;

  return (
    <div className="notice-stack" style={floating ? { position: "static", width: "100%" } : undefined}>
      {notices.map((n) => (
        <div className="notice" data-kind={n.kind} key={n.id} role="status">
          <div className="grow">
            <div className="notice-title">{n.title}</div>
            <div className="notice-text">{n.text}</div>
          </div>
          <button type="button" className="row-del" style={{ opacity: 1 }} aria-label="关闭通知" onClick={() => actions.dismissNotice(n.id)}>
            <Icon name="close" size={11} />
            <OctoSticker size={10} className="stk stk-btn" />
          </button>
        </div>
      ))}
    </div>
  );
}
