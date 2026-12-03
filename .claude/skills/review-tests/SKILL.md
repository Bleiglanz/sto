---
description: Independently judge whether the tests linked to a requirement actually verify its statement. Use in a fresh session after an implementation, before merging.
---

# Review tests against a requirement

UID: $ARGUMENTS.

Run this in a session that did not write the code. Do not read the
implementation before step 3, and do not edit anything.

1. `python3 tools/spec.py show <UID>`: read the statement and the acceptance
   criteria. Note the linked test locations.
2. Read only those tests. For each Then clause decide: is there an
   assertion that fails if the clause is violated?
3. Now read the implementation. Name one plausible wrong implementation
   (off-by-one, missing condition, wrong status, default not applied) and
   say whether the tests would catch it.
4. Check the negative side: does the statement have a condition
   ("When", "If", "While") whose opposite case is also tested?

Output per Then clause: covered / weak / missing, with the test name and
the reason. Verdict: accept, or the list of tests to add.
