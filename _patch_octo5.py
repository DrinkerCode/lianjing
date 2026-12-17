import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

old = """.octo-arm-line {
  fill: none;
  stroke: #1b4b9c;
  stroke-width: 10.4;
  stroke-linecap: round;
}
.octo-arm {
  fill: none;
  stroke: #4d92ee;
  stroke-width: 7.4;"""
new = """.octo-arm-line {
  fill: none;
  stroke: #1b4b9c;
  stroke-width: 8.9;
  stroke-linecap: round;
}
.octo-arm {
  fill: none;
  stroke: #4d92ee;
  stroke-width: 6.3;"""
assert old in s
s = s.replace(old, new, 1)

old_pill_geo = """.octo-pill rect {
  fill: rgba(255, 255, 255, 0.97);"""
new_pill_geo = """.octo-pill rect {
  fill: rgba(255, 255, 255, 0.97);
  filter: drop-shadow(0 2px 3px rgba(16, 48, 92, 0.16));"""
assert old_pill_geo in s
s = s.replace(old_pill_geo, new_pill_geo, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok", len(s))
