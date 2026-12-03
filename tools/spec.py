#!/usr/bin/env python3
"""Checks and reports over the specification. Standard library only.

    python3 tools/spec.py <command> [options]

    lint        quality and consistency checks on the requirements
    trace       check markers in code against the spec, report coverage
    roadmap     generate ROADMAP.md (--check: fail if it is out of date)
    progress    write build/progress.json and print a summary
    stale       requirements changed after their linked tests (--strict: fail)
    impact      code and tests affected by spec changes since a base ref
    paths       enforce the spec/impl separation for a branch
    commit-msg  validate a commit message file
    next-uid    print the next free UID for a prefix
    show        print one requirement with its links

StrictDoc itself stays the authority on syntax (`strictdoc export`). This
script reads the .sdoc files with a small parser of its own so that it does
not depend on StrictDoc's export formats, which still change between releases.
"""

from __future__ import annotations

import argparse
import heapq
import json
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = tomllib.loads((ROOT / "tools" / "config.toml").read_text())


# ---------------------------------------------------------------- model ----


@dataclass
class Node:
    tag: str
    file: str
    line: int
    fields: dict[str, str] = field(default_factory=dict)
    field_lines: dict[str, tuple[int, int]] = field(default_factory=dict)
    parents: list[str] = field(default_factory=list)

    @property
    def uid(self) -> str:
        return self.fields.get("UID", "")

    def get(self, name: str) -> str:
        return self.fields.get(name, "").strip()

    @property
    def content(self) -> str:
        """The part of a requirement whose change invalidates its tests."""
        return self.get("STATEMENT") + "\n" + self.get("ACCEPTANCE")


NODE_RE = re.compile(r"^\[([A-Z_]+)\]$")
FIELD_RE = re.compile(r"^([A-Z][A-Za-z0-9_]*):(?: (.*))?$")
SKIP_TAGS = {"DOCUMENT", "GRAMMAR", "DOCUMENT_FROM_FILE"}


def parse_sdoc(text: str, file: str) -> list[Node]:
    nodes: list[Node] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = NODE_RE.match(lines[i])
        if not m or m.group(1) in SKIP_TAGS:
            i += 1
            continue
        node = Node(tag=m.group(1), file=file, line=i + 1)
        i += 1
        while i < len(lines) and lines[i].strip():
            line = lines[i]
            if line == "RELATIONS:":
                i += 1
                while i < len(lines) and lines[i].strip():
                    if lines[i].strip() == "- TYPE: Parent" and i + 1 < len(lines):
                        value = lines[i + 1].strip()
                        if value.startswith("VALUE: "):
                            node.parents.append(value[7:].strip())
                    i += 1
                break
            fm = FIELD_RE.match(line)
            if not fm:
                i += 1
                continue
            name, value, start = fm.group(1), fm.group(2) or "", i + 1
            if value == ">>>":
                body = []
                i += 1
                while i < len(lines) and lines[i] != "<<<":
                    body.append(lines[i])
                    i += 1
                value = "\n".join(body)
            node.fields[name] = value
            node.field_lines[name] = (start, i + 1)
            i += 1
        nodes.append(node)
    return nodes


@dataclass
class Spec:
    nodes: list[Node]

    def __post_init__(self) -> None:
        self.by_uid = {n.uid: n for n in self.nodes if n.uid}
        self.children: dict[str, list[str]] = {}
        for n in self.nodes:
            for p in n.parents:
                self.children.setdefault(p, []).append(n.uid)

    @property
    def requirements(self) -> list[Node]:
        return [n for n in self.nodes if n.tag == "REQUIREMENT"]

    def is_leaf(self, n: Node) -> bool:
        kids = [self.by_uid[c] for c in self.children.get(n.uid, []) if c in self.by_uid]
        return not any(k.tag == "REQUIREMENT" for k in kids)

    @property
    def leaves(self) -> list[Node]:
        """Requirements that have a parent and no requirement children."""
        return [n for n in self.requirements if n.parents and self.is_leaf(n)]

    def approved_leaves(self) -> list[Node]:
        return [n for n in self.leaves if n.get("STATUS") == "Approved"]


