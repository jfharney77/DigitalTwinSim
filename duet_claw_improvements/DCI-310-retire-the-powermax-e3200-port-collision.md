# DCI-310 Retire the last port collision: DellPowerMax and DellPowerSwitchE3200 both serve on :8005 and :5178, so `dev.sh` cannot run them together and `smoke.sh --all` has to wait between them; move the E3200 to the next free pair and empty `knownCollisions`

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-14

## Summary

`ports.json` registers 135 twins and keeps one entry under
`knownCollisions`: `backend:8005` and `frontend:5178` are each held by both
`DellPowerMax` and `DellPowerSwitchE3200`. The registry's test allows it as
historical; `scripts/smoke.sh` carries a comment ("PowerMax and E3200
share ports") and a wait loop so `--all` does not see the ports busy; the
root README and CLAUDE.md list both twins on the same pair. Every other
twin since has had its own pair from `scripts/new_twin.py`'s
`allocate_ports`.

This item gives `DellPowerSwitchE3200` the next free pair (today
backend 8140, frontend 5313; read from `allocate_ports` at build time) in
every file that carries it, empties `knownCollisions`, and tightens the
test so the empty list stays empty.

## Motivation

- A reader running two twins side by side (the storage and network pillars
  are natural neighbours) gets an "address in use" error with no hint why.
- `TWIN_IMPROVEMENTS.md` item 2 introduced the registry because ports had
  collided twice; one of the two is still there.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `ports.json`: both twins `{"frontend": 5178, "proxyDefault": 8005,
  "backend": 8005}`; `knownCollisions` lists the pair; highest registered
  backend 8139, frontend 5312; reserved 5170 to 5172.
- `DellPowerSwitchE3200/scripts/start_backend.sh` (`--port 8005`) and
  `DellPowerSwitchE3200/frontend/vite.config.ts` (`port: 5178`, proxy
  default `http://localhost:8005`).
- Mentions of the shared pair in `README.md` and `CLAUDE.md` tables,
  `components.json`, `crossrefs.json`, `glossary.json` and
  `glossary-index.json` (generated), and the comment in `scripts/smoke.sh`.
- `CustomerSetup/tests/test_links.py::test_ports_registry` allows the
  listed collisions; `tools/check_twins.py` checks each twin's scripts
  against the registry.

## Proposed design

- New pair for the E3200 from `allocate_ports(registry)`.
- Update the E3200's start script, Vite config (port and proxy default),
  `ports.json`, the two documentation tables; regenerate
  `components.json`, `crossrefs.json` and the glossary files with their
  scripts rather than by hand.
- Remove `knownCollisions` entries; change `test_ports_registry` to assert
  the key is absent or empty, and drop the smoke script's comment (keep its
  generic wait loop).

## Implementation steps

1. Run `allocate_ports` to get the pair; edit the E3200's two files and
   `ports.json`.
2. Regenerate the derived JSON files with `scripts/gen_components.py` and
   the glossary and cross-reference generators.
3. Update README and CLAUDE.md rows; tighten the registry test.
4. Run `tools/check_twins.py`, `test_links.py`, and start both twins at
   once with `scripts/dev.sh` to confirm.

## Acceptance criteria

- `ports.json` has no duplicate backend or frontend port and no
  `knownCollisions` entries; the registry test fails if one is added.
- `tools/check_twins.py` passes for every twin.
- `DellPowerMax` and `DellPowerSwitchE3200` run at the same time.

## Effort estimate

S (about 1 hour): two config files, one registry entry, regenerated JSON
and one test change.

## Risks

- Any bookmark or note pointing at :5178 for the E3200 breaks; the README
  row is the place a reader looks, and it is updated.
- Generated files must be regenerated, not hand-edited, or the next
  generator run reverts them.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-second batch). Ports read from
  `ports.json` and the two twins' files on `5f368ec`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
