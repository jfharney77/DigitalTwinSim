# DellCableManagementArm

A twin of PowerEdge Cable Management Arm. Its one idea: **A folding arm that lets a running server be pulled out with all its cables on, so nothing is unplugged to reach the lid; in return it hangs in front of whatever is changed from the back.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellCableManagementArm.md`](../product_specs/DellCableManagementArm.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellCableManagementArm        # backend :8316, frontend :5489
```

Trace endpoint: `GET /api/pull` (7 steps, the last 5 of them the act, `pull`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `open-and-still-running` (`#tour/open-and-still-running`); the beat before it, `a-fan-fails`, carries the question.

## The act

Where the twenty cables are, in cables. The rows add to the last column on every step.

| Step | Label | Plugged in at server A, with the arm | Plugged in at server B, without | Unplugged | Cables on the two servers |
|---|---|---|---|---|---|
| 2 | In each a fan has failed | 10 | 10 | 0 | 20 |
| 3 | Server A comes out and goes on working | 10 | 10 | 0 | 20 |
| 4 | Server B has to stop first | 10 | 0 | 10 | 20 |
| 5 | Ten cables back into ten holes | 10 | 10 | 0 | 20 |
| 6 | Now the arm is in the way | 9 | 9 | 2 | 20 |

Under the map the reader sets "The arm at server A" (2 choices) and "The rails under server B" (2 choices) and "What is changed in both" (4 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- With the arm you can "extend the system from the rack for service without powering down or disconnecting the cables". Without it the server "must be powered down and all cables disconnected" first. The paper is for the R730, a server of 2014. [Dell, R730 and R730xd Cabling White Paper](https://i.dell.com/sites/doccontent/shared-content/data-sheets/Documents/R730_R730xd_Cabling_White_Paper.pdf), read 2026-12-30.
- On a right-hand arm the outer supply is free only after the tray, both halves of the arm and a bracket are off. Dell recommends the side away from the supplies. Too much slack in the arm can jam and damage cables. [Dell, R730 and R730xd Cabling White Paper](https://i.dell.com/sites/doccontent/shared-content/data-sheets/Documents/R730_R730xd_Cabling_White_Paper.pdf), read 2026-12-30.
- The rails of an R760 are 766 mm deep without the arm and 895 mm with it. The arm can block power strips at the back, and in some racks it has to come off before the rear door will close. [Dell, Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-30.
- Sliding rails let a server come all the way out of the rack. Fixed rails usually don't, and no arm fits them. [Dell, Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-30.
- The arm costs $61.34 as a kit and is listed for the R750, R760, R770 and others. [Dell, 2U Cable Management Arm 770-BDSK](https://www.dell.com/en-us/shop/p/APD/770-BDSK/), read 2026-12-30.
- The sliding rails cost $119. The arm goes on the left or the right without tools. [Dell, 2U B21 Sliding Rails 770-BFGM](https://www.dell.com/en-us/shop/p/APD/770-BFGM/), read 2026-12-30.
- On an R740 the fans can be changed while the server is on, one at a time. [Dell, How to Replace Fan for PowerEdge R740](https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-replace-fan-for-poweredge-r740/6079783018001), read 2026-12-30.
- Dell's general steps for changing a PowerEdge fan begin with the power cable off, so ask the guide for your own server. [Dell, PowerEdge: How to Remove and Install Cooling Fans](https://www.dell.com/support/kbdoc/en-us/000234366/poweredge-how-to-remove-and-install-cooling-fans-and-assembly), read 2026-12-30.
- With the 15th generation of PowerEdge servers Dell moved the two supplies apart, "one on each side of the chassis". Before that both were on one side. [Dell, Direct from Development, New PSU Layout](https://dl.dell.com/manuals/common/Direct_from_Development_-_New_PSU_Layout.pdf), read 2026-12-31.

**Read elsewhere**

- An older Dell manual allows five minutes with the lid off while the server runs. [Dell PowerEdge R720xd Owner's Manual, page 56, at ManualsLib](https://www.manualslib.com/manual/391354/Dell-Pe-R720xd.html?page=56), read 2026-12-30.
- The R760's own manual says to unlatch the arm and lift it away if it is in the way of a power supply. [Dell PowerEdge R760 Installation and Service Manual, page 291, at ManualOwl](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=291), read 2026-12-30.

**Worked out from those**

- With a supply on each side, one of them is behind the arm on whichever side it hangs.
- 895 less 766 is 129 mm of arm behind the server. Ten cables off and on again are 20 moves of the hand.

**Chosen for this example**

- Two servers with ten cables each: two for power, one for management, seven for the network. The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The question on the tour is now how many cables come off server A, because it stands right before the beat that answers it. The spec's question about the power supply became the beat after that.
- The spec says that an R760's fans can be changed while it runs. Dell's steps for the R760 and its general steps start by switching off; its page for the R740 allows it running. So the story names no model, the text says so, and the panel has both ways.
- The arm's price, open in the spec, was found: $61.34 in Dell's shop.
- Two servers stand side by side on the map, each with a place in the rack and a place in front of it, because the blocks can't slide.
- Open: how many cables fit into the arm, and whether it holds back warm air. No Dell page read says either.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- twenty cables on every step
- a server in the aisle has its cables in the arm or off
- with fixed rails nothing slides out
- changing a supply takes off one cord and never stops the server
- the arm never costs a cable
- the depth is the difference of dells two figures

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
