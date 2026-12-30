# PowerEdge XE7100: puts 800 disks into one rack, and then the rack may stand where it is but not be rolled anywhere

- **Twin:** [`DellPowerEdgeXE7100/`](../DellPowerEdgeXE7100/README.md) · **Family:** server · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR760xd2` stands 24 disks in front of its processors and asks about air. The spec for `DellPowerVaultME5084` counts how disks are laid out. Here nothing is counted but kilograms, and the limit isn't in the server at all.

## The idea

A server that holds a hundred disks is five units tall, and eight of them fit in a rack. That is 800 disks on the floor space of a wardrobe. On paper the sum is about space and it comes out well. But each of these servers weighs as much as two grown men. A good rack may carry 1,361 kilograms as long as it stands still. When it is rolled, over a threshold or down a ramp, the limit is 1,021. With six servers it may still be moved. With the seventh it may not, and nothing has beeped. The eighth fits too, and then only 85 kilograms are left for cables, switches and power strips. So the order in which things are done matters. Whoever fills the rack where the van unloads it has filled it in the wrong place.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 100 disks of 3.5 inches in 5 rack units, loaded from above. Inside sits one wide server or two half ones | read from Dell, summarised ([spec sheet](https://japancatalog.dell.com/c/wp-content/uploads/PowerEdge_XE7100_Spec_Sheet.pdf)) |
| Eight in a rack of 42 units make 800 disks | read from Dell, summarised ([blog](https://www.dell.com/en-sg/blog/the-poweredge-xe7100-significantly-improves-scalability-and-efficiency/)) |
| 142.81 kg at most, with everything in it | read from Dell, summarised ([technical guide](https://i.dell.com/sites/csdocuments/Product_Docs/en/poweredge-xe7100-xe7440-xe7420-technical-guide.pdf), December 2021). The guide also gives pounds, and there two digits seem to have changed places. The twin uses the kilograms |
| A common rack weighs about 295 pounds, may carry 3,000 standing and 2,250 rolling | read in a review, summarised ([ServeTheHome](https://www.servethehome.com/dell-emc-poweredge-xe7100-100-drive-top-loading-storage-server/)). It is a rack of another make |
| Dell's own NetShelter SX rack with 42 places has the same two limits, 3,000 pounds standing and 2,250 rolling, and weighs 124 kg | read from Dell, summarised ([rack page](https://www.dell.com/en-us/shop/povw/rack-enclosures)), added with batch 29. The twin still uses the reviewer's 134 kg |
| That review also counts eight servers and leaves about 305 pounds. It used about 300 pounds for a server | read in the same review |
| Whether the rack's own weight counts towards its limits | the review counts it, and the twin does too. To check with the rack's maker |
| A disk weighs 0.7 kg | from memory |
| The model is from 2020. Dell's support pages still have it, and no shop page was found | seen on the day of reading. So it may be off sale |

**Added up:** 295 pounds are 134 kg, 2,250 are 1,021 and 3,000 are 1,361. Six servers weigh 857 kg, seven 1,000 and eight 1,142. With the rack that is 991, 1,134 and 1,276. A hundred disks weigh 70 kg, so eight servers without disks weigh 582.

## The picture

The review at ServeTheHome has photographs, also of a pallet on a scale. They belong to the review, and no picture address of Dell's was seen. Use a drawing of the rack from the side, and say that it is drawn. Do not copy anything.

## The map

A rack from the side with room for eight flat, long boxes. **Under each wheel is a small scale, and the four needles go to one large dial. On the dial are two marks: a lower one with a wheel and an upper one with a foot.** To the left a ramp leads down from the van, and to the right lies the place where the rack is to stand. In front of it a trolley with a box on it and the lid open, so that the hundred disks can be seen from above. **A crate beside it holds disks that have been taken out.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `load`. **Ledger:** the 1,361 kg that the rack may carry standing: the rack itself, the servers, still free. The total is 1,361 on every step.

| Step | What happens | Rack / servers / free | On the wheels, 1,021 allowed |
|---|---|---|---|
| 1 | The empty rack stands by the van | 134 / 0 / 1,227 | 134 |
| 2 | Six servers with 600 disks are put in | 134 / 857 / 370 | 991 |
| 3 | The seventh follows. There is room, and it is allowed to stand | 134 / 1,000 / 227 | 1,134 |
| 4 | The eighth. 800 disks, and 85 kg left for everything else | 134 / 1,142 / 85 | 1,276 |
| 5 | The rack has to go to another room, so all disks come out and travel in crates | 134 / 582 / 645 | 716 |

Step 3 makes the claim: the rack is far from full and may no longer be rolled. Step 5 is the cost of finding out too late. It means 800 disks by hand, each back into its own place.

## Components, builds and tour

- **Categories:** rack, wheels, feet, servers, disks, sleds, rails, ramp, floor, cables and power strips.
- **Builds:** A film archive that fills the rack where it will stand. A firm that has it delivered full, for which the maker has to supply a stronger rack.
- **Signature step:** `the-seventh-one-stays-for-good`
- **Question:** Seven servers stand in the rack, and there is room for one more. What is no longer allowed? A: to switch it on. B: to roll it. C: to put in the eighth. Answer: B.

## Tests that only this twin has

- The three figures add to 1,361 on every step.
- The figure on the wheels is the rack plus the servers, always.
- A rack above 1,021 kg never moves in the twin.
- Taking out disks never changes the weight of the server around them.

## Open questions

- Which rack does Dell recommend for eight of them? The limits of its usual one agree with the reviewer's.
- What does the floor carry? 1,276 kg on four small feet is a question for the building.
- Has the model been replaced? No later server with 100 disks was found.
