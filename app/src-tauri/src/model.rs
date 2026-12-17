//! 前后端共享的数据契约。
//!
//! 字段名与 `app/src/core/types.ts` 严格对齐（camelCase），
//! 未知字段一律用 `serde_json::Value` 兜住，避免前端加字段时整包写入失败。

use serde::{Deserialize, Serialize};
use serde_json::Value;

fn d_i64() -> i64 {
    0
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Todo {
    pub id: String,
    #[serde(default)]
    pub text: String,
    #[serde(default)]
    pub done: bool,
    #[serde(default)]
    pub priority: String,
    #[serde(default)]
    pub sort: i64,
    #[serde(default)]
    pub archived: bool,
    #[serde(default = "d_i64")]
    pub created_at: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Note {
    pub id: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub body: String,
    #[serde(default)]
    pub font: String,
    #[serde(default = "d_i64")]
    pub updated_at: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Clip {
    pub id: String,
    #[serde(rename = "type", default)]
    pub kind: String,
    #[serde(default)]
    pub text: String,
    #[serde(default)]
    pub hash: String,
    #[serde(default)]
    pub pinned: bool,
    #[serde(default = "d_i64")]
    pub created_at: i64,
    #[serde(default)]
    pub chars: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Command {
    pub id: String,
    #[serde(default)]
    pub name: String,
    #[serde(default)]
    pub keywords: String,
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub target: String,
    #[serde(default)]
    pub uses: i64,
    #[serde(default)]
    pub pinned: bool,
    #[serde(default)]
    pub valid: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Run {
    pub id: String,
    #[serde(default)]
    pub name: String,
    #[serde(default)]
    pub model: String,
    #[serde(default)]
    pub dataset: String,
    #[serde(default)]
    pub lr: String,
    #[serde(default)]
    pub batch: String,
    #[serde(default)]
    pub epochs: String,
    #[serde(default)]
    pub metric: String,
    #[serde(default)]
    pub best: String,
    #[serde(default)]
    pub status: String,
    #[serde(default)]
    pub note: String,
    #[serde(default = "d_i64")]
    pub started_at: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TimerRec {
    pub id: String,
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub preset_min: i64,
    #[serde(default)]
    pub actual_sec: i64,
    #[serde(default = "d_i64")]
    pub started_at: i64,
    #[serde(default = "d_i64")]
    pub ended_at: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Notice {
    pub id: String,
    #[serde(default)]
    pub kind: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub text: String,
}

/// 落盘的整包状态。UI 态（面板开合、提示条）不入库，只存业务数据。
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PersistedState {
    #[serde(default)]
    pub settings: Value,
    #[serde(default)]
    pub todos: Vec<Todo>,
    #[serde(default)]
    pub notes: Vec<Note>,
    #[serde(default)]
    pub clips: Vec<Clip>,
    #[serde(default)]
    pub commands: Vec<Command>,
    #[serde(default)]
    pub runs: Vec<Run>,
    #[serde(default)]
    pub timer_records: Vec<TimerRec>,
    #[serde(default)]
    pub notices: Vec<Notice>,
}

/// 算力采集结果（对应前端 GpuSample）。
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GpuSample {
    pub name: String,
    pub driver: String,
    pub mem_total: f64,
    pub mem_used: f64,
    pub util: f64,
    pub temp: f64,
    pub hot: f64,
    pub power: f64,
    pub clk: f64,
    #[serde(default)]
    pub cpu_temp: Option<f64>,
    #[serde(default)]
    pub cpu_load: f64,
    #[serde(default)]
    pub ram_used: f64,
    #[serde(default)]
    pub ram_total: f64,
    #[serde(default)]
    pub procs: Vec<GpuProc>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GpuProc {
    pub pid: u32,
    #[serde(default)]
    pub mem: f64,
    #[serde(default)]
    pub name: String,
    #[serde(default)]
    pub cmd: String,
}
