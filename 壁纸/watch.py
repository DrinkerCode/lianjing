# -*- coding: utf-8 -*-
"""
帘镜 · 壁纸守护（后台常驻，无窗口）

盯着帘镜的数据库，待办/便签/台账/专注记录一变，就把壁纸重画一遍并替换桌面。

    pythonw 壁纸\\watch.py          # 后台常驻（开机自启走的就是它）
    python  壁纸\\watch.py --once   # 只跑一轮：立即重画 + 换壁纸

规则：
  * 只看"内容表"（todos / notes / clips / timer_records）。帘镜每 10 秒会写一次
    app_state 心跳，若把库文件 mtime 也算进去会一路误判，所以指纹里不含 mtime。
  * 内容变了 → 等 8 秒防抖再画；连续编辑超过 45 秒也强画一次，不会一直等下去。
  * 两次重绘之间至少间隔 60 秒，免得一张图还没画完下一张又来。
  * 没有变化 → 每 20 分钟刷一次，让 GPU 占用 / 时间 / 进度条不至于是过期数字。
  * 壁纸被别的程序换掉（Wallpaper Engine 之类）→ 自己抢回来。
"""
import argparse
import hashlib
import os
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import wallpaper as wl  # 复用生成 / 设置 / 备份逻辑

DB = os.environ.get("LIANJING_DB") or os.path.join(
    os.environ["APPDATA"], "com.huangyue.lianjing", "lianjing.db")
WLOG = os.path.join(HERE, "watch.log")
PID = os.environ.get("LIANJING_WATCH_PID") or os.path.join(HERE, "watch.pid")

POLL = 10            # 秒：多久查一次数据库
DEBOUNCE = 8         # 秒：变化后等多久再画
MAX_WAIT = 45        # 秒：一直在变也要强画一次
MIN_GAP = 60         # 秒：两次重绘的最小间隔
IDLE_REFRESH = 1200  # 秒：无变化时也定期刷新（20 分钟）

TABLES = ("todos", "notes", "clips", "timer_records")


def log(msg):
    line = "[%s] %s" % (time.strftime("%m-%d %H:%M:%S"), msg)
    try:
        with open(WLOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def signature():
    """内容指纹：只取真正会影响壁纸的那几张表的行内容。"""
    if not os.path.isfile(DB):
        return "no-db"
    try:
        con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=3)
        try:
            cur = con.cursor()
            h = hashlib.sha1()
            for t in TABLES:
                try:
                    # 整表按 rowid 取，别写死字段名：表结构改过也能跟得上
                    for row in cur.execute("SELECT * FROM %s ORDER BY rowid" % t):
                        h.update(repr(row).encode("utf-8"))
                except sqlite3.Error:
                    h.update(("<missing:%s>" % t).encode())
            return h.hexdigest()
        finally:
            con.close()
    except Exception as e:                      # 库正被写入 / 被锁
        return "err"


def repaint(why):
    w, h = wl.screen_size()
    t0 = time.time()
    png = wl.gen(w, h)
    wl.backup_once()
    wl.apply_wallpaper(png)
    log("重绘完成（%s，%dx%d，%.0fs）" % (why, w, h, time.time() - t0))


def one_shot():
    repaint("手动触发")
    return 0


def occupied_by_us():
    cur = wl.current_wallpaper() or ""
    return "帘镜壁纸" in cur and os.path.exists(cur)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    if a.once:
        return one_shot()

    # 单实例：pid 文件里的进程还活着就不再起第二个
    if os.path.isfile(PID):
        try:
            old = int(open(PID).read().strip())
            import ctypes
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, old)
            if handle:
                ctypes.windll.kernel32.CloseHandle(handle)
                log("已有守护进程在跑（pid %d），本次退出" % old)
                return 0
        except Exception:
            pass
    with open(PID, "w") as f:
        f.write(str(os.getpid()))

    log("壁纸守护启动（pid %d）" % os.getpid())

    last_sig = signature()
    last_paint = time.time()
    pending_sig, pending_at = None, 0.0

    if not occupied_by_us():
        log("桌面当前不是帘镜壁纸，先刷一次")
        try:
            repaint("启动对齐")
        except Exception as e:
            log("启动刷新失败：%r" % e)
        last_paint = time.time()

    while True:
        try:
            time.sleep(POLL)
            now = time.time()
            sig = signature()

            if sig != last_sig:
                last_sig = sig
                if not pending_sig:
                    log("检测到数据变化，%ds 后重绘" % DEBOUNCE)
                pending_sig = sig
                pending_at = pending_at or now

            want_paint = pending_sig and (
                now - pending_at >= DEBOUNCE or now - pending_at >= MAX_WAIT)

            if want_paint:
                if now - last_paint < MIN_GAP:
                    # 上一张刚画完，等间隔到了再说
                    if now - pending_at < MAX_WAIT:
                        continue
                pending_sig, pending_at = None, 0.0
                try:
                    repaint("待办/数据有更新")
                except Exception as e:
                    log("重绘失败：%r" % e)
                last_paint = time.time()
                continue

            if now - last_paint >= IDLE_REFRESH:
                try:
                    repaint("定时刷新")
                except Exception as e:
                    log("定时刷新失败：%r" % e)
                last_paint = time.time()
                continue

            if not occupied_by_us() and not pending_sig:
                log("壁纸被别的程序换掉了，重画并抢回来")
                try:
                    repaint("被替换后重占")
                except Exception as e:
                    log("重占失败：%r" % e)
                last_paint = time.time()

        except Exception as e:                  # 任何意外都不让守护进程死掉
            log("循环异常（已跳过）：%r" % e)
            time.sleep(POLL)


if __name__ == "__main__":
    sys.exit(main())
