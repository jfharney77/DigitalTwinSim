# DellQSAAdapter

A twin of Dell QSA adapter. Its one idea: **A metal sleeve that lets a small plug into a large switch port: it uses one of the port's four lanes, and the other three stay dark for as long as it is in.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellQSAAdapter.md`](../product_specs/DellQSAAdapter.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellQSAAdapter        # backend :8356, frontend :5529
```

Trace endpoint: `GET /api/lanes` (8 steps, the last 6 of them the act, `lanes`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-lane-costs-four` (`#tour/one-lane-costs-four`); the beat before it, `half-used`, carries the question.

## The act

The lanes of the eight ports, in lanes. The rows add to the last column on every step.

| Step | Label | To other switches | To small devices | Blocked by a small plug | Free | All 32 |
|---|---|---|---|---|---|---|
| 2 | Four links to other switches | 16 | 0 | 0 | 16 | 32 |
| 3 | The firewall gets a sleeve | 16 | 1 | 3 | 12 | 32 |
| 4 | Three more of the same | 16 | 4 | 12 | 0 | 32 |
| 5 | The ninth cable finds no port | 16 | 4 | 12 | 0 | 32 |
| 6 | One cable with four ends | 16 | 4 | 0 | 12 | 32 |
| 7 | The line across the road | 16 | 5 | 3 | 8 | 32 |

Under the map the reader sets "Small devices" (8 choices) and "How they are connected" (2 choices) and "The switch" (2 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "QSA Adapter, QSFP+/QSFP28 to SFP/SFP+/SFP28 for select optics only", $265.00. QSFP28 is the large plug of a 100-gigabit port, SFP28 the small one of 25. [Dell US shop, 407-BBZL, QSA adapter](https://www.dell.com/en-us/shop/transceivers/apd/407-bbzl/wifi-and-networking), read 2026-12-30.
- The page lists 14 PowerSwitch models for it, among them the S5212F-ON, S5232F-ON, Z9264F-ON and Z9664F-ON. It doesn't say which small modules "select optics" are. [Dell US shop, 407-BBZL, QSA adapter](https://www.dell.com/en-us/shop/transceivers/apd/407-bbzl/wifi-and-networking), read 2026-12-30.
- A Dell engineer on the adapter: "grabbing" one of the port's four lanes, and the other three can't be used. The port has to be set as if it were split in four. [Dell Community, QSA28 port config on Z9264F](https://www.dell.com/community/Networking-General/QSA28-port-config-on-Z9264F/td-p/8099939), read 2026-12-30.
- On a Z9264F-ON a customer found that this setting switches the neighboring port off as well. The thread ends without another way. [Dell Community, QSA28 port config on Z9264F](https://www.dell.com/community/Networking-General/QSA28-port-config-on-Z9264F/td-p/8099939), read 2026-12-30.
- On an S5224F-ON each 100-gigabit port is a group of its own, so its setting touches no neighbor. [Dell Community, port groups of the S5224F-ON](https://www.dell.com/community/en/conversations/networking-general/dell-0wtrd1-transceiver-with-s522f-on-switch/647fa154f4ccf8a8de68a0cf), read 2026-12-30.
- A 2-meter copper cable that splits one 100-gigabit port into four of 25 costs $459.00. [Dell US shop, 470-ABQF, 2 m copper breakout cable](https://www.dell.com/en-us/shop/p/APD/470-ABQF/), read 2026-12-30.

**Read elsewhere**

- NVIDIA's adapter of the same kind connects lane 1. "The three remaining RF channels on the QSFP28 connector are not connected." It passes 25, 10 or 1 gigabit and uses 0.1 W at most. [NVIDIA, MAM1Q00A-QSA28 adapter, product brief](https://network.nvidia.com/pdf/prod_cables/PB_MAM1Q00A-QSA28_QSFP28_to_SFP28_Adapter.pdf), read 2026-12-30.

**Worked out from those**

- Eight ports have 32 lanes. Four links use 16. Four adapters use 4 and block 12. One split cable carries the same four devices on the 4 lanes of one port.
- Four adapters cost 4 times $265, which is $1,060, and each still needs its small module or cable. One split cable is $459.

**Chosen for this example**

- The switch with eight ports, the four links, the devices, the days, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added: once the four near devices share a cable, one sleeve carries the line to the building across the road. In the spec that building was one of the four, and a cable of 2 meters could not have reached it.
- The clock among the small devices became a test server, because all four ends of a split cable must run at one speed.
- The spec asked whether neighbors are affected. A thread on Dell's forum says yes for the Z9264F-ON, and the "try it yourself" panel has a switch for it.
- That Dell's sleeve is wired like NVIDIA's is no longer only inferred: a Dell engineer describes it the same way.
- Which small modules Dell allows, and whether long-distance ones are among them, was not found. The twin says so where it matters.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the lanes add to 32 on every step
- every sleeve blocks exactly three lanes and fills a port
- the trace is the spec s table
- one split cable carries what four sleeves did
- no step counts a port with a sleeve as free
- the panel turns where the ports run out

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
