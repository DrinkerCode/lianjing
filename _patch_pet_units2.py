import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

s = s.replace("  container-type: size;\n  --pet-size: 100%;", "  container-type: size;\n  --pet-size: 88%;", 1)
s = s.replace(""".pet-pill {
  position: absolute;
  left: 50%;
  bottom: 1px;""", """.pet-pill {
  position: absolute;
  left: 50%;
  bottom: 1cqw;""", 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("size ok")
