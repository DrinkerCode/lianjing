//! 帘镜 · 原生外壳。
//!
//! 三个窗口（气泡 / 面板 / 提示）、一个状态机、一组命令。
//! 前端通过 `invoke` 调命令，原生通过事件回推状态：
//!   `lianjing://stage`  状态机变化
//!   `lianjing://notice` 需要弹提示条

mod anchor;
mod db;
mod drag;
mod formula;
mod gpu;
mod model;
mod pet;
mod proc;
mod sys;
mod winstate;

use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use tauri::{AppHandle, Manager, WindowEvent};
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut, ShortcutState};

// ---------------------------------------------------------------------------
// 命令：存储
// ---------------------------------------------------------------------------
#[tauri::command]
fn db_save_state(app: AppHandle, json: String) -> Result<(), String> {
    db::save(&app, &json)
}

// ---------------------------------------------------------------------------
// 命令：壁纸 —— 事件驱动：前端内容一变就调它，3 秒去抖后重画并替换桌面
// ---------------------------------------------------------------------------
static WALL_SEQ: AtomicU64 = AtomicU64::new(0);
static PAINT_LOCK: Mutex<()> = Mutex::new(());

fn python_exe() -> String {
    if let Ok(p) = std::env::var("LIANJING_PYTHON") {
        if !p.trim().is_empty() {
            return p;
        }
    }
    let known = r"D:\Python311\python.exe";
    if std::path::Path::new(known).is_file() {
        return known.to_string();
    }
    "python".to_string()
}

fn wallpaper_script() -> Option<std::path::PathBuf> {
    use std::path::PathBuf;
    if let Ok(p) = std::env::var("LIANJING_WALLPAPER") {
        let pb = PathBuf::from(p);
        if pb.is_file() {
            return Some(pb);
        }
    }
    let mut cands: Vec<PathBuf> = Vec::new();
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            cands.push(dir.join("壁纸").join("wallpaper.py"));
            cands.push(dir.join("..").join("壁纸").join("wallpaper.py"));
            cands.push(dir.join("..").join("..").join("壁纸").join("wallpaper.py"));
        }
    }
    cands.push(PathBuf::from(r"E:\01_项目\xmu\帘镜\壁纸\wallpaper.py"));
    cands.into_iter().find(|p| p.is_file())
}

fn paint_wallpaper() -> Result<(), String> {
    let script = wallpaper_script().ok_or_else(|| "找不到 壁纸\\wallpaper.py".to_string())?;
    let cwd = match script.parent() {
        Some(p) => p.to_path_buf(),
        None => std::path::PathBuf::new(),
    };
    let mut cmd = std::process::Command::new(python_exe());
    cmd.arg(&script).current_dir(&cwd);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000); // CREATE_NO_WINDOW：不弹黑框
    }
    let out = cmd.output().map_err(|e| format!("启动 python 失败：{e}"))?;
    if out.status.success() {
        Ok(())
    } else {
        Err(String::from_utf8_lossy(&out.stderr).trim().to_string())
    }
}

#[tauri::command]
fn refresh_wallpaper() -> Result<(), String> {
    let my = WALL_SEQ.fetch_add(1, Ordering::SeqCst) + 1;
    let delay = 3000;
    std::thread::spawn(move || {
        std::thread::sleep(std::time::Duration::from_millis(delay));
        let _guard = match PAINT_LOCK.lock() {
            Ok(g) => g,
            Err(e) => e.into_inner(), // 上一次画图线程 panic 过，也不影响这次
        };
        if WALL_SEQ.load(Ordering::SeqCst) != my {
            return; // 期间来了更新的请求，交给它画
        }
        if let Err(e) = paint_wallpaper() {
            let _ = std::fs::write(
                std::env::temp_dir().join("lianjing-wallpaper.err"),
                e.as_bytes(),
            );
        }
    });
    Ok(())
}

#[tauri::command]
fn db_load_state(app: AppHandle) -> Result<Option<String>, String> {
    db::load(&app)
}

// ---------------------------------------------------------------------------
// 命令：窗口
// ---------------------------------------------------------------------------
#[tauri::command]
fn window_state(app: AppHandle, state: String) -> Result<(), String> {
    let stage = winstate::Stage::parse(&state).ok_or_else(|| format!("未知状态：{state}"))?;
    winstate::set_stage(&app, stage)
}

#[tauri::command]
fn set_pinned(app: AppHandle, pinned: bool) -> Result<(), String> {
    winstate::set_pinned(&app, pinned)
}

#[tauri::command]
fn set_passthrough(app: AppHandle, enabled: bool) -> Result<(), String> {
    winstate::set_passthrough(&app, enabled)
}

#[tauri::command]
fn set_yield_fullscreen(app: AppHandle, enabled: bool) -> Result<(), String> {
    let _ = app;
    winstate::YIELD_FULLSCREEN.store(enabled, std::sync::atomic::Ordering::Relaxed);
    Ok(())
}

/// 请求前端把面板钉在某个显示器（多屏时手动挑屏幕用，暂由前端调用）。
#[tauri::command]
fn reposition(app: AppHandle) -> Result<(), String> {
    winstate::position_panel(&app)
}

