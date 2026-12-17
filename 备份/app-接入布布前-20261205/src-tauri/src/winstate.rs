//! 窗口状态机与原生窗口行为。
//!
//! 四状态（规格书 §5.1）：
//!   dormant  气泡在，面板收着
//!   peek     鼠标悬停，气泡放大/出提示，面板仍不展开
//!   focus    面板展开并抢焦点（唯一的焦点态）
//!   suspend  全屏让位 / 手动暂停，两个窗口都藏起来
//!
//! 这里只做窗口层的事：显示、隐藏、定位、穿透、置顶。
//! 淡入淡出与内容动画都在前端做，避免透明窗连续 resize（P-03）。

use crate::anchor::{self, Rect};
use serde::Serialize;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tauri::{AppHandle, Emitter, Manager, Position, WebviewWindow};

pub const BUBBLE: &str = "bubble";
pub const PANEL: &str = "panel";
pub const NOTICE: &str = "notice";

/// 面板与气泡之间的视觉间隙（逻辑像素，落位时按缩放换算）。
pub const GAP: i32 = 12;

/// 全屏让位开关，设置页可以关掉。
pub static YIELD_FULLSCREEN: AtomicBool = AtomicBool::new(true);

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Default)]
#[serde(rename_all = "lowercase")]
pub enum Stage {
    #[default]
    Dormant,
    Peek,
    Focus,
    Suspend,
}

impl Stage {
    pub fn parse(s: &str) -> Option<Stage> {
        match s {
            "dormant" => Some(Stage::Dormant),
            "peek" => Some(Stage::Peek),
            "focus" => Some(Stage::Focus),
            "suspend" => Some(Stage::Suspend),
            _ => None,
        }
    }

    pub fn as_str(&self) -> &'static str {
        match self {
            Stage::Dormant => "dormant",
            Stage::Peek => "peek",
            Stage::Focus => "focus",
            Stage::Suspend => "suspend",
        }
    }
}

#[derive(Debug, Default)]
pub struct Runtime {
    pub stage: Stage,
    pub pinned: bool,
    pub passthrough: bool,
    /// 上一次气泡位置，用来判断「被用户拖走」后重新计算锚点
    pub last_bubble: Option<(i32, i32)>,
}

/// 运行时状态用 Arc 共享，避免在命令里长期持有 `State` 的借用。
pub fn rt(app: &AppHandle) -> Arc<Mutex<Runtime>> {
    // State 实现 Deref，解引用拿到 Arc 再克隆，避免借用跨语句存活
    (*app.state::<Arc<Mutex<Runtime>>>()).clone()
}

fn get(app: &AppHandle, label: &str) -> Result<WebviewWindow, String> {
    app.get_webview_window(label)
        .ok_or_else(|| format!("找不到窗口 {label}"))
}

// ---------------------------------------------------------------------------
// 显示器几何：优先用 Windows 工作区（避开任务栏），取不到就退回监视器矩形
// ---------------------------------------------------------------------------
#[cfg(windows)]
fn work_area(w: &WebviewWindow) -> Rect {
    use windows_sys::Win32::Foundation::RECT;
    use windows_sys::Win32::UI::WindowsAndMessaging::{SystemParametersInfoW, SPI_GETWORKAREA};

    let mut r = RECT {
        left: 0,
        top: 0,
        right: 0,
        bottom: 0,
    };
    let ok = unsafe {
        SystemParametersInfoW(
            SPI_GETWORKAREA,
            0,
            &mut r as *mut RECT as *mut core::ffi::c_void,
            0,
        )
    };
    if ok != 0 && r.right > r.left && r.bottom > r.top {
        return Rect::new(r.left, r.top, r.right - r.left, r.bottom - r.top);
    }
    monitor_rect(w)
}

#[cfg(not(windows))]
fn work_area(w: &WebviewWindow) -> Rect {
    monitor_rect(w)
}

fn monitor_rect(w: &WebviewWindow) -> Rect {
    if let Ok(Some(m)) = w.current_monitor() {
        let p = m.position();
        let s = m.size();
        return Rect::new(p.x, p.y, s.width as i32, s.height as i32);
    }
    Rect::new(0, 0, 1920, 1080)
}

/// 把气泡挪回默认停靠点（首次启动或屏幕分辨率变化时调用）。
///
/// 坐标一律先在**逻辑像素**里算，再交给 `Position::Logical`：
/// Tauri 在 Windows 上会按缩放因子换算成物理像素，混用两套单位会落位偏移。
pub fn place_bubble_default(app: &AppHandle) -> Result<(), String> {
    let bubble = get(app, BUBBLE)?;
    let scale = bubble.scale_factor().unwrap_or(1.0);
    let work = logical_rect(work_area(&bubble), scale);
    let size_px = bubble.outer_size().map(|s| s.width as i32).unwrap_or(64);
    let size = to_logical(size_px, scale);
    let (x, y) = match read_bubble_pos() {
        Some((px, py)) => {
            let max_x = work.x + (work.w - size).max(0);
            let max_y = work.y + (work.h - size).max(0);
            (
                to_logical(px, scale).clamp(work.x, max_x),
                to_logical(py, scale).clamp(work.y, max_y),
            )
        }
        None => anchor::default_bubble_origin(work, size),
    };
    bubble
        .set_position(Position::Logical(tauri::LogicalPosition::new(
            x as f64, y as f64,
        )))
        .map_err(|e| e.to_string())?;
    rt(app).lock().unwrap().last_bubble = Some((x, y));
    if let Ok(pos) = bubble.outer_position() {
        log_line(&format!(
            "place_bubble: work=({},{} {}x{}) size={} -> logical({},{})=physical({},{})",
            work.x, work.y, work.w, work.h, size, x, y, pos.x, pos.y
        ));
    }
    Ok(())
}

