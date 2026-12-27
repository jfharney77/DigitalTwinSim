# DellPowerEdgeT360

A one-socket tower in a small office. Five of the builds Dell tested are table-top office machines; adding a 60 W NVIDIA A2 takes the same chassis to 7.5 bels, Dell's unattended data center category. The counter is `rooms ruled out`: the build's acoustical category minus one.

```bash
scripts/dev.sh DellPowerEdgeT360        # backend :8141, frontend :5314
```

Routes: `/api/office` (the trace and tables), `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`. Signature tour step: `one-card-sets-the-room`.

## Invariants

- `rooms_ruled_out` equals the category minus one on every step, and the category is `twinkit/acoustic_categories.py` (shared with the T560) applied to the build's idle and operating bels.
- The category function reproduces the two categories Dell states: 7.5 bels is 5, 5.9 with power capping is 4.
- The card is in the case only with the HPR PCI fan and shroud; the shared `Matrix` refuses it under ASHRAE A3 and A4.
- The 700 W supply is refused at 120 V.
- The socket ledger closes: supply maximum input plus headroom is 12 A.
- Every step names the tables it reads.
- Margins to the category lines are arithmetic on the declared means. K v is only added: no figure reads a unit as quieter than declared, and category and rooms ruled out use the mean.

## Sourced, illustrative, unpublished

Sourced, from the Technical Guide Rev. A03 (April 2024, mirrored copy read 2026-12-11; see `sources.json`): the category limits, the sound figures of the tested builds, the categories of the GPU build, the supplies and their input currents, slots, memory, the thermal restrictions and derating.

K v: Table 25 prints 0.4 B beside every figure. Its meaning is from ISO 9296:2017 3.3.6 (sample pages) and ECMA-109 11th edition, read 2026-12-12: a statistical adder for verification, not an uncertainty. Mean plus K v is the upper limit below which 93.5% of a batch is expected to lie, drawn as a one-sided whisker.

Not from Rev. A03:

- The "Volume Plus" row (4.7 / 4.8 bels) comes from the DCI-197 record of Rev. A06, which was not re-read. Its parts are shown as "not read" and no trace step uses it.
- The 12 A continuous limit is 80% of a 15 A breaker, North American practice.
- The capped build's idle figure is taken as unchanged; Table 26 gives operating only.
- Table 26 prints no K v for the capped 5.9 B; 0.4 B is assumed and drawn dashed. The Volume Plus row has no K v and no whisker.

Arithmetic on Dell's figures: the category of every build without the card, and the sound power ratios (10 to the power of the difference in bels).

Not shown: wattage drawn by the server or its parts (the guide's figures are maxima, and the trace estimates nothing), prices, any loss of speed from power capping (Dell says "up to 20%"), and photographs.
