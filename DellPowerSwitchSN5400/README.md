# DellPowerSwitchSN5400

A twin of PowerSwitch SN5400. Its one idea: **A 64-port 400GbE switch that can look at 33.3 billion packets a second: it keeps its cables full down to packets of about 76 bytes, where a switch with the same ports needs about 300.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchSN5400.md`](../product_specs/DellPowerSwitchSN5400.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchSN5400        # backend :8256, frontend :5429
```

Trace endpoint: `GET /api/packets` (8 steps, the last 6 of them the act, `packets`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-other-number` (`#tour/the-other-number`); the beat before it, `short-messages`, carries the question.

## The act

What the 64 cables hold, in Gb/s. The rows add to the last column on every step.

| Step | Label | Carrying packets | Empty | 64 ports of 400 Gb/s |
|---|---|---|---|---|
| 2 | Large packets: no difference | 25,600 | 0 | 25,600 |
| 3 | Short messages on the SN5400 | 25,600 | 0 | 25,600 |
| 4 | The same messages on the Z9664F-ON | 12,077 | 13,523 | 25,600 |
| 5 | The smallest packets on the SN5400 | 22,378 | 3,222 | 25,600 |
| 6 | The smallest packets on the Z9664F-ON | 6,854 | 18,746 | 25,600 |
| 7 | An ordinary mixture: no difference again | 25,600 | 0 | 25,600 |

Under the map the reader sets "Bytes in a packet" (9 choices) and "Switch" (2 choices) and "How busy the cables should be" (4 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- SN5400: 64 ports of 400 Gb/s, 25.6 Tb/s, 33.3 billion packets a second, 160 MB of buffer, 620 ns. [Dell shop, AI switches](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ai-switches), read 2026-12-30.
- Z9664F-ON: 64 ports of 400 Gb/s, 25.6 Tb/s, 10.2 billion packets a second, 114 MB of buffer, under 850 ns. [Dell shop, AI switches](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ai-switches), read 2026-12-30.
- SN5610: twice the capacity, 51.2 Tb/s, with the same 33.3 billion packets a second. [Dell shop, AI switches](https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ai-switches), read 2026-12-30.

**Read elsewhere**

- SN5400: 2U, about 670 W with passive cables, 200 to 264 V. [NVIDIA SN5000 hardware manual, specifications](https://networking-docs.nvidia.com/sn5000hw/specifications), read 2026-12-30.
- SN5400: four fans of which one may fail, two supplies that cover for each other. Runs Cumulus Linux or SONiC. NVIDIA's Spectrum-X set for AI leaves this model out. [NVIDIA SN5000 datasheet, at aivres.com](https://aivres.com/wp-content/uploads/SN5000-series-datasheet.pdf), read 2026-12-30.
- Arista sells a switch with 64 ports of 400 Gb/s and 114 MB of buffer, rated at 10.6 billion packets a second. Its sheet says "rated over operation with average packets larger than 295 bytes". [Arista 7060X5 datasheet](https://www.arista.com/assets/data/pdf/Datasheets/7060X5-Datasheet.pdf), read 2026-12-30.
- NVIDIA's older SN2700, with 32 ports of 100 Gb/s, is rated at 4.76 billion packets a second and "line rate performance on all ports at all packet sizes". [NVIDIA SN2700 product brief](https://network.nvidia.com/files/doc-2020/pb-sn2700.pdf), read 2026-12-30.
- On an Ethernet cable each packet takes 20 bytes more than its own size, whatever its size: 8 for a start signal and 12 for a gap. Packets run from 64 to 1,518 bytes. [Ostinato, Data Rate vs Line Rate](https://ostinato.org/guides/data-rate-vs-line-rate), read 2026-12-31.
- The most common test mixture is, of twelve packets, seven of 64 bytes, four of 594 and one of 1,518. [Ostinato, Testing IMIX traffic](https://ostinato.org/guides/imix), read 2026-12-31.

**Worked out from those**

- 25,600 Gb/s shared by 33.3 billion packets is 96 bytes each on the cable, so packets of 76. Shared by 10.2 billion it is 314, so packets of 294.
- Both makers count a packet once. 3,200 Gb/s of the smallest packets are 4.76 billion a second, which is the SN2700's figure. And 294 bytes for the Z9664F-ON fits the 295 on Arista's sheet.
- Seven times 64, four times 594 and once 1,518 are 4,342 bytes in twelve packets, or 362 on average.

**Chosen for this example**

- Every port busy, and all packets of one size except in the last step. It is harder than any real day.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec said not to publish the comparison before it is known that both makers count a packet the same way. Two sheets settle it: NVIDIA's figure for an older switch is one count for each packet, and Arista's for a switch with the same ports and buffer as the Z9664F-ON holds from 295 bytes up, which is what the 10.2 billion give.
- A sixth step was added, an ordinary mixture of sizes. It averages 362 bytes and fills both switches, which is the honest price of the number.
- The question on the tour asks how full the second switch stays with small packets. The spec's question, about large backups, is answered by the last step in place of the signature step.
- Whether adaptive routing changes the count was not found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the cables are the total on every step
- the steps have the numbers of the spec
- the load is the smaller of the two limits
- the switches part below 294 bytes and not above
- both makers count a packet once
- an ordinary mixture fills both
- every pipe is drawn alike
- backups need a fraction of a billion
- at a quarter load even the smallest packets get through

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
