import io, re

# 1) 贴纸位置：贴到图标的右下角，不再悬空
css_path = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(css_path, encoding="utf-8").read()
old = ".stk-btn {\n  right: 0;\n  bottom: -2px;\n  opacity: 0.86;\n}"
new = """.stk-btn {
  right: 1px;
  bottom: 2px;
  opacity: 0.9;
  filter: drop-shadow(0 0 1.5px #ffffff) drop-shadow(0 1px 1.2px rgba(16, 52, 88, 0.16));
}"""
assert old in s, "stk-btn block not found"
s = s.replace(old, new)
io.open(css_path, "w", encoding="utf-8", newline="\n").write(s)

# 2) 设置面板与提示条的小图标也挂上八爪鱼
for path, icon_lines in (
    (r"E:\01_项目\xmu\帘镜\app\src\shell\Settings.tsx", ['<Icon name="close" size={14} />']),
    (r"E:\01_项目\xmu\帘镜\app\src\shell\Notice.tsx", ['<Icon name="close" size={11} />']),
):
    src = io.open(path, encoding="utf-8").read()
    if "OctoSticker" in src:
        print("skip", path)
        continue
    # import
    src = src.replace(
        'import { Icon } from "../components/Icon";',
        'import { Icon } from "../components/Icon";\nimport { OctoSticker } from "../components/OctoSticker";',
        1,
    )
    for line in icon_lines:
        idx = src.find(line)
        assert idx > 0, (path, line)
        indent = " " * (len(src[:idx].split("\n")[-1]) )
        src = src[: idx + len(line)] + "\n" + indent + '<OctoSticker size={10} className="stk stk-btn" />' + src[idx + len(line):]
    io.open(path, "w", encoding="utf-8", newline="\n").write(src)
    print("patched", path)
