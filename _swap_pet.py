import io

def patch(path, pairs):
    s = io.open(path, encoding="utf-8").read()
    for old, new in pairs:
        if old not in s:
            raise SystemExit(f"missing in {path}: {old[:40]}")
        s = s.replace(old, new)
    io.open(path, "w", encoding="utf-8", newline="\n").write(s)
    print("patched", path)

patch(
    r"E:\01_项目\xmu\帘镜\app\src\shell\Bubble.tsx",
    [
        ('import { Octopus } from "../components/Octopus";', 'import { OctopusPet } from "../components/OctopusPet";'),
        ("<Octopus value={value} text={text} label={label} live={live} />", "<OctopusPet value={value} text={text} label={label} live={live} />"),
    ],
)

patch(
    r"E:\01_项目\xmu\帘镜\app\src\shell\Panel.tsx",
    [
        ('import { Octopus } from "../components/Octopus";', 'import { OctopusPet } from "../components/OctopusPet";'),
        ("<Octopus plain />", "<OctopusPet plain />"),
    ],
)