def load_spec() -> Spec:
    nodes: list[Node] = []
    for path in sorted((ROOT / CFG["spec"]["dir"]).rglob("*.sdoc")):
        nodes += parse_sdoc(path.read_text(), str(path.relative_to(ROOT)))
    return Spec(nodes)


def load_components() -> dict[str, list[str]]:
    data = tomllib.loads((ROOT / CFG["spec"]["components"]).read_text())
    return {k: v.get("depends_on", []) for k, v in data.get("components", {}).items()}


@dataclass
class Marker:
    uid: str
    file: str
    line: int
    function: str
    is_test: bool


MARKER_RE = re.compile(r"@relation\(([^)]*)\)")


def load_markers() -> list[Marker]:
    fn_re = re.compile(CFG["source"]["function"])
    test_re = re.compile(CFG["source"]["test_attribute"])
    markers: list[Marker] = []
    files = sorted({p for g in CFG["source"]["globs"] for p in ROOT.glob(g)})
    for path in files:
        rel = str(path.relative_to(ROOT))
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            m = MARKER_RE.search(line)
            if not m:
                continue
            parts = [p.strip() for p in m.group(1).split(",")]
            uids = [p for p in parts if p and "=" not in p]
            function, is_test = "", False
            for nxt in lines[i + 1 : i + 12]:
                if test_re.search(nxt):
                    is_test = True
                fm = fn_re.match(nxt)
                if fm:
                    function = fm.group(1)
                    break
            markers += [Marker(u, rel, i + 1, function, is_test) for u in uids]
    return markers


def git(*args: str) -> str:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else ""


def milestone(n: Node) -> int:
    try:
        return int(n.get("MILESTONE"))
    except ValueError:
        return 10**6


PRIORITY = {"High": 0, "Medium": 1, "Low": 2, "": 3}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: Node | str, msg: str) -> None:
        self.errors.append(f"ERROR   {_where(where)}: {msg}")

    def warn(self, where: Node | str, msg: str) -> None:
        self.warnings.append(f"WARNING {_where(where)}: {msg}")

    def finish(self, name: str) -> int:
        for line in self.warnings + self.errors:
            print(line, file=sys.stderr)
        print(f"{name}: {len(self.errors)} error(s), {len(self.warnings)} warning(s)")
        return 1 if self.errors else 0


def _where(w: Node | str) -> str:
    return f"{w.file}:{w.line} {w.uid}" if isinstance(w, Node) else w


# ----------------------------------------------------------------- lint ----


