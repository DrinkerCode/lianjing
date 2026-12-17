//! 本地存储：单文件 SQLite（WAL），七张表，可导出可清除。
//!
//! 前端只发一整包 JSON（`db_save_state`），这里拆成业务表落库，
//! 同时保留 `app_state` 快照作整包恢复；查询与导出都走 SQL，不依赖前端内存。

use crate::model::{Clip, Command, Note, Notice, PersistedState, Run, TimerRec, Todo};
use rusqlite::{params, Connection};
use serde_json::Value;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::{AppHandle, Manager};

const SCHEMA: &str = r#"
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS todos (
  id TEXT PRIMARY KEY, text TEXT NOT NULL DEFAULT '', done INTEGER NOT NULL DEFAULT 0,
  priority TEXT NOT NULL DEFAULT 'mid', sort INTEGER NOT NULL DEFAULT 0,
  archived INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS notes (
  id TEXT PRIMARY KEY, title TEXT NOT NULL DEFAULT '', body TEXT NOT NULL DEFAULT '',
  font TEXT NOT NULL DEFAULT 'serif', updated_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS clips (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'text', text TEXT NOT NULL DEFAULT '',
  hash TEXT NOT NULL DEFAULT '', pinned INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL DEFAULT 0, chars INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS commands (
  id TEXT PRIMARY KEY, name TEXT NOT NULL DEFAULT '', keywords TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL DEFAULT 'shell', target TEXT NOT NULL DEFAULT '',
  uses INTEGER NOT NULL DEFAULT 0, pinned INTEGER NOT NULL DEFAULT 0,
  valid INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY, name TEXT NOT NULL DEFAULT '', model TEXT NOT NULL DEFAULT '',
  dataset TEXT NOT NULL DEFAULT '', lr TEXT NOT NULL DEFAULT '', batch TEXT NOT NULL DEFAULT '',
  epochs TEXT NOT NULL DEFAULT '', metric TEXT NOT NULL DEFAULT '', best TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'running', note TEXT NOT NULL DEFAULT '',
  started_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS timer_records (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'pomodoro', preset_min INTEGER NOT NULL DEFAULT 25,
  actual_sec INTEGER NOT NULL DEFAULT 0, started_at INTEGER NOT NULL DEFAULT 0,
  ended_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS notices (
  id TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'info', title TEXT NOT NULL DEFAULT '',
  text TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS app_state (
  id INTEGER PRIMARY KEY CHECK (id = 1), json TEXT NOT NULL, updated_at INTEGER NOT NULL
);
"#;

fn now_ms() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as i64)
        .unwrap_or(0)
}

pub fn db_path(app: &AppHandle) -> PathBuf {
    let dir = app
        .path()
        .app_data_dir()
        .unwrap_or_else(|_| PathBuf::from("."));
    let _ = std::fs::create_dir_all(&dir);
    dir.join("lianjing.db")
}

pub fn open(app: &AppHandle) -> Result<Connection, String> {
    let conn = Connection::open(db_path(app)).map_err(|e| format!("打开数据库失败：{e}"))?;
    conn.execute_batch(SCHEMA)
        .map_err(|e| format!("建表失败：{e}"))?;
    Ok(conn)
}

/// 整包写入：解析失败直接报错，不做半截落库。
pub fn save(app: &AppHandle, json: &str) -> Result<(), String> {
    let state: PersistedState =
        serde_json::from_str(json).map_err(|e| format!("状态 JSON 解析失败：{e}"))?;
    let mut conn = open(app)?;
    let tx = conn.transaction().map_err(|e| e.to_string())?;

    tx.execute("DELETE FROM todos", []).map_err(|e| e.to_string())?;
    tx.execute("DELETE FROM notes", []).map_err(|e| e.to_string())?;
    tx.execute("DELETE FROM clips", []).map_err(|e| e.to_string())?;
    tx.execute("DELETE FROM commands", []).map_err(|e| e.to_string())?;
    tx.execute("DELETE FROM runs", []).map_err(|e| e.to_string())?;
    tx.execute("DELETE FROM timer_records", []).map_err(|e| e.to_string())?;
    tx.execute("DELETE FROM notices", []).map_err(|e| e.to_string())?;

    for t in &state.todos {
        tx.execute(
            "INSERT OR REPLACE INTO todos (id,text,done,priority,sort,archived,created_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7)",
            params![t.id, t.text, t.done as i32, t.priority, t.sort, t.archived as i32, t.created_at],
        )
        .map_err(|e| e.to_string())?;
    }
    for n in &state.notes {
        tx.execute(
            "INSERT OR REPLACE INTO notes (id,title,body,font,updated_at) VALUES (?1,?2,?3,?4,?5)",
            params![n.id, n.title, n.body, n.font, n.updated_at],
        )
        .map_err(|e| e.to_string())?;
    }
    for c in &state.clips {
        tx.execute(
            "INSERT OR REPLACE INTO clips (id,kind,text,hash,pinned,created_at,chars)
             VALUES (?1,?2,?3,?4,?5,?6,?7)",
            params![c.id, c.kind, c.text, c.hash, c.pinned as i32, c.created_at, c.chars],
        )
        .map_err(|e| e.to_string())?;
    }
    for c in &state.commands {
        tx.execute(
            "INSERT OR REPLACE INTO commands (id,name,keywords,kind,target,uses,pinned,valid)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8)",
            params![c.id, c.name, c.keywords, c.kind, c.target, c.uses, c.pinned as i32, c.valid as i32],
        )
        .map_err(|e| e.to_string())?;
    }
    for r in &state.runs {
        tx.execute(
            "INSERT OR REPLACE INTO runs
             (id,name,model,dataset,lr,batch,epochs,metric,best,status,note,started_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12)",
            params![
                r.id, r.name, r.model, r.dataset, r.lr, r.batch, r.epochs, r.metric, r.best,
                r.status, r.note, r.started_at
            ],
        )
        .map_err(|e| e.to_string())?;
    }
    for t in &state.timer_records {
        tx.execute(
            "INSERT OR REPLACE INTO timer_records
             (id,kind,preset_min,actual_sec,started_at,ended_at) VALUES (?1,?2,?3,?4,?5,?6)",
            params![t.id, t.kind, t.preset_min, t.actual_sec, t.started_at, t.ended_at],
        )
        .map_err(|e| e.to_string())?;
    }
    for n in &state.notices {
        tx.execute(
            "INSERT OR REPLACE INTO notices (id,kind,title,text) VALUES (?1,?2,?3,?4)",
            params![n.id, n.kind, n.title, n.text],
        )
        .map_err(|e| e.to_string())?;
    }

    tx.execute(
        "INSERT OR REPLACE INTO app_state (id, json, updated_at) VALUES (1, ?1, ?2)",
        params![json, now_ms()],
    )
    .map_err(|e| e.to_string())?;
    tx.commit().map_err(|e| e.to_string())?;
    Ok(())
}

/// 读回整包状态；没有记录时返回 None，前端回落 localStorage / 默认值。
pub fn load(app: &AppHandle) -> Result<Option<String>, String> {
    let conn = open(app)?;
    let mut stmt = conn
        .prepare("SELECT json FROM app_state WHERE id = 1")
        .map_err(|e| e.to_string())?;
    let mut rows = stmt.query([]).map_err(|e| e.to_string())?;
    match rows.next().map_err(|e| e.to_string())? {
        Some(row) => Ok(Some(row.get::<_, String>(0).map_err(|e| e.to_string())?)),
        None => Ok(None),
    }
}

/// 导出：把整包状态写到用户指定路径（前端设置页「导出」按钮用）。
#[tauri::command]
pub fn db_export(app: AppHandle, path: String) -> Result<String, String> {
    let json = load(&app)?.unwrap_or_else(|| "{}".to_string());
    std::fs::write(&path, json).map_err(|e| format!("写入失败：{e}"))?;
    Ok(path)
}

/// 清除：删库重建，用于「一键清除本地数据」（FR-SET-06）。
#[tauri::command]
pub fn db_clear(app: AppHandle) -> Result<(), String> {
    let path = db_path(&app);
    for suffix in ["", "-wal", "-shm"] {
        let p = PathBuf::from(format!("{}{}", path.display(), suffix));
        if p.exists() {
            std::fs::remove_file(&p).map_err(|e| format!("删除失败：{e}"))?;
        }
    }
    let _ = open(&app)?;
    Ok(())
}

#[allow(dead_code)]
pub fn table_counts(app: &AppHandle) -> Result<Value, String> {
    let conn = open(app)?;
    let mut map = serde_json::Map::new();
    for table in ["todos", "notes", "clips", "commands", "runs", "timer_records", "notices"] {
        let n: i64 = conn
            .query_row(&format!("SELECT COUNT(*) FROM {table}"), [], |r| r.get(0))
            .unwrap_or(0);
        map.insert(table.to_string(), Value::from(n));
    }
    Ok(Value::Object(map))
}

/// 供强类型表写入用的显式导入（避免 unused import 警告）。
#[allow(dead_code)]
fn _type_guard(_: &Todo, _: &Note, _: &Clip, _: &Command, _: &Run, _: &TimerRec, _: &Notice) {}
