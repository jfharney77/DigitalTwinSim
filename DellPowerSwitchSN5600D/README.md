# DellPowerSwitchSN5600D

A twin of PowerSwitch SN5600D. Its one idea: **A 64-port 800GbE switch with no power supply of its own, fed from the rack's 48 V bar: it is lighter and has fewer parts to fail, and four of them go dark together when the bar does.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchSN5600D.md`](../product_specs/DellPowerSwitchSN5600D.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchSN5600D        # backend :8233, frontend :5406
```

Trace endpoint: `GET /api/bar` (6 steps, the last 4 of them the act, `bar`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nothing-of-its-own` (`#tour/nothing-of-its-own`); the beat before it, `two-die`, carries the question.

## The act

What four switches need, in W. The rows add to the last column on every step.

| Step | Label | From their own supplies | From the bar | Missing | Four switches at 940 W |
|---|---|---|---|---|---|
| 2 | A supply of its own dies | 3,760 | 0 | 0 | 3,760 |
| 3 | The second one dies too | 2,820 | 0 | 940 | 3,760 |
| 4 | Two supplies die in the shelf | 0 | 3,760 | 0 | 3,760 |
| 5 | The bar itself goes off | 0 | 0 | 3,760 | 3,760 |

Under the map the reader sets "The switches" (2 choices) and "Supplies that fail" (7 choices) and "Everything else on the bar" (5 choices). The page looks up one of 70 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell's 33 kW power shelf holds six supplies of 5,500 W that feed the bar of the rack. The guide says nothing about spares. [Dell PowerEdge XE9712 technical guide](https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-xe9712-technical-guide.pdf), read 2026-12-30.
- Sold through Dell's sales desk, with no price shown. [Dell shop, PowerSwitch SN5600D](https://www.dell.com/en-us/shop/ipovw/powerswitch-sn5600d), read 2026-12-30.

**Read elsewhere**

- In NVIDIA's table the SN5600 has two power supplies and the SN5600D has none: it "is powered by a DC busbar assembly". Both have four fans, 64 cages of 800 Gb/s and 51.2 Tb/s. [NVIDIA SN5000 hardware manual, Introduction](https://networking-docs.nvidia.com/sn5000hw/introduction), read 2026-12-30.
- 940 W typical with copper cables for both. The SN5600D takes 48 volts, from 40 to 60, and weighs 18.5 kg against 23.5 kg. The SN5600 takes 220 to 240 V from the wall. The SN5610 weighs 26.9 kg and draws 900 W with copper cables and 2,080 W with 64 optical modules. [NVIDIA SN5000 hardware manual, Specifications](https://networking-docs.nvidia.com/sn5000hw/specifications), read 2026-12-30.
- The chapter on changing power supplies "does not apply to the SN5600D system which is powered by a DC busbar". On the others "either unit may be extracted without bringing down the system". The SN5600D runs with one of its four fans out. [NVIDIA SN5000 hardware manual, FRU Replacements](https://networking-docs.nvidia.com/sn5000hw/fru-replacements), read 2026-12-30.
- It fits a 19-inch rack of NVIDIA's MGX kind, and a 21-inch open rack with an adapter tray. The last step is to see that "the busbar connection is fully plugged". [NVIDIA SN5000 hardware manual, SN5600D OCP 21-inch Adapter Tray](https://networking-docs.nvidia.com/sn5000hw/sn5600d-ocp-21-adapter-tray-installation-instructions), read 2026-12-30.
- A rack full of GPUs has more than one shelf: NVIDIA's own has eight, each with six supplies of 5.5 kW, on one bar structure. [NVIDIA DGX GB200 user guide, Hardware](https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html), read 2026-12-30.
- The SN5610 has four supplies, of which two may fail. For the SN5600D Dell's data sheet gives "2 (1+1 redundant)" supplies and a bar input of 40 to 60 volts in the same column. It also gives the 160 MB buffer. On the supplies this twin follows NVIDIA, who says the same in two places. [Dell PowerSwitch SN5610 spec sheet, at a reseller](https://cdn.blueally.com/netsolutionworks/datasheets/powerswitch-sn5610-spec-sheet.pdf), read 2026-12-30.

**Worked out from those**

- Four switches at 940 W need 3,760 W. With 18,000 W for the rest of the rack the bar carries 21,760 W, which is four supplies of 5,500 W. Six in the shelf leave two to spare.

**Chosen for this example**

- Four switches in one rack, 18,000 W for everything else on the bar, one shelf, and which parts fail. A shelf asked for more than it can give is taken to shut down, and the bar with it.
- The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec left open whether this model has supplies, because Dell's data sheet and NVIDIA's manual disagree. A second chapter of NVIDIA's manual, on changing parts, says again that it has none, so the twin follows NVIDIA and shows Dell's line beside it. Dell should still be asked before an order.
- The spec's shelf had no real number of supplies. Dell's guide to the XE9712 rack describes one with six of 5,500 W, so the twin uses that. That the SN5600D is sold for that very rack is not stated in the guide.
- Whether two bars can feed one switch was not found. NVIDIA's table of sizes speaks of one "busbar plug", so the twin draws one bar and says so.
- No picture is compared: the only ones of the rear are NVIDIA's, and the pages here show Dell's pictures only.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- four switches need the same watts on every step
- a switch never draws from the other kind of supply
- the shelf has two to spare and the third failure is everybodys
- on the bar it is all or none
- with supplies of their own switches fail one at a time
- when the bar is off every switch on it is dark and the corded ones run

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
