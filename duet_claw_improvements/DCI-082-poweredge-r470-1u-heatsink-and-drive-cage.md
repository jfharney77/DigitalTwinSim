# DCI-082 PowerEdge R470 twin: the same Xeon 6 socket in 1U, where the drive cage and the fan decide which processor you may fit

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

A twin of the Dell PowerEdge R470, Dell's 1U, one-socket Intel Xeon 6 rack
server: E-core processors up to 144 cores, P-core processors up to 86,
sixteen DDR5 slots, front storage of 8 or 16 EDSFF E3.S NVMe drives or up
to 10 2.5-inch drives, up to four PCIe Gen5 slots, and two hot-swap power
supplies from 800 W to 1500 W.

The one idea: **in 1U, the front of the box chooses the back.** Dell's own
technical guide ties the processor you may fit to the heatsink, the fan and
the drive cage in front of it: processors over 250 W need the remote
heatsink, and 350 W needs the high-performance silver fans; with standard
fans the limit is 250 W behind 8 E3.S drives but 225 W behind 10 2.5-inch
drives. The twin lets you pick a front cage, a fan and a processor, says
whether Dell supports it and which rule decides, and draws why: a denser
front cage resists the air more, so the same fans push less of it past the
processor.

The R570 twin already teaches the one-socket core-versus-memory story
(1 TB for E-core, 4 TB for P-core), so this twin does not repeat it.

## Motivation

- Neither branch models this product. "R470" appears on
  `add-ai-factory-twins` only inside `DellPERC13/backend/app/catalog.py`
  and `glossary-index.json`, as a server some PERC controllers do not
  support (searched 2026-12-06). `main` has no mention.
- The suite has 1U servers (R6715, R6725, R670 proposed in DCI-067) but no
  twin whose lesson is the airflow coupling between the front storage and
  the processor, which is a choice every 1U buyer makes at order time.
- It is a real configuration rule a buyer can get wrong: the configurator
  offers both fan types and every processor; the technical guide's notes
  are where the coupling lives.

## Current state

- `DellPowerEdgeR570/` (2U, same socket) is the closest twin: a packing
  engine, `RackView`, `NodeView`, anatomy, catalog, tour and use cases. Its
  README's sources table already pins the Xeon 6 memory limits and the
  6780E, 6740E, 6787P and 6761P SKUs from the US configurator.
- `DellPowerEdgeR6725/` (DCI-042) teaches "the processor decides whether a
  1U box needs liquid" for AMD at 500 W; the R470 is air only.
- `DellPowerEdgeR760Thermal/` carries a server airflow and heat model and
  `twinkit` has shared fan-law helpers (`fan_power`, cube law), which this
  twin's illustrative airflow drawing can reuse.
- `scripts/new_twin.py` scaffolds a twin.

## What dell.com says (and does not say)

Read 2026-12-06 from Dell's pages (stored copies where marked):

- **US product page**, `dell.com/en-us/shop/ipovw/poweredge-r470` (stored
  copy of 2026-12-04): "1U, one-socket PowerEdge R470"; Intel Xeon 6
  Performance and Efficient processors; default 6505P (12 cores, 150 W);
  6780E listed at 144 cores and 330 W; 6787P at 86 cores and 350 W; lowest
  TDP listed 135 W (6503P); DDR5-6400 RDIMMs from 16 GB to 128 GB; front
  cages of 8 SAS/SATA, 8 NVMe, 10 SAS/SATA (4 universal) or 8 E3.S NVMe;
  PERC H365i default, H965i offered; riser configs 6 (2 × x16 full-height)
  and 8 (2 × x16 low-profile plus OCP); fans "1U Standard Fan" default or
  "1U High Performance Silver Fan" (+$50.65); "extended heatsink" default;
  ASHRAE A2, A3 and A4 ambient options; default PSU a single non-redundant
  800 W; "Starting at $8,229.01" with Add to Cart.
- **Spec sheet**, `delltechnologies.com/.../poweredge-r470-spec-sheet.pdf`:
  "One Intel Xeon 6 E-core processor with up to 144 cores per processor or
  One Intel Xeon 6 P-core processor with up to 86 Cores with R1S option";
  "16 DDR5 DIMM slot, supports RDIMM 4TB max, speeds up to 6400 MT/s"; E-core
  1 TB max, P-core 4 TB max; up to 8 or 16 front E3.S Gen5 NVMe, or up to 10
  2.5-inch, plus up to 2 rear E3.S; "Up to 4 Gen5 PCIe slots"; PSUs 800 W,
  1100 W, 1500 W (100 to 240 VAC or 240 HVDC), 1500 W 277 VAC, 1400 W
  −48 VDC, hot-swap redundant; "Up to 4 sets (dual fan module) hot
  swappable fans"; height 42.8 mm, width 482 mm, depth 815.14 mm without
  bezel.
