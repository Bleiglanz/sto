#!/usr/bin/env python3
"""PreToolUse hook: the branch decides which files a session may edit.

Exit code 2 blocks the edit; stderr is shown to Claude as the reason.
The same rules are checked in CI by `tools/spec.py paths`.
"""

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
try:
    file_path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
except json.JSONDecodeError:
    sys.exit(0)
if not file_path:
    sys.exit(0)
try:
    rel = Path(file_path).resolve().relative_to(root.resolve()).as_posix()
except ValueError:
    sys.exit(0)  # outside the project: not our concern

if rel == "ROADMAP.md":
    print("ROADMAP.md is generated. Change the requirements, then run: "
          "python3 tools/spec.py roadmap", file=sys.stderr)
    sys.exit(2)

branch = subprocess.run(
    ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, capture_output=True, text=True
).stdout.strip()
rules = tomllib.loads((root / "tools" / "config.toml").read_text())["branches"]
governed = ("requirements/", "src/", "tests/")

for prefix, allowed in rules.items():
    if branch.startswith(prefix):
        if rel.startswith(governed) and not any(rel == a or rel.startswith(a) for a in allowed):
            print(f"Branch '{branch}' may not edit {rel}. A '{prefix}' branch is limited to: "
                  f"{', '.join(allowed)}. If the requirement is wrong, stop and report it; "
                  f"spec changes go on a spec/ branch.", file=sys.stderr)
            sys.exit(2)
        sys.exit(0)

if branch in ("main", "master") and rel.startswith(governed):
    print(f"Do not edit {rel} on '{branch}'. Create spec/<topic> for requirements or "
          f"impl/<UID>-<slug> for code.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
