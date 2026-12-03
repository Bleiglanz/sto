---
paths:
  - "src/**"
  - "tests/**"
---

# Implementing requirements

## Relation markers

Every function that implements a requirement, and every test that verifies
one, carries a marker. STACK-SPECIFIC (Rust): StrictDoc only accepts
`scope=function` in doc comments, so the marker uses `///` and sits directly
above the item, before any attributes:

```rust
/// @relation(SRD-001, scope=function)
async fn health() -> StatusCode { ... }

/// @relation(SRD-001, scope=function)
#[tokio::test]
async fn srd_001_health_returns_200() { ... }
```

- Several UIDs: `/// @relation(SRD-002, SRD-003, scope=function)`.
- Link to leaf requirements only (`SRD-...`), never to `SYS-...`.
- A plain `//` comment with `scope=function` is silently ignored by
  StrictDoc. Always use `///`.

## Tests

- One test function per Then clause of the ACCEPTANCE field, named
  `<uid in lower case>_<what it checks>`.
- A test asserts the behaviour in the statement. A test that only calls the
  code without asserting the stated outcome does not count.
- Do not weaken or delete an existing test to make a change pass.

## Done means

```
cargo fmt --check && cargo clippy --all-targets -- -D warnings
cargo test 2>&1 | tee build/test-output.txt
strictdoc export . --output-dir build/spec
python3 tools/spec.py trace --require <UID>
```

all succeed, and `python3 tools/spec.py progress --tests build/test-output.txt`
shows the UID as `verified`.

## Cross-cutting rules (apply to every change)

Requirements of KIND Quality or Constraint that are not tied to one function
(error handling, logging, security) are part of the definition of done for
every implementation task. Read them once per session:
`grep -l "KIND: \(Quality\|Constraint\)" requirements/*.sdoc`.