// ---------------------------------------------------------------------------
// 命令：启动自检
// ---------------------------------------------------------------------------
#[tauri::command]
fn diag_note(msg: String) {
    diag(&msg);
}

// ---------------------------------------------------------------------------
// 命令：算力
// ---------------------------------------------------------------------------
#[tauri::command]
async fn gpu_probe(app: AppHandle) -> Result<serde_json::Value, String> {
    tauri::async_runtime::spawn_blocking(move || gpu::probe(&app))
        .await
        .map_err(|e| format!("采集线程异常：{e}"))?
}

#[tauri::command]
async fn kill_process(pid: u32) -> Result<(), String> {
    tauri::async_runtime::spawn_blocking(move || gpu::kill_process(pid))
        .await
        .map_err(|e| format!("线程异常：{e}"))?
}

#[tauri::command]
async fn power_plan_set(plan: String) -> Result<serde_json::Value, String> {
    tauri::async_runtime::spawn_blocking(move || gpu::set_power_plan(&plan))
        .await
        .map_err(|e| format!("线程异常：{e}"))?
}

// ---------------------------------------------------------------------------
// 命令：公式
// ---------------------------------------------------------------------------
#[tauri::command]
async fn formula_convert(
    app: AppHandle,
    dpi: f64,
    light_to_dark: bool,
) -> Result<serde_json::Value, String> {
    tauri::async_runtime::spawn_blocking(move || formula::convert(&app, dpi, light_to_dark))
        .await
        .map_err(|e| format!("线程异常：{e}"))?
}

// ---------------------------------------------------------------------------
// 命令：系统
// ---------------------------------------------------------------------------
#[tauri::command]
async fn scan_dataset(path: String) -> Result<serde_json::Value, String> {
    tauri::async_runtime::spawn_blocking(move || sys::scan_dataset(&path))
        .await
        .map_err(|e| format!("线程异常：{e}"))?
}

#[tauri::command]
async fn env_snapshot() -> Result<serde_json::Value, String> {
    tauri::async_runtime::spawn_blocking(sys::env_snapshot)
        .await
        .map_err(|e| format!("线程异常：{e}"))
}

#[tauri::command]
async fn run_command(kind: String, target: String) -> Result<(), String> {
    tauri::async_runtime::spawn_blocking(move || sys::run_command(&kind, &target))
        .await
        .map_err(|e| format!("线程异常：{e}"))?
}

// ---------------------------------------------------------------------------
// 托盘与快捷键
// ---------------------------------------------------------------------------
// ---------------------------------------------------------------------------
// 启动自检：把窗口几何与热键注册结果写进 %TEMP%\lianjing.log
// 发布版不弹控制台，出问题时靠这份日志定位。
// ---------------------------------------------------------------------------
fn diag(msg: &str) {
    use std::io::Write;
    let path = std::env::temp_dir().join("lianjing.log");
    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(path) {
        let _ = writeln!(f, "{}", msg);
    }
}

fn build_tray(app: &mut tauri::App) -> tauri::Result<()> {
    use tauri::menu::{Menu, MenuItem};
    use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};

    let show = MenuItem::with_id(app, "show", "展开面板", true, Some("Alt+Shift+Space"))?;
    let hide = MenuItem::with_id(app, "hide", "收起到气泡", true, None::<&str>)?;
    let pet_item = MenuItem::with_id(app, "pet", "唤出 / 收起 一二和布布", true, None::<&str>)?;
    let quit = MenuItem::with_id(app, "quit", "退出帘镜", true, None::<&str>)?;
    let menu = Menu::with_items(app, &[&show, &hide, &pet_item, &quit])?;

    let mut builder = TrayIconBuilder::with_id("lianjing-tray")
        .menu(&menu)
        .show_menu_on_left_click(false)
        .tooltip("帘镜 · 帘后之镜")
        .on_menu_event(|app, event| match event.id.as_ref() {
            "show" => {
                let _ = winstate::set_stage(app, winstate::Stage::Focus);
            }
            "hide" => {
                let _ = winstate::set_stage(app, winstate::Stage::Dormant);
            }
            "pet" => {
                pet::toggle(app);
            }
            "quit" => {
                pet::flush(app);
                app.exit(0)
            }
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                let _ = winstate::toggle_focus(tray.app_handle());
            }
        });

    if let Some(icon) = app.default_window_icon().cloned() {
        builder = builder.icon(icon);
    }
    builder.build(app)?;
    Ok(())
}

