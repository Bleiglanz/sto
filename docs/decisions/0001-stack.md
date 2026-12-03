# 0001: Rust with axum

- Status: accepted
- Date: 2026-11-30
- Requirements that force this decision: none (project constraint)

## Context

The spec process in this repository is independent of the implementation
language. The build, the test runner and the comment syntax for relation
markers are not.

## Decision

The Service is a web application in Rust using axum and tokio.

## Consequences

The stack shows up in exactly these places, each marked `STACK-SPECIFIC`:

- `strictdoc_config.py`: `include_source_paths`
- `tools/config.toml`: `[source]`, `[tests]`, and the `impl/` path list
- `.claude/rules/code.md`: marker syntax and the "done" commands
- `.github/workflows/ci.yml`: the `build` job
- `Cargo.toml`, `src/`, `tests/`

Changing the language means changing those and nothing in `requirements/`.
