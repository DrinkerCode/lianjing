//! 帘镜 · 桌面宠物（一二和布布）
//!
//! 一扇透明置顶窗口承载布布的 Canvas 画面，一个 Raw Input 线程把全局键鼠动作
//! 以 `pet-input` 事件推给它。宠物只读输入、不拦截，前台应用照常收到按键。
//!
//! 帘镜的状态（待办 / 专注 / 算力 / 久坐）通过 `pet_push_state` 推过去，
//! 由前端的 `lianjingBridge` 翻成它的待机演出，宠物于是成了工作台的状态显示器。

mod input;

pub use input::PetInput;

use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use tauri::{AppHandle, Emitter, EventTarget, Manager, PhysicalPosition, WebviewWindow};

pub const PET: &str = "pet";
const PET_W: f64 = 336.0;
const PET_H: f64 = 280.0;

// ---------------------------------------------------------------------------
// 配置
// ---------------------------------------------------------------------------
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PetPreferences {
    pub character: String,
    pub scale: f64,
    pub opacity: f64,
    pub always_on_top: bool,
    pub key_projection: bool,
    pub devices_face_pet: bool,
}

impl Default for PetPreferences {
    fn default() -> Self {
        Self {
            character: "一二".to_string(),
            scale: 1.0,
            opacity: 100.0,
            always_on_top: true,
            key_projection: false,
            devices_face_pet: false,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", default)]
pub struct PetConfig {
    pub preferences: PetPreferences,
    /// 是否启用布布（关闭后窗口不显示、钩子不跑）
    pub enabled: bool,
    /// 是否把全局键鼠动作推给它
    pub input_enabled: bool,
    pub autostart: bool,
    pub x: Option<i32>,
    pub y: Option<i32>,
}

impl Default for PetConfig {
    fn default() -> Self {
        Self {
            preferences: PetPreferences::default(),
            enabled: true,
            input_enabled: true,
            autostart: false,
            x: None,
            y: None,
        }
    }
}

pub struct PetState {
    pub config: Mutex<PetConfig>,
    /// 钩子线程无锁读取，避免每帧抢 Mutex
    pub input_enabled: Arc<AtomicBool>,
    /// 钩子线程句柄，随进程存活；放这里是为了能在关闭桌宠时停下来
    pub input: Mutex<Option<PetInput>>,
    /// 位置回写的节流时间戳
    pub last_save: Mutex<Option<std::time::Instant>>,
}

impl PetState {
    pub fn new(cfg: PetConfig) -> Self {
        Self {
            input_enabled: Arc::new(AtomicBool::new(cfg.enabled && cfg.input_enabled)),
            config: Mutex::new(cfg),
            input: Mutex::new(None),
            last_save: Mutex::new(None),
        }
    }
}

fn config_path(app: &AppHandle) -> Option<std::path::PathBuf> {
    app.path()
        .app_config_dir()
        .ok()
        .map(|d| d.join("pet.json"))
}

pub fn load(app: &AppHandle) -> PetConfig {
    let Some(path) = config_path(app) else {
        return PetConfig::default();
    };
    match std::fs::read_to_string(&path) {
        Ok(text) => serde_json::from_str(&text).unwrap_or_default(),
        Err(_) => PetConfig::default(),
    }
}

fn save(app: &AppHandle, cfg: &PetConfig) {
    let Some(path) = config_path(app) else { return };
    if let Some(dir) = path.parent() {
        let _ = std::fs::create_dir_all(dir);
    }
    if let Ok(text) = serde_json::to_string_pretty(cfg) {
        let _ = std::fs::write(path, text);
    }
}

// ---------------------------------------------------------------------------
// 窗口
// ---------------------------------------------------------------------------
fn pet_window(app: &AppHandle) -> Option<WebviewWindow> {
    app.get_webview_window(PET)
}

fn apply_preferences(app: &AppHandle, cfg: &PetConfig) {
    let Some(pet) = pet_window(app) else { return };
    let scale = cfg.preferences.scale.clamp(0.25, 1.5);
    let _ = pet.set_size(tauri::LogicalSize::new(PET_W * scale, PET_H * scale));
    let _ = pet.set_always_on_top(cfg.preferences.always_on_top);
}

/// 首次落位：记住的坐标优先，否则贴当前屏幕右下角，避开任务栏。
fn place(app: &AppHandle, cfg: &PetConfig) {
    let Some(pet) = pet_window(app) else { return };
    if let (Some(x), Some(y)) = (cfg.x, cfg.y) {
        let _ = pet.set_position(PhysicalPosition::new(x, y));
        return;
    }
    let Ok(Some(monitor)) = pet.current_monitor() else {
        return;
    };
    let size = monitor.size();
    let origin = monitor.position();
    let factor = monitor.scale_factor();
    let scale = cfg.preferences.scale.clamp(0.25, 1.5);
    let w = (PET_W * scale * factor) as i32;
    let h = (PET_H * scale * factor) as i32;
    let margin_x = (40.0 * factor) as i32;
    let margin_y = (72.0 * factor) as i32;
    let x = origin.x + size.width as i32 - w - margin_x;
    let y = origin.y + size.height as i32 - h - margin_y;
    let _ = pet.set_position(PhysicalPosition::new(x, y));
}

pub fn show(app: &AppHandle) {
    let state = app.state::<PetState>();
    let cfg = match state.inner().config.lock() {
        Ok(c) => c.clone(),
        Err(e) => e.into_inner().clone(),
    };
    if !cfg.enabled {
        hide(app);
        return;
    }
    state.inner().input_enabled.store(cfg.input_enabled, Ordering::Relaxed);
    apply_preferences(app, &cfg);
    place(app, &cfg);
    if let Some(pet) = pet_window(app) {
        let _ = pet.show();
    }
}

pub fn hide(app: &AppHandle) {
    let state = app.state::<PetState>();
    state.inner().input_enabled.store(false, Ordering::Relaxed);
    if let Some(pet) = pet_window(app) {
        let _ = pet.hide();
    }
}

/// 启动时按保存的配置决定是否让布布出场。
pub fn boot(app: &AppHandle) {
    let cfg = load(app);
    let enabled = cfg.enabled;
    {
        let state = app.state::<PetState>();
        if let Ok(mut guard) = state.inner().config.lock() {
            *guard = cfg;
        }
    }
    if enabled {
        show(app);
    } else {
        hide(app);
    }
}

// ---------------------------------------------------------------------------
// 命令：设置
// ---------------------------------------------------------------------------
#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PetSettingsDto {
    preferences: PetPreferences,
    input_enabled: bool,
    autostart: bool,
}

#[tauri::command]
pub fn get_pet_settings(state: tauri::State<'_, PetState>) -> PetSettingsDto {
    let cfg = match state.inner().config.lock() {
        Ok(c) => c.clone(),
        Err(e) => e.into_inner().clone(),
    };
    PetSettingsDto {
        preferences: cfg.preferences,
        input_enabled: cfg.input_enabled,
        autostart: cfg.autostart,
    }
}

#[tauri::command]
pub fn set_pet_preference(
    app: AppHandle,
    state: tauri::State<'_, PetState>,
    change: Value,
) -> Result<(), String> {
    let kind = change
        .get("kind")
        .and_then(Value::as_str)
        .ok_or_else(|| "缺少 kind".to_string())?;
    let value = change.get("value").cloned().unwrap_or(Value::Null);
    let mut cfg = match state.inner().config.lock() {
        Ok(c) => c,
        Err(e) => e.into_inner(),
    };
    match kind {
        "character" => {
            cfg.preferences.character = match value.as_str() {
                Some("布布") => "布布".to_string(),
                _ => "一二".to_string(),
            }
        }
        "scale" => cfg.preferences.scale = value.as_f64().unwrap_or(1.0).clamp(0.25, 1.5),
        "opacity" => cfg.preferences.opacity = value.as_f64().unwrap_or(100.0).clamp(20.0, 100.0),
        "alwaysOnTop" => cfg.preferences.always_on_top = value.as_bool().unwrap_or(true),
        "keyProjection" => cfg.preferences.key_projection = value.as_bool().unwrap_or(false),
        "devicesFacePet" => cfg.preferences.devices_face_pet = value.as_bool().unwrap_or(false),
        "autostart" => cfg.autostart = value.as_bool().unwrap_or(false),
        other => return Err(format!("未知的偏好：{other}")),
    }
    let snapshot = cfg.clone();
    drop(cfg);

    save(&app, &snapshot);
    apply_preferences(&app, &snapshot);
    let _ = app.emit_to(
        EventTarget::window(PET),
        "pet-preferences",
        snapshot.preferences.clone(),
    );
    Ok(())
}

#[tauri::command]
pub fn pet_set_enabled(app: AppHandle, on: bool) {
    set_enabled(&app, on);
}

#[tauri::command]
pub fn pet_toggle_enabled(app: AppHandle) -> bool {
    toggle(&app)
}

pub fn set_enabled(app: &AppHandle, on: bool) {
    {
        let state = app.state::<PetState>();
        let mut cfg = match state.inner().config.lock() {
            Ok(c) => c,
            Err(e) => e.into_inner(),
        };
        cfg.enabled = on;
        let snapshot = cfg.clone();
        drop(cfg);
        save(app, &snapshot);
    }
    if on {
        show(app);
    } else {
        hide(app);
    }
}

pub fn toggle(app: &AppHandle) -> bool {
    let state = app.state::<PetState>();
    let on = match state.inner().config.lock() {
        Ok(c) => !c.enabled,
        Err(e) => !e.into_inner().enabled,
    };
    set_enabled(app, on);
    on
}

pub fn is_enabled(app: &AppHandle) -> bool {
    let state = app.state::<PetState>();
    match state.inner().config.lock() {
        Ok(c) => c.enabled,
        Err(e) => e.into_inner().enabled,
    }
}

#[tauri::command]
pub fn pet_reset_position(app: AppHandle, state: tauri::State<'_, PetState>) {
    {
        let mut cfg = match state.inner().config.lock() {
            Ok(c) => c,
            Err(e) => e.into_inner(),
        };
        cfg.x = None;
        cfg.y = None;
        let snapshot = cfg.clone();
        drop(cfg);
        save(&app, &snapshot);
    }
    show(&app);
}

/// 拖拽结束由窗口 Moved 事件回写。拖拽期间事件很密，这里 600ms 防抖落盘。
pub fn remember_position(app: &AppHandle, x: i32, y: i32) {
    let state = app.state::<PetState>();
    let snapshot = {
        let mut cfg = match state.inner().config.lock() {
            Ok(c) => c,
            Err(e) => e.into_inner(),
        };
        if cfg.x == Some(x) && cfg.y == Some(y) {
            return;
        }
        cfg.x = Some(x);
        cfg.y = Some(y);
        cfg.clone()
    };
    let should_save = {
        let mut last = match state.inner().last_save.lock() {
            Ok(l) => l,
            Err(e) => e.into_inner(),
        };
        let now = std::time::Instant::now();
        match *last {
            Some(t) if now.duration_since(t) < std::time::Duration::from_millis(600) => false,
            _ => {
                *last = Some(now);
                true
            }
        }
    };
    if should_save {
        save(app, &snapshot);
    }
}

/// 退出前把最新位置写盘（防抖窗口可能刚好没到点）。
pub fn flush(app: &AppHandle) {
    let state = app.state::<PetState>();
    let snapshot = match state.inner().config.lock() {
        Ok(c) => c.clone(),
        Err(e) => e.into_inner().clone(),
    };
    save(app, &snapshot);
}

// ---------------------------------------------------------------------------
// 命令：与帘镜的桥
// ---------------------------------------------------------------------------
/// 帘镜把状态推给布布：{ mood, badge, detail, timerSec, todos }
#[tauri::command]
pub fn pet_push_state(app: AppHandle, state: Value) {
    let _ = app.emit_to(EventTarget::window(PET), "pet-state", state);
}

/// 布布右键：直接把帘镜面板叫出来（这就是「点宠物开工作台」）。
#[tauri::command]
pub fn open_pet_menu(app: AppHandle, _x: f64, _y: f64) -> Result<(), String> {
    crate::winstate::set_stage(&app, crate::winstate::Stage::Focus)
}

/// 前端关菜单时会带 action，帘镜不用独立菜单窗，这里保持兼容不做事。
#[tauri::command]
pub fn close_pet_menu(_action: Option<String>) {}