pub fn run() {
    tauri::Builder::default()
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, _shortcut, event| {
                    if event.state() == ShortcutState::Pressed {
                        let _ = winstate::toggle_focus(app);
                    }
                })
                .build(),
        )
        .manage(Arc::new(Mutex::new(winstate::Runtime::default())))
        .invoke_handler(tauri::generate_handler![
            drag::bubble_drag_start,
            db_save_state,
            db_load_state,
            refresh_wallpaper,
            db::db_export,
            db::db_clear,
            window_state,
            set_pinned,
            set_passthrough,
            set_yield_fullscreen,
            reposition,
            gpu_probe,
            kill_process,
            power_plan_set,
            formula_convert,
            scan_dataset,
            env_snapshot,
            run_command,
            diag_note,
            pet::get_pet_settings,
            pet::set_pet_preference,
            pet::pet_push_state,
            pet::pet_set_enabled,
            pet::pet_toggle_enabled,
            pet::pet_reset_position,
            pet::open_pet_menu,
            pet::close_pet_menu,
        ])
        .setup(|app| {
            let handle: AppHandle = app.handle().clone();

            // 桌面宠物：先装配置，再按开关决定出场；键鼠钩子只读输入、不拦前台按键
            app.manage(pet::PetState::new(pet::load(&handle)));
            pet::boot(&handle);
            let pet_enabled = app.state::<pet::PetState>().input_enabled.clone();
            match pet::PetInput::start(handle.clone(), pet_enabled) {
                Ok(input) => {
                    let state = app.state::<pet::PetState>();
                    if let Ok(mut slot) = state.input.lock() {
                        *slot = Some(input);
                    }
                    diag("pet input hook started");
                }
                Err(err) => diag(&format!("pet input hook failed: {err}")),
            }

            // 布布拖拽后记住位置（拖拽中事件很密，写盘做了防抖）
            if let Some(pet) = app.get_webview_window(pet::PET) {
                let h = handle.clone();
                pet.on_window_event(move |event| {
                    if let WindowEvent::Moved(pos) = event {
                        pet::remember_position(&h, pos.x, pos.y);
                    }
                });
                let load_handle = handle.clone();
                let _ = load_handle;
            }

            // 气泡落位 → 显示（面板保持隐藏，等第一次 focus）
            if let Some(bubble) = app.get_webview_window(winstate::BUBBLE) {
                // Windows 对无边框窗口有最小跟踪尺寸（约 136×39），
                // 先设尺寸再算锚点，否则会按错误宽度落位。
                let _ = bubble.set_min_size(Some(tauri::LogicalSize::new(1.0, 1.0)));
                let _ = bubble.set_size(tauri::LogicalSize::new(96.0, 96.0));
                let _ = bubble.set_always_on_top(true);
                let _ = bubble.set_skip_taskbar(true);

                let u = match bubble.url() {
                    Ok(u) => u.to_string(),
                    Err(e) => format!("<err {e}>"),
                };
                diag(&format!("bubble url = {u}"));

                let _ = winstate::place_bubble_default(&handle);
                let res = bubble.show();
                diag(&format!(
                    "bubble show: res={:?} visible={:?}",
                    res,
                    bubble.is_visible()
                ));
                match bubble.outer_size() {
                    Ok(sz) => diag(&format!(
                        "bubble show ok: outer={}x{} scale={:?}",
                        sz.width,
                        sz.height,
                        bubble.scale_factor()
                    )),
                    Err(e) => diag(&format!("bubble outer_size err: {e}")),
                }
            }

            // Alt+Shift+Space：气泡 ↔ 面板
            let shortcut = Shortcut::new(Some(Modifiers::ALT | Modifiers::SHIFT), Code::Space);
            match app.global_shortcut().register(shortcut) {
                Ok(_) => diag("hotkey register ok: Alt+Shift+Space"),
                Err(err) => diag(&format!("hotkey register failed: {err}")),
            }

            if let Err(err) = build_tray(app) {
                eprintln!("托盘不可用：{err}");
            }

            // 配置里的 visible=false 在透明窗口上不一定被尊重，显式再收一次
            if let Some(panel) = app.get_webview_window(winstate::PANEL) {
                let _ = panel.hide();
                diag(&format!("panel hidden: visible={:?}", panel.is_visible()));
            }
            if let Some(notice) = app.get_webview_window(winstate::NOTICE) {
                let _ = notice.hide();
            }

            // 气泡可拖拽：页面 mousedown 唤起 bubble_drag_start，Rust 侧搬窗口
            diag(&format!("bubble drag ready: {:?}", drag::install(&handle)));

            // 面板失焦即收回（除非钉住）
            if let Some(panel) = app.get_webview_window(winstate::PANEL) {
                let h = handle.clone();
                panel.on_window_event(move |event| {
                    if let WindowEvent::Focused(false) = event {
                        winstate::on_panel_blur(&h);
                    }
                });
            }

            // 全屏让位
            winstate::spawn_fullscreen_watch(handle.clone());

            // 透明无边框窗偶发在首帧后丢掉 WS_VISIBLE：补一轮幂等重显，
            // 顺带把可见状态写进日志，方便日后定位。
            {
                let h = handle.clone();
                std::thread::spawn(move || {
                    for i in 0..6 {
                        std::thread::sleep(std::time::Duration::from_millis(400));
                        if let Some(b) = h.get_webview_window(winstate::BUBBLE) {
                            let _ = b.set_always_on_top(true);
                            let _ = b.show();
                            if i == 1 || i == 5 {
                                diag(&format!(
                                    "bubble recheck#{i}: visible={:?}",
                                    b.is_visible()
                                ));
                            }
                        }
                    }
                });
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("帘镜启动失败");
}
