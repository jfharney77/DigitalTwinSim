# DellPowerEdgeXE9785

A twin of PowerEdge XE9785. Its one idea: **An air-cooled server with eight graphics chips that stands ten units tall: two of them use up an ordinary rack's power, so the height costs nothing until the room gets more.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeXE9785.md`](../product_specs/DellPowerEdgeXE9785.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeXE9785        # backend :8295, frontend :5468
```

Trace endpoint: `GET /api/fill` (8 steps, the last 6 of them the act, `fill`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `room-but-no-power` (`#tour/room-but-no-power`); the beat before it, `the-second`, carries the question.

## The act

Where the rack's height goes, in units. The rows add to the last column on every step.

| Step | Label | Servers | Switches | Empty | Height of the rack |
|---|---|---|---|---|---|
| 2 | An empty rack | 0 | 2 | 40 | 42 |
| 3 | The first server | 10 | 2 | 30 | 42 |
| 4 | The second server | 20 | 2 | 20 | 42 |
| 5 | Room for a third, and no power for it | 20 | 2 | 20 | 42 |
| 6 | Low servers would get no further | 6 | 2 | 34 | 42 |
| 7 | More power, and now the height costs | 40 | 2 | 0 | 42 |

Under the map the reader sets "Power the room gives the rack" (8 choices) and "Height of one server" (3 choices) and "What one server draws" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 10 units high. Eight AMD MI355X of 1,400 W each, or eight NVIDIA B300 of 1,100 W. Weighs 172.3 kg with the AMD chips. [PowerEdge XE9785 technical guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9785-technical-guide.pdf), read 2026-12-30.
- 15 fans for the graphics chips and 5 for the processors. The server runs on with one fan out. [PowerEdge XE9785 technical guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9785-technical-guide.pdf), read 2026-12-30.
- 12 power supplies of 3,200 W, in two halves of six. Either half can carry the server. [PowerEdge XE9785 technical guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9785-technical-guide.pdf), read 2026-12-30.
- Made for a room of 10 to 35 °C. The guide gives no figure for what the whole server draws and points to Dell's calculator. [PowerEdge XE9785 technical guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9785-technical-guide.pdf), read 2026-12-30.
- On sale through Dell's sales people. Two EPYC processors of the 9005 series with up to 192 cores each. [Dell's product page for the PowerEdge XE9785](https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785), read 2026-12-30.
- The version with liquid, XE9785L, is 3 units high, takes the same eight AMD chips and fits only a wider kind of rack (ORv3). [Dell's product page for the PowerEdge XE9785L](https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785l), read 2026-12-30.
- An older server with eight H100 chips, the XE9680, draws about 11.5 kW at most. [Dell InfoHub, PowerEdge XE9680 rack integration](https://www.dell.com/en-us/infohub/articles/poweredge-xe9680-rack-integration), read 2026-12-30.
- Each of the XE9680's eight H100 chips draws 700 W, and each of its two processors up to 350 W. [PowerEdge XE9680 technical guide](https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-xe9680-technical-guide.pdf), read 2026-12-31.
- The largest processors of the XE9785 draw 500 W each. [PowerEdge XE9785 technical guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9785-technical-guide.pdf), read 2026-12-31.

**Worked out from those**

- 17.4 kW for one server, an estimate: 11.2 for the graphics chips, 1.0 for two processors, and 5.2 for all the rest. The 5.2 is what the XE9680 leaves when its own chips and processors are taken off 11.5 kW. Ask Dell's calculator for your build.

**Chosen for this example**

- The rack: 42 units, two of them for switches. The room gives the servers in it 40 kW, and 90 kW after a rebuild. Many rooms give less. What the switches draw is left out.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- One server is taken to draw 17.4 kW and not 15. The spec guessed 2.8 kW for everything besides chips and processors; Dell's figure for the XE9680 leaves 5.2 kW there. The panel still offers 15 kW.
- The room gives 40 kW in place of 35, and later 90 in place of 65. With 17.4 kW a server, two fit and a third does not, and in the end the height is the limit. With the spec's 15 kW both answers stay the same.
- A step was added in which two servers of three units stand in the same rack: they get no further, which is the idea in one picture.
- Left open: what Dell's calculator gives for a full load, how many of these servers Dell itself puts into a rack, and whether a floor carries four.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the rack is 42 units on every step
- the estimate is built from dells older server
- the count is the smaller of height and power
- the third server changes nothing in the rack
- lower servers stop at two as well
- with more power the height ends it
- the panel names the limit

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
