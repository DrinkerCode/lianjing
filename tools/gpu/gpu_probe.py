# -*- coding: utf-8 -*-
"""帘镜 · 算力看板的后端采集入口。

把旧工具「GPU监控工作台」里的 nvidia-smi / CIM 采集逻辑重写成一次性的
JSON 打印器：不常驻、不开窗、没有 GUI，由帘镜面板按需调用（默认 2s 一次）。

    python gpu_probe.py            # 打印一段 JSON
    python gpu_probe.py --pretty    # 人读模式，调试用

字段与前端 core/types.ts 的 GpuSample 一一对应（camelCase）。
退出码：0 成功 / 1 找不到 nvidia-smi / 2 其它错误。
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000
TIMEOUT = 8

GPU_FIELDS = [
    "name", "driver_version", "memory.total", "memory.used", "memory.free",
    "utilization.gpu", "temperature.gpu", "temperature.memory",
    "power.draw", "clocks.sm",
]


def run(cmd: list[str], timeout: float = TIMEOUT) -> str:
    proc = subprocess.run(cmd, capture_output=True, timeout=timeout,
                          creationflags=CREATE_NO_WINDOW)
    out = proc.stdout.decode("utf-8", "replace").strip()
    if not out:
        out = proc.stderr.decode("mbcs", "replace").strip()
    return out


def smi_exe() -> str | None:
    found = shutil.which("nvidia-smi")
    if found:
        return found
    for cand in (
        os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvidia-smi.exe"),
        r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
    ):
        if os.path.isfile(cand):
            return cand
    return None


def num(value: str, default: float = 0.0) -> float:
    try:
        v = value.strip()
        if v.lower() in ("n/a", "[not supported]", "[n/a]", ""):
            return default
        return float(v.replace("W", "").replace("MiB", "").replace("MHz", "").strip())
    except (TypeError, ValueError):
        return default


def probe_gpu(exe: str) -> dict:
    raw = run([exe, "--query-gpu=" + ",".join(GPU_FIELDS), "--format=csv,noheader,nounits"])
    if not raw:
        raise RuntimeError("nvidia-smi 没有返回数据")
    cells = [c.strip() for c in raw.splitlines()[0].split(",")]
    if len(cells) < len(GPU_FIELDS):
        raise RuntimeError("nvidia-smi 返回字段不足：%s" % raw)

    def at(name: str) -> str:
        return cells[GPU_FIELDS.index(name)]

    mem_total = num(at("memory.total"))
    mem_used = num(at("memory.used"))
    return {
        "name": at("name"),
        "driver": at("driver_version"),
        "memTotal": mem_total,
        "memUsed": mem_used,
        "util": num(at("utilization.gpu")),
        "temp": num(at("temperature.gpu")),
        "hot": num(at("temperature.memory"), num(at("temperature.gpu"))),
        "power": round(num(at("power.draw")), 1),
        "clk": num(at("clocks.sm")),
    }


def probe_procs(exe: str) -> list[dict]:
    raw = run([exe, "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"])
    rows = []
    for line in raw.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2 or not parts[0].isdigit():
            continue
        rows.append({"pid": int(parts[0]), "mem": num(parts[1])})
    if not rows:
        return []

    pids = ",".join(str(r["pid"]) for r in rows)
    script = (
        "$ids=@(%s);"
        "Get-CimInstance Win32_Process | Where-Object { $ids -contains $_.ProcessId } | "
        "Select-Object ProcessId,Name,CommandLine | ConvertTo-Json -Compress"
    ) % pids
    detail = {}
    try:
        out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script])
        if out:
            data = json.loads(out)
            if isinstance(data, dict):
                data = [data]
            for item in data:
                pid = int(item.get("ProcessId", 0))
                detail[pid] = (item.get("Name") or "", item.get("CommandLine") or "")
    except Exception:  # noqa: BLE001 - 进程信息属于锦上添花
        pass

    for row in rows:
        name, cmd = detail.get(row["pid"], ("", ""))
        row["name"] = name or "python.exe"
        row["cmd"] = (cmd or "").strip()

    # WDDM 驱动下 nvidia-smi 会把若干 0 MiB 的桌面进程也列进来，
    # 它们对「谁在跑训练」没有意义，只保留真正占到显存的那些。
    rows = [r for r in rows if r["mem"] >= 1 or "python" in r["name"].lower()]
    rows.sort(key=lambda r: r["mem"], reverse=True)
    return rows[:6]


def probe_system() -> dict:
    """CPU 负载 / CPU 温度 / 内存，一次性走 PowerShell CIM。"""
    script = (
        "$cpu=Get-CimInstance Win32_Processor;"
        "$load=[int](($cpu|Measure-Object -Property LoadPercentage -Average).Average);"
        "$temp=$null;"
        "try{$t=Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
        "-ErrorAction Stop;$temp=[math]::Round((($t|Measure-Object -Property CurrentTemperature "
        "-Average).Average)/10.0-273.15,0)}catch{};"
        "[pscustomobject]@{load=$load;temp=$temp}|ConvertTo-Json -Compress"
    )
    result = {"cpuLoad": 0.0, "cpuTemp": None}
    try:
        out = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script])
        if out:
            data = json.loads(out)
            result["cpuLoad"] = float(data.get("load") or 0)
            t = data.get("temp")
            result["cpuTemp"] = float(t) if t not in (None, "") else None
    except Exception:  # noqa: BLE001
        pass
    return result


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def probe_ram() -> tuple[float, float]:
    """返回 (已用 GB, 总量 GB)，不依赖 psutil。"""
    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
        return 0.0, 0.0
    total = stat.ullTotalPhys / (1024 ** 3)
    used = (stat.ullTotalPhys - stat.ullAvailPhys) / (1024 ** 3)
    return round(used, 2), round(total, 1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="帘镜 · 算力采集")
    ap.add_argument("--pretty", action="store_true", help="人读输出")
    args = ap.parse_args(argv)

    exe = smi_exe()
    if not exe:
        payload = {"ok": False, "note": "未找到 nvidia-smi，请安装 NVIDIA 驱动"}
        sys.stdout.write(json.dumps(payload, ensure_ascii=False))
        return 1

    try:
        gpu = probe_gpu(exe)
        procs = probe_procs(exe)
        sysinfo = probe_system()
        ram_used, ram_total = probe_ram()
        payload = {
            "ok": True,
            "name": gpu["name"],
            "driver": gpu["driver"],
            "memTotal": gpu["memTotal"],
            "memUsed": gpu["memUsed"],
            "util": gpu["util"],
            "temp": gpu["temp"],
            "hot": gpu["hot"],
            "power": gpu["power"],
            "clk": gpu["clk"],
            "cpuTemp": sysinfo["cpuTemp"],
            "cpuLoad": sysinfo["cpuLoad"],
            "ramUsed": ram_used,
            "ramTotal": ram_total,
            "procs": procs,
        }
        text = json.dumps(payload, ensure_ascii=False, indent=2 if args.pretty else None)
        sys.stdout.write(text)
        return 0
    except Exception as exc:  # noqa: BLE001 - 采集失败要让面板能显示原因
        sys.stdout.write(json.dumps({"ok": False, "note": "%s: %s" % (type(exc).__name__, exc)},
                                    ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
