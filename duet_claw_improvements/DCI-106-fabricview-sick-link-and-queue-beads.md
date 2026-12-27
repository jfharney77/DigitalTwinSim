# DCI-106 Draw the sick link and the queues on PhysicsFabric's FabricView: the gray link marked where it runs, a queue bead on every uplink, and the flows the hash piled on the worst one

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

PhysicsFabric's gray-failure lesson is that every status light stays green
while one link quietly loses goodput. `FabricView`, the twin's map, cannot
show that lesson: it colours each leaf-to-spine line by load only, so the
sick link looks exactly like its neighbours, and the map never says which
link it is. This item draws three things on the existing topology: the gray
link in its own place with a hatch whose density follows its frame loss, a
queue bead at the spine end of every uplink sized by the engine's own queue
multiplier, and on the worst link one tick per flow the static ECMP hash put
there, against a bracket at the fair share.

## Motivation

- The gray link is the twin's adversarial story, and since DCI-033 it is a
  margin dial with a real FEC cliff behind it. A reader who moves the margin
  from −1.11 dB to −1.25 dB sees the Link health panel change (goodput factor
  0.886 to 0.592 on the `sn6000-static` preset, read from the engine) but
  nothing on the picture of the fabric.
- The map's thick dashed line marks the most-loaded link, `l0-s0`. A reader
  can easily conclude that the hot link is the sick one. The point of a gray
  failure is that it is usually not: load and health are independent.
- Queueing is the README's second core lesson ("congestion → latency/loss,
  the storage app's 1/(1−ρ) knee, per link"), but the map shows ρ as a
  colour, not what ρ costs. A bead that swells near the knee shows the cost.
- DCI-048 gave the fabric an exact ECMP collision model (`EcmpState`:
  `worstLinkFlows` against `fairFlows`), printed in the Instruments panel.
  Ticks on the worst link make "the hash put five flows where two belong"
  visible where it happens.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsFabric/frontend/src/components/FabricView.tsx` (236 lines) draws
  the region blocks painted by `regionLoad`, a single animated flow line, and
  for the fabric products one line per `linkLoad` key `l{i}-s{j}` between the
  leaf band and the spine band, coloured by `loadColor(v)`. The worst link is
  1.4 units wide with a dashed white overlay above 90 %; dead links are grey.
  Nothing reads `state.linkHealth`, `state.ecmp` or `state.latencyUs`.
- `PhysicsFabric/backend/app/engine.py` builds `link_load` from a fixed
  deterministic pattern: link `(0, 0)` carries the worst load, the rest
  spread between mean and worst. The gray-failure event sets `gray_margin`
  and applies `gray_factor` to the affected flows' completion time and to
  `affectedFlowPenaltyPct`, but records no link key: the engine knows a link
  is sick, not which one.
- The engine's queue rule (line 490): `queue_mult = 1/(1−ρ)` when the worst
  link is past `queue_onset` (0.9), otherwise `1 + 0.2·ρ`. It is computed for
  the fabric as a whole, not per link.
- `LinkHealthPanel.tsx` already prints margin, BER, corrected and
  uncorrectable codewords and the go-back-N and selective goodput. The map is
  the only view of the fabric that ignores them.
- Running the unchanged engine on `sn6000-static`: `steady` mean 31.2 %,
  worst 42.8 %; `allreduce` mean 62.5 %, worst 68.6 %; `elephants` mean
  39.1 %, worst 81.5 %. The gray link's goodput factor at margins 0, −1.0,
  −1.11, −1.2, −1.25 and −1.3 dB is 1.000, 0.971, 0.886, 0.722, 0.592 and
  0.454.

## Proposed design

### Engine (two fields, no change to any existing number)

- `gray_link: str | None`: the key of the sick link while a gray failure is
  active. A new constant `gray_link_key = "l0-s2"` (estimated, documented as
  a deliberate choice: not the worst link, so load and health are seen to be
  independent). The E3200 campus product uses `"a1-u0"`.
- `link_queue_mult: dict[str, float]`: the engine's own queue rule applied
  per link, `1 + 0.2·ρ` below `queue_onset` and `1/(1−ρ)` at or above it, ρ
  clamped at 0.99. For the gray link ρ is divided by its goodput factor, since
  retransmitted frames ride the same wire. The fabric-wide `queue_mult` is
  unchanged, so `latencyUs` and the golden digest stay the same.

### Frontend layout helper

`PhysicsFabric/frontend/src/linkGlyphs.ts`, pure, with Vitest cases:

- `beadRadius(mult)`: `0.35 + 0.45·log2(mult)`, clamped to 0.35..2.0, so
  1.0 gives the smallest bead, 2× adds 0.45, and 10× (the knee) about 1.85.
- `hatchSpacing(frameLossRatio)`: from 3.0 units at FLR ≤ 1e-6 down to 0.6
  units at FLR ≥ 1e-2, linear in log10(FLR). Healthy or absent: no hatch.
- `flowTicks(ecmp, maxTicks = 12)`: `worstLinkFlows` ticks (capped, with a
  "+n" label beyond the cap) and the fair-share bracket at `fairFlows`.

### Drawing (inside the existing `linkLoad` group)

1. Every uplink keeps its load colour. At its spine end, a bead of
   `beadRadius(link_queue_mult[k])` in the same colour with a dark outline;
   a `<title>` gives "l3-s1: 64 %, queue ×1.13".
2. The gray link: a second stroke of the same geometry with a 45° hatch
   pattern in amber (`#e8c33d`) at `hatchSpacing(FLR)`, plus a small
   label "FEC" at its midpoint with the goodput factor ("FEC · 0.59"). The
   status light glyph in the corner stays green, with the caption "status:
   all green", because that is the lesson.
