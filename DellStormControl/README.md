# DellStormControl

A twin of PowerSwitch storm control. Its one idea: **A counter that drops a flood of broadcast calls after a set number a second: the network lives, a few honest questions are thrown away too, and the wrong cable is still in.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellStormControl.md`](../product_specs/DellStormControl.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellStormControl        # backend :8381, frontend :5554
```

Trace endpoint: `GET /api/count` (7 steps, the last 5 of them the act, `count`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-cable-is-still-in` (`#tour/the-cable-is-still-in`); the beat before it, `a-million`, carries the question.

## The act

The honest questions of one second, in questions. The rows add to the last column on every step.

| Step | Label | Answered | Drowned in the noise | Thrown away by the counter | Honest questions asked |
|---|---|---|---|---|---|
| 2 | A quiet second | 100 | 0 | 0 | 100 |
| 3 | Somebody plugs in the wrong cable | 0 | 100 | 0 | 100 |
| 4 | The counter lets a thousand through | 90 | 0 | 10 | 100 |
| 5 | No storm, and the number is too low | 50 | 0 | 50 | 100 |
| 6 | Back at a thousand | 100 | 0 | 0 | 100 |

Under the map the reader sets "Limit at each port" (6 choices) and "The wrong cable" (2 choices) and "Honest questions at each port" (3 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On Dell's N series the number can also be a share of the port's speed. The switch can turn the port off altogether, or send a report. It looks once a second. [Dell article 000136869, storm control on N series switches, changed 30 April 2025](https://www.dell.com/support/kbdoc/ro-md/000136869/how-to-configure-storm-control-on-dell-emc-networking-n-series-switch?lang=en), read 2026-12-30.

**Read elsewhere**

- On Dell's OS10 it is made to "control unknown unicast, multicast, and broadcast traffic", each by a number of packets a second at a port. [Dell OS10 User Guide 10.4.3, page 983 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=983), read 2026-12-30.
- At fixed intervals the switch compares the rate with the number that was set, and drops what is above it. [Dell OS10 User Guide 10.4.3, page 983 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=983), read 2026-12-30.
- "By default, storm control is disabled on all interfaces." [Dell OS10 User Guide 10.4.3, page 983 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=983), read 2026-12-30.
- The guide's own example is 1,000 broadcasts a second at one port. It gives no advice on the right number. [Dell OS10 User Guide 10.4.3, page 983 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/PowerSwitch-S5212F-ON/Manual/592172?page=983), read 2026-12-30.
- An American government security rule for OS10 switches wants it on every port that leads to a device. It says that the switch counts over one second, and its example is 1,000 as well. [Security rule for Dell OS10 switches, from the DISA guide, at tenable.com](https://www.tenable.com/audits/items/DISA_STIG_Dell_OS10_Switch_Layer_2_Switch_v1r1.audit:4b7732185de24bf15ce43b6c83bce7e0), read 2026-12-30.
- A loop comes about when two ports of the same switch are joined to each other, among other ways. The switch then sends the same call out again and again, and nothing in the call ever makes it stop. [Wikipedia, Switching loop](https://en.wikipedia.org/wiki/Bridge_loop), read 2026-12-31.
- Another function, spanning tree, lets switches agree on a network without loops, though the cables form one. [Wikipedia, Switching loop](https://en.wikipedia.org/wiki/Bridge_loop), read 2026-12-31.
- In Cisco's forum a network engineer writes that a simple switch may know no spanning tree, and that a loop can form with one that doesn't. [Cisco community, Will spanning tree function with unmanaged switches](https://community.cisco.com/t5/switching/will-spanning-tree-funcion-with-unmanaged-switches/m-p/2198371), read 2026-12-31.

**Worked out from those**

- At the port with the storm, 1,000 out of 1,000,010 calls come through, one in a thousand. Of its ten honest ones, that leaves a hundredth of one, so none. The 90 at the other nine ports aren't touched.

**Chosen for this example**

- The small switch on the desk takes no part in spanning tree, and the large one doesn't see the loop.
- Ten ports with ten honest questions a second each, a storm of a million, and the two customers. Also that devices lose track above 50,000 calls a second. Real ones differ very much, and a small one may have trouble with far fewer.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The wrong cable is in a small switch on a desk, with both ends plugged into it. That is how a storm comes in at a single port, as the spec has it. A cable between two ports of the big switch would storm at both.
- The spec asks whether the storm keeps itself alive at the level of the limit. With the loop in the desk switch it goes on there at full speed, whatever the big switch drops, until the cable is out. The twin says so.
- The spec asks whether a thousand a second is small enough for a small device. No page was found that says so. The panel for your own numbers uses 50,000 as a stand-in and calls it illustrative.
- The security rule for OS10 was not in the spec. It settles how long the switch counts, one second, and that the example of 1,000 is a common one.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every honest question is counted once
- the five steps of the story
- no port lets in more than its limit
- a storm at one port costs no other port a question
- the counter takes the same share of honest and repeated calls
- the wrong cable is still in when the storm is held

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
