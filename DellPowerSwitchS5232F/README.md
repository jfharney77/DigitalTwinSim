# DellPowerSwitchS5232F

A digital twin of the **Dell PowerSwitch S5232F-ON** as the spine above a row
of leaf pairs (catalog item DCI-232).

**The one idea: a spine's port count is the size of the fabric, and the number
of spines is how much of it survives one failure.** Each leaf spreads four
100 GbE uplinks evenly over the spines. Two spines take two ports a leaf each,
so 32 ports hold 16 leaves; four take one, so 32 ports hold 32. A leaf is 3:1
either way. With one spine away it is 6:1 on two spines and 4:1 on four.

## Start it

```bash
scripts/dev.sh DellPowerSwitchS5232F        # backend :8170, frontend :5343
```

| Page | Hash | What it shows |
|---|---|---|
| Spine layer | (none), `#step=N`, `#phase=<name>` | The ten-step trace on the row map, the counters, and the card with the design table, the buffer, the packet rates and the power |
| Inside the row | `#anatomy` | The map, Dell's figures with their pages, and the open questions |
| Components & options | `#components` | The switch, two or four spines, supplies and airflow |
| Use cases | `#usecases` | Two illustrative build sheets |
| Guided tour | `#tour`, `#tour/<step id>` | Seven narrated beats; signature step `the-ports-size-the-fabric` |

API: `GET /api/row` (the trace and its arithmetic), `/api/anatomy`,
`/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`.
Every content route takes `?level=1..5`. There are no scenarios: the reload
and the failure are steps of the default trace.

## The trace

`off` → `cable` (16 leaves fill all 32 ports of both spines) → `routes` →
`serve` (3:1) → `reload` (spine B away: 200 Gb/s up, 6:1) → `rejoin` → `grow`
(spines C and D; every leaf re-cabled to one link per spine) → `fill` (32
leaves, ports full again) → `fail` (spine C: 300 Gb/s up, 4:1) → `steady`.

## Invariants (pytest)

- `max_leaves(2, 4, 32) == 16` and `max_leaves(4, 4, 32) == 32`; the leaf is
  1,200 / 400 Gb/s = 3:1 in both. An uneven spread (three spines) is refused.
- The ratio after one spine loss is 6:1 on two spines and 4:1 on four.
- `leaves x linksPerLeafPerSpine == spinePortsUsed <= 32` on every step.
- `serverPortsCutOff` is 0 on every step and `pathsPerServer` is at least 1 on
  every step from `routes` on; the single-spine comparison loses 768 server
  ports at the reload and 1,536 at the failure.
- 3.2 Tb/s of 64-byte frames is 4.762 Bpps. 4.8, 2.4 and 1.5 Bpps are line rate
  from about 63, 147 and 247 bytes.
- Four 100 GbE senders into one port fill half of 32 MB in 0.427 ms and all of
  it in 0.853 ms.
- Engine, fabric and tour modules are pure (AST-checked); the signature step
  pins the `cable` trace step by label.

## Sourced, quoted, estimated, illustrative

**Read on 2026-12-19** (`sources.json`):

- Dell's S5232F-ON product page (US): "32-port 100GbE multi-rate spine/leaf
  switch", 1RU fixed ports, 4.8 Bpps, 100–240 VAC, 0–45 °C, 10–85% RH, Contact
  Sales (no price).
- Dell's data-centre switches comparison page: 32 x 100 GbE QSFP28 and 2 x 10
  GbE SFP+, Trident3-X7, 3.2 Tbps, 2.4 Bpps, 32 MB, 877 ns; and the S5248F-ON's
  ports, which the twin's leaf uses.
- Dell's S Series overview page: 4.8 Bpps on the US page, 1.5 Bpps on the
  Canadian one.

**Where Dell's pages disagree:** the packet rate is 4.8, 2.4 or 1.5 Bpps. The
twin shows all three beside the 64-byte arithmetic and picks none.

**Quoted, not re-read:** 360 W typical and 635 W maximum draw, two AC supplies,
four fan modules, either airflow. They come from Dell's S5200-ON spec sheet as
quoted in the DCI-232 spec; the sheet refused this project's request (HTTP
403). They are labelled so wherever they appear.

**Estimate:** the share of the 32 MB buffer one congested port may take (50%).
Dell gives only the total. The card lets the reader change it.

**Illustrative:** the leaf (an S5248F-ON with all four QSFP28 ports as uplinks,
in VLT pairs), one BGP session per link, the order of events, the reload, the
failure, the re-cabling, the layout of the map and every elapsed time. Dell
also sells the S5232F-ON as a leaf; the twin uses it only as a spine.

**Not modelled:** port groups and breakouts (the installation guide is on
Dell's support site, which refuses this project), ECMP hashing, congestion
control, the thermals, and a launch year: the map's year is when the pages were
read. The two SFP+ ports, the supplies and the fans are not drawn.

## Layout

- `backend/app/fabric.py` — constants with their sources and the arithmetic.
- `backend/app/engine.py` — the trace and the arithmetic block.
- `backend/app/anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`, `viz.py`.
- `frontend/src/spines.ts` — pure helpers (cages, links, design table, incast),
  tested with `npm test`.
- `frontend/src/components/FabricView.tsx` — the map; `FabricCard.tsx` — the
  design table, buffer, packet rates and power.
