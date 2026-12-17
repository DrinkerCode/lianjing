//! 子进程调用（带超时）与资源路径解析。
//!
//! 所有外部依赖（nvidia-smi、python 脚本、powercfg）都从这里出去：
//! 统一隐藏控制台窗口、统一超时，避免一次卡死拖住 UI 线程。

use std::path::PathBuf;
use std::process::Command;
use std::sync::mpsc;
use std::time::Duration;
use tauri::{AppHandle, Manager};

#[cfg(windows)]
use std::os::windows::process::CommandExt;

pub const CREATE_NO_WINDOW: u32 = 0x0800_0000;

pub fn silent(cmd: &mut Command) -> &mut Command {
    #[cfg(windows)]
    {
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    cmd
}

/// 跑一条命令并收集 stdout+stderr；超时返回 Err，进程不被强杀（Windows 上够用了）。
pub fn capture(cmd: Command, secs: u64) -> Result<(bool, String), String> {
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        let mut cmd = cmd;
        let out = cmd.output();
        let _ = tx.send(out);
    });
    match rx.recv_timeout(Duration::from_secs(secs)) {
        Ok(Ok(out)) => {
            let mut text = String::from_utf8_lossy(&out.stdout).to_string();
            if text.trim().is_empty() {
                text = String::from_utf8_lossy(&out.stderr).to_string();
            }
            Ok((out.status.success(), text))
        }
        Ok(Err(e)) => Err(format!("启动失败：{e}")),
        Err(_) => Err(format!("执行超时（>{secs}s）")),
    }
}

/// 找 python：环境变量 → PATH 里的 python / python3 → 常见安装位置。
pub fn python() -> Result<String, String> {
    use std::sync::OnceLock;
    static CACHE: OnceLock<Option<String>> = OnceLock::new();

    let found = CACHE.get_or_init(|| {
        if let Ok(p) = std::env::var("LIANJING_PYTHON") {
            if PathBuf::from(&p).exists() {
                return Some(p);
            }
        }
        for cand in ["python", "python3"] {
            let mut c = Command::new(cand);
            c.arg("--version");
            silent(&mut c);
            if let Ok(out) = c.output() {
                if out.status.success() {
                    return Some(cand.to_string());
                }
            }
        }
        for cand in [
            r"C:\Program Files\Python312\python.exe",
            r"C:\Program Files\Python311\python.exe",
            r"C:\Program Files\Python310\python.exe",
        ] {
            if PathBuf::from(cand).exists() {
                return Some(cand.to_string());
            }
        }
        None
    });

    found.clone().ok_or_else(|| "未找到 python，可设置环境变量 LIANJING_PYTHON 指向解释器".to_string())
}

/// 定位随包分发的 python 脚本：随包资源 → 开发期工程目录 → 可执行文件旁。
pub fn tool_file(app: &AppHandle, rel: &str) -> Result<PathBuf, String> {
    let mut candidates: Vec<PathBuf> = Vec::new();

    if let Ok(dir) = app.path().resource_dir() {
        candidates.push(dir.join("tools").join(rel));
        candidates.push(dir.join("_up_").join("tools").join(rel));
        candidates.push(dir.join(rel));
    }
    // 开发期：src-tauri 的上一级的上一级就是工程根
    let manifest = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    candidates.push(manifest.join("..").join("..").join("tools").join(rel));
    candidates.push(manifest.join("..").join("tools").join(rel));
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            candidates.push(dir.join("tools").join(rel));
        }
    }

    for c in &candidates {
        if c.exists() {
            return Ok(c.clone());
        }
    }
    Err(format!(
        "找不到脚本 {rel}；已查找：{}",
        candidates
            .iter()
            .map(|p| p.display().to_string())
            .collect::<Vec<_>>()
            .join(" | ")
    ))
}
