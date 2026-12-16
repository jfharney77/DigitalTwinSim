# DellPowerEdgeR470

A twin of Dell's 1U one-socket Intel Xeon 6 rack server, about one rule Dell's own thermal tables make: **in 1U the front chooses the back.** The front drive cage is the first thing the air meets, so it decides which fan a processor needs, and the processor's watts decide the heat sink. The twin checks eleven builds against Dell's R470 tables and names the rule that decides each one, with the watts to spare or over. Where Dell's tables say nothing, or disagree with each other, it answers unknown.

Spec: `duet_claw_improvements/DCI-082-*.md`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeR470        # backend :8135, frontend :5308
```

Trace endpoint: `GET /api/rules` (11 steps, plus Dell's Table 3 as `cpus` and the illustrative `airflow` curves). Also `GET /api/validate?cpu=6730P&cage=sff-10&fan=std&heatsink=extended&ambient=A2` (any configuration; cages `e3s-8`, `e3s-16`, `sff-8`, `sff-10`, `lff-4`; fans `std`, `hpr-silver`; heat sinks `extended`, `remote`; `A2` to `A4`; `dimm_gb` default 64, `gpu` default false, `psus` 1 or 2, default 2), `POST /api/validate` with the same build as a JSON body (`dimmGb`), `/api/options`, `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, prose with `?level=1..5`. The tour's signature step is `the-front-chooses-the-fan` (`#tour/the-front-chooses-the-fan`); the beat before it, `250w-behind-e3s`, asks the reader to predict the verdict.

## The trace

| Step | Phase | Build | Verdict | Deciding rule | Limit, spare |
|---|---|---|---|---|---|
| 0 | default | 6505P 150 W, 8 x E3.S, STD fans, extended | supported | fan note | 250 W, 100 W |
| 1 | two-cages | 6730P 250 W, 8 x E3.S, STD | supported | fan note | 250 W, 0 W |
| 2 | two-cages | 6730P, **10 x 2.5-inch**, STD | not supported | fan (Table 3) | 225 W, 25 W over |
| 3 | two-cages | the same with HPR SLVR fans | supported | heat sink | 250 W, 0 W |
| 4 | 350w | 6787P 350 W, extended heat sink | not supported | heat sink (Table 2) | 250 W, 100 W over |
| 5 | 350w | remote heat sink, STD fans | not supported | fan (Table 3, 350 W note) | 250 W, 100 W over |
| 6 | 350w | remote heat sink, HPR SLVR | supported | none | |
| 7 | ambient | 6730P, 8 x E3.S, HPR, A3 (40 °C) | not supported | ambient | 225 W, 25 W over |
| 8 | ambient | 6521P 225 W, A3, 64 GB, no GPU, two PSUs | supported | ambient | 225 W, 0 W |
| 9 | gaps | 6731P 245 W, 10 x 2.5-inch, STD | unknown | tables disagree | 225 W |
| 10 | gaps | 6503P | unknown | not listed | |

## The model

`backend/app/matrix.py` holds the transcription; `backend/app/engine.py` holds `validate(Config)` and the trace.

