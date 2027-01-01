# DellPowerLossThrottle

A twin of PowerEdge power-loss throttle. Its one idea: **A server that brakes its processors the moment one power cord is out, so that the other supply isn't overloaded: it slows down for a while, and with one early firmware it stayed slow after the cord was back.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerLossThrottle.md`](../product_specs/DellPowerLossThrottle.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerLossThrottle        # backend :8424, frontend :5597
```

Trace endpoint: `GET /api/brake` (7 steps, the last 5 of them the act, `brake`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `both-lights-green-and-the-brake-is-on` (`#tour/both-lights-green-and-the-brake-is-on`); the beat before it, `all-clear`, carries the question.

## The act

What the server would like to have, in W. The rows add to the last column on every step.

| Step | Label | From supply A | From supply B | Held back by the brake | What it wants |
|---|---|---|---|---|---|
| 2 | An ordinary day | 500 | 500 | 0 | 1,000 |
| 3 | Cord B is out | 800 | 0 | 200 | 1,000 |
| 4 | The cord is back, and the alarm is taken back | 500 | 500 | 0 | 1,000 |
| 5 | The cord is back, and the alarm stays | 400 | 400 | 200 | 1,000 |
| 6 | Off the mains once | 500 | 500 | 0 | 1,000 |

Under the map the reader sets "Each supply gives up to" (3 choices) and "Cord B" (3 choices) and "iDRAC10 firmware" (2 choices). The page looks up one of 18 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On PowerEdge servers of the 17th generation, removing a power supply raises an alert that slows the processors. Dell calls that expected. [Dell article 000247062, 17Gen performance throttle post PSU cable removal in iDRAC10](https://www.dell.com/support/kbdoc/en-pr/000247062/observed-performance-degraded-post-psu-cable-removal-in-idrac10), read 2027-01-01.
- With earlier firmware the alert stayed after the supply was back, and the processors stayed slow. The stated cause: "iDRAC10 firmware is not clearing the SMB alert." [Dell article 000247062, 17Gen performance throttle post PSU cable removal in iDRAC10](https://www.dell.com/support/kbdoc/en-pr/000247062/observed-performance-degraded-post-psu-cable-removal-in-idrac10), read 2027-01-01.
- It happens with two supplies and the policy A/B Grid Redundant. Fixed in iDRAC10 1.10.17.00. Until then, take the server off the mains once, or do the same by command, a virtual AC cycle. [Dell article 000247062, 17Gen performance throttle post PSU cable removal in iDRAC10](https://www.dell.com/support/kbdoc/en-pr/000247062/observed-performance-degraded-post-psu-cable-removal-in-idrac10), read 2027-01-01.
- Named servers: R570, R670, R770, R6715, R6725, R7715, R7725 and R7725xd. Article last changed on May 22, 2026. [Dell article 000247062, 17Gen performance throttle post PSU cable removal in iDRAC10](https://www.dell.com/support/kbdoc/en-pr/000247062/observed-performance-degraded-post-psu-cable-removal-in-idrac10), read 2027-01-01.
- With smaller supplies a server runs at full speed on both. After one is lost, it "may dynamically reduce system performance" to stay within what the healthy one can give. [Dell, Full Redundancy vs. Fault Tolerance Redundancy for PowerEdge Server PSUs](https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/direct-from-development-full-redundancy-vs-fault-tolerance-redundancy-for-poweredge-server-psus.pdf), read 2027-01-01.
- Supplies so large that one is enough keep full speed after a loss. Dell's planning tool marks them green, and the smaller ones white. [Dell, Full Redundancy vs. Fault Tolerance Redundancy for PowerEdge Server PSUs](https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/direct-from-development-full-redundancy-vs-fault-tolerance-redundancy-for-poweredge-server-psus.pdf), read 2027-01-01.
- With the policy A/B Grid Redundant the supplies form two groups, and the server stays up if one group fails. [Dell article 000202926, PowerEdge power settings](https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings), read 2027-01-01.
- For servers with AMD processors Dell advises the green size, because they don't support the other way. [Dell article 000204424, AMD platforms do not support Fault Tolerant Redundancy](https://www.dell.com/support/kbdoc/000204424/amd-platform-not-support-fault-tolerant-r), read 2027-01-01.

**Worked out from those**

- One supply of 800 W is 200 short of 1,000, so a fifth is held back. A month of that is 144 kWh that the server would have turned into work.
- That supplies large enough for everything need no brake follows from Dell's paper. Whether the earlier firmware also left such a server slow isn't said, and the menu assumes that it didn't.

**Chosen for this example**

- A server that wants 1,000 W, with two supplies of 800 W. The brake takes exactly what is missing, and the work done falls by the same share. How hard the real brake grips was not stated.
- The two lights on the supplies are taken to show only whether each supply has power. What iDRAC shows about the brake was not stated on the pages read.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The cord that is pulled is B, where the spec pulled A, so that the alarm stands directly below the supply that raises it. The figures are the same.
- The page doesn't say that iDRAC reports the server as redundant and well. Dell's article doesn't say what iDRAC shows, so the page speaks of the two lights only, as an assumption.
- Whether the brake also comes on with supplies that are large enough is answered by Dell's paper: full speed is kept. Whether the bug shows there is still open.
- Dell's article names AMD servers among those affected, while another article says AMD servers don't support supplies that are too small alone. The example is meant to be an Intel server such as the R770.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- what the server wants is the total on every step
- no supply ever gives more than it can
- with the earlier firmware the alarm outlives the trouble
- the lights are the same on a good day and with the brake on
- exactly one case is slow with both cords in
- supplies that are large enough need no brake

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
