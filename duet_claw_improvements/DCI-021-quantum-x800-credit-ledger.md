# DCI-021 Draw the credit ledger on the Quantum-X800 fabric map

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

The Quantum-X800 twin's whole lesson is credit-based flow control: a sender
never transmits without a receiver credit, so incast makes senders wait instead
of dropping. Its map, `FabricView.tsx`, never shows a credit. It lights whole
regions and draws every link the same thin line. Draw the credits: a small
credit meter at the receiving end of each leaf link, links whose width and tone
follow their load, and senders that visibly pause with a dashed "waiting" link
during the incast burst. The `packets_sent_without_credit = 0` counter then has
a picture behind it.

## Motivation

- The counters panel prints `stallMicrosPerSec` and a zero for packets sent
  without credit, but the map stays the same during `credits`, `burst` and
  `steady`. A learner cannot see where the credits are, which receiver ran out,
  or which senders are waiting.
- The phase list in `DellQuantumX800/backend/app/models.py` already tells a
  credit story in order: `credits` (receivers grant buffer credits), `burst`
  (incast: senders stall on credits), `steady`. Each phase has a natural
  picture: meters fill, one meter drains to empty, senders' links go dashed.
- The SHARP phase says "less data crossing, more work finishing". Link width
  that follows load makes that visible: spine links thin out while
  `allreduceGbps` rises.

## Current state

- `DellQuantumX800/frontend/src/components/FabricView.tsx` (225 lines). It is
  data-driven: draws regions by `RegionKind` (spine, leaf, endpoint, manager,
  optics, cooling), derives the full leaf-to-spine mesh and the endpoint
  links from the region list, and brightens regions in the `active` set. Every
  link is a plain `<line>` of one width and colour.
- `FabricState` (models.py) carries `phase`, `active_regions`, `fabric_tbps`,
  `peak_link_percent`, `packets_sent_without_credit` (always 0),
  `stall_micros_per_sec` and `allreduce_gbps`. Nothing per link.
- `FabricCounters.tsx` shows the counters as numbers.
- Checked against `future_enhancements/11` (moving particles along power,
  coolant and data paths), `22` (one palette for region kinds), `24` (draw the
  trace's numbers), and both `physics_specs/VISUAL_IMPROVEMENTS*.md`: none
  names the Quantum-X800 twin or draws credits. `11`'s particles could later
  ride on these links; this item does not need them. `PhysicsFabric` and
  `DellPowerSwitchSN6000` model Ethernet losslessness (PFC), a different
  mechanism, and are untouched.

## Proposed design

### Data (backend, illustrative and labelled so)

Add to `FabricState` an optional list, empty for phases before `credits`:

```python
class LinkState(CamelModel):
    a: str            # region id, upstream end (spine or leaf)
    b: str            # region id, downstream end (leaf or endpoint)
    load_percent: int # 0..100, this link's utilisation
    credit_fill: float  # 0..1, free receive buffer at b's port, as credits
    waiting: bool     # sender at a holds data and has no credit
```

`link_states: list[LinkState] = []`. Values are illustrative, written in the
engine per phase from the topology, with three rules the tests pin:

1. `waiting` implies `credit_fill == 0` on that link.
2. Any link with `waiting` true occurs only in `burst`, and
   `stall_micros_per_sec > 0` in exactly the steps that have one.
3. `max(load_percent)` over links equals `peak_link_percent`.

In `burst`, pick one endpoint as the incast receiver: its leaf downlink runs at
100 %, its credit meter is at 0, and the leaf's uplinks from the spines that
feed it are `waiting`. Other links keep normal credit.

### Drawing

- **Link width and tone.** Stroke width `0.25 + 0.9 × load/100` in the
  anatomy's units; tone steps through the existing `leaf` and `spine` stroke
  colours toward the active fill as load rises. No new palette; reuse
  `KIND_STYLE`.
- **Credit meter.** A 3 × 0.8 unit bar just above the receiving port of every
  leaf-to-endpoint and spine-to-leaf link, filled to `credit_fill`. Empty
  outline when 0, with a one-character "0" in the error token beside it.
- **Waiting.** A waiting link draws dashed (`strokeDasharray="0.8 0.6"`) with
  the dash offset animated slowly backwards, so it reads as "held", and the
  sender end gets a small pause glyph (two bars). Under
  `prefers-reduced-motion`, no animation, dashes only.
- **Legend.** One line under the map: "Bar = free credits at the receiver.
  Dashed = sender waiting for a credit. Nothing is ever dropped." The last
  sentence echoes the always-zero counter.
- **Tours.** The `camera` and `regionLook` props keep working; meters and
  links take the region's ghost opacity, so the existing tour stops still
  frame correctly.
- **Accessibility.** Each meter gets a `<title>` ("Leaf 2 to GPU 5: 0 % credits,
  sender waiting"), in line with `future_enhancements/17`.

## Implementation steps

1. Add `LinkState` and `link_states` to `models.py`; mirror in
   `frontend/src/types.ts` (check camelCase by hand per CLAUDE.md).
2. Fill `link_states` in the engine for `credits`, `ready`, `collective`,
   `sharp`, `burst` and `steady`, derived from the anatomy's region ids.
3. Tests: the three rules above; every `a`/`b` is a real region id; links
   exist only between adjacent tiers; `link_states` empty before `credits`;
   `credit_fill` in [0, 1].
4. Extend `FabricView.tsx` with an optional `links` prop; draw widths, meters,
   dashes and pause glyphs. Without the prop it draws exactly as today.
5. Pass `state.linkStates` from the page; add the legend line.
6. Add a smoke check that the `burst` step renders at least one dashed link.
7. `npm run build`, the twin's backend tests, and `tools/check_twins.py`.

## Acceptance criteria

- During `credits`, every meter fills; during `burst`, exactly one receiver's
  meter is empty and its feeding links are dashed; in `steady` none are dashed.
- The widest link on the map is the one whose `loadPercent` equals
  `peakLinkPercent`.
- In `sharp`, spine links are visibly thinner than in `collective` while
  `allreduceGbps` is higher.
- An old response without `linkStates` renders unchanged.
- Reduced motion shows dashes without animation.

## Effort estimate with reasoning

M (about 4 to 6 hours). The topology is already derived from region data, so
links have ids; the work is one optional model field with three invariants,
per-phase values in the engine, and about 100 lines of SVG. No new physics.

## Risks

- Per-link numbers are illustrative; a learner may read them as measured.
  Mitigation: the legend and the field docstring say "illustrative", like the
  twin's existing `elapsed_seconds`.
- Meters on a dense map can clutter. Mitigation: draw meters only on links
  touching the active set outside `burst`.
- The in-flight Visual set (CLAUDE.md on `add-ai-factory-twins`) may be editing
  shared twin-ui pieces; this change is local to the twin's own component, but
  check the in-flight list before starting.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted. It moved `DellQuantumX800/frontend/src/components/FabricView.tsx` to the shared palette (`kindStyles`, `kindActiveFills`) and added pan and zoom (`usePanZoom`); the credit-ledger colours should come from the same palette.
- 2026-12-05 04:00 ET check: still Proposed. `bf67a14` gave the twin
  `viz.py` charts, one of them `packetsSentWithoutCredit` over the trace, and
  a five-line change to `FabricView.tsx`; there is still no per-link state
  and no ledger drawn on the links. The new chart is the whole-fabric total
  this item's per-link ledger should sum to.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellQuantumX800/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