- **Technical guide**, `delltechnologies.com/.../poweredge-r470-technical-guide.pdf`,
  Rev. A07, December 2025 (first 100,000 of 119,050 characters read):
  heatsink by TDP, "Extend HSK <=250 W" and "Remote HSK >250 W"; "Remote
  heatsink and HPR SLVR fan is required for 350 W CPU TDP supporting at
  35°C ambient temperature"; "System can support CPU TDP up to 250 W with
  extended heatsink and STD fan in 8x EDSFF E3.S cold aisle config"; "System
  can support CPU TDP up to 225 W with extended heatsink and STD fan in 10 x
  2.5-inch SAS/SATA config"; "The configuration's ambient temperature is
  dictated by its critical component"; N+1 fan redundancy; 8 channels,
  6400 MT/s at 1DPC and 5200 MT/s at 2DPC; "Risers RC4, RC5, and RC7 support
  only R1S processors"; PSU peak highline 1240 W (800 W), 1705 W (1100 W),
  2325 W (1500 W).

**Not stated in what was read, so not invented:** the number of fan modules
fitted per configuration, fan curves or airflow in CFM, the thermal rows for
the 16 × E3.S and 8 × NVMe 2.5-inch cages, any A3 or A4 restriction (the
matrices read list 35 °C for every row), the weight, and what "R1S" means
beyond the riser rule. The last 19,050 characters of the technical guide
were not read; step 1 reads them.

## Proposed design

### Product and data

`DellPowerEdgeR470/backend/app/catalog.py` holds Dell's facts with a
`source` on each (URL, document, revision, date read), in the shape of the
R570 twin's catalog:

```python
FRONT_CAGES = {
    "e3s_8":   {"label": "8 × E3.S NVMe (cold aisle)", "std_fan_tdp_w": 250},
    "sas_10":  {"label": "10 × 2.5-inch SAS/SATA (4 universal)", "std_fan_tdp_w": 225},
    "e3s_16":  {"label": "16 × E3.S NVMe", "std_fan_tdp_w": None},  # not read: unknown
    "nvme_8":  {"label": "8 × 2.5-inch NVMe", "std_fan_tdp_w": None},
    "sas_8":   {"label": "8 × 2.5-inch SAS/SATA", "std_fan_tdp_w": None},
}
HEATSINK_RULE = {"extended_max_w": 250, "remote_min_w": 251}
HPR_REQUIRED_AT_W = 350
CPUS = [...]   # the configurator rows read: model, kind (P/E), cores, TDP W
```

A `None` limit means Dell's rule for that cage was not read; the UI says
"Dell's guide, as read, gives no standard-fan limit for this cage" and the
validator returns `unknown`, never a guess.

### Engine: a rule check with the rule that decided

`validate(cfg) -> Verdict` with `cfg = (cpu, cage, fan, heatsink, ambient)`
returns `supported | not_supported | unknown` and the **binding rule** by
name, in a fixed order:

1. Heatsink: TDP over 250 W needs `remote`; TDP at or under 250 W may use
   either.
2. 350 W needs `remote` and `hpr_silver` (at 35 °C).
3. Standard fan: TDP must not exceed the cage's `std_fan_tdp_w`.
4. Ambient: any choice above A2 (35 °C) returns `unknown` until the A3 and
   A4 rows are read.

