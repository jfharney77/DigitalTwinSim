# DellPowerEdgeStaticRails

A twin of PowerEdge Static Rails. Its one idea: **Rails that hold a server like a shelf and not like a drawer: they are the only ones that fit a rack with two posts, and every repair under the lid means taking the server out.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeStaticRails.md`](../product_specs/DellPowerEdgeStaticRails.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeStaticRails        # backend :8350, frontend :5523
```

Trace endpoint: `GET /api/mount` (7 steps, the last 5 of them the act, `mount`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `everything-fits-nothing-opens` (`#tour/everything-fits-nothing-opens`); the beat before it, `the-second-order`, carries the question.

## The act

The twelve servers, if a fan fails, in servers. The rows add to the last column on every step.

| Step | Label | Can be repaired in the rack | Have to come out first | Find no place | Servers to be mounted |
|---|---|---|---|---|---|
| 2 | Sliding rails for all twelve | 8 | 0 | 4 | 12 |
| 3 | Static rails for all twelve | 0 | 12 | 0 | 12 |
| 4 | In the deep rack a fan fails | 0 | 12 | 0 | 12 |
| 5 | Sliding rails go back into the deep rack | 8 | 4 | 0 | 12 |
| 6 | A third kind for the shallow rack | 10 | 2 | 0 | 12 |

Under the map the reader sets "Rails" (5 choices) and "Posts of the shallow rack" (5 choices) and "What is repaired" (2 choices). The page looks up one of 50 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Sliding rails "allow a system to be fully extended out of the rack for service". Static rails "typically do not support the ability to service the system in the rack", and the cable arm doesn't fit them. [Dell, Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-30.
- For an R760 in a rack with square holes the posts may stand 685 to 868 mm apart with sliding rails, 608 to 879 mm with static ones, and 609 to 931 mm with a third kind, the combo rail. [Dell, Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-30.
- The combo rail also lets a server come all the way out. It and the sliding rail need 766 mm behind the front posts, the static one 622 mm. [Dell, Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-30.
- In a rack with two posts only the static rail is marked as fitting. The screws for it are not in the box. [Dell, Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-30.
- The versions of the R670 and R770 with their sockets at the front, called Cold Aisle, are listed with static rails only. [Dell, Rail Sizing and Rack Compatibility Matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf), read 2026-12-30.
- Static rails hold a server "without an option to move them after installation". If another server is mounted directly above, "the system has to be unmounted for any work on the server hardware". [Dell, Rack Rail Types for Installation, Static Rails vs. Sliding Rails](https://www.dell.com/support/kbdoc/en-us/000139234/server-rack-rails-information-and-resources), read 2026-12-30.
- The static kit for 2U servers costs $99.00 and is listed for the R760, the R770 and others. It fits racks with two or four posts. [Dell, ReadyRails 2U Static Rails for 2/4-Post Racks, 770-BEBQ](https://www.dell.com/en-us/shop/p/APD/770-BEBQ/), read 2026-12-30.
- The static kit for 1U servers costs $66.83. Its page says that it can't be serviced in the rack and doesn't take the cable arm. [Dell, ReadyRails 1U Static Rails for 2/4-Post Racks, 770-BBIC](https://www.dell.com/en-us/shop/p/APD/770-BBIC/), read 2026-12-30.
- The sliding kit for 2U servers costs $119.00. [Dell, 2U B21 Sliding Rails, 770-BFGM](https://www.dell.com/en-us/shop/p/APD/770-BFGM/), read 2026-12-30.
- On an R740 the fans are "hot swappable", one at a time while it is on. The steps on the same page begin with switching it off, so ask the guide for your own server. [Dell, How to Replace Fan for PowerEdge R740](https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-replace-fan-for-poweredge-r740/6079783018001), read 2026-12-30.
- Without a cable arm a server has to be switched off and freed of its cables before it is pulled out. The paper is for the R730. [Dell, R730 and R730xd Cabling White Paper](https://i.dell.com/sites/doccontent/shared-content/data-sheets/Documents/R730_R730xd_Cabling_White_Paper.pdf), read 2026-12-30.

**Worked out from those**

- 740 mm lie between 685 and 868, and 620 mm don't. 620 mm lie within the ranges of the static and the combo rail. So sliding rails find a place for 8 of 12 servers and static ones for all.
- A combo rail in the shallow rack reaches 146 mm past its rear posts, so there has to be room behind.

**Chosen for this example**

- The three racks, their 12 servers of the R760's size, 10 cables on each, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's matrix has a third kind for the R760, the combo rail. It slides and also fits 620 mm between the posts. So the shallow rack is not lost to sliding, and on the last step it gets combo rails where the spec replaced the rack.
- Only the rack with two posts really forces the static rail. The page says so.
- The spec has the server above switched off and taken out as well. Dell's sentence says that the server itself has to come out when another lies directly above it. So one server stops and not two.
- Whether a fan may be changed while the server runs differs from model to model, as in the twin of the cable arm. The text says so, and no model is promised.
- The prices, unknown in the spec, were found: $99.00 for the static kit and $119.00 for the sliding one.
- Open: why the servers with their sockets at the front get only static rails. The matrix gives no reason.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- twelve servers on every step
- the story
- on two posts only static rails hold
- nothing on static rails opens in place
- a rail fits only within its range
- in the panel a drive never makes a server come out
- one server stops for a fan on static rails and none on sliding ones

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
