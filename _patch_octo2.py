import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

old = """.octo-arm {
  fill: none;
  stroke-width: 6;
  stroke-linecap: round;
  transform-box: view-box;
  transform-origin: 48px 56px;
}"""
new = """.octo-arm {
  fill: none;
  stroke: var(--octo-500);
  stroke-width: 6.6;
  stroke-linecap: round;
  transform-box: view-box;
  transform-origin: 48px 56px;
}
.octo-arms .a0 { stroke: var(--octo-600); }
.octo-arms .a3 { stroke: var(--octo-400); }
.octo-sucker { fill: rgba(255, 255, 255, 0.72); }"""
assert old in s, "arm block"
s = s.replace(old, new, 1)

# armSway 里已经按 .a0/.a1/.a2 排过动画，这里补上 a3
old_anim = """.octo-arms .a2 { animation: armSway 3.4s var(--ease) infinite 0.36s; }"""
new_anim = """.octo-arms .a2 { animation: armSway 3.4s var(--ease) infinite 0.36s; }
.octo-arms .a3 { animation: armSway 3.4s var(--ease) infinite 0.54s; }"""
assert old_anim in s
s = s.replace(old_anim, new_anim, 1)

anchor = """.octo-live circle { fill: rgba(255, 255, 255, 0.55); }"""
pill = """.octo-pill rect {
  fill: rgba(255, 255, 255, 0.95);
  stroke: rgba(46, 119, 229, 0.26);
  stroke-width: 1;
}
.octo-pill-text {
  font-family: var(--font-sans);
  font-size: 9.6px;
  font-weight: 700;
  fill: #2059b8;
  letter-spacing: 0.01em;
}
.octo-pill-fill { fill: var(--octo-400); opacity: 0.85; }

.octo-live circle { fill: rgba(255, 255, 255, 0.55); }"""
assert anchor in s
s = s.replace(anchor, pill, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok", len(s))