3. The worst link: ticks perpendicular to the line near its leaf end, one per
   flow from `flowTicks`, and a bracket where the fair share ends. With
   adaptive routing on, the ticks fall inside the bracket.
4. The legend line gains "bead = queue delay · hatch = frame loss".

Labels use `inkFor` and must pass DCI-035's contrast check on the hatch.

## Implementation steps

1. Add `gray_link_key` (and the campus key) to `constants.py` with source
   "deliberate choice, see DCI-106".
2. Emit `gray_link` and `link_queue_mult` in `SimState`; add them to
   `types.ts` (`grayLink`, `linkQueueMult`, camelCase checked by hand).
3. Engine tests: `gray_link` is None before the event and after
   `clear-gray`; `link_queue_mult[k] == 1 + 0.2·ρ` for every link below the
   onset on `steady`; the gray link's multiplier is at least its neighbour's
   at equal load; golden digests unchanged except for the two new fields.
4. Write `linkGlyphs.ts` and its Vitest cases (bead monotone and clamped;
   hatch spacing at FLR 1e-3 between the ends; ticks capped at 12 with
   "+n").
5. Draw the beads, hatch, FEC label and ticks in `FabricView`; leave the
   campus branch's geometry as is apart from the bead and the hatch.
6. Run the `gray-failure` guided scenario and the `elephants` preset and
   check the acceptance criteria by eye and with the e2e SVG contrast job.

## Acceptance criteria

- With the gray-failure scenario at −1.11 dB, the hatched link is `l0-s2`,
  not the dashed worst link, and its label reads "FEC · 0.89"; at −1.25 dB
  the hatch is visibly denser and the label reads "FEC · 0.59".
- On `steady` every bead is near its minimum; on `elephants` the worst
  link's bead is the largest on the map.
- On `sn6000-static` with `elephants`, the worst link shows
  `worstLinkFlows` ticks and a bracket at `fairFlows`; on `sn6000-adaptive`
  the ticks fit inside the bracket.
- No existing trace number changes; `latencyUs` is byte-identical.
- Vitest and the backend suite pass; DCI-035's contrast check passes on the
  new labels.

## Effort estimate with reasoning

M (about 4 to 5 hours): two engine fields with three tests, one small layout
helper with Vitest cases, and drawing inside an existing SVG group. The only
judgement call is the hatch density mapping, which is cosmetic.

## Risks

- The link loads are a deterministic pattern, not a routed flow model; the
  beads inherit that. The map must not imply that the bead is a measured
  queue; the legend says "queue delay from load".
- Putting the gray link on a fixed key is a teaching choice. If DCI-033's
  remaining work later attaches the margin to a specific port, use that key
  instead.
- The engine's queue rule is discontinuous at the onset (1.18 just below 0.9,
  10 at 0.9). Beads will jump there. That is faithful to the engine; DCI-070
  (p99 from the queue) is the place to smooth it.

## Status history

- 2026-12-08: Proposed. `FabricView.tsx`, `engine.py`, `types.ts` and the
  README read on `8a5be8a`; the load and goodput figures from running the
  unchanged engine on the `sn6000-static` preset.
- 2026-12-08: Approved. John wrote "Approve DCI-106, 107 108 109 110" in
  the channel at 23:31 UTC; kept at P1 and moved to the top of the build list.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/linkGlyphs.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
