# SPDX-License-Identifier: MIT
"""Run from the repository root after extracting this package to notes/t2-evidence/."""
from pathlib import Path
import shutil

root = Path.cwd()
if not (root / "2-rv32im/Makefile").is_file() or not (root / ".git").exists():
    raise SystemExit("Run this script from the ca2026-mycpu repository root.")
dest = root / "notes/t2-evidence"
dest.mkdir(parents=True, exist_ok=True)
sources = sorted(p for p in (root / "build").glob("t2-*.log")
                 if "retire" not in p.name)
sources += [root / "build/bench/t2.csv", root / "build/bootcamp.patch",
            root / "build/t2-q1-special34-retire.log",
            root / "build/t2-q1-special66-retire.log"]
for source in sources:
    if source.is_file():
        shutil.copy2(source, dest / source.name)
        print(f"COPY {source.name} ({source.stat().st_size} bytes)")
    else:
        print(f"MISSING {source.relative_to(root)}")

# Preserve original evidence bytes and declare intentional documentation images.
rules = [
    "/notes/t2-evidence/*.log whitespace=-blank-at-eof,-trailing-space",
    "/notes/t2-evidence/bootcamp.patch whitespace=-blank-at-eof,-trailing-space",
    "/notes/t2-evidence/t2-q3-waveform.png binary",
    "/notes/t2-evidence/t2-q3-iterations.png binary",
]
attributes = root / ".gitattributes"
text = attributes.read_text(encoding="utf-8")
missing = [rule for rule in rules if rule not in text.splitlines()]
if missing:
    text = text.rstrip("\n") + "\n\n# Preserve T2 evidence and documentation images.\n"
    text += "\n".join(missing) + "\n"
    attributes.write_text(text, encoding="utf-8")
    print("Updated .gitattributes for T2 evidence.")
print("Evidence ready for review in notes/t2-evidence/.")
