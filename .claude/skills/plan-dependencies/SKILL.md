---
description: Propose component allocation, milestones and dependency edges for requirements, then regenerate the roadmap. Use when requirements lack planning fields or the component graph needs review.
---

# Plan dependencies

Scope: $ARGUMENTS (a component, a section, or UIDs). Work on one component
or section at a time so that the proposal stays reviewable.

1. Read `design/components.toml`, `design/architecture.md` and the
   requirements in scope.
2. **Components first.** If a requirement fits no existing component,
   propose a new component with its `depends_on` and a one-line reason.
   "B depends_on A" means B cannot be built or tested without A.
3. **Allocate** each leaf requirement to exactly one component.
4. **Milestones.** Milestone 0 is the walking skeleton: the thinnest
   end-to-end path. Later milestones are vertical slices, each a small set
   of leaves that together form one testable behaviour. A requirement may
   depend only on the same or a lower milestone.
5. **Requirement-level `DEPENDS_ON`** only where the order inside a
   component or milestone matters and the component graph does not imply
   it. Direct edges only. Typical case: the requirement that introduces a
   data entity precedes the ones that use it.
6. **Effort** S/M/L, relative. Leave `PRIORITY` to the human unless told.
7. Present the proposal as a table (UID, component, milestone, depends on,
   effort, reason) and wait for approval before editing.
8. After approval, write the fields, then run
   `python3 tools/spec.py lint` (reports cycles and milestone violations)
   and `python3 tools/spec.py roadmap`.

Do not move a requirement to a later milestone to resolve a cycle without
saying so. A cycle usually means a requirement is not atomic or an interface
is missing; propose the split.
