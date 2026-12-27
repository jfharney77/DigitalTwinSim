# DCI-356 Draw the one question and the four pipes on DellExascale's PlatformView: a layout token that goes to the metadata server and back once, four stripe pipes as wide as each data server's share (3,000 Gb/s each at first stripe, 12,000 at full feed, 9,000 flowing the other way at the checkpoint), and a sum bar that meets Dell's 6 TB/s line at 48,000 Gb/s

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

DellExascale's one idea is that a parallel file system asks the metadata
server one question, gets a layout, and then reads from every data server at
once with the metadata server out of the path. `PlatformView` shows none of
that motion. It lights regions: on the `layout` step it lights `clients`,
`fabric` and `metadata`; on every bulk step it lights `clients`, `fabric`,
the four `data-ds*` servers and their media. A lit block looks the same at
3,000 Gb/s and at 48,000 Gb/s, reads look the same as checkpoint writes, and
the metadata server's absence from the data path is only the absence of a
highlight.

This item draws three things over the existing map, all computed from
fields the trace already serves:

1. **The one question.** On the `layout` step a small token travels
   `clients → metadata → clients` along the fabric, once. From then on,
   while `layoutHeld` is true, the token sits as a badge on the client
   block ("layout held"), so the reader sees that the answer is kept and
   reused, not asked again.
2. **Four stripe pipes.** On every bulk step one pipe per streaming data
   server, from the fan-out to the client block, each as wide as
   `throughputGbps / dataServersStreaming`. The arrows point toward the
   clients for reads and toward the servers on the `checkpoint` step,
   which writes; on `tier` they point from the data servers to the object
   protocol block.