def cmd_lint(args: argparse.Namespace) -> int:
    spec, comps, rep = load_spec(), load_components(), Report()
    uid_re = re.compile(CFG["spec"]["uid_pattern"])
    terms = {n.get("TITLE") for n in spec.nodes if n.tag == "TERM"}
    ignore = set(CFG["lint"]["ignore_capitalised"])

    seen: dict[str, Node] = {}
    for n in spec.nodes:
        if n.tag == "TEXT":
            continue
        if not uid_re.match(n.uid):
            rep.error(n, f"UID '{n.uid}' does not match {CFG['spec']['uid_pattern']}")
        if n.uid in seen:
            rep.error(n, f"duplicate UID, first used at {seen[n.uid].file}:{seen[n.uid].line}")
        seen[n.uid] = n
        for p in n.parents:
            if p not in spec.by_uid:
                rep.error(n, f"parent {p} does not exist")

    for c, deps in comps.items():
        for d in deps:
            if d not in comps:
                rep.error(CFG["spec"]["components"], f"component {c} depends on unknown {d}")

    for n in spec.requirements:
        status, stmt = n.get("STATUS"), n.get("STATEMENT")
        if status == "Obsolete":
            continue
        # Statement form (INCOSE / EARS).
        if len(re.findall(r"\bshall\b", stmt)) != 1:
            rep.error(n, "statement must contain 'shall' exactly once (one requirement per item)")
        if not stmt.rstrip().endswith(".") or len(re.findall(r"\.(\s|$)", stmt)) > 1:
            rep.warn(n, "statement should be a single sentence ending with a full stop")
        low = stmt.lower()
        for word in CFG["lint"]["vague"]:
            if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", low):
                rep.error(n, f"vague term '{word}' in statement")
        if re.search(r"\bshall not\b", low):
            rep.warn(n, "negative requirement; prefer a positive statement if one exists")
        for word in re.findall(r"(?<=[a-z,] )([A-Z][a-z]+)\b", stmt):
            if word not in terms and word not in ignore:
                rep.warn(n, f"capitalised term '{word}' is not in the glossary")

        deps = [d.strip() for d in n.get("DEPENDS_ON").split(",") if d.strip()]
        for d in deps:
            dep = spec.by_uid.get(d)
            if dep is None or dep.tag != "REQUIREMENT":
                rep.error(n, f"DEPENDS_ON {d} is not a requirement")
            elif dep.get("STATUS") == "Obsolete":
                rep.error(n, f"DEPENDS_ON {d} is Obsolete")
            elif status == "Approved" and dep.get("STATUS") != "Approved":
                rep.error(n, f"Approved requirement depends on {d}, which is {dep.get('STATUS')}")
            elif milestone(dep) > milestone(n):
                rep.error(n, f"depends on {d}, which is in a later milestone")

        if not n.parents:
            continue  # top level: no planning fields needed
        if not spec.is_leaf(n):
            if n.get("COMPONENT"):
                rep.warn(n, "has children, so COMPONENT is ignored; allocate the leaves")
            continue
        if status == "Approved":
            for f in ("COMPONENT", "MILESTONE", "PRIORITY", "EFFORT", "VERIFICATION"):
                if not n.get(f):
                    rep.error(n, f"Approved leaf requirement needs {f}")
            if n.get("VERIFICATION") == "Test" and not n.get("ACCEPTANCE"):
                rep.error(n, "VERIFICATION is Test, so ACCEPTANCE (Given/When/Then) is required")
            if n.get("MILESTONE") and not n.get("MILESTONE").isdigit():
                rep.error(n, "MILESTONE must be a non-negative integer")
            for q in spec.children.get(n.uid, []):
                qn = spec.by_uid.get(q)
                if qn and qn.tag == "QUESTION" and qn.get("STATUS") == "Open":
                    rep.error(n, f"Approved, but question {q} is still Open")
        if n.get("COMPONENT") and n.get("COMPONENT") not in comps:
            rep.error(n, f"unknown component '{n.get('COMPONENT')}'")

    for n in spec.requirements:
        if not n.parents and not spec.children.get(n.uid) and n.get("STATUS") == "Approved":
            rep.warn(n, "top-level requirement has no children yet")
    try:
        order_leaves(spec, comps)
    except ValueError as e:
        rep.error("dependency graph", str(e))
    return rep.finish("lint")


# -------------------------------------------------------------- roadmap ----


def order_leaves(spec: Spec, comps: dict[str, list[str]]) -> list[Node]:
    """Milestone first; inside a milestone a topological order, ties by priority."""
    leaves = spec.approved_leaves()
    by_uid = {n.uid: n for n in leaves}
    result: list[Node] = []
    for ms in sorted({milestone(n) for n in leaves}):
        group = [n for n in leaves if milestone(n) == ms]
        ids = {n.uid for n in group}
        preds: dict[str, set[str]] = {n.uid: set() for n in group}
        for n in group:
            for d in (d.strip() for d in n.get("DEPENDS_ON").split(",")):
                if d in ids:
                    preds[n.uid].add(d)
            for other in group:  # inherited from the component graph
                if other.get("COMPONENT") in comps.get(n.get("COMPONENT"), []):
                    preds[n.uid].add(other.uid)
        heap = [(PRIORITY.get(by_uid[u].get("PRIORITY"), 3), u) for u, p in preds.items() if not p]
        heapq.heapify(heap)
        done: set[str] = set()
        while heap:
            _, u = heapq.heappop(heap)
            done.add(u)
            result.append(by_uid[u])
            for v, p in preds.items():
                if u in p:
                    p.discard(u)
                    if not p and v not in done:
                        heapq.heappush(heap, (PRIORITY.get(by_uid[v].get("PRIORITY"), 3), v))
        cyc = sorted(ids - done)
        if cyc:
            raise ValueError(f"dependency cycle in milestone {ms}; cannot order: {', '.join(cyc)}")
    return result


