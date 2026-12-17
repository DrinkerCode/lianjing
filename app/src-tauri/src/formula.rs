//! 公式出图：迁移自旧工具「Visio 公式助手」。
//!
//! 旧版是一个 PyQt5 悬浮窗 + 两个 bat。这里把「渲染 → 抠透明 → 落盘 → 写剪贴板」
//! 的整条链路保留在 `tools/formula/formula_convert.py`，帘镜只负责触发和展示：
//! 用户复制公式后点一次按钮，拿回 dataUrl 做预览、拿回 pngPath 归档。

use crate::proc;
use serde_json::Value;
use std::process::Command;
use tauri::AppHandle;

const BEGIN: &str = "<<<LJ>>>";
const END: &str = "<<<END>>>";

pub fn convert(app: &AppHandle, dpi: f64, light_to_dark: bool) -> Result<Value, String> {
    let script = proc::tool_file(app, "formula/formula_convert.py")?;
    let py = proc::python()?;

    let mut cmd = Command::new(py);
    cmd.arg(&script)
        .arg("--dpi")
        .arg(format!("{:.0}", dpi))
        .arg("--json");
    if !light_to_dark {
        cmd.arg("--light-to-dark").arg("false");
    }
    proc::silent(&mut cmd);

    let (_status, out) = proc::capture(cmd, 30)?;

    let payload = extract(&out).ok_or_else(|| {
        let chars: Vec<char> = out.chars().collect();
        let tail: String = chars.iter().rev().take(300).rev().collect();
        format!("转换脚本没有返回结果：{}", tail.trim())
    })?;

    let value: Value =
        serde_json::from_str(&payload).map_err(|e| format!("返回结果不是合法 JSON：{e}"))?;

    if value.get("ok").and_then(|v| v.as_bool()) == Some(false) {
        let note = value.get("note").and_then(|v| v.as_str()).unwrap_or("转换失败");
        return Err(note.to_string());
    }
    Ok(value)
}

fn extract(raw: &str) -> Option<String> {
    if let (Some(s), Some(e)) = (raw.find(BEGIN), raw.rfind(END)) {
        let from = s + BEGIN.len();
        if from <= e {
            return Some(raw[from..e].trim().to_string());
        }
    }
    let trimmed = raw.trim();
    if trimmed.starts_with('{') {
        return Some(trimmed.to_string());
    }
    None
}