The verdict carries the TDP headroom against the binding limit (for
example "a 250 W processor fits behind 8 E3.S with standard fans, 0 W
spare; behind 10 × 2.5-inch it is 25 W over").

### The illustrative airflow drawing (labelled as such)

Why a denser cage costs processor watts is drawn, not computed as fact.
The system curve of the chassis is `Δp = k_total × Q²` with
`k_total = k_cage + k_board + k_heatsink`; the fan curve is a falling line
`Δp = p0 × (1 − Q/Q0) × s²` at speed fraction `s`. Their crossing gives the
airflow `Q`. The heat the processor's heatsink can reject at a fixed
case-temperature rise is proportional to `Q` (the air's temperature rise
`ΔT_air = P / (ρ c_p Q)`). The constants `k_cage` for 8 × E3.S and
10 × 2.5-inch are **chosen so that the crossing reproduces Dell's 250 W and
225 W limits** at the standard fan's top speed, and labelled "fitted to
Dell's two rules, not measured". With two rules and two unknown cage
impedances the fit is exact and teaches only the shape; the page says so.
The drawing shows the two curves, the crossing for each cage, and the
processor watts that airflow allows, with Dell's rule as the authority in
the verdict box.

### Scenarios

- `std-fan-two-cages`: a 250 W processor from the configurator's list
  (picked in step 2, by its listed TDP), standard fan; 8 × E3.S
  supported (0 W spare), 10 × 2.5-inch not supported (25 W over).
- `350w-needs-both`: 6787P at 350 W; extended heatsink fails rule 1, remote
  with standard fan fails rule 2, remote with HPR silver passes.
- `e-core-at-330`: 6780E at 330 W: remote heatsink required; fan rule read
  from the guide's tail in step 1.
- `unknown-cage`: 16 × E3.S with standard fan returns `unknown` and names the
  missing row.

### Anatomy

A 1U top view from the technical guide's system figures: front cage,
fan wall, the socket with its heatsink (extended or remote drawn
differently), DIMMs either side, risers and PSUs at the rear. Regions carry
`source` lines like the R570 twin's.

## Implementation steps

1. Read the technical guide's last 19,050 characters and the installation
   and service manual's thermal restriction tables; fill the `None` rows
   only from what they state, and record which document gave each.
2. Re-read the US product page live for the CPU list (model, cores, TDP)
   and the PSU list; record the date.
3. Scaffold `DellPowerEdgeR470/` with `scripts/new_twin.py` from
   `DellPowerEdgeR570`, drop the packing engine, and add `catalog.py`,
   `rules.py` (`validate`) and `airflow.py` (the fitted illustrative curve).
4. Tests: `test_sources.py` pins every catalog number to its quoted source
   string; `test_rules.py` covers the four scenarios and the rule order;
   `test_airflow.py` checks that the fitted `k_cage` values reproduce 250 W
   and 225 W within 0.5 W and that airflow falls monotonically with
   `k_cage`.
5. Frontend: `ConfigPanel` (CPU, cage, fan, heatsink, ambient), `VerdictBox`
   (supported / not / unknown with the binding rule and headroom),
   `AirflowChart` (two curves and the crossing), and `TopView` (anatomy).
6. Tour (three stops), use cases, glossary entries, the Learn link, the
   fact consistency registry (DCI-015) for the shared Xeon 6 numbers with
   the R570 twin, and the golden trace digest (DCI-025).

## Acceptance criteria

- The four scenarios return the verdicts and binding rules listed above.
- No configuration returns `supported` or `not_supported` on a rule the
  read documents do not state; those return `unknown` with the missing
  source named.
- Every Dell number on the page shows its source and date; the airflow
  chart says "illustrative, fitted to Dell's two rules" in its caption.
- The R570 and R470 twins agree on every shared Xeon 6 fact (DCI-015
  check passes).

## Effort estimate with reasoning

L, about 1.5 days: reading the remaining guide and the service manual's
tables (2 h), scaffolding from the R570 twin (1 h), the rule engine and its
tests (3 h), the fitted airflow helper and tests (2 h), four frontend
components (4 h), tour, glossary, registry and digests (2 h).

## Risks

- The thermal tables may hold many more rows than the two notes read
  (per-cage, per-ambient, per-GPU). The rule engine is table-driven, so
  more rows are data, but the scenarios may need re-pinning.
- The airflow drawing could be mistaken for a measurement. It is fitted to
  exactly two published limits and labelled so on the chart and in the
  README; it never overrides a verdict.
- Dell may revise the technical guide (it is at Rev. A07); the catalog
  records the revision and date so a later change is visible.
- The page's "Starting at" price moves; the twin does not show prices.

## Status history

- 2026-12-06: Proposed. Searched both branches for "R470" (found only in
  `DellPERC13`'s catalog and the glossary index). Read the US product page
  (stored copy of 2026-12-04, $8,229.01 shown with Add to Cart), the spec
  sheet and the first 100,000 characters of the technical guide Rev. A07;
  the R570 twin's README was read to keep the lesson distinct.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