def render_roadmap(spec: Spec, comps: dict[str, list[str]]) -> str:
    out = [
        "# Roadmap",
        "",
        "Generated by `python3 tools/spec.py roadmap`. Do not edit by hand.",
        "Order: milestone, then dependencies, then priority. Only Approved leaf",
        "requirements appear. Work top to bottom, one UID per `impl/` branch.",
    ]
    current = None
    for n in order_leaves(spec, comps):
        if milestone(n) != current:
            current = milestone(n)
            out += ["", f"## Milestone {current}", "", "| # | UID | Title | Component | Priority | Effort | Depends on |", "|---|---|---|---|---|---|---|"]
            pos = 0
        pos += 1
        out.append(
            f"| {pos} | {n.uid} | {n.get('TITLE')} | {n.get('COMPONENT')} | {n.get('PRIORITY')} "
            f"| {n.get('EFFORT')} | {n.get('DEPENDS_ON') or '-'} |"
        )
    drafts = [n for n in spec.leaves if n.get("STATUS") == "Draft"]
    if drafts:
        out += ["", "## Not ready (Draft)", ""]
        out += [f"- {n.uid} {n.get('TITLE')}" for n in drafts]
    return "\n".join(out) + "\n"


def cmd_roadmap(args: argparse.Namespace) -> int:
    text = render_roadmap(load_spec(), load_components())
    path = ROOT / "ROADMAP.md"
    if args.check:
        if not path.exists() or path.read_text() != text:
            print("ROADMAP.md is out of date. Run: python3 tools/spec.py roadmap", file=sys.stderr)
            return 1
        print("roadmap: up to date")
        return 0
    path.write_text(text)
    print(f"roadmap: wrote {path.relative_to(ROOT)}")
    return 0


# ---------------------------------------------------- trace and progress ----


def test_results(path: str | None) -> dict[str, bool] | None:
    """Function name -> passed. None if no result file was given."""
    if not path:
        return None
    line_re = re.compile(CFG["tests"]["result_line"])
    results: dict[str, bool] = {}
    for line in Path(path).read_text().splitlines():
        m = line_re.match(line)
        if m:
            name = m.group(1).split("::")[-1]
            ok = m.group(2) == CFG["tests"]["passed"]
            results[name] = results.get(name, True) and ok
    return results


def states(spec: Spec, markers: list[Marker], results: dict[str, bool] | None,
           stale: dict[str, list[str]] | None = None) -> dict[str, dict]:
    out = {}
    stale = stale or {}
    for n in spec.approved_leaves():
        mine = [m for m in markers if m.uid == n.uid]
        impl = [m for m in mine if not m.is_test]
        tests = [m for m in mine if m.is_test]
        verified = bool(tests) and results is not None and all(results.get(t.function) is True for t in tests)
        manual = n.get("VERIFICATION") not in ("Test", "")
        state = "verified" if verified else "tested" if tests else "implemented" if impl else "approved"
        if n.uid in stale and tests:
            state = "stale"  # requirement changed after its tests: not verified any more
        out[n.uid] = {
            "title": n.get("TITLE"), "milestone": milestone(n), "state": state,
            "manual_verification": manual, "effort": n.get("EFFORT"),
            "implementation": [f"{m.file}:{m.line}" for m in impl],
            "tests": [f"{m.file}:{m.line} {m.function}" for m in tests],
        }
    return out


