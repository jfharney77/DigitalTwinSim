# DellSpanningTree

A twin of PowerSwitch spanning tree. Its one idea: **Switches joined in a ring that leave one good cable unused on purpose: used, it would let messages circle for ever, and when another cable breaks it opens, within milliseconds if the break is plain.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSpanningTree.md`](../product_specs/DellSpanningTree.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSpanningTree        # backend :8422, frontend :5595
```

Trace endpoint: `GET /api/barrier` (8 steps, the last 6 of them the act, `barrier`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `whole-lit-and-empty` (`#tour/whole-lit-and-empty`); the beat before it, `round-and-round`, carries the question.

## The act

Three cables that were paid for, in Gb/s. The rows add to the last column on every step.

| Step | Label | Carrying traffic | Held back | Torn or flooded | All three cables |
|---|---|---|---|---|---|
| 2 | No tree, and somebody asks a question | 0 | 0 | 300 | 300 |
| 3 | One tree, and one cable is held back | 200 | 100 | 0 | 300 |
| 4 | The cable from A to C is torn | 200 | 0 | 100 | 300 |
| 5 | An old switch is plugged in | 200 | 100 | 0 | 300 |
| 6 | A head is chosen by hand | 200 | 100 | 0 | 300 |
| 7 | Two trees for two halves | 300 | 0 | 0 | 300 |

Under the map the reader sets "Who is the head" (4 choices) and "Torn cable" (4 choices) and "The old switch is" (2 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- On OS10 a spanning tree runs unless somebody changes it, in the kind called RPVST+, which builds a tree of its own for each VLAN. [Dell article 000317735, SmartFabric OS10 spanning tree protocol with VLT](https://www.dell.com/support/kbdoc/en-us/000317735/smartfabric-os10-spanning-tree-protocol-mit-vlt?lang=en), read 2027-01-01.
- "The switch with the lowest bridge ID becomes the root bridge in the network." The bridge ID is a priority, 32768 unless set otherwise, followed by the switch's own address. [Dell EMC spanning tree interoperability reference guide](https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1), read 2027-01-01.
- Every other switch keeps its best path to that head. The ports that are on nobody's path are put in a blocking state. [Dell EMC spanning tree interoperability reference guide](https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1), read 2027-01-01.
- Spanning tree "prevents bridge loops and the broadcast storms that result from these loops". [Dell EMC spanning tree interoperability reference guide](https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1), read 2027-01-01.
- The first version needs 30 to 50 seconds to answer a change. The rapid one answers within 6 seconds, or in milliseconds when a cable plainly fails. [Dell EMC spanning tree interoperability reference guide](https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1), read 2027-01-01.
- In Dell's test the switch kept the blocked port ready to take over, and a tree for each VLAN let one port carry VLAN 10 and another VLAN 20. [Dell EMC spanning tree interoperability reference guide](https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1), read 2027-01-01.
- The command "show spanning-tree active" on OS10 prints the head's ID, the switch's own ID and the role and state of each port. [Dell EMC spanning tree interoperability reference guide](https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1), read 2027-01-01.
- Two switches joined by VLT have no loop between them. Dell still advises a spanning tree for ports outside the pair. [Dell article 000317735, SmartFabric OS10 spanning tree protocol with VLT](https://www.dell.com/support/kbdoc/en-us/000317735/smartfabric-os10-spanning-tree-protocol-mit-vlt?lang=en), read 2027-01-01.

**Read elsewhere**

- Root guard, set on a port, keeps a switch with a lower number from becoming the head through that port. [Dell MX9116n SmartFabric OS10 User Guide 10.5.1, page 504, on ManualOwl](https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=504), read 2027-01-01.
- The command is "spanning-tree guard root". A guarded port that hears a better number carries no traffic while it lasts. The page doesn't say whether it is on by default. [STIG Viewer, Dell OS10 Switch, finding V-269955](https://stigviewer.com/stigs/dell_os10_switch_layer_2_switch/2024-12-11/finding/V-269955), read 2027-01-01.
- A port for a computer can be excused from the wait and then starts about 30 seconds sooner. Read for the older OS9. [Dell S6100 Configuration Guide for OS9, page 820, on ManualsLib](https://www.manualslib.com/manual/1289224/Dell-S6100.html?page=820), read 2027-01-01.

**Worked out from those**

- Three cables are 300 Gb/s. One tree joins three switches with two cables, so 200 are in use and 100 wait. Two trees with different heads use all three, and for each single VLAN it is still two of three.
- In this triangle a question to everybody runs round both ways, and neither copy ever ends. Each new question adds two more, until the cables are full.

**Chosen for this example**

- Three switches A, B and C, three cables of 100 Gb/s, and a fourth, old switch. Their addresses are shortened to 20, 40, 30 and 10. The cable to the old switch isn't counted in the 300.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The steps form one story in time: storm, tree, torn cable, old switch, head chosen by hand, two trees. The spec put the old switch last, after a head had been chosen by hand, and then it could not have won with an ordinary priority.
- A step was added in which A gets a lower priority by hand, because that is the remedy for the old switch.
- The spec let a single message become two, then four. In a triangle it doesn't multiply: two copies circle for ever, and each new question adds two. The page says that.
- That switches with a lower address are often the older ones was from memory, so the page says only that the factory's number decides, whatever the switch's age or speed.
- Whether root guard is on by default was not stated on the pages that could be read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- three cables are the total on every step
- one tree holds back exactly one cable and never closes a ring
- any one cable may break and everybody still reaches everybody
- the head is the lowest number and nothing else
- the old switch changes the way and not the sums
- two trees use every cable and each tree still two
- without a tree only a torn cable saves the network

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
