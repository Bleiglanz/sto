---
description: Review requirements for quality, consistency and verifiability. Use before a spec pull request or when asked to check requirements.
---

# Review requirements

Scope: $ARGUMENTS (UIDs or files). With no argument, review the requirements
changed against `main`: `python3 tools/spec.py impact --base main`.

Do not edit anything. Produce findings only.

For each requirement in scope, check:

1. **Necessary**: does it trace to a parent and a source? Would anything be
   lost if it were removed?
2. **Singular**: exactly one behaviour. Flag "and", lists of responses,
   several conditions.
3. **Unambiguous**: could two developers build different things from it?
   Name the two readings.
4. **Verifiable**: is there a finite test with a clear pass or fail? Does
   each Then clause in ACCEPTANCE follow from the statement, and does the
   statement need nothing beyond those clauses?
5. **What, not how**: flag design decisions in the statement.
6. **Complete**: conditions, units, ranges and error cases stated.
7. **Terms**: every domain term is in the glossary and used with one meaning.

Then across the set:

8. **Conflicts**: pairs that cannot both hold. Quote both UIDs.
9. **Duplicates and overlaps**.
10. **Gaps**: behaviour a parent demands that no child covers; obvious
    failure cases with no requirement. Mark these as suggestions.

Output a table: UID, severity (blocker / should fix / note), finding,
proposed rewording. End with the list of UIDs that are fit for `Approved`.
A human decides the status.
