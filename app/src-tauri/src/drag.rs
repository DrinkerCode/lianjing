//! 气泡拖拽。
//!
//! 试过的三条路都不通：给顶层窗口返回 `HTCAPTION`（鼠标命中被 WebView2 子窗口
//! 抢走）、顶层自己接管 `WM_NCLBUTTONDOWN`（收不到）、给子窗口换 wndproc
//! （`SetWindowLongPtrW` 跨进程返回 0，挂不上）。
//!
//! 现在由**页面**发起：气泡 mousedown → `bubble_drag_start`；Rust 开个线程，
//! 在左键按住期间按「光标相对起点的位移」把顶层窗口 `SetWindowPos` 搬走，
//! 松手写盘。全程不用系统的 `SC_MOVE`，也就绕开了跨进程输入的限制。
//! 位移不足 4px 视作单击，交回页面原有的 onClick 展开面板。

#[cfg(windows)]
pub use imp::install;

#[cfg(windows)]
#[tauri::command]
pub fn bubble_drag_start() -> Result<(), String> {
    imp::start()
}

#[cfg(not(windows))]
#[tauri::command]
pub fn bubble_drag_start() -> Result<(), String> {
    Ok(())
}

#[cfg(windows)]
mod imp {
    use std::sync::atomic::{AtomicBool, AtomicIsize, Ordering};
    use std::thread;
    use std::time::Duration;

    use tauri::{AppHandle, Manager};
    use windows_sys::Win32::Foundation::{HWND, POINT, RECT};
    use windows_sys::Win32::UI::Input::KeyboardAndMouse::{GetAsyncKeyState, VK_LBUTTON};
    use windows_sys::Win32::UI::WindowsAndMessaging::{
        GetCursorPos, GetWindowRect, SetWindowPos, SWP_NOACTIVATE, SWP_NOSIZE, SWP_NOZORDER,
    };

    static TOP_HWND: AtomicIsize = AtomicIsize::new(0);
    static APP: std::sync::OnceLock<AppHandle> = std::sync::OnceLock::new();
    static RUNNING: AtomicBool = AtomicBool::new(false);

    fn top() -> HWND {
        TOP_HWND.load(Ordering::Relaxed) as HWND
    }

    fn cursor_xy() -> (i32, i32) {
        let mut p = POINT { x: 0, y: 0 };
        unsafe {
            GetCursorPos(&mut p as *mut POINT);
        }
        (p.x, p.y)
    }

    fn window_xy(hwnd: HWND) -> Option<(i32, i32)> {
        let mut r = RECT {
            left: 0,
            top: 0,
            right: 0,
            bottom: 0,
        };
        unsafe {
            if GetWindowRect(hwnd, &mut r as *mut RECT) == 0 {
                return None;
            }
        }
        Some((r.left, r.top))
    }

    /// 没拖动的松开 = 单击：气泡 ↔ 面板
    fn toggle_stage() {
        let Some(app) = APP.get() else { return };
        let stage = crate::winstate::rt(app).lock().unwrap().stage;
        let next = if stage == crate::winstate::Stage::Focus {
            crate::winstate::Stage::Dormant
        } else {
            crate::winstate::Stage::Focus
        };
        crate::winstate::log_line(&format!("bubble click -> {next:?}"));
        let _ = crate::winstate::set_stage(app, next);
    }

    fn button_down() -> bool {
        unsafe { (GetAsyncKeyState(VK_LBUTTON as i32) as u16 & 0x8000) != 0 }
    }

    pub fn install(app: &AppHandle) -> Result<(), String> {
        let _ = APP.set(app.clone());
        let bubble = app
            .get_webview_window(crate::winstate::BUBBLE)
            .ok_or_else(|| "气泡窗口不存在".to_string())?;
        let raw = bubble.hwnd().map_err(|e| e.to_string())?;
        let hwnd = raw.0 as isize;
        TOP_HWND.store(hwnd, Ordering::Relaxed);
        crate::winstate::log_line(&format!("bubble drag: ready, hwnd = 0x{hwnd:x}"));
        Ok(())
    }

    /// 开始一次拖拽：线程按光标位移搬窗口，松手落位并写盘。
    pub fn start() -> Result<(), String> {
        let hwnd = top();
        if hwnd.is_null() {
            return Err("气泡窗口句柄未就绪".into());
        }
        if RUNNING.swap(true, Ordering::SeqCst) {
            return Ok(()); // 上一轮还没收尾，忽略重复按下
        }

        let hwnd_raw = hwnd as isize;
        thread::spawn(move || {
            let hwnd: HWND = hwnd_raw as HWND;
            let start_cursor = cursor_xy();
            let start_win = window_xy(hwnd).unwrap_or((0, 0));
            crate::winstate::log_line(&format!(
                "bubble drag begin: cursor={start_cursor:?} win={start_win:?}"
            ));
            let mut moved = false;

            while button_down() {
                let cur = cursor_xy();
                let dx = cur.0 - start_cursor.0;
                let dy = cur.1 - start_cursor.1;
                if !moved && dx.abs() + dy.abs() >= 4 {
                    moved = true;
                }
                if moved {
                    unsafe {
                        SetWindowPos(
                            hwnd,
                            std::ptr::null_mut(),
                            start_win.0 + dx,
                            start_win.1 + dy,
                            0,
                            0,
                            SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE,
                        );
                    }
                }
                thread::sleep(Duration::from_millis(10));
            }

            if moved {
                let pos = window_xy(hwnd).unwrap_or(start_win);
                crate::winstate::save_bubble_pos(pos.0, pos.1);
                crate::winstate::log_line(&format!("bubble drag -> physical({}, {})", pos.0, pos.1));
            } else {
                toggle_stage();
            }
            RUNNING.store(false, Ordering::SeqCst);
        });

        Ok(())
    }
}
