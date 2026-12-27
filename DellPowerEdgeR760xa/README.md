# Dell PowerEdge R760xa: the cards breathe first

A 2U two-socket server with its GPU risers at the front. The cards take the air
straight from the room; what they add to it is what the processors and memory
behind them breathe. Each riser is wired to one processor.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR760xa        # backend :8140, frontend :5313
```

Pages: the trace (`#build=<id>&phase=<name>` or `&step=N`), `#anatomy`,
`#limits`, `#components`, `#usecases`, `#tour`. Builds: `dw4` (default),
`dw4-bridge`, `dw2`, `dw2-bridge`, `dw4-lowline`, `sw12`
(`GET /api/builds`).

## Invariants

- Rise = front GPU watts / (rho x cp x Q), on every step of every build
  (rho x cp = 1,160 J/(m3 K)). Zero until the GPU driver starts the cards,
  largest in the sustained phase. Rear cards are not in the sum.
- Every front card position lies upstream of every fan, processor and DIMM.
- Card pairs crossing sockets are counted from the slot-to-processor wiring:
  4 of 6 with four cards, with or without a bridge; 1 of 1 with two cards
  unbridged (slots 31 and 36) and 0 of 1 bridged (31 and 33); 36 of 66 with
  twelve A2.
- No card sits in a slot its configuration does not have. Maximum 4
  double-width, 12 single-width A2.
- Only the 120 V build draws more than one supply's rating.

## The exchange, timed

`GET /api/exchange?build=<id>&gb=10` times one gradient exchange of `gb` per
card (`backend/app/exchange.py`), drawn on the "Cards exchange results" step.

- Ring in slot order: 2 (N-1)/N x S / slowest hop. With four cards it is
  0.24 s with or without the bridges.
- Pair first, then across: S / bridge + 0.5 x S / PCIe for four cards, 0.11 s
  bridged and 0.24 s not.
- Two cards make one hop: 0.033 s bridged, 0.16 s not.
- Twelve A2 (PCIe Gen4 x8, no bridge): ring only, 1.16 s.

Ceilings, not measurements: no latency or protocol cost, a hop between
processors at the PCIe rate with no contention, and 10 GB illustrative. The
bridge rate (600 GB/s total, so 300 each way) is from the H100 PCIe product
brief's table, read from a reseller's mirror; its overview prints 900 GB/s.
PCIe rates are computed from generation and lane count. The flat ring is the
comparison case: NCCL may already order the hops better.

## Sourced

Read on 2026-12-11 through a fetch tool that summarises pages (see
`sources.json`): risers, slots, processor assignment, fill order and maximum
card counts; six standard fans; the 35 degrees C matrix footnotes and 96 GB
DIMM note; the A3 and A4 restrictions; class ranges and altitude derating; PSU
ratings and the 1400 W low-line figure; the product page's processor, drive and
supply lines. The spec sheet was read from a reseller's mirror.

## Estimates, labelled in the UI

- Airflow through the GPU zone, 150 CFM at full fan speed. Dell publishes none,
  so the hero counter is an illustration. The page shows the figure at 100, 200
  and 250 CFM too.
- 350 W for the double-width card and 60 W for the A2; idle and partial card
  watts; processor, platform and fan watts; 25 degrees C room.
- The formula assumes the processors breathe only air that passed the cards, so
  it is an upper figure.
- Map layout. The front-to-back order comes from the parts list, the fan
  airflow arrow note, the spec sheet and a launch article. Dell's drawing was
  not seen.

## Not read or not modelled

- The thermal matrix's cells by CPU column did not survive reading; its
  footnotes and the air restrictions carry the limits. Only the 8 x 2.5-inch
  cage is judged.
- Dell's technical guide (403). No airflow figure was found.
- Intel ATS-M: the manual's card tables, as read, list no ATS-M entry.
- Liquid cooling, prices, photographs.
