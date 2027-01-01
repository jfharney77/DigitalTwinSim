# DellPowerSwitchN1108EP

A twin of PowerSwitch N1108EP-ON. Its one idea: **An eight-port switch that needs no socket: it runs on power from the cable to the switch above it, passes on what is left to a phone, a radio or a camera, and goes dark whenever that switch does.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerSwitchN1108EP.md`](../product_specs/DellPowerSwitchN1108EP.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerSwitchN1108EP        # backend :8191, frontend :5364
```

Trace endpoint: `GET /api/feed` (7 steps, the last 5 of them the act, `feed`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `fed-and-feeding` (`#tour/fed-and-feeding`); the beat before it, `one-cable`, carries the question.

## The act

Where the power goes, in W. The rows add to the last column on every step.

| Step | Label | The switch itself | Its devices | Arrives, not used | Not connected | What two cables can bring |
|---|---|---|---|---|---|---|
| 2 | On the wall, without a cable | 0 | 0 | 0 | 120 | 120 |
| 3 | One cable, and it wakes | 19.5 | 0 | 40.5 | 60 | 120 |
| 4 | Two devices run, with no socket anywhere | 19.5 | 25 | 15.5 | 60 | 120 |
| 5 | The camera needs a second cable | 19.5 | 37 | 63.5 | 0 | 120 |
| 6 | The cabinet loses its power | 0 | 0 | 0 | 120 | 120 |

Under the map the reader sets "Cables that bring power" (3 choices) and "Its own adapter" (2 choices) and "What hangs on it" (6 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Eight ports that give power, up to PoE+, two more towards the network, two slots for glass fiber. The switch needs up to 19.51 W itself. [Dell EMC Networking N1100 series spec sheet](https://i.dell.com/sites/doccontent/shared-content/data-sheets/en/Documents/Dell-EMC-Networking-N1100-Series-Spec-Sheet.pdf), read 2026-12-29.
- The two ports towards the network are listed as PD, which means that they take power. There is no fan. The adapter gives at most 157 W for long, and this guide says 123 W of it for devices, where the sheets say 137. [Dell N1100 series setup guide](https://dl.dell.com/manuals/all-products/esuprt_networking_int/esuprt_networking_switches_series/networking-n1100-series_Setup-Guide_en-us.pdf), read 2026-12-29.
- A user's switch kept losing its feed from another maker's switch. Fed by a second N1108EP-ON it worked, and the user praised the design. Nobody in the thread names a wattage. [Dell community, N1108EP-ON redundancy PoE pass-through](https://www.dell.com/community/en/conversations/networking-general/how-to-disable-n1108ep-on-redundancy-poe-pass-through/66e45a09631be3413cd2d68d), read 2026-12-29.
- 1,491.76 dollars on 2026-11-09. The page doesn't say whether the adapter is in the box. [Dell shop, PowerSwitch N1108EP](https://www.dell.com/en-us/work/shop/networking/power-switch-n1108ep/spd/networking-n1100-series/dn_n1108ep_12018), read 2026-12-29.

**Read elsewhere**

- For its devices the switch has "25W with one 60W PoE uplink, 75W with two" and "up to 137W with external power adapter". This is Dell's sheet, read at a reseller. [Dell N1108EP-ON spec sheet, at a reseller](https://netsolutionworks.com/datasheets/dell_emc_networking_N1108EP-ON_specsheet.pdf), read 2026-12-29.
- It can draw its power "from an uplink PoE device without needing a dedicated power supply". With cable and adapter together, one covers for the other. [Dell N1108EP-ON spec sheet, at a reseller](https://netsolutionworks.com/datasheets/dell_emc_networking_N1108EP-ON_specsheet.pdf), read 2026-12-29.
- A PoE+ port gives up to 30 W. Ports of 60 W follow a newer standard, or Cisco's UPOE, so the switch above needs one of those. Dell's pages don't say what the N1108EP-ON does on 30. [Cisco UPOE+ white paper, table 1](https://www.cisco.com/c/en/us/solutions/collateral/enterprise-networks/nb-06-upoe-plus-it-ot-wp-cte-en.html), read 2026-12-30.

**Worked out from those**

- One cable: 60 = 19.5 for itself + 25 for devices + 15.5 unused. Two: 120 = 19.5 + 75 + 25.5. So the second cable adds 50 W for devices, twice what the first gave.

**Chosen for this example**

- The radio at 18 W, the telephone at 7, the camera at 12, and the corridor. That the unused watts are held back for losses in the cable and as a reserve is a guess.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- In the spec the big switch restarts in the last step. Some switches go on giving power while they restart, so here the cabinet loses its power, and then there is no doubt.
- Dell's setup guide gives 123 W for devices with the adapter, and both spec sheets give 137. The twin counts with 137 and shows both.
- It was not found which device goes dark first when one of two cables fails. The panel serves the sockets in order, which is the twin's own rule.
- What the switch does on a feed of 30 W stays open. A forum user ran one from another N1108EP-ON, whose ports give no more than that, and doesn't say what hung on it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- two cables worth of power is the total on every step
- the specs numbers
- devices never get more than the sheet allows
- the camera does not fit on one cable
- the second cable brings twice what the first did
- without a cable and without the adapter nothing runs
- the switch serves itself first
- the bar is the ledger and the camera fits only with the second cable

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
