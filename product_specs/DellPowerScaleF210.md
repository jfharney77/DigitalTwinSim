# PowerScale F210: sets one box in three aside as insurance, and still only one when there are eight

- **Twin:** [`DellPowerScaleF210/`](../DellPowerScaleF210/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScaleF910` is about which nodes may join which group. The spec [`DellPowerScaleA3100`](DellPowerScaleA3100.md) is about drawers of disks. This one is about the smallest beginning, and what it costs to be small.

## The idea

A PowerScale cluster is a file store made of equal boxes. The F210 is the smallest of the fast ones: one rack unit high, with four drives. Three of them are the least one can begin with. So that nothing is lost when a box fails, pieces are written with each file from which the missing ones can be worked out. With three boxes these pieces take up a third of all the room, exactly as much as one whole box holds. If a fourth is added, one would expect the insurance to grow with it. It doesn't. It is still one box's worth, now spread over four. With five it is a fifth, with eight an eighth. The insurance is like the fee for a taxi: alone one pays all of it. The small customer pays the most for each terabyte, and that is not a surcharge of Dell's but arithmetic.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 1U, four NVMe drives, 7.7 to 61 TB raw in each node, 3 to 252 nodes | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/powerscale-f210)), in a copy from 2026-12-21 |
| 286 W at most in each node at 25 °C | read from Dell, summarised ([spec sheet H15963](https://www.delltechnologies.com/asset/en-hk/products/storage/technical-support/h15963-ss-powerscale-all-flash-nodes.pdf)) |
| At level "+2d:1n", which stands two drives or one node failing, the overhead is 33% with 3 nodes, 25% with 4, 20% with 5, 17% with 6, 14% with 7 and 12.5% with 8 | read from Dell, summarised ([article on protection overhead](https://www.dell.com/en-us/infohub/articles/unstructured-data-quick-tips-onefs-protection-overhead)), in a copy from 2026-12-28 |
| At level "+2n", which stands two nodes failing, it is 40% with 5 nodes and 25% with 8. For 3 and 4 nodes the table has no entry | read in the same article |
| Dell calls these figures a rough guide. Many small files need more | read in the same article |
| The level "+2d:1n" is the recommended one for the boxes of that time | read in the same article, which names an older generation. Whether it holds for the F210 was not read |
| Dell guarantees a data reduction of 2 to 1 | read on the product page. It is left out here |
| 60 TB raw in each node, eight places in the rack | illustrative |

**Added up:** Three nodes hold 180 TB raw, and a third is 60. Four hold 240, and a quarter is 60. Five hold 300, and a fifth is 60. Eight hold 480, and an eighth is 60. For the usable 120 TB of the first step one pays for three boxes, and for each 60 more only one.

## The picture

`https://i.dell.com/is/image/DellContent/content/dam/images/products/storage/powerscale/dell-powerscale-f210-0015lf.psd?fmt=pjpg&pscan=auto&scl=1&hei=402&wid=2392&qlt=100,1&resMode=sharp2&size=2392,402&chrss=full`

The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the eight places. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A rack with eight places, one above the other. At first three are filled, and each box shows its four drives. **Across all the boxes that are there runs a coloured band, and it stands for the insurance.** With three boxes the band is broad, a third of each. **When a fourth is pushed in, the band gets narrower in all of them, and its area stays the same.** Beside the rack hangs an empty box, drawn in outline, with the same area as the band. **It never changes its size as long as the level stays the same.** If the level is raised, a second outline appears next to it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `grow`. **Ledger:** 480 TB raw that would fit in the eight places: for data, for protection, not bought yet. The total is 480 on every step.

| Step | What happens | Data / protection / not bought | Share of protection in what is there |
|---|---|---|---|
| 1 | Three nodes, the smallest cluster | 120 / 60 / 300 | 33% |
| 2 | A fourth comes in | 180 / 60 / 240 | 25% |
| 3 | A fifth comes in | 240 / 60 / 180 | 20% |
| 4 | The owner now wants to stand two nodes failing | 180 / 120 / 180 | 40% |
| 5 | Back to the first level, and all eight places are filled | 420 / 60 / 0 | 12.5% |

Step 2 makes the claim: the whole new box is there for data, and the middle figure hasn't moved. Step 4 shows what the figure hangs on. It isn't the number of boxes but the number that may fail. This wish can only be had from the fifth box on.

## Components, builds and tour

- **Categories:** node, drives, protection level, failure of a node, small files, network between the nodes, power, growth.
- **Builds:** Three nodes in a small studio. Eight in a hospital. Three nodes with a million tiny files, where the table no longer holds.
- **Signature step:** `the-fourth-box-is-all-yours`
- **Question:** A cluster of three nodes gets a fourth of the same size, at the same level. How much of it is there for data? A: two thirds. B: three quarters. C: all of it. Answer: C.

## Tests that only this twin has

- The three figures add to 480 on every step.
- At the first level the middle figure is 60 with any number of nodes from three to eight.
- The higher level is refused with three or four nodes.
- The failure of a single node never loses data on any step.

## Open questions

- From nine or ten nodes on, a strip of data no longer reaches across all of them, and the rule comes to an end. Where exactly? The article's table ends at eight.
- How much room must stay free so that the cluster can repair itself after a failure? With three nodes there is no fourth to take over, and this belongs on the page.
- Which level does Dell recommend for the F210 today?
