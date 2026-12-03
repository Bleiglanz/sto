---
description: Draft new requirements in the project's StrictDoc grammar from a description, an idea file or source documents. Use when asked to add, write or derive requirements.
---

# Draft requirements

Input: $ARGUMENTS (a description, or paths under `docs/ideas/` or `docs/sources/`).

1. Check the branch. If it is not `spec/...` or `change/...`, ask to create
   `spec/<topic>` first.
2. Read the input, `requirements/grammar.sgra`, the glossary, and the
   existing requirements in the affected area so that you do not duplicate
   or contradict them.
3. Decide the level for each new item:
   - `SYS`: a goal of the system, independent of design, has children.
   - `SRD`: one implementable, testable behaviour with a `SYS` parent.
4. Write each requirement following `.claude/rules/sdoc.md`. Get UIDs from
   `python3 tools/spec.py next-uid <PREFIX>`. Set `STATUS: Draft`. Fill
   `SOURCE` with the file or person it came from.
5. For anything the input does not settle, add a `[QUESTION]` or
   `[ASSUMPTION]` in `90_open_items.sdoc` linked to the requirement. Do not
   fill gaps with plausible guesses.
6. Add missing glossary terms.
7. Run `strictdoc export . --output-dir build/spec` and
   `python3 tools/spec.py lint`. Fix all errors.
8. In an idea file that was used, add a first line `→ <UIDs>` so that it is
   visible what has been promoted.
9. Report: the new UIDs with their one-line statements, the open questions,
   and anything in the input you deliberately left out and why.

Leave `COMPONENT`, `MILESTONE`, `PRIORITY`, `EFFORT` and `DEPENDS_ON` empty
unless the input states them; `/plan-dependencies` proposes them later.
