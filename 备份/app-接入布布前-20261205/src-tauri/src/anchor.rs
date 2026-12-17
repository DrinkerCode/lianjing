//! 锚点计算：面板相对气泡展开的位置。
//!
//! 规格书 FR-WIN-06 要求「以气泡中心为锚点、按屏幕象限翻转」，
//! 这里抽成纯函数，便于单测（`cargo test` 不依赖窗口环境）。

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Rect {
    pub x: i32,
    pub y: i32,
    pub w: i32,
    pub h: i32,
}

impl Rect {
    pub fn new(x: i32, y: i32, w: i32, h: i32) -> Self {
        Self { x, y, w, h }
    }

    pub fn right(&self) -> i32 {
        self.x + self.w
    }

    pub fn bottom(&self) -> i32 {
        self.y + self.h
    }

    pub fn center_x(&self) -> i32 {
        self.x + self.w / 2
    }

    pub fn center_y(&self) -> i32 {
        self.y + self.h / 2
    }
}

/// 根据显示器工作区、气泡位置算出面板左上角坐标。
///
/// - 气泡在屏幕右半 → 面板向左展开；在左半 → 向右展开
/// - 竖直方向以气泡中心偏上 40px 对齐，越界则夹紧到工作区内
/// - 任一侧放不下且另一侧放得下时翻转（象限翻转）
pub fn panel_origin(work: Rect, bubble: Rect, panel_w: i32, panel_h: i32, gap: i32) -> (i32, i32) {
    let space_right = work.right() - bubble.right() - gap;
    let space_left = bubble.x - work.x - gap;

    let mut x = if bubble.center_x() >= work.center_x() {
        bubble.x - gap - panel_w
    } else {
        bubble.right() + gap
    };

    if x < work.x || x + panel_w > work.right() {
        // 当前侧放不下：优先翻到另一侧，翻不过去就夹紧
        if space_left >= panel_w {
            x = bubble.x - gap - panel_w;
        } else if space_right >= panel_w {
            x = bubble.right() + gap;
        } else {
            x = (work.right() - panel_w).max(work.x);
        }
    }

    let mut y = bubble.center_y() - 40;
    if y + panel_h > work.bottom() {
        y = work.bottom() - panel_h;
    }
    if y < work.y {
        y = work.y;
    }

    (x, y)
}

/// 气泡默认停靠点：右侧竖中偏上，留 24px 边距。
pub fn default_bubble_origin(work: Rect, size: i32) -> (i32, i32) {
    let x = work.right() - size - 24;
    let y = work.y + (work.h - size) / 2 - work.h / 8;
    (x.max(work.x), y.max(work.y))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn work() -> Rect {
        Rect::new(0, 0, 1920, 1040)
    }

    #[test]
    fn bubble_on_right_opens_left() {
        let bubble = Rect::new(1832, 480, 64, 64);
        let (x, _) = panel_origin(work(), bubble, 360, 520, 12);
        assert_eq!(x, 1832 - 12 - 360);
    }

    #[test]
    fn bubble_on_left_opens_right() {
        let bubble = Rect::new(20, 480, 64, 64);
        let (x, _) = panel_origin(work(), bubble, 360, 520, 12);
        assert_eq!(x, 20 + 64 + 12);
    }

    #[test]
    fn panel_kept_inside_workarea() {
        let bubble = Rect::new(0, 1000, 64, 64);
        let (x, y) = panel_origin(work(), bubble, 360, 520, 12);
        assert!(x >= 0 && x + 360 <= 1920);
        assert!(y >= 0 && y + 520 <= 1040);
    }
}
