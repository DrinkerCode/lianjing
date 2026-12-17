import os, sqlite3, traceback

p = os.path.join(os.environ["APPDATA"], "com.huangyue.lianjing", "lianjing.db")
print("path", p, os.path.exists(p), os.path.getsize(p))
try:
    c = sqlite3.connect(p)
    rows = list(c.execute(
        "select text, done, priority, created_at from todos where archived=0 "
        "order by done asc, case priority when 'high' then 0 when 'mid' then 1 else 2 end, sort asc, created_at asc"
    ))
    print("rows", len(rows))
    print(rows[:3])
except Exception:
    traceback.print_exc()
