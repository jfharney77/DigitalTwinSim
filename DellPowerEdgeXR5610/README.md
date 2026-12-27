# DellPowerEdgeXR5610

A twin of Dell's 1U short-depth single-socket edge server, the PowerEdge XR5610. Its one idea: **which way it faces is a thermal choice made on the order form.** Dell sells it front accessed or rear accessed, and its thermal restriction matrix gives the same parts different ceilings in the two: an NVIDIA A2 or L4 is supported to 50 °C front accessed and 40 °C rear accessed. The chassis cannot be converted, so the difference is fixed when the order is placed.

Spec: `duet_claw_improvements/DCI-152-poweredge-xr5610-which-way-it-faces.md`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeXR5610        # backend :8128, frontend :5301
```

Trace endpoint: `GET /api/order` (9 steps). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `faces-one-way-for-good` (`#tour/faces-one-way-for-good`); the beat before it, `two-boxes-same-parts`, asks the reader to predict the rear-accessed figure.

## The trace (inference build, front accessed, sea level)

| Step | Phase | What happens |
|---|---|---|
| 0 | order | The build is picked: Gold 6421N, 4 x 64 GB, a -48 V DC pair, two NVIDIA L4; no chassis yet |
| 1 | order | Front accessed: 50 °C here, 40 °C rear accessed, the L4 binding in both (signature step) |
| 2 | rack | Racked, cabled from the front, 25 °C cabinet (illustrative) |
| 3 | power-on | Two 1,100 W -48 V DC supplies online |
| 4 to 7 | warm | 35, 40, 45, 50 °C: `partsRunningAboveTheirLine` stays 0; the same build rear accessed has 1 over from 45 °C |
| 8 | filter | The front-accessed bezel's pressure sensor asks for a filter change |

Beside the trace the response carries `builds` (the four pinned builds in both chassis), `parts` (every part's own line in each chassis with its table), `regionLines` (the map's rings), `altitudeCase` and `openQuestions`. The map's chassis toggle redraws the same parts' lines for the other chassis; it does not change the order.

## One supply fails (`#scenario=psu-fail`, TI-035)

`GET /api/order?scenario=psu-fail` orders a fifth build, `edge2` (Gold 6421N with the standard heat sink, 4 x 64 GB, a PSU pair, no drives, no GPU, no BOSS-N1 because the front tables do not list it). Dell's matrix gives it 55 °C with two supplies and 50 °C with one, in both chassis. The cabinet warms to 52 °C, PSU 2 fails and the server stays up; `partsRunningAboveTheirLine` is 1, naming the supply configuration, until the cabinet is cooled to 50 °C. The supply is then replaced, the line returns to 55 °C and the cabinet goes back to 52 °C.

The default answer is unchanged: `edge2`, `ceilingNowC`, `serverUp`, `failedSupply`, `partsAboveTheirLine` and `supplyRows` appear only under the scenario. `ceilingC` stays the line as ordered; `ceilingNowC` is the line with the supplies working on that step. `simulate(..., psu_state="fail")` runs for every build, and at 50 °C or below the failure changes no count (`tests/test_psu_fail.py`).

Above the line means outside Dell's table, not a predicted failure. What iDRAC or firmware does there is unpublished and the twin claims nothing. The 52 °C is illustrative. Replacing the supply with the server running is an assumption: the XR5610 removal procedure was not read. The PSU rule was re-read on 2026-12-12, again through a summarising fetch and not cell by cell.

## The rules (`backend/app/rules.py`, on `twinkit.restrictions`)

- `FRONT` and `REAR` are two `Matrix` values, one per chassis; every cell names its table (ISM Tables 1 to 6).
- `ceiling(build, chassis)` returns the shared `build_ceiling`'s limit and every part whose own ceiling equals it.
- `site_ceiling(build, chassis, altitude_m)` derates each class with its own slope above 900 m.
- `orientation_cost(build) = ceiling(front) - ceiling(rear)`.

