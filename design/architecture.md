# Architecture

How the requirements are met. This is design, not specification: it may
change without changing what the Service must do.

## Components

The authoritative list and dependency graph is `components.toml`. Describe
each component here in a few lines: its responsibility, its public interface,
and what it must not know about.

| Component | Responsibility | Depends on |
|---|---|---|
| config | Reads settings from the environment | none |
| http | Router, handlers, HTTP concerns | config |

## Walking skeleton (milestone 0)

One request path through every layer that exists, built and tested in CI.
Each later milestone adds a vertical slice to it.

## Cross-cutting concerns

Error handling, logging, security, performance. Each is either a Quality or
Constraint requirement that applies to every change, or a decision record in
`docs/decisions/`.
