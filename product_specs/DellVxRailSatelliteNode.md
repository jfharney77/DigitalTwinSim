# VxRail satellite node: is one server alone in a shop, looked after by a cluster hundreds of miles away that can't stand in for it

- **Twin:** `DellVxRailSatelliteNode` · **Family:** edge · **Status:** proposed
- **Nearest twin:** `DellVxRail` joins several servers so that one may fail. The spec for `DellAX770` does it with two. `DellNativeEdge` brings a single box into service without a technician. This one stays alone for good, and it is about what belonging to a cluster means then, and what it doesn't.

## The idea

A shop needs a server for its tills. A cluster would be the safe thing, but three servers in a cupboard behind the coffee machine are too much, and two are often too much as well. So one is put there, and it is made a member of the family. At headquarters stands a real VxRail cluster, and it watches the lone one, tells when something is wrong, and brings its updates, just as if it stood in the next rack. One would think that headquarters would also take over if it breaks. But they share no storage. The data of the shop are in the shop, on its own disks, behind its own RAID card. If the line to headquarters fails, nothing happens in the shop. It sells on, and only nobody is watching. If the server itself fails, headquarters sees it at once, and can do nothing but send someone. It is looked after, not insured.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Satellite nodes are single servers for places outside the data center. They share no storage and have no vSAN licence | read from Dell, summarised ([architecture overview](https://www.dell.com/support/manuals/en-us/vxrail-appliance-series/vxrail_architecture_guide/satellite-nodes?guid=guid-0c3a1fac-fd57-495f-ba00-c533ecc72c60&lang=en-us)) |
| Most can have a PERC card that protects the data by RAID inside the box. The VD-4000 can't | read in Dell's tech book, summarised ([tech book](https://www.dell.com/en-us/infohub/articles/dell-vxrail-tech-book)) |
| An ordinary cluster can look after up to 500, a cluster of two servers after no more than 20 | read in the architecture overview |
| From there come firmware, BIOS and ESXi. The cluster is updated first, then the satellites to the same version, and not both at once | read in the architecture overview |
| Each needs an address and a line to VxRail Manager. It isn't found by itself | read in the architecture overview |
| A satellite can't be turned into a member of a cluster later | read in the architecture overview |
| If a satellite's version is too old for the list that the cluster keeps, the check before the update fails, and Dell's support has to help | read from Dell, summarised ([article 000219121](https://www.dell.com/support/kbdoc/en-ca/000219121/dell-vxrail-satellite-node-upgrade-failed-with-an-incompatible-error)) |
| It is named as a way to use the VE-660, the VP-760 and the VD-4510c and VD-4520c | read from Dell, summarised ([spec sheet](https://www.delltechnologies.com/asset/en-us/products/converged-infrastructure/technical-support/h16763-vxrail-spec-sheet.pdf)) |
| That the machines in the shop run on while the line is cut | inferred from their having their own storage. To check with Dell before building |
| 100 shops, and what happens to them | illustrative |

**Added up:** 100 shops with one server each are 100 servers. With two each they would be 200, with three 300. One cluster of three at headquarters looks after all of them, so 103 servers do instead of 300.

## The picture

No address of a picture was seen. Use a drawing of a lighthouse and a harbour office. Do not copy anything.

## The map

On the right is a harbour with an office, where three lamps stand close together. **Far out on the left are 100 small lighthouses, each alone on its rock.** From each a thin thread runs to the office. **Along the thread go reports in one direction and small parcels in the other.** In each lighthouse is a store of oil of its own, in two barrels. **Between the lighthouses there is no thread at all.** When one of the long threads is cut, the lighthouse burns on. **Only its little flag in the office turns grey.** When a lighthouse goes out, its flag turns red at once. **From the office a boat sets off, and it takes hours.** On each lighthouse is a number for its version. If a number is too far behind, the parcel is sent back at the door. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `alone-on-the-rock`. **Ledger:** 100 shops: working and looked after, working with nobody watching, closed. The total is 100 on every step.

| Step | What happens | Looked after / unwatched / closed | Shops with an older version than headquarters |
|---|---|---|---|
| 1 | All is well, and all have the same version | 100 / 0 / 0 | 0 |
| 2 | The cluster at headquarters is updated, as it must be first | 100 / 0 / 0 | 100 |
| 3 | A provider's line fails, and 10 shops are cut off. The other 90 get their update | 90 / 10 / 0 | 10 |
| 4 | The line is back, and the ten have been updated. In one shop a drive dies | 100 / 0 / 0 | 0 |
| 5 | In another the main board dies | 99 / 0 / 1 | 0 |

Steps 3 and 5 make the claim together. Without headquarters the shops lose nothing that a customer would notice. With headquarters, one is closed all the same. In step 4 the RAID card caught the dead drive, and that is all the insurance there is. The cost of one server instead of three is step 5, until the boat arrives.

## Components, builds and tour

- **Categories:** lighthouse, thread, parcel, flag, oil barrels, office, boat, version number.
- **Builds:** A chain of shops with one cluster. 20 sites on a cluster of two. A VD-4000 without a RAID card, in which even a drive closes the shop.
- **Signature step:** `the-flag-turns-grey-the-light-burns-on`
- **Question:** The line between a shop and headquarters is dead. What happens at the till? A: it stops. B: headquarters takes over. C: nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- No shop is closed because of a cut line.
- No work ever moves from one lighthouse to another or to the office.
- No satellite has a newer version than the office.

## Open questions

- Is VxRail still offered to new customers for this, now that VMware's licences have changed? The spec sheet read has no date. It should be asked before building.
- The overview says that at least three servers are needed to look after satellites, and also that two will do from version 7.0.450 on. The twin takes the newer sentence.
- Can a machine be copied from the shop to headquarters every night, so that it can be started there? This is probably done with a backup program, and it would soften step 5.
