#!/usr/bin/env python3
"""PostToolUse hook: after an edit to the spec, run the real parser and the
linter and hand any error back to Claude (exit code 2, message on stderr).

After an edit to source code, check that relation markers point at
requirements that exist and are Approved.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
try:
    file_path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
    rel = Path(file_path).resolve().relative_to(root.resolve()).as_posix()
except (json.JSONDecodeError, ValueError):
    sys.exit(0)


def run(*cmd: str) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        return 0, ""  # tool not installed: do not block editing
    return p.returncode, p.stdout + p.stderr


problems = []
if rel.startswith("requirements/") or rel == "design/components.toml":
    code, out = run("strictdoc", "export", ".", "--output-dir", "build/spec")
    if code != 0:
        lines = [l for l in out.splitlines() if "error" in l.lower() or "Location" in l]
        problems.append("strictdoc export failed:\n" + "\n".join(lines or out.splitlines()[-15:]))
    code, out = run(sys.executable, "tools/spec.py", "lint")
    if code != 0:
        problems.append(out.strip())
elif rel.startswith(("src/", "tests/")):
    code, out = run(sys.executable, "tools/spec.py", "trace")
    if code != 0:
        problems.append(out.strip())

if problems:
    print("\n\n".join(problems), file=sys.stderr)
    sys.exit(2)
sys.exit(0)
