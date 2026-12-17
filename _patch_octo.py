import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

old_body = ".octo-body { fill: var(--octo-600); }\n.octo-gloss { fill: rgba(255, 255, 255, 0.13); }"
new_body = (
    ".octo-body {\n"
    "  fill: url(#octoBody);\n"
    "  stroke: rgba(255, 255, 255, 0.72);\n"
    "  stroke-width: 1.4;\n"
    "}\n"
    ".octo-gloss { fill: rgba(255, 255, 255, 0.14); }"
)
assert old_body in s
s = s.replace(old_body, new_body, 1)

old_value = """.octo-value {
  font-family: var(--font-mono);
  font-size: 18px;
  font-weight: 700;
  fill: #ffffff;
  letter-spacing: 0.02em;
}"""
new_value = """.octo-value {
  font-family: var(--font-mono);
  font-size: 17.5px;
  font-weight: 800;
  fill: #ffffff;
  letter-spacing: 0.01em;
  font-variant-numeric: tabular-nums;
  paint-order: stroke;
  stroke: rgba(17, 54, 95, 0.62);
  stroke-width: 1.7px;
  stroke-linejoin: round;
}"""
assert old_value in s
s = s.replace(old_value, new_value, 1)

old_label = """.octo-label {
  font-family: var(--font-sans);
  font-size: 8.2px;
  fill: rgba(255, 255, 255, 0.9);
  letter-spacing: 0.08em;
}"""
new_label = """.octo-label {
  font-family: var(--font-sans);
  font-size: 8.4px;
  fill: #ffffff;
  letter-spacing: 0.1em;
  paint-order: stroke;
  stroke: rgba(17, 54, 95, 0.5);
  stroke-width: 1.2px;
}"""
assert old_label in s
s = s.replace(old_label, new_label, 1)

old_bub = """.bubble > .octo {
  filter: drop-shadow(0 6px 10px rgba(18, 62, 112, 0.26));
}"""
new_bub = """.bubble > .octo {
  filter: drop-shadow(0 5px 9px rgba(18, 62, 112, 0.3)) drop-shadow(0 0 1px rgba(255, 255, 255, 0.9));
}"""
assert old_bub in s
s = s.replace(old_bub, new_bub, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched", len(s))