def cmd_trace(args: argparse.Namespace) -> int:
    spec, markers, rep = load_spec(), load_markers(), Report()
    for m in markers:
        n = spec.by_uid.get(m.uid)
        where = f"{m.file}:{m.line}"
        if n is None:
            rep.error(where, f"marker references unknown UID {m.uid}")
        elif n.tag != "REQUIREMENT" or not (n.parents and spec.is_leaf(n)):
            rep.error(where, f"{m.uid} is not a leaf requirement; link code to leaves only")
        elif n.get("STATUS") != "Approved":
            rep.error(where, f"{m.uid} is {n.get('STATUS')}; only Approved requirements may be implemented")
    st = states(spec, markers, None)
    required = set(args.require or [])
    for uid in required - set(st):
        rep.error("trace", f"--require {uid}: not an Approved leaf requirement")
    for uid, s in st.items():
        missing = [k for k in ("implementation", "tests") if not s[k]]
        if s["manual_verification"]:
            missing = [k for k in missing if k != "tests"]
        if missing:
            msg = f"no {' and no '.join(missing)} linked"
            (rep.error if args.strict or uid in required else rep.warn)(spec.by_uid[uid], msg)
    if args.orphans:
        marked = {m.file for m in markers}
        for g in CFG["source"]["globs"]:
            for p in sorted(ROOT.glob(g)):
                if str(p.relative_to(ROOT)) not in marked:
                    rep.warn(str(p.relative_to(ROOT)), "no @relation marker: missing requirement or dead code?")
    return rep.finish("trace")


def cmd_progress(args: argparse.Namespace) -> int:
    spec, markers = load_spec(), load_markers()
    st = states(spec, markers, test_results(args.tests), stale_uids(spec, markers))
    weights = CFG["spec"]["effort"]
    w = lambda s: weights.get(s["effort"], 1)  # noqa: E731
    total = sum(w(s) for s in st.values())
    rank = ["approved", "implemented", "tested", "stale", "verified"]
    reqs = [n for n in spec.requirements if n.get("STATUS") != "Obsolete"]
    summary = {
        "commit": git("rev-parse", "--short", "HEAD").strip(),
        "scope_leaves": len(st),
        "scope_weight": total,
        "verified_weight": sum(w(s) for s in st.values() if s["state"] == "verified"),
        "percent_verified": round(100 * sum(w(s) for s in st.values() if s["state"] == "verified") / total, 1) if total else 0.0,
        "by_state": {r: sum(1 for s in st.values() if s["state"] == r) for r in rank},
        "by_milestone": {},
        "draft_share": round(sum(1 for n in reqs if n.get("STATUS") == "Draft") / len(reqs), 2) if reqs else 0,
        "open_questions": sum(1 for n in spec.nodes if n.tag == "QUESTION" and n.get("STATUS") == "Open"),
        "open_assumptions": sum(1 for n in spec.nodes if n.tag == "ASSUMPTION" and n.get("STATUS") == "Open"),
        "test_results_used": args.tests is not None,
        "requirements": st,
    }
    for s in st.values():
        m = summary["by_milestone"].setdefault(str(s["milestone"]), {"leaves": 0, "verified": 0})
        m["leaves"] += 1
        m["verified"] += s["state"] == "verified"
    out = ROOT / "build" / "progress.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(summary, indent=2) + "\n")

    print("## Progress\n")
    print(f"Verified: **{summary['percent_verified']}%** of approved scope (weighted by effort), "
          f"{summary['by_state']['verified']} of {len(st)} leaf requirements.\n")
    if args.tests is None:
        print("_No test results given (--tests), so nothing can count as verified._\n")
    print("| Milestone | Verified | Leaves |\n|---|---|---|")
    for ms, m in sorted(summary["by_milestone"].items(), key=lambda kv: int(kv[0])):
        print(f"| {ms} | {m['verified']} | {m['leaves']} |")
    print("\n| UID | State | Title |\n|---|---|---|")
    for uid, s in st.items():
        print(f"| {uid} | {s['state']} | {s['title']} |")
    print(f"\nSpec maturity: {int(summary['draft_share'] * 100)}% of requirements in Draft, "
          f"{summary['open_questions']} open question(s), {summary['open_assumptions']} open assumption(s).")
    return 0


