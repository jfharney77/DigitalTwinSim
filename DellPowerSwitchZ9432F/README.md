# DellPowerSwitchZ9432F — in 1U, the air's direction decides which optics fit

A digital twin of one **Dell PowerSwitch Z9432F-ON**, Dell's 1RU 400 GbE
spine: 32 QSFP56-DD ports at 400 GbE and two SFP+ ports at 10 GbE. The
`DellDataLakehouse` twin names it as the spine over its S5248F-ON leaves;
this twin is that switch. (Catalog item DCI-387.)

## The one idea

**In a 1U spine the optics are a power budget, and the fans' direction sets
it.** Dell allows 15 W optics in all 32 ports, and four ports of 20 W only
when the air enters at the ports (I/O-to-PSU airflow). A switch ordered with
reverse airflow takes no high-power optics.

| Faceplate | Sum | Optics | Share of 1,404 W | Chassis without optics (estimate) |
|---|---|---|---|---|
| Every port at 15 W | 32 × 15 | 480 W | 34.2% | about 924 W |
| Four ports at 20 W, I/O-to-PSU only | 4 × 20 + 28 × 15 | 500 W | 35.6% | about 904 W |

The chassis column assumes Dell's 1,404 W maximum includes the optics in
the row. The sheet, as quoted, does not say what its maximum assumes, so the
figures are estimates and the page prints the assumption beside them.

| Build | Optics powered | Refused | Links | One supply pulled |
|---|---|---|---|---|
| I/O-to-PSU, four 20 W optics, 200 to 240 V (default trace) | 500 W of 500 W | 0 | 32 | stays on |
| PSU-to-I/O, the same optics (`reverse-airflow`) | 420 W of 500 W | 4, and 28 to confirm | 28 | stays on |
| I/O-to-PSU, five 20 W optics (`fifth-20w-optic`) | 485 W of 505 W | 1 | 31 | stays on |
| I/O-to-PSU on 100 to 127 V (`low-line`) | 500 W of 500 W | 0 | 32 | powers off |
| I/O-to-PSU, two fans fail (`second-fan-fault`) | 500 W of 500 W | 0 | 32 | stays on |

- **Hero counter:** `opticsOverBudget`, which exists to be 0 in the default
  trace, beside `reverseAirflowOverBudget`: the same 32 optics checked on
  reverse airflow. It reads 4 from the optics check onward.
- **The honest cost:** the airflow direction is fixed by what was ordered,
  so the optics list has to be checked against it before either is bought.

## Run

```
scripts/dev.sh DellPowerSwitchZ9432F    # backend :8149, frontend :5322
```

- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build and unit tests: `cd frontend && npm run build && npm test`
- Trace: `GET /api/optics`, with an `arithmetic` block (the ceilings table,
  the builds table, the forwarding arithmetic, buffer share, power band).
- Other builds: `GET /api/scenarios` lists `reverse-airflow`,
  `fifth-20w-optic`, `low-line` and `second-fan-fault`;
  `GET /api/optics?scenario=<id>` plays one (404 for an unknown id),
  `#scenario=<id>` in the UI. The default trace is the same whether or not a
  scenario is ever asked for.
- Pages: the trace (`/`), `#anatomy`, `#components`, `#usecases`, `#tour`
  and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a
  step, and combine with a scenario as `#scenario=<id>&phase=<name>`.

## The trace

Nine steps in every build: `off → standby → boot → optics → links → traffic
→ fanfault → psufault → steady`.

Each step carries `airflow`, `lineVoltage`, `suppliesOk`, `fansOk`,
`portOptics` (32 entries: watts, the cage's ceiling, the verdict, whether it
is powered and whether its link is up), `opticsWatts`, `opticsAskedWatts`,
`rejectedOptics`, `opticsOverBudget`, `reverseAirflowOverBudget`,
`opticsToConfirm` and `linksUp`. The map tints each cage by its optic's
watts against its ceiling, outlines the 20 W ports, crosses a refused optic
and prints the sum under the cages.

Pure helpers in `backend/app/budget.py`, pinned by `tests/test_budget.py`:

- `check_ports(port_watts, airflow)` gives each cage a verdict. Normal
  airflow: `fits` up to 15 W; `fits-high-power` for the first four ports
  over 15 W and at most 20 W; `rejected` for a fifth, and for anything over
  20 W. Reverse airflow: `rejected` over 15 W; `to-confirm` at or under
  15 W, because Dell's threshold for that direction was not read.
- `optics_ceiling_watts(airflow)` = 500 (normal) or 480 (reverse, an upper
  bound); `chassis_peak_estimate_watts(optics)` = 1,404 − optics.
- `pps_per_port_mpps(directions)` = 5.2 Bpps / 32 = 162.5 Mpps (one
  direction) or 81.25 (both); `line_rate_floor_bytes(directions)` =
  400e9 / (8 × pps) − 20 = 287.7 bytes or 595.4; `line_rate_mpps(400)` =
  595.2 Mpps at 64-byte frames, 19.05 Bpps for 32 ports. All but the 5.2
  are the twin's arithmetic and are labelled estimates.
- `supplies_redundant(line)`, `cooling_within_rating(fans_ok)`: Dell's 1+1
  (200 to 240 V only) and 6+1, as quoted.

Invariants (`tests/test_engine.py`):

- `opticsWatts` is the sum of the watts of the optics marked powered, and
  never exceeds the airflow's ceiling; `linksUp` counts the cages whose link
  is up; no optic has a link without power.
- 500 W and 0 refused on the default optics step; 420 W and 4 refused on
  reverse airflow; 485 W and 1 refused with a fifth 20 W optic.
