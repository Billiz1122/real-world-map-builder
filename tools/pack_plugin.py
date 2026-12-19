"""Synchronize the standalone skill into a self-contained Codex package."""

import argparse, json, shutil, subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
name = "real-world-map-builder"
plugin = root / "plugins" / name
dest = plugin / "skills"
p = argparse.ArgumentParser()
p.add_argument("--check", action="store_true")
a = p.parse_args()
paths = (
    subprocess.check_output(
        ["git", "ls-files", "-z", "--", name, "LICENSE", "THIRD_PARTY.md"], cwd=root
    )
    .decode()
    .strip("\0")
    .split("\0")
)
assert name + "/SKILL.md" in paths and name + "/Install.cmd" in paths
for path in paths:
    target = (dest if path.startswith(name + "/") else plugin) / path
    src = root / path
    if a.check:
        if not target.is_file() or src.read_bytes() != target.read_bytes():
            raise SystemExit("Out of sync: " + path)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
for f in dest.rglob("*"):
    if (
        f.is_file()
        and "__pycache__" not in f.parts
        and f.relative_to(dest).as_posix() not in paths
    ):
        raise SystemExit("Unexpected packaged file: " + str(f))
print("Plugin files checked:", len(paths))