/// 面板展开位置：锚在气泡上，按象限翻转（同样在逻辑像素里算）。
pub fn position_panel(app: &AppHandle) -> Result<(), String> {
    let bubble = get(app, BUBBLE)?;
    let panel = get(app, PANEL)?;
    let scale = bubble.scale_factor().unwrap_or(1.0);
    let bpos = bubble.outer_position().map_err(|e| e.to_string())?;
    let bsize = bubble.outer_size().map_err(|e| e.to_string())?;
    let psize = panel.outer_size().map_err(|e| e.to_string())?;

    let work = logical_rect(work_area(&bubble), scale);
    let bubble_rect = Rect::new(
        to_logical(bpos.x, scale),
        to_logical(bpos.y, scale),
        to_logical(bsize.width as i32, scale),
        to_logical(bsize.height as i32, scale),
    );
    let (x, y) = anchor::panel_origin(
        work,
        bubble_rect,
        to_logical(psize.width as i32, scale),
        to_logical(psize.height as i32, scale),
        GAP,
    );

    panel
        .set_position(Position::Logical(tauri::LogicalPosition::new(
            x as f64, y as f64,
        )))
        .map_err(|e| e.to_string())?;
    rt(app).lock().unwrap().last_bubble = Some((bubble_rect.x, bubble_rect.y));
    if let Ok(pos) = panel.outer_position() {
        log_line(&format!(
            "position_panel: bubble=({},{}) logical({},{}) => physical({},{})",
            bubble_rect.x, bubble_rect.y, x, y, pos.x, pos.y
        ));
    }
    Ok(())
}

/// 气泡位置存档（物理像素），拖动结束写一次，启动时优先读它。
fn bubble_pos_path() -> std::path::PathBuf {
    let base = std::env::var_os("APPDATA")
        .map(std::path::PathBuf::from)
        .unwrap_or_else(std::env::temp_dir);
    base.join("com.huangyue.lianjing").join("bubble.pos")
}

pub fn save_bubble_pos(x: i32, y: i32) {
    let path = bubble_pos_path();
    if let Some(dir) = path.parent() {
        let _ = std::fs::create_dir_all(dir);
    }
    let _ = std::fs::write(path, format!("{x},{y}"));
}

fn read_bubble_pos() -> Option<(i32, i32)> {
    let txt = std::fs::read_to_string(bubble_pos_path()).ok()?;
    let mut it = txt.trim().split(',');
    let x: i32 = it.next()?.trim().parse().ok()?;
    let y: i32 = it.next()?.trim().parse().ok()?;
    Some((x, y))
}

fn to_logical(px: i32, scale: f64) -> i32 {
    (px as f64 / scale).round() as i32
}

fn logical_rect(r: Rect, scale: f64) -> Rect {
    Rect::new(
        to_logical(r.x, scale),
        to_logical(r.y, scale),
        to_logical(r.w, scale),
        to_logical(r.h, scale),
    )
}

pub fn log_line(msg: &str) {
    use std::io::Write;
    if let Ok(mut f) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(std::env::temp_dir().join("lianjing.log"))
    {
        let _ = writeln!(f, "{msg}");
    }
}

// ---------------------------------------------------------------------------
// 状态切换
// ---------------------------------------------------------------------------
pub fn set_stage(app: &AppHandle, stage: Stage) -> Result<(), String> {
    rt(app).lock().unwrap().stage = stage;
    apply(app)?;
    let _ = app.emit("lianjing://stage", stage.as_str());
    {
        use std::io::Write;
        if let Ok(mut f) = std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(std::env::temp_dir().join("lianjing.log"))
        {
            let _ = writeln!(f, "stage -> {}", stage.as_str());
        }
    }
    Ok(())
}

fn apply(app: &AppHandle) -> Result<(), String> {
    let stage = rt(app).lock().unwrap().stage;
    let bubble = get(app, BUBBLE)?;
    let panel = get(app, PANEL)?;

    match stage {
        Stage::Dormant | Stage::Peek => {
            let _ = panel.hide();
            bubble.show().map_err(|e| e.to_string())?;
        }
        Stage::Focus => {
            bubble.show().map_err(|e| e.to_string())?;
            position_panel(app)?;
            panel.show().map_err(|e| e.to_string())?;
            // 面板是唯一允许抢焦点的地方；气泡永远不抢
            let _ = panel.set_focus();
        }
        Stage::Suspend => {
            let _ = panel.hide();
            let _ = bubble.hide();
        }
    }
    Ok(())
}

