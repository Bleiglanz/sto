# Project rules

This repository is specification-driven. `requirements/*.sdoc` (StrictDoc) is
the only binding description of what the software must do.

## Hard rules

- Every code change implements exactly one requirement UID, or is pure
  refactoring with no behaviour change.
- Only leaf requirements with `STATUS: Approved` may be implemented.
  Check with `python3 tools/spec.py show <UID>`.
- The branch decides what you may edit. Hooks enforce this.
  - `spec/<topic>`: `requirements/`, `docs/`, `design/` only.
  - `impl/<UID>-<slug>`: `src/`, `tests/` only. Never edit `requirements/`.
  - `change/<topic>`: both, only when a human asked for it.
- If a requirement is wrong, incomplete or contradictory while implementing:
  stop, say which UID and why, and propose the spec change. Do not adapt the
  requirement to the code and do not guess.
- If a prerequisite is missing: stop and name the missing UID so that
  `DEPENDS_ON` or the component graph can be corrected. Do not build the
  prerequisite ad hoc.
- Nothing under `docs/ideas/` or `docs/sources/` is a requirement. Never
  implement from those folders.
- `ROADMAP.md` is generated. Change the spec, then run
  `python3 tools/spec.py roadmap`.
- Commit messages start with the UID: `SRD-014: lockout counter`. Spec and
  housekeeping commits use `spec:`, `docs:`, `chore:`, `ci:` or `tools:`.

## Where things are

| Path | Content |
|---|---|
| `requirements/` | the spec; `grammar.sgra` defines the allowed fields |
| `design/components.toml` | component dependency graph |
| `docs/ideas/`, `docs/sources/` | non-binding input material |
| `docs/decisions/` | decision records, each linked to UIDs |
| `ROADMAP.md` | generated implementation order |
| `tools/spec.py` | lint, trace, roadmap, progress, stale, impact |

## Commands

```
strictdoc export . --output-dir build/spec      # parse and link check, HTML
python3 tools/spec.py lint                      # requirement quality
python3 tools/spec.py trace --require <UID>     # is this UID implemented and tested?
python3 tools/spec.py roadmap                   # regenerate ROADMAP.md
cargo test 2>&1 | tee build/test-output.txt
python3 tools/spec.py progress --tests build/test-output.txt
```

## Skills

- `/new-requirement`: draft requirements from notes or a description
- `/review-requirements`: quality review of changed requirements
- `/plan-dependencies`: propose component allocation and dependency edges
- `/implement <UID>`: implement one requirement with tests and markers
- `/review-tests <UID>`: independent check that tests cover the statement
