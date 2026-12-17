import { useEffect } from "react";
import { DesktopStage } from "./shell/DesktopStage";
import { Panel } from "./shell/Panel";
import { Bubble } from "./shell/Bubble";
import { NoticeStack } from "./shell/Notice";
import { actions, flushPersist, useStore } from "./core/store";
import { startPetBridge } from "./core/petBridge";

type WinKind = "stage" | "panel" | "bubble" | "notice";

function currentWindow(): WinKind {
  const q = new URLSearchParams(window.location.search);
  const w = q.get("win");
  if (w === "panel" || w === "bubble" || w === "notice") return w;
  return "stage";
}

export function App() {
  const theme = useStore((s) => s.settings.theme);
  const win = currentWindow();

  useEffect(() => {
    const mq = window.matchMedia?.("(prefers-color-scheme: dark)");
    const apply = () => {
      const ink = theme === "ink" || (theme === "auto" && Boolean(mq?.matches));
      document.documentElement.dataset.theme = ink ? "ink" : "paper";
    };
    apply();
    mq?.addEventListener("change", apply);
    return () => mq?.removeEventListener("change", apply);
  }, [theme]);

  useEffect(() => {
    const onUnload = () => flushPersist();
    window.addEventListener("beforeunload", onUnload);
    return () => window.removeEventListener("beforeunload", onUnload);
  }, []);

  // 主工作台把状态推给布布；其它窗口只管自己那块，不重复推。
  useEffect(() => {
    if (win !== "stage") return;
    return startPetBridge();
  }, [win]);

  useEffect(() => {
    if (win !== "stage") return;
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey && e.shiftKey && e.code === "Space") {
        e.preventDefault();
        actions.toggleOpen();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [win]);

  if (win === "panel") {
    return (
      <div style={{ padding: 8, height: "100%" }}>
        <Panel />
      </div>
    );
  }

  if (win === "bubble") {
    return (
      <div className="win-bubble">
        <Bubble />
      </div>
    );
  }

  if (win === "notice") {
    return (
      <div className="win-notice">
        <NoticeStack floating />
      </div>
    );
  }

  return <DesktopStage />;
}
