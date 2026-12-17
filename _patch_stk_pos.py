import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()
old = ".stk-btn {\n  right: -3px;\n  bottom: -2px;\n  opacity: 0.82;\n}"
new = ".stk-btn {\n  right: 0;\n  bottom: -2px;\n  opacity: 0.86;\n}"
assert old in s
s = s.replace(old, new)
# 页眉最右侧的按钮贴纸不要再被面板圆角裁掉
s = s.replace(
    ".icon-btn {\n  position: relative;\n  overflow: visible;\n}",
    ".icon-btn {\n  position: relative;\n  overflow: visible;\n}\n\n.head-actions .icon-btn:last-child .stk-btn {\n  right: 1px;\n}",
)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