- `reverseAirflowOverBudget` on the default trace equals `opticsOverBudget`
  on the reverse-airflow trace, step for step.
- A refused optic is never powered and never has a link, in any build.
- Nothing is powered before the optics check or while the switch is dark.
- One fan fault is inside 6+1 and changes no other counter. A second is
  marked outside the rating and still changes no other counter: the
  switch's response was not read, so none is modelled.
- On 200 to 240 V a pulled supply drops no link. On 100 to 127 V it powers
  the switch off: 0 links, 0 W of optics, no lit region.
- No step carries a chassis wattage; the 924 W and 904 W estimates live in
  the arithmetic block with their assumption.
- A scenario never changes the default trace.
- Lit regions agree with the state; shared invariants via `twinkit.testing`
  (phase order, regions, determinism, purity).

Tour: eight beats, 210 s. Signature step `airflow-picks-the-optics`, pinned
to the trace step labelled "32 optics checked against the airflow: four at
20 W fit, 500 W in all". The one question (on the beat before it) asks how
many of the 32 optics the switch accepts.

Reading levels: the overview, the trace page's intro, every trace step in
every build and every scenario intro and summary are authored at all five
levels; the tour at 1, 3 and 5; region, catalog and use-case text at 1, 3
and 5 or level 3 only.

## Sourced, quoted, illustrative

**Sourced** (read 2026-12-18 through ordinary public access):

- Dell's data-centre switches comparison page (US), PowerSwitch Z9432F-ON
  row: "32x 400 GbE QSFP56-DD, 2x 10 GbE SFP+", Broadcom Trident4-X11,
  switch capacity 12.8 Tbps, forwarding capacity 5.2 Bpps, buffer 132 MB.
  The row prints no latency.
- Dell's Z9432F-ON product page (US): "1RU Fixed ports", "Up to 5.2 Bpps",
  100–240 VAC 50/60 Hz, 0–45 °C, Contact Sales with no price.
- Dell's PowerSwitch Z-series pages (US and Canada): the same figures,
  5 to 90% RH non-condensing, Enterprise SONiC, and SmartFabric OS10 for
  the Z9664F-ON and Z9432F-ON.

**Quoted, not re-read.** Dell's Z9432F-ON specification sheet and its
support documents (the installation guide) refused this project's request
(HTTP 403, 2026-12-18). Everything from them is carried as quoted in the
DCI-387 spec, whose author read the sheet on 2026-12-17 and a stored copy
of the guide, and is labelled "quoted, not re-read" in code and copy: 15 W
optics in all QSFP56-DD ports; four ports of 20 W when airflow is I/O to
PSU; "Reverse airflow switches do not support high-power cables or optics";
1,404 W maximum and 900 W typical; two hot-swap supplies, 1+1, non-redundant
on 100 to 127 V; seven hot-swap fans, 6+1.

**Quoted in the spec and left out of the twin**, because they were not
re-read and nothing in the model needs them: the processor model and memory
size, the latency figure, the breakout counts, the dimensions and weight.

**Not read at all.** Dell's "PowerSwitch with High-Power Optics" guide and
Dell's optics specification sheet (support site, 403), and any test report
on how 5.2 Bpps is counted (none was found). So the twin names no Dell
optic and no power class of a real module.

**Illustrative:** the two optic classes (15 W and 20 W, by watts only) and
where they sit, the cage numbering and the plan-view positions of the
modules, the order of events, every elapsed time, which fan fails and which
supply is pulled, and the use cases (not named customers). The anatomy's
`year` field (2021) was not read from a Dell page and is not shown in the
UI.

**Open questions, shown on the anatomy page and the trace page and not
resolved:**

- The reverse-airflow threshold in watts. The twin refuses optics over 15 W
  there and marks the rest "to confirm".
- Which four ports take 20 W. The twin lets any four: the first four in
  port order.
- Whether 5.2 Bpps counts one direction or both. The line-rate floor is
  about 288 bytes on the first reading and about 595 on the second.
- What the 1,404 W maximum assumes about optics (924 W or 904 W left for
  the chassis).
- One supply's wattage. "Non-redundant" on low line is played at a full
  faceplate as a power-off; a lightly loaded switch might stay up.

## Differences from the DCI-387 spec

- Scaffolded from `DellPowerSwitchS5224F` (built the same day by the same
  recipe), not `DellPowerSwitchS5448F`.
- No step carries `chassisWatts`. The 924 W estimate is in the arithmetic
  block with its assumption, beside a second row (904 W) for the case
  where the maximum includes the four 20 W ports.
- On reverse airflow the spec's port check has two outcomes; the twin has
  three. Optics at or under 15 W are `to-confirm`, not allowed, because
  the threshold was not read.
- The second fan failure is a scenario (`second-fan-fault`), not a step of
  the default trace, and models no thermal response.
- The low-line power-off is labelled the twin's reading of Dell's
  "non-redundant", at a full faceplate.
- `ppsPerPort` and `lineRateFloorBytes` are in the arithmetic block
  (`forwarding`), not on each step, with the both-directions reading beside
  them.
- The specification sheet, installation guide, high-power optics guide,
  optics sheet and a Tolly report could not be read (step 1 of the spec),
  so the spec's "every number is Dell's (cited) or labelled estimate" holds
  with the sheet's figures cited as quoted.
- Catalog: the spec asks for the S5248F-ON leaves as a catalog entry; they
  appear as the `spine-over-leaves` role, with no leaf figures.

## Photos

None. The map photo slot holds a schematic drawn for this project
(`frontend/public/z9432f-faceplate.svg`), credited as such. No openly
licensed photograph of the product was searched for in this pass.