pub fn toggle_focus(app: &AppHandle) -> Result<(), String> {
    let stage = rt(app).lock().unwrap().stage;
    match stage {
        Stage::Focus | Stage::Suspend => set_stage(app, Stage::Dormant),
        _ => set_stage(app, Stage::Focus),
    }
}

pub fn set_pinned(app: &AppHandle, pinned: bool) -> Result<(), String> {
    rt(app).lock().unwrap().pinned = pinned;
    if let Ok(panel) = get(app, PANEL) {
        // 钉住与否只影响失焦行为，窗口本身始终置顶
        let _ = panel.set_always_on_top(true);
    }
    Ok(())
}

pub fn set_passthrough(app: &AppHandle, enabled: bool) -> Result<(), String> {
    rt(app).lock().unwrap().passthrough = enabled;
    let bubble = get(app, BUBBLE)?;
    bubble
        .set_ignore_cursor_events(enabled)
        .map_err(|e| e.to_string())?;
    Ok(())
}

#[cfg(windows)]
fn foreground_is_bubble(app: &AppHandle) -> bool {
    use windows_sys::Win32::UI::WindowsAndMessaging::GetForegroundWindow;
    let hwnd = match get(app, BUBBLE).and_then(|w| w.hwnd().map_err(|e| e.to_string())) {
        Ok(h) => h.0 as isize,
        Err(_) => return false,
    };
    unsafe { GetForegroundWindow() as isize == hwnd }
}

#[cfg(not(windows))]
fn foreground_is_bubble(_app: &AppHandle) -> bool {
    false
}

/// 面板失焦：没钉住就收回气泡态（FR-WIN-04）。
pub fn on_panel_blur(app: &AppHandle) {
    let handle = rt(app);
    let (pinned, stage) = {
        let guard = handle.lock().unwrap();
        (guard.pinned, guard.stage)
    };
    if pinned || stage != Stage::Focus {
        return;
    }
    // 焦点落在气泡上说明用户是在点气泡，别把面板抢着收掉
    if foreground_is_bubble(app) {
        return;
    }
    let _ = set_stage(app, Stage::Dormant);
}

// ---------------------------------------------------------------------------
// 全屏让位：前台窗口铺满所在显示器且不是自己 → 藏起来；退出全屏 → 回来
// ---------------------------------------------------------------------------
#[cfg(windows)]
fn foreground_is_fullscreen() -> bool {
    use windows_sys::Win32::Foundation::RECT;
    use windows_sys::Win32::Graphics::Gdi::{
        GetMonitorInfoW, MonitorFromWindow, MONITORINFO, MONITOR_DEFAULTTONEAREST,
    };
    use windows_sys::Win32::UI::WindowsAndMessaging::{
        GetForegroundWindow, GetWindowRect, GetWindowThreadProcessId,
    };

    unsafe {
        let hwnd = GetForegroundWindow();
        if hwnd.is_null() {
            return false;
        }
        let mut pid = 0u32;
        GetWindowThreadProcessId(hwnd, &mut pid as *mut u32);
        if pid == std::process::id() {
            return false;
        }

        let mut wr = RECT {
            left: 0,
            top: 0,
            right: 0,
            bottom: 0,
        };
        if GetWindowRect(hwnd, &mut wr as *mut RECT) == 0 {
            return false;
        }
        let mon = MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST);
        if mon.is_null() {
            return false;
        }
        let mut mi: MONITORINFO = std::mem::zeroed();
        mi.cbSize = std::mem::size_of::<MONITORINFO>() as u32;
        if GetMonitorInfoW(mon, &mut mi as *mut MONITORINFO) == 0 {
            return false;
        }
        let r = mi.rcMonitor;
        let tol = 4;
        (wr.left - r.left).abs() <= tol
            && (wr.top - r.top).abs() <= tol
            && (wr.right - r.right).abs() <= tol
            && (wr.bottom - r.bottom).abs() <= tol
    }
}

#[cfg(not(windows))]
fn foreground_is_fullscreen() -> bool {
    false
}

static SUSPENDED_BY_FULLSCREEN: AtomicBool = AtomicBool::new(false);

pub fn spawn_fullscreen_watch(app: AppHandle) {
    std::thread::spawn(move || loop {
        std::thread::sleep(Duration::from_millis(1500));
        if !YIELD_FULLSCREEN.load(Ordering::Relaxed) {
            continue;
        }
        let fg = foreground_is_fullscreen();
        let was = SUSPENDED_BY_FULLSCREEN.swap(fg, Ordering::Relaxed);
        if fg && !was {
            rt(&app).lock().unwrap().stage = Stage::Suspend;
            let _ = apply(&app);
            let _ = app.emit("lianjing://stage", "suspend");
        } else if !fg && was {
            let _ = set_stage(&app, Stage::Dormant);
        }
    });
}
