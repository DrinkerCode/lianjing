import { useEffect, useMemo, useRef, useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, getState, useStore } from "../core/store";
import { moduleDef } from "./registry";
import { fmtMinute } from "../core/format";

export function NoteModule() {
  const notes = useStore((s) => s.notes);
  const activeId = useStore((s) => s.ui.activeNote);
  const active = useMemo(
    () => notes.find((n) => n.id === activeId) ?? notes[0],
    [notes, activeId]
  );
  const [draft, setDraft] = useState(active?.body ?? "");
  const draftRef = useRef(draft);
  const savedRef = useRef(active?.body ?? "");
  draftRef.current = draft;

  useEffect(() => {
    setDraft(active?.body ?? "");
    savedRef.current = active?.body ?? "";
  }, [active?.id, active?.body]);

  // FR-NOTE-03：失焦保存 + 编辑期间每 5 秒兜底写入
  useEffect(() => {
    const id = window.setInterval(() => {
      const a = getState().notes.find((n) => n.id === getState().ui.activeNote);
      if (!a) return;
      if (draftRef.current !== savedRef.current) {
        actions.saveNote(a.id, draftRef.current);
        savedRef.current = draftRef.current;
      }
    }, 5000);
    return () => window.clearInterval(id);
  }, []);

  if (!active) {
    return (
      <ModuleShell def={moduleDef("note")} badge="空">
        <div className="empty">没有便签页。</div>
      </ModuleShell>
    );
  }

  return (
    <ModuleShell def={moduleDef("note")} badge={`${notes.length} 页`}>
      <div className="chips">
        {notes.map((n) => (
          <button
            key={n.id}
            type="button"
            className="chip"
            aria-pressed={n.id === active.id}
            onClick={() => actions.setUi({ activeNote: n.id })}
            title={n.title}
          >
            {n.title.slice(0, 6)}
          </button>
        ))}
        <button type="button" className="chip" onClick={() => actions.addNote()} aria-label="新建便签">
          +
        </button>
      </div>

      <div className="row-between" style={{ margin: "6px 0" }}>
        <span className="mini muted">
          {fmtMinute(active.updatedAt)} 保存 · {active.body.length} 字
        </span>
        <div className="row" style={{ gap: 2 }}>
          <button
            type="button"
            className="btn btn-sm btn-quiet"
            aria-pressed={active.font === "serif"}
            onClick={() => actions.setNoteFont(active.id, "serif")}
          >
            宋
          </button>
          <button
            type="button"
            className="btn btn-sm btn-quiet"
            aria-pressed={active.font === "mono"}
            onClick={() => actions.setNoteFont(active.id, "mono")}
          >
            等
          </button>
          <button
            type="button"
            className="btn btn-sm btn-quiet"
            aria-label="删除此页"
            onClick={() => {
              if (window.confirm(`删除「${active.title}」？删除后进入回收站。`)) {
                actions.removeNote(active.id);
              }
            }}
          >
            <Icon name="trash" size={12} />
          </button>
        </div>
      </div>

      <textarea
        className={`textarea note-body ${active.font === "mono" ? "is-mono" : ""}`}
        value={draft}
        maxLength={6000}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={() => {
          actions.saveNote(active.id, draft);
          savedRef.current = draft;
        }}
        aria-label="便签内容"
      />
      {draft.length > 5600 ? (
        <div className="hint" style={{ color: "var(--zhu)" }}>
          已接近单页上限 6000 字，超出部分不会被保存。
        </div>
      ) : null}
    </ModuleShell>
  );
}
