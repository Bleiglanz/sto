# Spec-driven starter

A repository layout where requirements are the source of truth, kept as plain
text in Git, checked by tools, and implemented one requirement at a time by a
coding agent (Claude Code) or a person.

It says nothing about what you build. The sample requirements only cover a
walking skeleton that any web service needs. The implementation stack is Rust
with axum, confined to the places listed in `docs/decisions/0001-stack.md`.

## Layout

```
requirements/        the binding spec (StrictDoc .sdoc), grammar.sgra
design/              components.toml (dependency graph), architecture.md
docs/ideas/          non-binding notes
docs/sources/        initial documents, as received
docs/decisions/      decision records linked to UIDs
src/  tests/         implementation and tests, with relation markers
tools/spec.py        lint, trace, roadmap, progress, stale, impact, paths
tools/config.toml    settings; everything stack-specific is marked
ROADMAP.md           generated implementation order
CLAUDE.md  .claude/  agent rules, skills, hooks
.github/workflows/   CI
.githooks/           commit-msg and pre-push
```

## Setup

```
pip install strictdoc==0.32.2          # Python 3.11 or newer
git config core.hooksPath .githooks
strictdoc export . --output-dir build/spec     # open build/spec/html/index.html
strictdoc server .                             # browser editor on the .sdoc files
```

## The model

- **Two levels.** `SYS-nnn` are goals without design. `SRD-nnn` are leaf
  requirements: one implementable, testable behaviour each, with a `SYS`
  parent. Only leaves are implemented.
- **Status is set by hand, state is derived.** `STATUS` is `Draft`,
  `Approved` or `Obsolete`. Whether a requirement is implemented, tested or
  verified is computed from markers and test results, never typed in.
- **Traceability by marker.** Code and tests carry
  `/// @relation(SRD-001, scope=function)`. StrictDoc renders the links;
  `tools/spec.py` checks them.
- **Order.** Milestone first, then dependencies, then priority.
  Dependencies come mainly from the component graph in
  `design/components.toml`; `DEPENDS_ON` on a requirement is for exceptions.
  Component order applies inside a milestone only, because a walking
  skeleton takes a thin slice of every component.
- **Unknowns are items.** `ASM-nnn` assumptions and `QST-nnn` questions link
  to the requirement they affect. An Approved requirement with an open
  question fails the lint.

## Working on requirements

1. Open an issue for the change.
2. `git switch -c spec/<topic>`. Only `requirements/`, `docs/`, `design/`.
3. Edit by hand, in `strictdoc server`, or with `/new-requirement`.
4. `/review-requirements`, then a human sets `STATUS: Approved`.
5. `/plan-dependencies` fills component, milestone, effort, dependencies.
6. `python3 tools/spec.py roadmap` and commit `ROADMAP.md`.
7. Pull request. CI attaches the rendered HTML and an impact list.

Changing a requirement: keep the UID, edit the statement. `tools/spec.py
impact` lists the code and tests linked to it. From then on `tools/spec.py
stale` reports the requirement and `progress` shows it as `stale`, not
`verified`, until its tests are revisited on an `impl/` branch. Retiring: `STATUS: Obsolete`, never delete.

## Implementing

1. Take the next item from `ROADMAP.md`.
2. `git switch -c impl/<UID>-<slug>`. Only `src/`, `tests/`.
3. `/implement <UID>`: tests first, then code, both with markers.
4. `/review-tests <UID>` in a fresh session.
5. Pull request. CI requires that the UID is implemented and tested.

If the requirement is wrong: stop, fix it on a `spec/` branch first. A
`change/<topic>` branch may touch both, for the rare case where that is not
practical; it needs a human review of the spec diff.

## Checks

| Command | Fails when |
|---|---|
| `strictdoc export .` | syntax error, unknown field value, broken parent link, marker to an unknown UID |
| `spec.py lint` | no or several `shall`, vague term, missing planning field on an Approved leaf, unknown component, dependency on a later milestone or a non-Approved item, cycle, open question on an Approved item |
| `spec.py trace` | marker to a Draft, Obsolete or non-leaf requirement; with `--strict` or `--require UID`, missing implementation or test |
| `spec.py roadmap --check` | `ROADMAP.md` differs from what the spec implies |
| `spec.py stale --strict` | statement or acceptance criteria changed after the linked tests last changed (without `--strict` it only reports) |
| `spec.py paths` | a branch touches files outside its type |

Reports: `spec.py progress --tests build/test-output.txt` (writes
`build/progress.json`), `spec.py impact --base main`, `spec.py show <UID>`.

## Progress

Progress is the effort-weighted share of Approved leaf requirements whose
linked tests all pass. `progress.json` also records scope size, so plotting
it per commit or tag gives a burn-up chart, plus the share of Draft items
and the number of open questions as a measure of how far the scope itself
can be trusted.

Coverage is not correctness: a marker proves a link, not that the test
checks the statement. That is what `/review-tests` and, for critical code,
mutation testing are for.

## Baselines and publishing

- Every push and pull request: export as a check, HTML as a build artifact.
- `main`: HTML published to GitHub Pages (enable Pages with source
  "GitHub Actions" in the repository settings).
- Tag `v*`: a release with the frozen HTML spec and `progress.json` attached.
- Generated output is never committed.

## Adapting

- Fields and item types: `requirements/grammar.sgra`, then the lint rules
  that reference them in `tools/spec.py`.
- Vague-word list, branch rules, commit prefixes, effort weights:
  `tools/config.toml`.
- Another language: see `docs/decisions/0001-stack.md`.
- Delete the sample requirements `SRD-001` to `SRD-004` and the sample code
  once your own walking skeleton exists, or keep them as its first slice.

## Known limits

- StrictDoc is pre-1.0; syntax and config change between releases. The
  version is pinned in CI. After an upgrade, run the export and read the
  deprecation notes it prints.
- `tools/spec.py` reads `.sdoc` with its own small parser. StrictDoc stays
  the authority on syntax; run both.
- Staleness is tracked per test file: any later commit to the file clears
  it, whether or not the affected test was really re-checked.
- The test-to-requirement match relies on the test function carrying the
  marker and on `cargo test` printing `test <path> ... ok`.
- No per-requirement access control and no electronic signatures. If an
  auditor requires those, this setup is not enough.
