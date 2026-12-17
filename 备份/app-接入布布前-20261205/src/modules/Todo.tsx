import { useMemo, useState } from "react";
import { ModuleShell } from "../components/ModuleShell";
import { Icon } from "../components/Icon";
import { actions, getState, openTodos, todayStats, useStore } from "../core/store";
import { moduleDef } from "./registry";
import type { Priority } from "../core/types";

const PRIO_LABEL: Record<Priority, string> = { high: "高", mid: "中", low: "低" };
const NEXT: Record<Priority, Priority> = { high: "mid", mid: "low", low: "high" };

export function TodoModule() {
  const todos = useStore((s) => s.todos);
  const stats = useStore(todayStats);
  const list = useMemo(() => openTodos(getState()), [todos]);
  const [editing, setEditing] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [dragId, setDragId] = useState<string | null>(null);

  const badge = stats.total ? `${stats.done}/${stats.total}` : "空";
  const tone = stats.total && stats.done === stats.total ? "live" : undefined;

  return (
    <ModuleShell def={moduleDef("todo")} badge={badge} tone={tone}>
      {list.length === 0 ? (
        <div className="empty">还没有条目。在顶部输入框回车即记一条。</div>
      ) : (
        <div className="stack-tight">
          {list.map((t) => (
            <div
              key={t.id}
              className="todo-row"
              data-done={t.done}
              draggable
              onDragStart={() => setDragId(t.id)}
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => {
                if (dragId) actions.reorderTodos(dragId, t.id);
                setDragId(null);
              }}
            >
              <button
                type="button"
                className="check"
                data-done={t.done}
                aria-label={t.done ? "标记为未完成" : "标记为完成"}
                aria-pressed={t.done}
                onClick={() => actions.toggleTodo(t.id)}
              >
                <Icon name="check" size={11} stroke={2} />
              </button>
              <button
                type="button"
                className="prio-bar"
                data-p={t.priority}
                title={`优先级：${PRIO_LABEL[t.priority]}（点击切换）`}
                aria-label={`优先级 ${PRIO_LABEL[t.priority]}，点击切换`}
                onClick={() => actions.setTodoPriority(t.id, NEXT[t.priority])}
              />
              {editing === t.id ? (
                <input
                  className="input grow"
                  style={{ height: 26 }}
                  autoFocus
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  onBlur={() => {
                    actions.editTodo(t.id, draft);
                    setEditing(null);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      actions.editTodo(t.id, draft);
                      setEditing(null);
                    }
                    if (e.key === "Escape") setEditing(null);
                  }}
                />
              ) : (
                <span
                  className="todo-text"
                  onDoubleClick={() => {
                    setEditing(t.id);
                    setDraft(t.text);
                  }}
                  title={t.text}
                >
                  {t.text}
                </span>
              )}
              <span className="todo-time">
                {new Date(t.createdAt).getHours().toString().padStart(2, "0")}:
                {new Date(t.createdAt).getMinutes().toString().padStart(2, "0")}
              </span>
              <button
                type="button"
                className="row-del"
                aria-label="删除条目"
                onClick={() => actions.removeTodo(t.id)}
              >
                <Icon name="trash" size={12} />
              </button>
            </div>
          ))}
        </div>
      )}
      <div className="row-between" style={{ marginTop: 8 }}>
        <button type="button" className="btn btn-sm btn-quiet" onClick={() => actions.archiveDone()}>
          归档已完成
        </button>
        <span className="mini muted">
          完成率 {Math.round(stats.rate * 100)}% · 拖拽可排序
        </span>
      </div>
    </ModuleShell>
  );
}
