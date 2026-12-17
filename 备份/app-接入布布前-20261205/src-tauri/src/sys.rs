//! 系统能力：数据集体检、环境快照、快捷指令。
//!
//! 三件事都不引第三方重库：目录遍历用 std，PNG/JPEG 尺寸自己读文件头，
//! 环境信息靠 python -c 与 nvidia-smi，注册表只在取 Windows 版本时用一下。

use crate::proc;
use serde_json::{json, Value};
use std::collections::HashMap;
use std::fs;
use std::io::{Read, Seek, SeekFrom};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{SystemTime, UNIX_EPOCH};

const MAX_DEPTH: usize = 10;
const SKIP_DIRS: [&str; 4] = ["node_modules", "__pycache__", ".git", "site-packages"];

fn now_ms() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as i64)
        .unwrap_or(0)
}

// ---------------------------------------------------------------------------
// 数据集体检
// ---------------------------------------------------------------------------
fn read_dims(path: &Path) -> Option<(u32, u32)> {
    let ext = path
        .extension()
        .and_then(|e| e.to_str())
        .map(|e| e.to_lowercase())
        .unwrap_or_default();
    let mut file = fs::File::open(path).ok()?;
    match ext.as_str() {
        "png" => {
            let mut head = [0u8; 24];
            file.read_exact(&mut head).ok()?;
            let w = u32::from_be_bytes([head[16], head[17], head[18], head[19]]);
            let h = u32::from_be_bytes([head[20], head[21], head[22], head[23]]);
            Some((w, h))
        }
        "jpg" | "jpeg" => {
            let len = file.metadata().map(|m| m.len()).unwrap_or(0);
            let cap = len.min(512 * 1024);
            let mut buf = vec![0u8; cap as usize];
            file.read_exact(&mut buf).ok()?;
            let mut i = 2usize;
            while i + 9 < buf.len() {
                if buf[i] != 0xFF {
                    i += 1;
                    continue;
                }
                let marker = buf[i + 1];
                if (0xC0..=0xC3).contains(&marker) {
                    let h = u16::from_be_bytes([buf[i + 5], buf[i + 6]]) as u32;
                    let w = u16::from_be_bytes([buf[i + 7], buf[i + 8]]) as u32;
                    return Some((w, h));
                }
                if marker == 0xD8 || marker == 0xD9 || (0xD0..=0xD7).contains(&marker) {
                    i += 2;
                    continue;
                }
                let seg_len = u16::from_be_bytes([buf[i + 2], buf[i + 3]]) as usize;
                if seg_len < 2 {
                    break;
                }
                i += 2 + seg_len;
            }
            None
        }
        _ => {
            // BMP：偏移 18 起是宽高（小端，带符号）
            let mut head = [0u8; 26];
            file.seek(SeekFrom::Start(0)).ok()?;
            file.read_exact(&mut head).ok()?;
            if &head[0..2] == b"BM" {
                let w = i32::from_le_bytes([head[18], head[19], head[20], head[21]]) as u32;
                let h = i32::from_le_bytes([head[22], head[23], head[24], head[25]]).abs() as u32;
                if w > 0 && h > 0 {
                    return Some((w, h));
                }
            }
            None
        }
    }
}

fn digest(path: &Path, size: u64) -> u64 {
    use std::hash::{Hash, Hasher};
    let mut hasher = std::collections::hash_map::DefaultHasher::new();
    size.hash(&mut hasher);
    if let Ok(mut f) = fs::File::open(path) {
        let mut buf = [0u8; 4096];
        if let Ok(n) = f.read(&mut buf) {
            buf[..n].hash(&mut hasher);
        }
    }
    hasher.finish()
}

pub fn scan_dataset(input: &str) -> Result<Value, String> {
    let root = PathBuf::from(input.trim());
    if !root.exists() {
        return Err(format!("路径不存在：{}", root.display()));
    }
    if root.is_file() {
        return Err("请选择一个数据集目录，而不是单个文件".to_string());
    }

    let mut files = 0u64;
    let mut bytes = 0u64;
    let mut empty = 0u64;
    let mut exts: HashMap<String, u64> = HashMap::new();
    let mut seen: HashMap<u64, u64> = HashMap::new();
    let mut dup = 0u64;
    let mut min_edge = u32::MAX;
    let mut max_edge = 0u32;
    let mut images = 0u64;

    let mut stack: Vec<(PathBuf, usize)> = vec![(root.clone(), 0)];
    while let Some((dir, depth)) = stack.pop() {
        if depth > MAX_DEPTH {
            continue;
        }
        let entries = match fs::read_dir(&dir) {
            Ok(e) => e,
            Err(_) => continue,
        };
        for entry in entries.flatten() {
            let path = entry.path();
            let name = entry.file_name().to_string_lossy().to_string();
            let meta = match entry.metadata() {
                Ok(m) => m,
                Err(_) => continue,
            };
            if meta.is_dir() {
                if name.starts_with('.') || SKIP_DIRS.contains(&name.as_str()) {
                    continue;
                }
                stack.push((path, depth + 1));
                continue;
            }
            if !meta.is_file() {
                continue;
            }
            files += 1;
            bytes += meta.len();
            if meta.len() == 0 {
                empty += 1;
            }
            let ext = path
                .extension()
                .and_then(|e| e.to_str())
                .map(|e| format!(".{}", e.to_lowercase()))
                .unwrap_or_else(|| "(无扩展名)".to_string());
            *exts.entry(ext).or_insert(0) += 1;

            let key = digest(&path, meta.len());
            let cnt = seen.entry(key).or_insert(0);
            *cnt += 1;
            if *cnt > 1 {
                dup += 1;
            }

            if let Some((w, h)) = read_dims(&path) {
                if w > 0 && h > 0 {
                    images += 1;
                    min_edge = min_edge.min(w.min(h));
                    max_edge = max_edge.max(w.max(h));
                }
            }
        }
    }

    let mut ext_list: Vec<Value> = exts
        .into_iter()
        .map(|(ext, count)| json!({ "ext": ext, "count": count }))
        .collect();
    ext_list.sort_by(|a, b| {
        b["count"].as_u64().unwrap_or(0).cmp(&a["count"].as_u64().unwrap_or(0))
    });
    ext_list.truncate(8);

    Ok(json!({
        "path": root.display().to_string(),
        "files": files,
        "bytes": bytes,
        "exts": ext_list,
        "empty": empty,
        "minEdge": if images == 0 { 0 } else { min_edge },
        "maxEdge": max_edge,
        "dupRate": if files == 0 { 0.0 } else { (dup as f64 / files as f64 * 1000.0).round() / 1000.0 },
        "scannedAt": now_ms()
    }))
}

