import io

p = r"E:\01_项目\xmu\帘镜\app\src\shell\Panel.tsx"
s = io.open(p, encoding="utf-8").read()
if "OctoSticker" not in s:
    s = s.replace(
        'import { OctopusPet } from "../components/OctopusPet";',
        'import { OctopusPet } from "../components/OctopusPet";\nimport { OctoSticker } from "../components/OctoSticker";',
    )
for name in ("pin", "settings", "close"):
    old = f'            <Icon name="{name}" size={{14}} />\n'
    new = old + '            <OctoSticker size={11} className="stk stk-btn" />\n'
    assert old in s, name
    s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print(s.count("OctoSticker"))