# ----------------------------------------------------- stale and impact ----


def stale_uids(spec: Spec, markers: list[Marker]) -> dict[str, list[str]]:
    """UID -> test files, where statement or acceptance is newer than the tests.

    Granularity is the test file: any later commit to the file clears it.
    """
    out: dict[str, list[str]] = {}
    for n in spec.approved_leaves():
        tests = sorted({m.file for m in markers if m.uid == n.uid and m.is_test})
        if not tests:
            continue
        req_time = 0
        for name in ("STATEMENT", "ACCEPTANCE"):
            if name in n.field_lines:
                a, b = n.field_lines[name]
                blame = git("blame", "--line-porcelain", "-L", f"{a},{b}", "--", n.file)
                times = [int(x.split()[1]) for x in blame.splitlines() if x.startswith("committer-time ")]
                req_time = max([req_time, *times])
        test_time = max([int(t) for f in tests if (t := git("log", "-1", "--format=%ct", "--", f).strip())], default=0)
        if req_time and test_time and req_time > test_time:
            out[n.uid] = tests
    return out


def cmd_stale(args: argparse.Namespace) -> int:
    spec, rep = load_spec(), Report()
    for uid, tests in stale_uids(spec, load_markers()).items():
        msg = f"statement or acceptance changed after its tests ({', '.join(tests)}); re-check the tests"
        (rep.error if args.strict else rep.warn)(spec.by_uid[uid], msg)
    return rep.finish("stale")


def cmd_impact(args: argparse.Namespace) -> int:
    spec, markers = load_spec(), load_markers()
    old_nodes: list[Node] = []
    for f in git("ls-tree", "-r", "--name-only", args.base, "--", CFG["spec"]["dir"]).split():
        if f.endswith(".sdoc"):
            old_nodes += parse_sdoc(git("show", f"{args.base}:{f}"), f)
    old = {n.uid: n for n in old_nodes if n.tag == "REQUIREMENT"}
    new = {n.uid: n for n in spec.requirements}
    changes = []
    for uid in sorted(set(old) | set(new)):
        if uid not in old:
            changes.append((uid, "added"))
        elif uid not in new:
            changes.append((uid, "removed"))
        elif old[uid].content != new[uid].content:
            changes.append((uid, "statement or acceptance changed"))
        elif old[uid].get("STATUS") != new[uid].get("STATUS"):
            changes.append((uid, f"status {old[uid].get('STATUS')} -> {new[uid].get('STATUS')}"))
    print(f"## Spec impact since `{args.base}`\n")
    if not changes:
        print("No requirement changes.")
        return 0
    for uid, what in changes:
        print(f"- **{uid}**: {what}")
        for m in (m for m in markers if m.uid == uid):
            kind = "test" if m.is_test else "code"
            print(f"  - {kind}: `{m.file}:{m.line}` {m.function}")
    return 0


# ------------------------------------------------------ process checks ----


