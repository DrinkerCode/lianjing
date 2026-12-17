import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

old = ".octo-blush { fill: var(--blush); opacity: 0.55; }"
new = ".octo-blush { fill: #ffa8c0; opacity: 0.72; }"
assert old in s
s = s.replace(old, new, 1)

old2 = """.octo-arm {
  fill: none;
  stroke: var(--octo-500);
  stroke-width: 6.6;"""
new2 = """.octo-arm {
  fill: none;
  stroke: var(--octo-500);
  stroke-width: 6.2;"""
assert old2 in s
s = s.replace(old2, new2, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok", len(s))
