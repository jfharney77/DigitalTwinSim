# DCI-391 Draw the data path on DellPowerProtect's SiteView: arrows from the workloads through PPDM and the production Data Domain, across the gap to the vault, CyberSense and the clean room, lit only on the step that uses them; a logical-over-stored stack on each Data Domain (500 TB written, 25 TB kept, 20 : 1); and a Retention Lock badge on the vault from the `airgap` step on

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`DellPowerProtect`'s whole lesson is a data path: data leaves the
workloads, is deduplicated on the production Data Domain, crosses a gap
that is open only for a while, is locked in the vault, is scanned, and is
the source of the restore after the attack. `SiteView` draws none of that
path. It draws eight boxes, lights the ones in `activeRegions`, and
prints "SPACE ALERT" on failed ones. A reader cannot see which way the
data moves, that the gap is a link that opens rather than a box that
glows, or that the trace's two headline numbers (`logicalTb` 500 and
`storedTb` 25) are a 20 : 1 reduction sitting inside one appliance.

This item adds three things, all from fields the trace already sends:

1. **Path arrows** between region edges, one per hop of the story, drawn
   dim by default and bright (with a moving dash) when both of their ends
   are in the step's `activeRegions`.
2. **A dedupe stack** inside `dd-prod` and, once a copy has crossed,
   `dd-vault`: a tall outlined bar for `logicalTb` and, beside it, a short
   filled bar for `storedTb`, at one shared scale, with "20 : 1" under it.
3. **A Retention Lock badge** (a small padlock glyph and "locked") on
   `dd-vault` from the `airgap` phase on, so the reader sees the copy
   become immutable at the step that says it does.

Related but separate: DCI-056 draws copies on a shelf and the gap as a
gate on `PhysicsResilience`'s `ResilienceView`. This item is for the
product twin, whose trace has no per-copy list; it draws the path and the
reduction instead.

## Motivation

- The trace's `label`s narrate a path ("The air gap opens — a copy
  crosses into the vault"), but the map shows a set of lit boxes. In the
  `replicate` step the lit set is `dd-prod`, `gap`, `dd-vault`; in
  `recover` it is `dd-vault`, `recovery-host`, `gap`, `dd-prod`. Same
  boxes, opposite meaning (copy out, restore in), and only an arrow says
  which.
- `LifecycleCounters` shows 500 TB and 25 TB as numbers. The ratio is the
  reason one appliance holds a month of backups, and a bar the length of
  20 boxes beside one box makes it physical.
- Retention Lock is the property the `attack` step depends on (the
  attacker cannot delete the vault copy). Today nothing on the map changes
  when it arms.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerProtect/frontend/src/components/SiteView.tsx` (263 lines):
  regions as rects with fitted labels, `active` and `failed` sets, the
  PRODUCTION and vault orientation labels, tour camera and `regionLook`.
  No edges, no per-step data beyond the two sets.
- `DellPowerProtect/backend/app/anatomy.py`: eight regions:
  `workload-vm` (1, 6, 16 × 14), `workload-db` (1, 24, 16 × 14),
  `backup-server` "PPDM" (1, 42, 16 × 12), `dd-prod` (20, 6, 22 × 48),
  `gap` (45, 21, 10 × 16), `dd-vault` (58, 6, 22 × 48), `cybersense`
  (83, 6, 16 × 20), `recovery-host` "Clean room" (83, 29, 16 × 13) and
  `mgmt` (83, 45, 16 × 9).
- `DellPowerProtect/backend/app/models.py`: `LifecycleState` with
  `phase` (`idle`, `backup`, `dedupe`, `replicate`, `airgap`, `scan`,
  `attack`, `recover`, `restored`), `active_regions`, `logical_tb`,
  `stored_tb`, `elapsed_hours`, `copies_scanned`, `copies_flagged`.
- `DellPowerProtect/backend/app/engine.py`: `logical_tb` 0, 100, 500 …
  520 and `stored_tb` 0, 20, 25 … 26 across the nine steps.

## Proposed design

A pure helper, `DellPowerProtect/frontend/src/siteMarks.ts`:

```ts
type Hop = { id: string; from: string; to: string; kind: "backup" | "replicate" | "scan" | "restore" };
export const HOPS: Hop[];            // workload-* -> backup-server -> dd-prod -> gap -> dd-vault
                                     // dd-vault -> cybersense; dd-vault -> recovery-host -> gap -> dd-prod
