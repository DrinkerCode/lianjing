import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

anchor = ".octo-bubble1, .octo-bubble2 { fill: #ffffff; opacity: 0.42; }"
pet_css = """/* ───────────── 桌面小章鱼（位图 + CSS 动效） ───────────── */
.pet {
  position: relative;
  width: 100%;
  height: 100%;
  display: grid;
  place-items: center;
  --pet-size: 100%;
}

.pet-img {
  width: var(--pet-size);
  height: var(--pet-size);
  object-fit: contain;
  user-select: none;
  -webkit-user-drag: none;
  pointer-events: none;
  transform-origin: 50% 86%;
  filter: drop-shadow(0 5px 9px rgba(14, 48, 92, 0.24));
  animation: petFloat 4.4s ease-in-out infinite;
}

/* 浮沉 + 轻微挤压：像浮在水里，不是贴纸在抖 */
@keyframes petFloat {
  0%, 100% { transform: translateY(0) scale(1, 1) rotate(-1.2deg); }
  32% { transform: translateY(-2.4px) scale(1.02, 0.985) rotate(0deg); }
  68% { transform: translateY(1px) scale(0.99, 1.012) rotate(1.2deg); }
}

.bubble:hover .pet-img { animation-duration: 2.4s; }
.bubble:hover .pet { --pet-size: 104%; }
.pet { transition: none; }
.pet-img { transition: width 260ms var(--ease), height 260ms var(--ease); }

/* 徽章：数字 + 细进度条 */
.pet-pill {
  position: absolute;
  left: 50%;
  bottom: 1px;
  transform: translateX(-50%);
  display: grid;
  justify-items: center;
  gap: 1px;
  padding: 1.5px 7px 2px;
  border-radius: var(--pill);
  background: rgba(255, 255, 255, 0.96);
  border: 1.2px solid #4d92ee;
  box-shadow: 0 2px 6px rgba(14, 48, 92, 0.18);
  min-width: 36px;
}

.pet-pill-text {
  font: 700 9.5px/1.15 var(--font-sans);
  color: #1f5fc4;
  letter-spacing: 0.01em;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.pet-pill-bar {
  width: 100%;
  height: 2px;
  border-radius: 2px;
  background: #dce9fb;
  overflow: hidden;
}

.pet-pill-bar > i {
  display: block;
  height: 100%;
  border-radius: 2px;
  background: linear-gradient(90deg, #4890ee, #a9d6fb);
  transition: width 420ms var(--ease);
}

/* 围绕章鱼上浮的小水泡：给静图补一层环境的“活” */
.pet-bub {
  position: absolute;
  border-radius: 50%;
  background: radial-gradient(circle at 30% 26%, rgba(255, 255, 255, 0.95), rgba(160, 214, 252, 0.55));
  box-shadow: inset 0 0 0 1px rgba(90, 168, 244, 0.55);
  opacity: 0;
  animation: petBub 5.4s linear infinite;
  pointer-events: none;
}

.pet-bub.pb1 { left: 10%; bottom: 34%; width: 5px; height: 5px; animation-delay: 0.2s; }
.pet-bub.pb2 { right: 8%; bottom: 42%; width: 4px; height: 4px; animation-delay: 2s; }
.pet-bub.pb3 { left: 22%; bottom: 22%; width: 3.4px; height: 3.4px; animation-delay: 3.7s; }

@keyframes petBub {
  0% { transform: translate(0, 8px) scale(0.5); opacity: 0; }
  18% { opacity: 0.9; }
  72% { opacity: 0.55; }
  100% { transform: translate(-6px, -26px) scale(1.15); opacity: 0; }
}

.pet-live {
  position: absolute;
  top: 4%;
  right: 6%;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--aqua);
  box-shadow: 0 0 0 3px rgba(56, 182, 222, 0.22);
  animation: livePulse 1.8s ease-in-out infinite;
}

/* 面板徽标：同一只章鱼的小头像，不摆徽章 */
.pet.is-plain { --pet-size: 92%; }
.pet.is-plain .pet-img { animation-duration: 6.4s; filter: none; }
.pet.is-plain .pet-bub { display: none; }

.octo-bubble1, .octo-bubble2 { fill: #ffffff; opacity: 0.42; }"""
assert anchor in s
s = s.replace(anchor, pet_css, 1)

old_mark = ".brand-mark > .octo { filter: none; }"
new_mark = ".brand-mark > .pet .pet-img { filter: none; }"
assert old_mark in s
s = s.replace(old_mark, new_mark, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok", len(s))