// ---------------------------------------------------------------------------
// 环境快照
// ---------------------------------------------------------------------------
fn windows_version() -> String {
    #[cfg(windows)]
    {
        use winreg::enums::HKEY_LOCAL_MACHINE;
        use winreg::RegKey;
        if let Ok(key) = RegKey::predef(HKEY_LOCAL_MACHINE)
            .open_subkey(r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
        {
            let name: String = key.get_value("ProductName").unwrap_or_default();
            let build: String = key.get_value("CurrentBuild").unwrap_or_default();
            let ubr: String = key.get_value("UBR").unwrap_or_default();
            if !name.is_empty() {
                return format!("{} · {}", name, if ubr.is_empty() { build } else { format!("{build}.{ubr}") });
            }
        }
    }
    std::env::consts::OS.to_string()
}

pub fn env_snapshot() -> Value {
    let py = proc::python().unwrap_or_default();

    let python_ver = {
        let mut c = Command::new(&py);
        c.arg("--version");
        proc::silent(&mut c);
        proc::capture(c, 8)
            .map(|(_, out)| out.trim().replace("Python ", ""))
            .unwrap_or_else(|_| "未检测到".to_string())
    };

    let (torch_ver, cuda_ver, gpu_from_torch) = {
        let probe = "import json,sys\n\
            try:\n import torch\n\
            d={'v':torch.__version__,'cuda':(torch.version.cuda or ''),'gpu':(torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')}\n\
            print(json.dumps(d))\n\
            except Exception:\n print(json.dumps({}))";
        let mut c = Command::new(&py);
        c.arg("-c").arg(probe);
        proc::silent(&mut c);
        match proc::capture(c, 25) {
            Ok((_, out)) => {
                match serde_json::from_str::<Value>(out.trim()) {
                    Ok(v) => (
                        v.get("v").and_then(|x| x.as_str()).unwrap_or("未安装").to_string(),
                        v.get("cuda").and_then(|x| x.as_str()).unwrap_or("—").to_string(),
                        v.get("gpu").and_then(|x| x.as_str()).unwrap_or("").to_string(),
                    ),
                    Err(_) => ("未安装".into(), "—".into(), String::new()),
                }
            }
            Err(_) => ("未安装".into(), "—".into(), String::new()),
        }
    };

    let (gpu_name, driver, vram) = {
        let mut c = Command::new("nvidia-smi");
        c.args([
            "--query-gpu=name,driver_version,memory.total",
            "--format=csv,noheader,nounits",
        ]);
        proc::silent(&mut c);
        match proc::capture(c, 8) {
            Ok((_, out)) if !out.trim().is_empty() => {
                let line = out.lines().next().unwrap_or("");
                let cells: Vec<&str> = line.split(',').map(|s| s.trim()).collect();
                let name = cells.first().copied().unwrap_or("").to_string();
                let drv = cells.get(1).copied().unwrap_or("").to_string();
                let mem = cells.get(2).copied().unwrap_or("");
                let mem = if mem.is_empty() { "—".to_string() } else { format!("{mem} MiB") };
                (name, drv, mem)
            }
            _ => ("未检测到".into(), "—".into(), "—".into()),
        }
    };

    let gpu = if gpu_from_torch.is_empty() { gpu_name } else { gpu_from_torch };

    json!({
        "python": python_ver,
        "torch": torch_ver,
        "cuda": cuda_ver,
        "driver": driver,
        "gpu": gpu,
        "vram": vram,
        "os": windows_version(),
        "capturedAt": now_ms()
    })
}

// ---------------------------------------------------------------------------
// 快捷指令
// ---------------------------------------------------------------------------
pub fn run_command(kind: &str, target: &str) -> Result<(), String> {
    let t = target.trim();
    if t.is_empty() {
        return Err("指令目标为空".to_string());
    }

    match kind {
        "app" => {
            let exe = t.trim_matches('"').to_string();
            Command::new(exe)
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .map(|_| ())
                .map_err(|e| format!("启动失败：{e}"))
        }
        "url" => {
            let mut c = Command::new("rundll32.exe");
            c.arg("url.dll,FileProtocolHandler").arg(t);
            proc::silent(&mut c);
            c.spawn().map(|_| ()).map_err(|e| format!("打开链接失败：{e}"))
        }
        "dir" => {
            Command::new("explorer")
                .arg(t)
                .spawn()
                .map(|_| ())
                .map_err(|e| format!("打开目录失败：{e}"))
        }
        "shell" => {
            let mut c = Command::new("cmd");
            c.args(["/C", t]).stdout(Stdio::null()).stderr(Stdio::null());
            proc::silent(&mut c);
            c.spawn().map(|_| ()).map_err(|e| format!("执行失败：{e}"))
        }
        other => Err(format!("未知指令类型：{other}")),
    }
}
