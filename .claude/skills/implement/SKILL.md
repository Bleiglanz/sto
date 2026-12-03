---
description: Implement exactly one approved leaf requirement with tests and relation markers. Use when asked to implement a UID or the next roadmap item.
---

# Implement one requirement

UID: $ARGUMENTS. With no argument, take the first item in `ROADMAP.md`
whose state in `python3 tools/spec.py progress` is not `verified`.

1. `python3 tools/spec.py show <UID>`. Stop if it is not an Approved leaf.
2. Check every UID in `DEPENDS_ON`, and every earlier roadmap item of the
   components this one depends on, is `verified`. If not, stop and report.
3. Create or switch to `impl/<UID>-<slug>`.
4. Read the statement, the acceptance criteria and the parent. Read the
   Quality and Constraint requirements once (see `.claude/rules/code.md`).
5. Write the tests first, one per Then clause, with markers. Run them and
   confirm they fail for the right reason.
6. Implement the minimum that satisfies the statement. Add the marker to
   each function that carries the behaviour. Do not add behaviour the
   requirement does not ask for; note ideas in `docs/ideas/` instead.
7. Run the "Done means" commands from `.claude/rules/code.md`.
8. Commit as `<UID>: <summary>`.
9. Report: files changed, tests added, the trace and progress result, and
   any doubt about the requirement itself.

If the requirement turns out to be wrong, ambiguous or untestable, stop at
that point and report. Never edit `requirements/` here.
