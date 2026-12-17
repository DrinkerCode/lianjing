import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

# 1) 触手：描边层 + 本体层
old_arm = """.octo-arm {
  fill: none;
  stroke: var(--octo-500);
  stroke-width: 6.2;
  stroke-linecap: round;
  transform-box: view-box;
  transform-origin: 48px 56px;
}
.octo-arms .a0 { stroke: var(--octo-600); }
.octo-arms .a3 { stroke: var(--octo-400); }
.octo-sucker { fill: rgba(255, 255, 255, 0.72); }"""
new_arm = """.octo-arm-pair {
  transform-box: view-box;
  transform-origin: 48px 56px;
}
.octo-arm-line {
  fill: none;
  stroke: #1b4b9c;
  stroke-width: 10.4;
  stroke-linecap: round;
}
.octo-arm {
  fill: none;
  stroke: #4d92ee;
  stroke-width: 7.4;
  stroke-linecap: round;
  transform-box: view-box;
  transform-origin: 48px 56px;
}
.octo-arms .a0, .octo-arms .a1 { stroke: #3c7ee0; }
.octo-arms .a2, .octo-arms .a3 { stroke: #62a6f4; }
.octo-sucker { fill: rgba(255, 255, 255, 0.8); }"""
assert old_arm in s, "arm"
s = s.replace(old_arm, new_arm, 1)

# 2) 身体：厚描边
old_body = """.octo-body {
  fill: url(#octoBody);
  stroke: rgba(255, 255, 255, 0.72);
  stroke-width: 1.4;
}"""
new_body = """.octo-body {
  fill: url(#octoBody);
  stroke: #1b4b9c;
  stroke-width: 2.4;
  stroke-linejoin: round;
}"""
assert old_body in s, "body"
s = s.replace(old_body, new_body, 1)

# 3) 眼睛高光 + 腮红 + 嘴
old_face = """.octo-face ellipse { fill: #ffffff; }
.octo-pupil { fill: #123a5e; }
.octo-spark { fill: #ffffff; }"""
new_face = """.octo-face ellipse { fill: #ffffff; }
.octo-pupil { fill: #10395e; }
.octo-spark { fill: #ffffff; }
.octo-spark2 { fill: #ffffff; opacity: 0.8; }"""
assert old_face in s
s = s.replace(old_face, new_face, 1)

old_mouth = """.octo-mouth {
  fill: none;
  stroke: #ffffff;
  stroke-width: 1.8;
  stroke-linecap: round;
}"""
new_mouth = """.octo-mouth {
  fill: none;
  stroke: #ffffff;
  stroke-width: 2;
  stroke-linecap: round;
}"""
assert old_mouth in s
s = s.replace(old_mouth, new_mouth, 1)

# 4) 徽章：白底 + 蓝描边 + 字重
old_pill = """.octo-pill rect {
  fill: rgba(255, 255, 255, 0.95);
  stroke: rgba(46, 119, 229, 0.26);
  stroke-width: 1;
}"""
new_pill = """.octo-pill rect {
  fill: rgba(255, 255, 255, 0.97);
  stroke: #4d92ee;
  stroke-width: 1.4;
}"""
assert old_pill in s
s = s.replace(old_pill, new_pill, 1)

# 5) 触手动画挪到双轨外壳上，让描边和本体一起摆
old_anim = """.octo-arms .a0 { animation: armSway 3.4s var(--ease) infinite; }
.octo-arms .a1 { animation: armSway 3.4s var(--ease) infinite 0.18s; }
.octo-arms .a2 { animation: armSway 3.4s var(--ease) infinite 0.36s; }
.octo-arms .a3 { animation: armSway 3.4s var(--ease) infinite 0.54s; }"""
new_anim = """/* 每对触手（描边 + 本体）作为整体摆动，锚点都在身体底部 */
.octo-arms > .octo-arm-pair:nth-child(1) { animation: armSway 3.4s var(--ease) infinite; }
.octo-arms > .octo-arm-pair:nth-child(2) { animation: armSway 3.4s var(--ease) infinite 0.17s; }
.octo-arms > .octo-arm-pair:nth-child(3) { animation: armSway 3.4s var(--ease) infinite 0.34s; }
.octo-arms > .octo-arm-pair:nth-child(4) { animation: armSway 3.4s var(--ease) infinite 0.5s; }
.octo-arms > g:nth-child(5) .octo-arm-pair { animation: armSway 3.4s var(--ease) infinite 0.08s; }"""
assert old_anim in s
s = s.replace(old_anim, new_anim, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok", len(s))