- **The tables are one shared `twinkit.restrictions.Matrix` per front cage**, because Dell's Table 3 splits by storage column. Each processor has a cell at A2 (Table 3's fan, `std` or `fan:hpr-silver`) and at A3 and A4 (the same fan, or `not-supported` above the warm-room page's limit for that cage). Every cell names its table; `assert_matrix_sourced` checks it. Cells are read through the shared `build_verdict`.
- **The rules run in a fixed order**, and the first that refuses decides: a processor with no Table 3 row is unknown; over 250 W on the extended heat sink is refused (Table 2, which states the rule by TDP, so it is not a cell); Table 3 asking for HPR SLVR with standard fans fitted is refused; over the A3/A4 limit is refused; at A3 or A4, an RDIMM of 128 GB or more (`memory`), then a GPU or DPU (`gpu`), then one power supply (`psu`), is refused; where Table 3 says standard fans and a note under Table 4 caps standard fans below the processor's TDP, the answer is unknown and both are quoted.
- **Warm-room conditions.** A supported A3 or A4 verdict carries `conditions` and its reason lists them, then names the lines on the same page the twin does not ask about (cards over 25 W or not Dell-qualified, 85 °C optics or DAC, and at A4 BOSS-N1). At A2 memory size, GPU and supply count change no verdict; with a GPU the reason says Table 3 is the non-GPU table and the card is not judged. The page's *Check your own build* form posts to the engine and opens filled in from `#build=cpu/cage/fan/heatsink/ambient/dimmGb/gpu/psus`.
- **Limit and spare.** A supported build reports the tightest limit that applies to it: the A3/A4 cap, the extended heat sink's 250 W, or the standard-fan note for its cage (250 W behind 8 x E3.S and 8 x 2.5-inch, 225 W behind 10 x 2.5-inch). Spare is limit minus TDP.
- **The airflow drawing is illustrative** (`backend/app/airflow.py`). A falling fan line and a quadratic chassis curve per cage, normalised. The 8 x E3.S coefficient is set to 1 by choice, the watts per unit of airflow make it carry 250 W, and the 10 x 2.5-inch coefficient is solved to carry 225 W: three unknowns against two published numbers, so it fits exactly by construction. It shows only the shape (more resistance in front, less air past the processor) and decides no verdict.

What it does not capture: altitude (Dell's environmental page returned no content, so the twin judges at sea level; the classes carry ASHRAE's slopes only because the shared type requires one), memory, GPU and network-card thermal rules beyond the A3/A4 refusal of any GPU or DPU, the A3/A4 lines on peripheral cards, optics and BOSS-N1, fan speeds, power, and any measured temperature.

## Invariants (pytest)

`backend/tests/test_engine.py`: every matrix is sourced; Table 3 has 23 rows against 24 processors on sale; spot cells as printed; every processor over 250 W needs HPR SLVR in every column and every one at or below 225 W needs only STD (checked, not assumed); fifteen worked verdicts with their deciding rule; each warm-room condition refuses at A3 and A4 and changes nothing at A2; spare is always limit minus TDP; every refusal names a rule and a table across all 1,440 configurations times two memory sizes, GPU or none, and one or two supplies; upgrading the fan or heat sink never turns a supported build into a refused one; the airflow fit reproduces both notes and stays out of the verdict; at the signature step only the cage changes and the verdict flips. Plus trace invariants, determinism, purity of the engine and the tables, and a pinned digest. `test_tour.py` pins the signature step to trace step 2 by label and checks its script quotes the step's limit and overage.

## How it differs from the R570 and the R6725

`DellPowerEdgeR570` is the 2U one-socket Xeon 6 server: its lesson is cores against memory and a single power supply in a fleet, with no thermal table. `DellPowerEdgeR6725` is the 1U two-socket AMD server whose processor pick is a cooling pick (air or liquid) by chassis and ASHRAE class. The R470 has the same Xeon 6 socket as the R570 in half the height, so its lesson moves to the front cage: with one socket and no liquid option, the drives in front set the fan and the heat sink.

## Sourced, paraphrased, illustrative

**Sourced, read 2026-12-10** (`sources.json` has the claims per URL):

- Dell's R470 Installation and Service Manual, "Thermal restriction matrix" page: Table 2 (extended heat sink up to 250 W, remote above), Table 3 (all 23 rows and five columns, every row at 35 °C) and the notes: "Extended heatsink and shroud can support CPU TDP up to 250 W."; "Remote heatsink and HPR SLVR fan is required for 350 W CPU TDP supporting at 35°C ambient temperature."; "System can support CPU TDP up to 250 W with extended heatsink and STD fan in 8x EDSFF E3.S cold aisle config"; "System can support CPU TDP up to 225 W with extended heatsink and STD fan in 10 x 2.5-inch SAS/SATA config at 35°C ambient temperature."
- Dell's US product page: the 24 processors on sale with cores and TDP (6741P and 6761P marked no longer available), the two fan names, the A2/A3/A4 ambient options at 35, 40 and 45 °C, and the front cages.
- Dell's India product page: up to 86 P-cores, one socket; 1 TB of RDIMM on E-core parts, 4 TB on P-core parts.

**Read through a summary:** the manual's "Thermal air restrictions" page (A3: above 225 W not supported behind 8 or 16 E3.S and 8 x 2.5-inch, above 185 W behind 10 x 2.5-inch and 4 x 3.5-inch; A4: 185 W, 185 W, 185 W, 165 W, 165 W; plus no RDIMM of 128 GB or more, no GPU or DPU, two PSUs). The fetch tool summarised the rows; the figures are its reading and should be checked against the page by eye. A second summarised read on 2026-12-12 gave the same figures, quoted the condition lines the twin now uses, and added that BOSS-N1 is not supported at A4; a direct download for reading by eye returned HTTP 403.

**Where Dell's documents disagree:** Table 3 lists standard fans for the 6731P (245 W) behind 10 x 2.5-inch, while the note caps standard fans there at 225 W. The twin returns unknown. The 6503P (135 W) is on the configurator with no Table 3 row; the twin returns unknown rather than inferring STD from its TDP.

**Spec claims that did not hold:** the spec expected an unknown-cage scenario because some Table 3 columns were unread; all five columns were read, so the unknowns are now the two above. The spec's "RC4/5/7 R1S only" riser note was not found on any Dell page and is not modelled. The spec's e-core-at-330 scenario (6780E) is a test case, not a trace step: it is refused on the extended heat sink and supported with the remote heat sink and HPR SLVR fans.

**Not read:** the technical guide and spec sheet returned HTTP 403; the environmental specifications page returned no content, so the altitude derating is not Dell's figure. Dimensions come from a third-party mirror of the spec sheet and appear only in the anatomy's stats.

No photographs: none are licensed.
