# Connectrix DS-7730B: puts two links into one hole, so that 128 fit where 112 would, and one pull takes out both

- **Twin:** [`DellConnectrixDS7730B/`](../DellConnectrixDS7730B/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellConnectrixDS7710B` is about a pair of small switches, and one of its ports is one hole. The spec for `DellConnectrixDS8820B` asks which generations understand each other. Here the question is how many links a front panel can hold.

## The idea

A switch runs out of front before it runs out of anything else. Every link needs a hole, and the holes stand side by side until the metal ends. This one has 112 of them and carries 128 links. Sixteen of the holes take a longer optic with two small plugs, and behind it are two links that have nothing to do with each other. They can go to two different servers. So the same metal carries 16 links more, and it comes with a catch that no diagram of the network shows. The two links share one part. When one of them fails and the part has to be changed, the other one, which was fine, goes dark as well.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 2 rack units, 48 ports to start with, up to 128, up to 64 Gb/s | read from Dell, summarised ([Connectrix switches](https://www.dell.com/en-us/lp/dt/storage-connectrix-switches)) |
| 96 ordinary holes and 16 double ones, 32 links in the double ones | read from Dell, summarised ([spec sheet H18424](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/h18424-connectrix-b-series-ds-7700b-ss.pdf)) |
| Links are paid for in three lots after the first 48: two of 24 for the ordinary holes and one of 32 for the double ones, in any order | read from the same sheet |
| The optic holds two separate 64G links with a small plug for each, and is changed while the switch runs | read from Broadcom, summarised ([the optic](https://docs.broadcom.com/doc/SFP-DD-64G-SWL-PB)) |
| An ordinary optic fits into a double hole and uses one of its two links. A double one does not fit into an ordinary hole, because it is longer | read from Broadcom, summarised ([questions and answers](https://docs.broadcom.com/doc/Gen7-Switch-FAQ)) |
| The small plugs need their own cables, which do not come with the switch | read in a user's article, summarised ([IBM community](https://community.ibm.com/community/user/blogs/nezih-boyacioglu/2022/09/21/brocade-gen7-64g-san-switch-sfp-dd-ports)) |
| Changing the optic stops both links | inferred: it is one part and comes out as one. To check with Dell before building |

**Added up:** 96 + 16 = 112 holes. 96 + 2 x 16 = 128 links. 48 + 24 + 24 + 32 = 128.

## The picture

Dell's support page for this model has a placeholder and no photograph. The spec sheet probably has a front view, and no address of one was seen. Pair the block of ordinary holes, the block of double ones, the management ports and the handles of the supplies. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The front of the switch, flat and wide. **96 ordinary holes and, set apart, 16 double ones, each drawn with two small lights.** Below, one double optic pulled out and enlarged: **two plugs in front, one body behind**. A line from each lit light to a server, so that the two lines of one optic can be seen to go different ways. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fill`. **Ledger:** links: in use, not in use. The total is 128 on every step. Beside it: holes that are filled.

| Step | What happens | In use / not in use | Holes filled |
|---|---|---|---|
| 1 | The switch as it comes, with 48 links paid for | 48 / 80 | 48 |
| 2 | Two lots of 24 are bought. Every ordinary hole is full | 96 / 32 | 96 |
| 3 | The third lot is bought, and somebody uses up ordinary optics in the double holes. Every hole is full, and 16 links have no way out | 112 / 16 | 112 |
| 4 | The right optics go in, with the small plugs | 128 / 0 | 112 |
| 5 | One link of a double optic fails. The part is pulled, and a healthy server beside it loses this path too | 126 / 2 | 111 |

Step 4 makes the claim: the same holes and 16 more links. Step 5 is the cost. It is harmless if the two servers have a second path through another switch, and a bad surprise if one optic held both paths of one server.

## Components, builds and tour

- **Categories:** ordinary optics, double optics, the two kinds of cable, lots of ports, links between switches, power and direction of air, which path goes where.
- **Builds:** A bank that puts all its links between switches into the double holes, where a pair of links goes to the same place anyway. A hosting firm that gives them to customers, and must write down who shares a part with whom.
- **Signature step:** `two-links-one-hole`
- **Question:** A server has both of its paths on this switch, in the two plugs of one double optic. What protects it when the optic is changed? A: the second path. B: nothing. C: the switch moves it. Answer: B.

## Tests that only this twin has

- Links add to 128 on every step, and holes never pass 112.
- An ordinary hole never holds a double optic.
- Pulling a part darkens exactly the links that were in it.
- The engine names every server whose two paths share one part.

## Open questions

- Whether Dell's switch says beforehand which two links share an optic, and how the ports are numbered. The page has to use those numbers.
- Whether one of the two plugs can be taken out alone. Probably, since they are separate, and then a broken cable costs one link and only a broken optic costs two.
- How much longer Dell sells it. The faster DS-8820B is on the same page.
