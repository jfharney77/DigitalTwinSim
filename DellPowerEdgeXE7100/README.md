# DellPowerEdgeXE7100

A twin of PowerEdge XE7100. Its one idea: **Servers of 100 disks and 143 kg, eight to a rack: the rack may stand with all eight, but with its switches and power strips in it the seventh server makes it too heavy to be rolled.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerEdgeXE7100.md`](../product_specs/DellPowerEdgeXE7100.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerEdgeXE7100        # backend :8205, frontend :5378
```

Trace endpoint: `GET /api/load` (7 steps, the last 5 of them the act, `load`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-seventh-one-stays-for-good` (`#tour/the-seventh-one-stays-for-good`); the beat before it, `six-in`, carries the question.

## The act

What the rack may carry standing still, in kg. The rows add to the last column on every step.

| Step | Label | The rack itself | Servers | Switches and power strips | Still free | Limit, standing |
|---|---|---|---|---|---|---|
| 2 | The rack with everything but servers | 124 | 0 | 30 | 1,206 | 1,360 |
| 3 | Six servers | 124 | 857 | 30 | 349 | 1,360 |
| 4 | The seventh server | 124 | 1,000 | 30 | 206 | 1,360 |
| 5 | The eighth server | 124 | 1,142 | 30 | 64 | 1,360 |
| 6 | It has to go next door after all | 124 | 941 | 30 | 265 | 1,360 |

Under the map the reader sets "Servers in the rack" (8 choices) and "Disks in each" (3 choices) and "Switches and power strips" (4 choices). The page looks up one of 96 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- One server weighs 142.81 kg at most, "with all sleds and drives". The same table gives 341.84 pounds, which does not match; the twin uses the kilograms. When disks come out, Dell asks for each one's slot to be noted, so that it goes back into the same place. [Dell PowerEdge XE7100 Installation and Service Manual, chassis weight](https://dl.dell.com/topicspdf/poweredge-xe7100_owners-manual_en-us.pdf), read 2026-12-29.
- 100 disks of 3.5 inches in 5 rack units, on sliding rails, in a rack 1,070 mm deep. Inside is one wide server or two half ones. [Dell PowerEdge XE7100, XE7440 and XE7420 Technical Guide](https://i.dell.com/sites/csdocuments/Product_Docs/en/poweredge-xe7100-xe7440-xe7420-technical-guide.pdf), read 2026-12-29.
- Eight of them in a rack of 42 units make 800 disks. [The PowerEdge XE7100 improves scalability and efficiency, Dell blog](https://www.dell.com/en-sg/blog/the-poweredge-xe7100-significantly-improves-scalability-and-efficiency/), read 2026-12-29.
- Dell's NetShelter SX rack of 42 units weighs 124 kg. It carries 1,360 kg standing (static load) and 1,020 kg while it is moved (dynamic load). [Rack enclosures, Dell](https://www.dell.com/en-us/shop/povw/rack-enclosures), read 2026-12-29.

**Read elsewhere**

- Dell told the reviewer that its standard rack is fine for eight, standing, with a small margin, and that the rack's own weight counts. A network switch weighed about 22 pounds. [ServeTheHome, Dell EMC PowerEdge XE7100](https://www.servethehome.com/dell-emc-poweredge-xe7100-100-drive-top-loading-storage-server/), read 2026-12-29.
- The rack's maker: the rolling limit is for the equipment in the rack, on a level and smooth floor. To move a rack that is over it, equipment has to be taken out first. A third, separate limit applies to shipping. [Schneider Electric, static, dynamic and shipping loads of a NetShelter](https://www.se.com/us/en/faqs/FA294888), read 2026-12-29.
- The rack's maker again: no limit may be exceeded, and the limits "do not include the weight of the cabinet". [Schneider Electric, can the load rating of a cabinet be exceeded](https://www.se.com/us/en/faqs/FA368023), read 2026-12-29.
- A 3.5-inch disk of 16 TB weighs 670 g. [Seagate Exos X16 data sheet](https://www.seagate.com/files/www-content/datasheets/pdfs/exos-x16-DS2011-1-1904US-en_IN.pdf), read 2026-12-29.
- One tall power strip for a rack, with 24 outlets, weighs 5.17 kg. [CyberPower PDU30MVT24F](https://www.cyberpowersystems.com/product/pdus/metered/pdu30mvt24f/), read 2026-12-30.
- The XE7100 came out in October 2020. [TechTarget, Dell EMC PowerEdge XE7100](https://www.techtarget.com/searchdatacenter/news/252490325/Dell-EMC-PowerEdge-XE7100-seeks-to-corral-unstructured-data), read 2026-12-30.

**Worked out from those**

- Six servers weigh 857 kg, seven 1,000 and eight 1,142. A hundred disks weigh 67 kg.
- The sources disagree on whether the rack's own 124 kg count. The twin counts them for standing, as Dell told the reviewer, and not for rolling, as the maker says. Counted both times, six servers may still be rolled and seven may not, so the story stays the same.
- With seven servers and nothing else at all in it, the rack would be 20 kg under the rolling limit. One pair of switches uses that up.

**Chosen for this example**

- Two strips of 5 kg and two switches of 10 kg make 30 kg. Rails and cables would come on top.
- The room where the rack was filled, the move, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec counted the rack's own weight towards the rolling limit. The rack's maker says the limit is for the equipment only. By that rule seven bare servers would pass with 20 kg to spare, so the twin puts two switches and two power strips in the rack, 30 kg. The seventh server is then the one that ends the rolling under either rule.
- The rack is Dell's own: 124 kg, 1,360 kg standing and 1,020 kg rolling, as Dell's page has it, in place of the reviewer's 134, 1,361 and 1,021.
- A disk weighs 0.67 kg, from a maker's data sheet, in place of 0.7 from memory.
- The rack is moved between two rooms and not from a van down a ramp, because the rolling limit holds only on a level, smooth floor.
- In the last step the disks of three servers come out, and not all 800. That is the least that brings the rack under the limit, counted in whole servers.
- No picture of Dell's was found, so none is shown.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the standing limit is the total on every step
- rolling counts the equipment and standing adds the rack
- the seventh is the one whether or not the rack counts
- all eight may stand
- a rack over the limit never moves
- taking out disks leaves the server around them alone
- three servers is the least that have to be unloaded
- the stack is the ledger and crosses only the rolling line from the seventh server

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
