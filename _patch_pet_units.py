import io

p = r"E:\01_项目\xmu\帘镜\app\src\styles\app.css"
s = io.open(p, encoding="utf-8").read()

s = s.replace(
    """.pet {
  position: relative;
  width: 100%;
  height: 100%;
  display: grid;
  place-items: center;
  --pet-size: 100%;
}""",
    """.pet {
  position: relative;
  width: 100%;
  height: 100%;
  display: grid;
  place-items: center;
  container-type: size;
  --pet-size: 100%;
}""",
    1,
)

s = s.replace(
    """  padding: 1.5px 7px 2px;
  border-radius: var(--pill);
  background: rgba(255, 255, 255, 0.96);
  border: 1.2px solid #4d92ee;
  box-shadow: 0 2px 6px rgba(14, 48, 92, 0.18);
  min-width: 36px;
}""",
    """  padding: 1.2cqw 6cqw 2cqw;
  border-radius: var(--pill);
  background: rgba(255, 255, 255, 0.96);
  border: 1.2cqw solid #4d92ee;
  box-shadow: 0 2px 6px rgba(14, 48, 92, 0.18);
  min-width: 38cqw;
}""",
    1,
)

s = s.replace(
    """  font: 700 9.5px/1.15 var(--font-sans);""",
    """  font: 700 10cqw/1.12 var(--font-sans);""",
    1,
)

s = s.replace(
    """  width: 100%;
  height: 2px;
  border-radius: 2px;
  background: #dce9fb;""",
    """  width: 100%;
  height: 2.2cqw;
  border-radius: 2px;
  background: #dce9fb;""",
    1,
)

s = s.replace(
    ".pet-bub.pb1 { left: 10%; bottom: 34%; width: 5px; height: 5px; animation-delay: 0.2s; }\n"
    ".pet-bub.pb2 { right: 8%; bottom: 42%; width: 4px; height: 4px; animation-delay: 2s; }\n"
    ".pet-bub.pb3 { left: 22%; bottom: 22%; width: 3.4px; height: 3.4px; animation-delay: 3.7s; }",
    ".pet-bub.pb1 { left: 8%; bottom: 36%; width: 5.4cqw; height: 5.4cqw; animation-delay: 0.2s; }\n"
    ".pet-bub.pb2 { right: 6%; bottom: 44%; width: 4.4cqw; height: 4.4cqw; animation-delay: 2s; }\n"
    ".pet-bub.pb3 { left: 20%; bottom: 24%; width: 3.6cqw; height: 3.6cqw; animation-delay: 3.7s; }",
    1,
)

s = s.replace(
    """  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--aqua);""",
    """  width: 9cqw;
  height: 9cqw;
  border-radius: 50%;
  background: var(--aqua);""",
    1,
)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("units ok")
