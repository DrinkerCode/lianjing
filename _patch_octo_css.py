import io

CSS = r"""
/* ═══════════════════════════════════════════════════════════════
   章鱼贴纸 · 让每一个图标都带着八爪鱼
   ═══════════════════════════════════════════════════════════════ */
.mod-icon {
  position: relative;
  overflow: visible;
}

.stk {
  position: absolute;
  pointer-events: none;
  filter: drop-shadow(0 1px 1.2px rgba(16, 52, 88, 0.14));
  transform-origin: 50% 74%;
  transition: transform 220ms cubic-bezier(0.34, 1.56, 0.64, 1);
}

.stk-mod {
  right: -6px;
  bottom: -5px;
  animation: stkFloat 3.8s ease-in-out infinite;
}

.stk-btn {
  right: -3px;
  bottom: -2px;
  opacity: 0.82;
}

@keyframes stkFloat {
  0%, 100% { transform: translateY(0) rotate(-5deg); }
  50% { transform: translateY(-2px) rotate(5deg); }
}

@keyframes stkWiggle {
  0% { transform: rotate(-12deg) scale(1.02); }
  45% { transform: rotate(10deg) scale(1.14); }
  100% { transform: rotate(-4deg) scale(1.04); }
}

.mod-head:hover .stk-mod {
  animation: stkWiggle 420ms cubic-bezier(0.34, 1.56, 0.64, 1) 1 both;
}

.icon-btn {
  position: relative;
  overflow: visible;
}

.icon-btn:hover .stk-btn {
  opacity: 1;
  transform: scale(1.14) rotate(9deg);
}
.icon-btn:active .stk-btn {
  transform: scale(0.94);
}

/* ═══════════════════════════════════════════════════════════════
   交互微动效 · 点、按、悬、开 都有自己的手感
   ═══════════════════════════════════════════════════════════════ */

/* 统一的回弹曲线，轻微过冲，像真的按下去 */
.icon-btn,
.btn,
.chip,
.seg button,
.prio-dot,
.mod-head,
.mod-chev,
.row-del,
.switch,
.check {
  transition-timing-function: cubic-bezier(0.34, 1.28, 0.64, 1);
}

/* 卡片：悬停轻轻浮起，展开时描边收紧 */
.mod {
  transition: border-color 200ms ease, box-shadow 220ms ease, transform 210ms cubic-bezier(0.34, 1.28, 0.64, 1);
}
.mod:hover {
  box-shadow: 0 6px 18px rgba(23, 63, 110, 0.08);
  border-color: var(--line-strong);
}
.mod-head {
  transition: background 170ms ease, transform 170ms cubic-bezier(0.34, 1.28, 0.64, 1);
}
.mod-head:active {
  transform: scale(0.995);
  background: var(--zhu-wash);
}
.mod-chev {
  transition: transform 280ms cubic-bezier(0.34, 1.4, 0.64, 1), color 170ms ease;
}
.mod-head:hover .mod-chev {
  color: var(--octo-600);
  transform: translateX(1px);
}

/* 模块展开：先撑开再落定，带一点点回弹 */
@keyframes modIn {
  0% { opacity: 0; transform: translateY(-7px) scaleY(0.94); transform-origin: top center; }
  60% { opacity: 1; transform: translateY(1px) scaleY(1.012); transform-origin: top center; }
  100% { opacity: 1; transform: none; }
}

/* 图标按钮：按下缩、悬停抬 */
.icon-btn {
  transition: background 170ms ease, color 170ms ease, transform 190ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
.icon-btn:hover {
  transform: translateY(-1px);
}
.icon-btn:active {
  transform: translateY(0) scale(0.9);
}
.icon-btn.is-on {
  transform: rotate(-8deg);
}

/* 文字按钮：抬升 + 按压 + 主按钮一道扫光 */
.btn {
  transition: background 170ms ease, border-color 170ms ease, color 170ms ease,
    transform 170ms cubic-bezier(0.34, 1.28, 0.64, 1), box-shadow 190ms ease;
}
.btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(23, 63, 110, 0.08);
}
.btn:active {
  transform: translateY(0) scale(0.96);
  box-shadow: none;
}
.btn-primary {
  position: relative;
  overflow: hidden;
}
.btn-primary::after {
  content: "";
  position: absolute;
  inset: 0;
  background: linear-gradient(100deg, transparent 32%, rgba(255, 255, 255, 0.38) 50%, transparent 68%);
  transform: translateX(-130%);
  transition: transform 560ms cubic-bezier(0.22, 0.8, 0.3, 1);
  pointer-events: none;
}
.btn-primary:hover::after {
  transform: translateX(130%);
}

/* 输入区：聚焦时光环慢慢亮起，左侧的章鱼跟着点头 */
.quickcap-box {
  transition: border-color 180ms ease, box-shadow 220ms ease, background 180ms ease;
}
.quickcap-box > :first-child {
  transition: transform 260ms cubic-bezier(0.34, 1.56, 0.64, 1), color 180ms ease;
}
.quickcap-box:focus-within > :first-child {
  transform: rotate(90deg) scale(1.06);
}

/* 优先级点：点中选择时弹一下 */
.prio-dot {
  transition: background 170ms ease, box-shadow 170ms ease, transform 180ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
.prio-dot:hover {
  transform: translateY(-1px) scale(1.04);
}
.prio-dot:active {
  transform: scale(0.86);
}
.prio-dot[aria-pressed="true"] {
  animation: segPop 260ms cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes segPop {
  0% { transform: scale(1); }
  45% { transform: scale(1.16); }
  100% { transform: scale(1); }
}

/* 分段控件 / 胶囊：选中态像被“按”进轨道 */
.seg button {
  transition: background 170ms ease, color 170ms ease, transform 180ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
.seg button[aria-pressed="true"] {
  animation: segPop 240ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
.chip {
  transition: background 170ms ease, border-color 170ms ease, color 170ms ease,
    transform 170ms cubic-bezier(0.34, 1.28, 0.64, 1);
}
.chip:hover {
  transform: translateY(-1px);
}
.chip:active {
  transform: scale(0.95);
}
.chip[aria-pressed="true"] {
  animation: segPop 240ms cubic-bezier(0.34, 1.56, 0.64, 1);
}

/* 勾选：按下去瘪一下，勾上时弹回来 */
.check {
  transition: transform 180ms cubic-bezier(0.34, 1.56, 0.64, 1), background 170ms ease, border-color 170ms ease;
}
.check:hover {
  transform: scale(1.06);
}
.check:active {
  transform: scale(0.86);
}
.check[data-done="true"] {
  animation: checkPop 300ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
@keyframes checkPop {
  0% { transform: scale(1); }
  42% { transform: scale(1.18); }
  100% { transform: scale(1); }
}

/* 列表行：悬停整行右移一点，删除键淡入 */
.list-row {
  transition: background 150ms ease, transform 160ms cubic-bezier(0.34, 1.28, 0.64, 1);
}
.list-row:hover {
  transform: translateX(2px);
}
.row-del {
  opacity: 0.5;
  transition: opacity 160ms ease, transform 170ms cubic-bezier(0.34, 1.56, 0.64, 1),
    color 160ms ease, background 160ms ease;
}
.list-row:hover .row-del,
.row-del:focus-visible {
  opacity: 1;
}
.row-del:hover {
  transform: rotate(-8deg) scale(1.08);
}
.row-del:active {
  transform: scale(0.86);
}

/* 开关：滑块带惯性滑到位 */
.switch i {
  transition: left 230ms cubic-bezier(0.34, 1.56, 0.64, 1), background 190ms ease;
}
.switch:active i {
  width: 16px;
}

/* 徽标数字：换值时轻轻一跳 */
.mod-badge {
  transition: background 170ms ease, border-color 170ms ease, color 170ms ease;
}
.mod[data-open="true"] .mod-badge {
  animation: badgePop 320ms cubic-bezier(0.34, 1.56, 0.64, 1);
}
@keyframes badgePop {
  0% { transform: scale(1); }
  38% { transform: scale(1.1); }
  100% { transform: scale(1); }
}

/* 键盘可达：一圈柔光描边 */
.mod-head:focus-visible,
.icon-btn:focus-visible,
.btn:focus-visible,
.chip:focus-visible,
.prio-dot:focus-visible,
.check:focus-visible,
.seg button:focus-visible {
  outline: 2px solid var(--octo-300);
  outline-offset: 1px;
}
"""

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()
marker = "@media (prefers-reduced-motion: reduce) {"
assert marker in s
if "章鱼贴纸 · 让每一个图标都带着八爪鱼" in s:
    raise SystemExit("already patched")
s = s.replace(marker, CSS.strip() + "\n\n" + marker, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("css patched", len(s))