def cmd_paths(args: argparse.Namespace) -> int:
    branch = args.branch or git("rev-parse", "--abbrev-ref", "HEAD").strip()
    files = [f for f in git("diff", "--name-only", f"{args.base}...HEAD").split("\n") if f]
    rep = Report()
    rule = next((p for p in CFG["branches"] if branch.startswith(p)), None)
    if rule:
        allowed = CFG["branches"][rule]
        for f in files:
            if not any(f == a or f.startswith(a) for a in allowed):
                rep.error(f, f"not allowed on a '{rule}' branch (allowed: {', '.join(allowed)})")
    elif not branch.startswith("change/"):
        spec_dir = CFG["spec"]["dir"] + "/"
        if any(f.startswith(spec_dir) for f in files) and any(f.startswith(("src/", "tests/")) for f in files):
            rep.error(branch, "touches both requirements and code; split it, or use a 'change/' branch")
    if branch.startswith("impl/"):
        m = re.match(r"impl/([A-Z]+-\d+)", branch)
        leaf_ids = {n.uid for n in load_spec().approved_leaves()}
        if not m:
            rep.error(branch, "impl branches are named impl/<UID>-<slug>")
        elif m.group(1) not in leaf_ids:
            rep.error(branch, f"{m.group(1)} is not an Approved leaf requirement on this branch")
    return rep.finish("paths")


def cmd_commit_msg(args: argparse.Namespace) -> int:
    first = Path(args.file).read_text().splitlines()[0] if Path(args.file).read_text().strip() else ""
    if any(first.startswith(p) for p in CFG["commits"]["free_prefixes"]):
        return 0
    m = re.match(r"([A-Z]+-\d+): \S", first)
    if m and m.group(1) in load_spec().by_uid:
        return 0
    print(f"commit message must start with '<UID>: ' for a known UID, or one of "
          f"{CFG['commits']['free_prefixes']}.\nGot: {first!r}", file=sys.stderr)
    return 1


def cmd_next_uid(args: argparse.Namespace) -> int:
    nums = [int(u.split("-")[1]) for u in load_spec().by_uid if u.startswith(args.prefix + "-")]
    print(f"{args.prefix}-{max(nums, default=0) + 1:03d}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    spec = load_spec()
    n = spec.by_uid.get(args.uid)
    if n is None:
        print(f"unknown UID {args.uid}", file=sys.stderr)
        return 1
    print(f"{n.uid} [{n.tag}] {n.file}:{n.line}")
    for k, v in n.fields.items():
        if k != "UID":
            print(f"{k}: {v}" if "\n" not in v else f"{k}:\n  " + v.replace("\n", "\n  "))
    print(f"PARENTS: {', '.join(n.parents) or '-'}")
    print(f"CHILDREN: {', '.join(spec.children.get(n.uid, [])) or '-'}")
    for m in (m for m in load_markers() if m.uid == n.uid):
        print(f"{'TEST' if m.is_test else 'CODE'}: {m.file}:{m.line} {m.function}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lint").set_defaults(fn=cmd_lint)
    p = sub.add_parser("trace")
    p.add_argument("--strict", action="store_true", help="every Approved leaf must be implemented and tested")
    p.add_argument("--require", action="append", metavar="UID", help="this UID must be implemented and tested")
    p.add_argument("--orphans", action="store_true", help="also report source files without markers")
    p.set_defaults(fn=cmd_trace)
    p = sub.add_parser("roadmap")
    p.add_argument("--check", action="store_true")
    p.set_defaults(fn=cmd_roadmap)
    p = sub.add_parser("progress")
    p.add_argument("--tests", metavar="FILE", help="captured test runner output")
    p.set_defaults(fn=cmd_progress)
    p = sub.add_parser("stale")
    p.add_argument("--strict", action="store_true", help="exit non-zero if anything is stale")
    p.set_defaults(fn=cmd_stale)
    p = sub.add_parser("impact")
    p.add_argument("--base", default="origin/main")
    p.set_defaults(fn=cmd_impact)
    p = sub.add_parser("paths")
    p.add_argument("--base", default="origin/main")
    p.add_argument("--branch")
    p.set_defaults(fn=cmd_paths)
    p = sub.add_parser("commit-msg")
    p.add_argument("file")
    p.set_defaults(fn=cmd_commit_msg)
    p = sub.add_parser("next-uid")
    p.add_argument("prefix")
    p.set_defaults(fn=cmd_next_uid)
    p = sub.add_parser("show")
    p.add_argument("uid")
    p.set_defaults(fn=cmd_show)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