export function hopsLit(phase: LifecyclePhase, active: string[]): Set<string>;
export function stack(logicalTb: number, storedTb: number): { logical: number; stored: number; ratio: string } | null;
export function locked(phase: LifecyclePhase): boolean;   // true from "airgap" on
export function vaultHasCopy(phase: LifecyclePhase): boolean; // true from "replicate" on
```

- **Which hops light.** A hop lights when both ends are in
  `activeRegions` *and* its `kind` matches the phase (`backup` and
  `dedupe` → backup hops; `replicate` → replicate hops; `scan` → scan;
  `recover` → restore). This rule keeps `recover`'s restore arrows from
  also lighting the replicate arrow that joins the same two boxes.
- **Geometry.** Arrows run between the facing edges of the two region
  rects (mid-height of the overlap band, or centre-to-centre when they do
  not overlap), computed from the anatomy, so a different deployment is
  still data. The gap hop is drawn as two segments with a break in the
  middle of the `gap` rect when the hop is not lit (closed) and joined
  when it is (open).
- **Stack.** Inside the appliance rect, two bars bottom-aligned, logical
  as an outline and stored as a fill, scaled so the logical bar is 80 % of
  the rect's height at the trace's maximum `logicalTb` (520). The ratio
  label is `round(logical / stored)` followed by " : 1", shown only when
  `storedTb > 0`.
- **Lock.** A 2.4-unit padlock glyph in the top-right corner of
  `dd-vault` and "locked" in the kind's text colour; no colour change of
  the region itself, so it never reads as an alert.
- **Accessibility.** Each lit hop gets a `<title>` ("Backup: VMs & apps to
  PPDM") and the map's screen-reader summary adds one line per step:
  "Data moving: production Data Domain to vault, across the open gap."
  Motion respects `prefers-reduced-motion` (dashes still, no animation).
- `SiteView` takes optional `phase`, `logicalTb`, `storedTb` props;
  without them it draws exactly as today, so the anatomy page and the
  tour are unchanged.

## Implementation steps

1. Read `anatomy.py` for every region id and rect, and `engine.py` for the
   nine steps' `phase`, `active_regions`, `logical_tb` and `stored_tb`.
2. Write `siteMarks.ts` and `siteMarks.test.mjs` (node test runner, as the
   other twins' frontend tests): `hopsLit` for every phase of the real
   trace (dump it with the twin's own `/api/simulate` fixture or
   `golden.json`), `stack(500, 25).ratio === "20 : 1"`,
   `stack(0, 0) === null`, `locked` false before `airgap` and true after,
   and no restore hop lit in `replicate`.
3. Add the arrows layer under the regions (so labels stay on top), the
   stack inside the two appliance rects, and the badge to `SiteView`.
4. Pass `phase`, `logicalTb`, `storedTb` from `App.tsx`'s current state.
5. Check the tour still frames correctly with arrows present (the camera
   boxes are in anatomy units, so nothing should move).

## Acceptance criteria

- On `replicate` exactly the production-to-vault hops are lit, with the
  gap joined; on `recover` exactly the vault-to-clean-room-to-production
  hops are lit; on `attack` no hop into the vault is lit.
- The stack reads 20 : 1 on `dedupe` and stays within the appliance rect
  at every step.
- The badge appears at `airgap` and stays to the end.
- With no trace props, `SiteView` renders byte-identical SVG to today
  (snapshot test).
- Reduced motion: no animated dash.

## Effort estimate

M (2 to 6 hours): one pure helper with tests, an arrows layer and two
small glyph groups in one component, and three props from `App.tsx`.
The geometry is simple because every region is an axis-aligned rect.

## Risks

- Busy map: eight boxes plus seven arrows. Mitigation: unlit arrows at
  25 % opacity and 0.25 stroke, and only the step's hops bright.
- The ratio is the trace's illustrative figure. The label stays "20 : 1
  in this story", not a product claim; the twin's own copy already says
  the figures are illustrative.

## Status history

- 2026-12-17: Proposed (catalog run, 08:00 ET slot, started from the
  channel). `SiteView.tsx`, `anatomy.py`, `models.py` and `engine.py`
  read on `add-ai-factory-twins` at `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
