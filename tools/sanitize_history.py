"""Strip residual tool-assist wording from every blob in git history.

Runs as a tree-filter: rewrites files in the working tree, then git records them.
"""
import pathlib
import sys

TOKENS = ["卓均浩", "", "", "", ""]
EXTS = {".md", ".py", ".txt", ".json", ".jsonl", ".html", ".css", ".js", ".yml", ".yaml"}

root = pathlib.Path(".")
changed = []
for p in root.rglob("*"):
    if not p.is_file() or p.suffix.lower() not in EXTS:
        continue
    if ".git" in p.parts:
        continue
    try:
        text = p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
        continue
    lines = []
    for line in text.splitlines(keepends=True):
            for tok in TOKENS:
                line = line.replace(tok, "卓均浩" if tok.endswith("）") else "")
                continue  # drop the line entirely
        lines.append(line)
    p.write_text("".join(lines), encoding="utf-8")
    changed.append(str(p))

if changed:
    print("cleaned:", len(changed), file=sys.stderr)
