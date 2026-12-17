import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

block = '''/* ───────────── 通用控件 ───────────── */
.btn {
  height: 28px;
  padding: 0 12px;
  border: 1px solid var(--line-strong);
  border-radius: var(--pill);
  background: var(--surface);
  color: var(--ink-2);
  font-size: 12px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
  transition: background var(--dur) var(--ease), border-color var(--dur) var(--ease),
    color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}
.btn:hover { background: var(--dai-wash); border-color: var(--octo-400); color: var(--ink); }
.btn:active { transform: scale(0.97); }
.btn:disabled { color: var(--ink-3); opacity: 0.5; cursor: not-allowed; }

.btn-primary {
  background: var(--octo-600);
  border-color: var(--octo-600);
  color: var(--on-accent);
  box-shadow: var(--shadow-blue);
}
.btn-primary:hover {
  background: var(--octo-700);
  border-color: var(--octo-700);
  color: var(--on-accent);
}

.btn-quiet { border-color: transparent; background: transparent; }
.btn-quiet:hover { border-color: var(--line); background: var(--surface-2); }

.btn-sm { height: 24px; padding: 0 10px; font-size: 11px; }

.input {
  width: 100%;
  height: 30px;
  padding: 0 10px;
  background: var(--surface-2);
  border: 1px solid var(--line);
  border-radius: var(--radius-1);
  outline: none;
  font-size: 12px;
  transition: border-color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}
.input:focus {
  border-color: var(--octo-400);
  background: var(--surface);
  box-shadow: 0 0 0 3px rgba(46, 119, 229, 0.1);
}

.textarea {
  width: 100%;
  min-height: 92px;
  resize: vertical;
  padding: 9px 10px;
  background: var(--surface-2);
  border: 1px solid var(--line);
  border-radius: var(--radius-1);
  outline: none;
  font-size: 13px;
  line-height: 20px;
}
.textarea:focus {
  border-color: var(--octo-400);
  background: var(--surface);
  box-shadow: 0 0 0 3px rgba(46, 119, 229, 0.1);
}

.row { display: flex; align-items: center; gap: 8px; }
.row-between { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.grow { flex: 1; min-width: 0; }
.stack { display: flex; flex-direction: column; gap: 8px; }
.stack-tight { display: flex; flex-direction: column; gap: 5px; }

.tag {
  display: inline-flex;
  align-items: center;
  height: 18px;
  padding: 0 8px;
  border-radius: var(--pill);
  font-size: 10px;
  letter-spacing: 0.02em;
  border: 1px solid var(--line);
  color: var(--ink-3);
  background: var(--surface-2);
  white-space: nowrap;
}
.tag[data-tone="dai"] { color: var(--dai); border-color: rgba(47, 111, 208, 0.28); background: var(--dai-wash); }
.tag[data-tone="zhu"] { color: var(--octo-600); border-color: rgba(46, 119, 229, 0.3); background: var(--zhu-wash); }
.tag[data-tone="shi"] { color: var(--shi); border-color: rgba(47, 178, 214, 0.3); background: var(--shi-wash); }
.tag[data-tone="huang"] { color: var(--huang); border-color: rgba(226, 138, 28, 0.3); background: var(--huang-wash); }

.seg {
  display: inline-flex;
  padding: 2px;
  gap: 2px;
  border: 1px solid var(--line);
  border-radius: var(--pill);
  background: var(--surface-2);
}
.seg button {
  height: 22px;
  padding: 0 10px;
  font-size: 11px;
  color: var(--ink-3);
  border-radius: var(--pill);
  transition: background var(--dur) var(--ease), color var(--dur) var(--ease);
}
.seg button:hover { color: var(--ink-2); }
.seg button[aria-pressed="true"] {
  background: var(--octo-600);
  color: var(--on-accent);
  box-shadow: 0 2px 8px rgba(46, 119, 229, 0.22);
}

.meter {
  height: 8px;
  border-radius: var(--pill);
  background: var(--surface-3);
  overflow: hidden;
}
.meter > i {
  display: block;
  height: 100%;
  border-radius: var(--pill);
  background: linear-gradient(90deg, var(--octo-500), var(--octo-300));
  transition: width 300ms var(--ease);
  position: relative;
  overflow: hidden;
}
.meter > i::after {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.5), transparent);
  animation: meterSheen 2.8s var(--ease) infinite;
}
@keyframes meterSheen {
  0% { transform: translateX(-110%); }
  55%, 100% { transform: translateX(110%); }
}
'''

anchor = '.meter > i[data-tone="warn"]'
assert anchor in s
s = s.replace(anchor, block + anchor, 1)
# 顺手把粘在一起的两条规则换行
s = s.replace(
    '}.meter > i[data-tone="ok"]',
    '}\n.meter > i[data-tone="ok"]',
    1,
)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("controls section restored, len =", len(s))