| Build | Front accessed | Rear accessed | Cost | What binds |
|---|---|---|---|---|
| Telco: 6421N, 4 x 64 GB, 2 x SAS SSD, -48 V DC pair | 45 °C | 45 °C | 0 | SAS SSD in both |
| Inference: telco without drives, plus 2 x L4 | 50 °C | 40 °C | 10 °C | L4 in both |
| Inference with 2 x SAS SSD | 45 °C | 40 °C | 5 °C | SAS front, L4 rear |
| NVMe: telco with NVMe in place of SAS | 35 °C | 35 °C | 0 | NVMe in both |
| Inference, front accessed, at 1,700 m | 40 °C | 35.43 °C | | the rear chassis's sea-level figure, front |

## Invariants (pytest)

- `test_rules.py`: both matrices sourced on every cell (`assert_matrix_sourced`); every build judged in both; the altitude arithmetic per class (`assert_derate`); the four builds and the altitude case above; A2 and L4 at 50 and 40 °C; the rows the spec named (memory, PSU, optics, OCP, BOSS, the 4514Y); a part with no row refuses the build; **adding a part never raises the ceiling**, over every pair of listed parts in both chassis; purity.
- `test_engine.py`: trace invariants for every order the matrices allow; `partsRunningAboveTheirLine` is 0 on every step of every order; the rear chassis above 40 °C with L4s runs a part over its line; the chassis is chosen once; the supplies are a -48 V DC pair from power-on; the filter sensor belongs to the front chassis.
- `test_tour.py`: the signature step's `trace_cursor` is the step where the chassis is chosen, by label, and its script quotes that step's 50, 40 and 10 °C; the correct answer to the question is the rear figure.

## Sourced, estimated, illustrative, unpublished

**Sourced, read on 2026-12-10** (`sources.json`), both through a summarising fetch rather than copied cell by cell:

- Dell, XR5610 product page (UK): processor, memory, drives, PCIe, accelerators, the PSU list including 800 and 1,100 W -48 V DC units in NAF and RAF versions, height, depth for each chassis, bezel with dust filter.
- Dell, XR5610 Installation and Service Manual, "Thermal restriction matrix" web page: Tables 1 to 6 (front and rear: processors with heat sink by class, memory, commodities), the PSU-pair rule above 50 °C, -5 to 55 °C operation, cold boot from 5 °C, no hot-swap fans.

**From the spec's reading of the Technical Guide, not re-read** (the PDF returned HTTP 403): the Edge classes' altitude slope (1 °C per 80 m above 900 m); "cannot be converted"; supplies keyed per chassis; check and change the filter every three months; the front-accessed bezel's pressure sensor. Each is labelled as such in the class table string or the source label.

**Estimates:** the A2, A3 and A4 class ranges and altitude slopes (300, 175, 125 m per °C) are the ASHRAE class definitions, not read from an XR5610 document; their `EnvClass.table` says so.

**Illustrative:** the 25 °C cabinet at rack time and the 5 °C warming steps; the four builds' make-up (the inference build has no front drives so that the L4 binds, which is the spec's case); the map's positions; the year field (2023) on the anatomy, which is not from a page read for this twin.

**Open questions, shown in the UI and not settled:**

- The product page says one 4th Generation Xeon Scalable processor; the manual's tables list the Silver 4514Y, 4510 and 4509Y, which are 5th Generation parts.
- Table 1 calls the 5423N and 3408U Gold; Table 4 calls them Bronze.
- The rear table's SAS SSD cells at A3 and A4 were ambiguous in the summary read; the twin uses the front table's 45 °C.

**Differences from the spec, because of what the tables say:**

- The spec's telco build was to reach 55 °C "if the processor row allows it". With SAS SSDs it cannot: Dell's tables stop SAS at 45 °C in both chassis. The telco build is 45 °C either way and the drive binds.
- The spec's inference build ("the same plus two L4") would also carry the SAS SSDs, which hold the front chassis to 45 °C, making the orientation cost 5 °C with different parts binding. The twin pins that as `inference-sas` and pins the spec's 10 °C on an inference build with no front drives.
- The spec cited Tables 37 to 42 of the Technical Guide; the cells here are from the manual's Tables 1 to 6 on Dell's web page.
- No airflow arrows on the map: no page read states the airflow direction of either chassis (the PSU list has normal- and reverse-airflow units, which is all the twin says).
- Trace endpoint is `GET /api/order` with the default order, plus `?scenario=psu-fail`. Other builds and chassis are answered in the response's `builds` and `parts` tables, and by `simulate(chassis, build_id, altitude_m)` in tests.

No photographs: none are licensed.
