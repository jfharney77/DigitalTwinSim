# 50. A generator for new twins

- **Category:** Platform and tooling
- **Effort:** medium (about a week)
- **Status:** proposed

## Problem

Each of the last hundred twins began as a copy of another, followed by renaming a package, changing ports in five files and deleting a stale lockfile. Agents collided on duplicate workspace names in every parallel round.

## Proposal

Add `scripts/new_twin.py <Name> --template <Twin>`, which copies, renames, assigns the next free ports, registers the twin and leaves failing placeholder tests.

## Design notes

- Allocate ports from `ports.json` under a file lock so parallel runs cannot collide.
- Add the `EDITORIAL` stub, the CI entry and the conftest in one step.
- Longer term, move shared models and routes into `twinkit` so a new twin is data plus an engine (improvement spec item 13).

## Acceptance checks

- Two concurrent invocations produce two twins with distinct ports and package names.
- A freshly generated twin builds, and its tests fail only on the placeholders.

## Risks and open questions

- A generator freezes the template's flaws; pair it with the consolidation.
