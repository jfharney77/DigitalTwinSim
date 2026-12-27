# 48. Triage the seven scaffolds

- **Category:** Content and provenance
- **Effort:** medium (about a week)
- **Status:** built 2026-11-25 — four specs archived under `archive/`, two kept with a reason, `DellObjectScale` built; every scaffold carries a dated decision enforced by `gen_components.py`.

## Problem

Seven components have been spec-only since the discovery loop ended: AI Data Platform, Automation Studio, Telecom Blocks, APEX, MDR, XE7745 and ObjectScale. They occupy rows in every table and reserved ports, and some overlap twins built since.

## Proposal

Decide each one: build, merge into an existing twin, or archive.

## Design notes

- `DellAIDataPlatform` overlaps `DellDataLakehouse` in name; `DellPowerEdgeXE7745` is a personality in `PhysicsCompute`.
- Archived specs move to `archive/` with status `archived`, which the lifecycle rules already support.
- Build the ones that fill a concept gap; object storage is the clearest.

## Acceptance checks

- No component remains in `scaffold` without a dated decision.
- Released ports are removed from the reservation notes.

## Risks and open questions

- Archiving loses the worked-out invariants; keep the spec file in the archive.
