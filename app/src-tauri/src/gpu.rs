//! 算力看板：迁移自旧工具「GPU监控工作台」。
//!
//! 旧版是 PyQt5 常驻窗口，这里只保留采集与两个动作（结束进程、切电源计划），
//! 采集交给 `tools/gpu/gpu_probe.py`，窗口和呈现全部由帘镜前端负责。

use crate::proc;
use serde_json::{json, Value};
use std::process::Command;
use tauri::AppHandle;

const HIGH_PERF: &str = "8c5e7fda-e8bf-4a96-9a85-a6e23c8c635c";
/// 标准「平衡」计划；部分机器上这个名字被自定义方案替代，故再留一个旧工具用过的 GUID
const BALANCED: &str = "381b4222-f694-41f0-9685-ff5bb260df2e";
const BALANCED_ALT: &str = "c24e02e9-f421-4682-9ee0-cb06690a5c5d";

pub fn probe(app: &AppHandle) -> Result<Value, String> {
    let script = proc::tool_file(app, "gpu/gpu_probe.py")?;
    let py = proc::python()?;
    let mut cmd = Command::new(py);
    cmd.arg(&script);
    proc::silent(&mut cmd);
    let (ok, out) = proc::capture(cmd, 12)?;

    let text = out.trim();
    if text.is_empty() {
        return Err("采集脚本没有输出".to_string());
    }
    let value: Value = serde_json::from_str(text).map_err(|e| {
        let head: String = text.chars().take(200).collect();
        format!("采集结果不是合法 JSON：{e}；原始输出：{head}")
    })?;

    if value.get("ok").and_then(|v| v.as_bool()) == Some(false) {
        let note = value
            .get("note")
            .and_then(|v| v.as_str())
            .unwrap_or("采集失败");
        return Err(note.to_string());
    }
    if !ok {
        // 退出码非 0 但拿到了数据（例如只读部分字段）也算可显示，交给前端判断
        eprintln!("gpu_probe 退出异常，仍返回数据");
    }
    Ok(value)
}

pub fn kill_process(pid: u32) -> Result<(), String> {
    if pid == 0 {
        return Err("PID 无效".to_string());
    }
    let pid_text = pid.to_string();
    let mut cmd = Command::new("taskkill");
    cmd.args(["/PID", pid_text.as_str(), "/T", "/F"]);
    proc::silent(&mut cmd);
    let (ok, out) = proc::capture(cmd, 8)?;
    if ok {
        Ok(())
    } else {
        Err(format!("结束进程失败：{}", out.trim()))
    }
}

/// 切换电源计划，返回当前生效的计划标识（`high` / `bal`）。
pub fn set_power_plan(plan: &str) -> Result<Value, String> {
    let guid = match plan {
        "high" | "高性能" => HIGH_PERF,
        "bal" | "平衡" => BALANCED,
        other => {
            return Err(format!("未知电源计划：{other}"));
        }
    };
    let mut cmd = Command::new("powercfg");
    cmd.args(["/setactive", guid]);
    proc::silent(&mut cmd);
    let (mut ok, mut out) = proc::capture(cmd, 8)?;
    if !ok && guid == BALANCED {
        // 该机器没有标准平衡计划，退回旧工具记录的 GUID 再试一次
        let mut alt = Command::new("powercfg");
        alt.args(["/setactive", BALANCED_ALT]);
        proc::silent(&mut alt);
        let (ok2, out2) = proc::capture(alt, 8)?;
        ok = ok2;
        out = out2;
    }
    if !ok {
        return Err(format!("切换失败：{}", out.trim()));
    }

    let mut q = Command::new("powercfg");
    q.arg("/getactivescheme");
    proc::silent(&mut q);
    let (_ok, text) = proc::capture(q, 8)?;
    let active = if text.to_lowercase().contains(HIGH_PERF) {
        "high"
    } else {
        "bal"
    };
    Ok(json!({ "active": active }))
}
