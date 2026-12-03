---
paths:
  - "requirements/**"
---

# Writing requirements (StrictDoc)

The allowed elements and fields are defined in `requirements/grammar.sgra`.
Read it before adding a field. Fields must appear in the order the grammar
lists them. A hook runs `strictdoc export` and `tools/spec.py lint` after every
edit and reports errors; fix them before doing anything else.

## A complete leaf requirement

```
[REQUIREMENT]
UID: SRD-001
STATUS: Approved
KIND: Functional
COMPONENT: http
MILESTONE: 0
PRIORITY: High
EFFORT: S
DEPENDS_ON: SRD-002, SRD-003
VERIFICATION: Test
TITLE: Liveness endpoint
STATEMENT: When the Service receives a GET request for the path /health, the Service shall respond with HTTP status 200.
RATIONALE: Gives the Operator a cheap liveness probe.
ACCEPTANCE: >>>
Given a running Service
When a client sends GET /health
Then the response status is 200
<<<
SOURCE: docs/ideas/monitoring.md
RELATIONS:
- TYPE: Parent
  VALUE: SYS-001
```

## Syntax traps

- Exactly one blank line between elements; no blank line inside an element
  (except inside a `>>>` ... `<<<` block).
- A multi-line value starts with `>>>` on the field's line and ends with a
  line that is exactly `<<<`. A single-line value must not be empty.
- `RELATIONS:` comes last. `VALUE:` is indented by two spaces.
- Sections are `[[SECTION]]` with `TITLE:`, closed by `[[/SECTION]]`.
- Every `.sdoc` file starts with `[DOCUMENT]`, `TITLE:`, then the
  `[GRAMMAR]` / `IMPORT_FROM_FILE: grammar.sgra` block.
- Omit optional fields that have no value. Do not write `FIELD:` with nothing
  after it.

## UIDs

- Get the next one with `python3 tools/spec.py next-uid SRD`.
- Never reuse or renumber a UID. To retire a requirement set
  `STATUS: Obsolete`; do not delete it.
- Prefixes: `SYS` top level, `SRD` leaf level, `ASM` assumption, `QST`
  question, `TRM` glossary term.

## Statement rules (INCOSE Guide to Writing Requirements, EARS patterns)

Use one of these patterns, with `shall` exactly once:

- Ubiquitous: `The <system> shall <response>.`
- Event: `When <trigger>, the <system> shall <response>.`
- State: `While <state>, the <system> shall <response>.`
- Unwanted behaviour: `If <condition>, then the <system> shall <response>.`
- Optional feature: `Where <feature is included>, the <system> shall <response>.`

And:

- One sentence, active voice, one thought. Split anything joined by "and".
- No vague terms (the list is in `tools/config.toml`), no "etc.", no escape
  clauses such as "where possible".
- Quantities have units and, where it matters, a tolerance or range.
- State what, not how. Design belongs in `design/` and `docs/decisions/`.
- Use glossary terms capitalised and exactly as defined in
  `00_glossary.sdoc`. Add a `[TERM]` before using a new one.
- Quality requirements need a measurable criterion (for example
  "95 % of requests within 200 ms at 50 concurrent clients").

## Fields

- `STATUS`: `Draft` until every linked question is answered and a human has
  approved it. Only a human sets `Approved`.
- `ACCEPTANCE`: Given/When/Then; each Then becomes at least one test.
  Required when `VERIFICATION: Test`.
- `COMPONENT`: must exist in `design/components.toml`.
- `MILESTONE`: integer. A requirement may only depend on the same or a lower
  milestone. Milestone 0 is the walking skeleton.
- `DEPENDS_ON`: only for dependencies the component graph does not already
  imply. Direct dependencies only.
- `SOURCE`: the idea, source document or person the requirement came from.

## Unknowns

Do not invent facts. Record an `[ASSUMPTION]` or a `[QUESTION]` in
`90_open_items.sdoc` with a Parent relation to the affected requirement, and
leave that requirement in `Draft`.