3. **A sum bar with Dell's line.** Beside the map, a horizontal bar of
   `throughputGbps` against a fixed 48,000 Gb/s mark labelled "6 TB/s per
   rack (Dell's figure)". The metadata block carries a tag reading "0 Gb/s
   of data" on every bulk step.

| Step | `throughputGbps` | Servers | Each pipe | Direction | Bar |
|---|---|---|---|---|---|
| `layout` | 0 | 0 | none (token travels) | question and answer | 0 % |
| `stripe` | 12,000 | 4 | 3,000 Gb/s | reads, to clients | 25 % |
| `feed` | 48,000 | 4 | 12,000 Gb/s | reads, to clients | 100 % |
| `checkpoint` | 36,000 | 4 | 9,000 Gb/s | writes, to servers | 75 % |
| `tier` | 8,000 | 4 | 2,000 Gb/s | servers to object | 17 % |
| `steady` | 48,000 | 4 | 12,000 Gb/s | reads, to clients | 100 % |

(Values from `DellExascale/backend/app/engine.py` on `add-ai-factory-twins`
at `5f368ec`. Dell's "up to 6 TB/s" of reads per rack is 48,000 Gb/s, which
is what the `feed` and `steady` steps already carry.)

## Motivation

- The twin's whole argument is geometric: many pipes, one question. Today
  the reader has to read the caption to learn either.
- The checkpoint is the twin's longest stage (`cycle_cost` 5) and the only
  write. Drawing it with the same lit blocks as a read hides the direction
  of the burst, which is the reason storage for AI is sized for it.
- `PlatformView` already accepts an `overlay` prop (the `FlowLayer` from
  `@twinsim/twin-ui` uses it), so the drawing needs no change to the
  renderer's region logic.
- No catalog item draws on this view. DCI-269 asks when the metadata
  server comes back into the path; this item draws the case it starts from.

## Current state

- `DellExascale/backend/app/models.py`: `DataState` has `phase`,
  `active_regions`, `throughput_gbps`, `data_servers_streaming` (0 to 4),
  `layout_held` and `cycle_cost`.
- `DellExascale/backend/app/engine.py`: `DATA_SERVERS = ["ds1", "ds2",
  "ds3", "ds4"]`, `BULK_PHASES = {"stripe", "feed", "checkpoint", "tier",
  "steady"}`; the table above.
- `DellExascale/backend/app/anatomy.py`: regions `clients`, `fabric`,
  `metadata`, `fanout`, `data-ds1` to `data-ds4`, `media-ds1` to
  `media-ds4`, `protocol-file`, `protocol-object`, `protocol-block`,
  `mgmt`.
- `DellExascale/frontend/src/components/PlatformView.tsx` (184 lines):
  draws regions, `active` highlights, tour camera, an optional `overlay`.
- `DellExascale/frontend/src/App.tsx` mounts `PlatformView` twice (lines
  about 277 and 368), the second with a `FlowLayer` overlay.

## Proposed design

- New `DellExascale/frontend/src/stripeGlyphs.ts`, pure functions of a
  `DataState` and the anatomy:
  - `pipes(state, anatomy)`: one `{from, to, widthGbps, direction}` per
    streaming server; empty off the bulk steps.
  - `pipeWidth(gbps)`: map width linearly, 12,000 Gb/s = 2.4 map units,
    with a floor of 0.3 so the 2,000 Gb/s tier pipes stay visible.
  - `questionToken(state, prev)`: the token's path on the `layout` step
    only; `badge` true when `layoutHeld`.
  - `flowDirection(phase)`: `read`, `write` or `tier`.
- New `StripeLayer.tsx` that renders those as SVG inside `PlatformView`'s
  `overlay` slot, using the shared palette's fabric colour for pipes and
  the accent for the token. Arrowheads use a marker; the token animates by
  the app's cursor progress within a step (the clock stays in `App.tsx`).
- New `SumBar.tsx` beside the map, `throughputGbps` against the 48,000 mark.
- Everything behind an optional `state` prop, so the anatomy page and the
  tour's still frames render exactly as today.
- Clean-design skin rules apply: no eyebrow text, no numbered steps, no
  divider rules, no highlighted text.

## Implementation steps

1. Write `stripeGlyphs.ts` with Vitest cases pinned to the table: pipe
   count 0 / 4 / 4 / 4 / 4 / 4 on `layout`, `stripe`, `feed`, `checkpoint`,
   `tier`, `steady`; widths 3,000 / 12,000 / 9,000 / 2,000 / 12,000 Gb/s;
   direction `write` only on `checkpoint`; token on `layout` only; badge on
   every step with `layoutHeld`.
2. Add a backend test that every bulk step has `throughput_gbps` divisible
   by `data_servers_streaming` and that no bulk step lights `metadata`
   (the second exists in spirit as `test_metadata_leaves_the_data_path`;
   reuse it).
3. Build `StripeLayer.tsx` and `SumBar.tsx`; pass them through the overlay
   on the trace view only.
4. Add a smoke entry that the `feed` step renders four pipe paths and the
   bar at 100 %.
5. Update the README's "What it shows" with one sentence per glyph.

## Acceptance criteria

- On `feed` the four pipes are equal and each labelled 12,000 Gb/s; the
  bar touches the 6 TB/s mark.
- On `checkpoint` the arrows point at the data servers and the pipes are
  three quarters as wide as on `feed`.
- The metadata block shows "0 Gb/s of data" on all five bulk steps and is
  never crossed by a pipe.
- The layout token appears on the `layout` step only; the badge stays from
  then on.
- The anatomy page and tour frames are pixel-identical without `state`.
- `npm run build` and the backend tests pass.

## Effort estimate

M (about 4 hours): two pure helpers with tests, two small SVG components,
one overlay hook-up. No engine change.

## Risks

- Four drawn servers stand for many. The pipes must say "each drawn server
  stands for a share of the rack", or readers will think one server
  streams 12,000 Gb/s.
- The 6 TB/s line is Dell's read claim; the checkpoint is a write, and the
  bar must not suggest writes reach the same figure.
- Overlay crowding with the existing `FlowLayer`; if both draw on the same
  step, the stripe pipes replace the flow markers on bulk steps.

## Status history

- 2026-12-16: Proposed (catalog run, 04:00 ET slot, started from the
  channel). Figures read from the engine at `add-ai-factory-twins`
  `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
