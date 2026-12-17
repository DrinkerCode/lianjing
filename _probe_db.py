import sqlite3, json

p = r"C:\Users\Administrator\AppData\Roaming\com.huangyue.lianjing\lianjing.db"
c = sqlite3.connect(p)
for row in c.execute("select type,name,sql from sqlite_master"):
    print(row[0], row[1])
    print((row[2] or "")[:400])
    print("-----")

for (name,) in c.execute("select name from sqlite_master where type='table'"):
    try:
        n = c.execute(f"select count(*) from {name}").fetchone()[0]
        print(name, "rows=", n)
    except Exception as e:
        print(name, "err", e)
