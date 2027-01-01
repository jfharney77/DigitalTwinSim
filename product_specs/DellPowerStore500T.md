# PowerStore 500T: gives all 25 of its slots to data, because it keeps the newest writes in memory and on a battery

- **Twin:** [`DellPowerStore500T/`](../DellPowerStore500T/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerStore` shows how a write is safe as soon as it lies on special fast drives at the front. The spec [`DellPowerStore1200T`](DellPowerStore1200T.md) is about two sites. This one is the smallest of the family, and it does without those drives.

## The idea

A storage array says "done" long before a write has found its final place. Until then it has to lie somewhere where a power cut cannot hurt it. The larger PowerStore models use special drives for this, and these sit at the front, among the others. Four of the 25 slots belong to them. With extra shelves behind it one hardly notices. In a small installation with a single box it is every sixth slot. So the 500T does it differently. The newest writes lie in the memory of both of its nodes. If the power fails, a battery keeps each node awake just long enough to write them to a small module inside. The slots at the front are all for data. It is the cheaper way and a clever one, but the smallest model also stays a model for itself: the others can be exchanged for a bigger one with the drives in place, and for the 500T Dell's paper lists no such path.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Slots 0 to 24 take data drives. On the models 1000 to 9200 only 0 to 20 do, and 21 to 24 are reserved for write-cache drives | read from Dell, summarised ([paper on the platform](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18149-dell-powerstore-platform-introduction.pdf)) |
| The smaller of those models fit two write-cache drives, the larger four. Four slots are kept for them in either case | read in the same paper |
| On the 500 a write is mirrored to the memory of the other node before the host is told that it is done | read in the same paper |
| When the power fails, a battery feeds the node while it encrypts these writes and saves them to its internal module of 240 GB | read from Dell, summarised ([paper on both generations](https://www.dell.com/en-us/infohub/articles/dell-powerstore-introduction-to-gen-1-gen-2-platforms)), in a copy from 2026-12-25 |
| One processor in each node. The larger models have two | read in the first paper |
| Up to 97 drives with three extra shelves of 24 | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/powerstore-500t)), in a copy of today |
| Drives of 1.92 to 15.36 TB | read on the same page |
| The upgrades with drives in place are listed for the models from 1000 up. The 500 is not among them | read in the first paper. That it is impossible is not said |
| How long the battery lasts and how much lies in memory | not known |

**Added up:** 25 slots, less four, are 21. The four are 16% of the front. With the largest drives, 25 slots are 384 TB before anything is taken off for protection, and 21 are 322.56 TB, so the difference is 61.44 TB. With three shelves of 24 it is 97 against 93.

## The picture

Dell's page gives `https://i.dell.com/is/image/DellContent//content/dam/ss2/product-images/dell-enterprise-products/storage-systems/powerstore/500t/global-spi/ng/enterprise-storage-powerstore-lf-hero-504x350-ng.psd?fmt=jpg&wid=482&hei=140`. The address comes from that page; the picture was not looked at. Pair it with the front in the drawing. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Two fronts stand one above the other, each with 25 slots. **On the upper one the last four slots have another colour and hold no data. On the lower one all 25 look the same.** Behind the upper front runs a short way from the host to the four coloured slots. Behind the lower one stand the two nodes, each with its memory, a battery and a module no larger than a stick of chewing gum. **A new write lies in both memories at once, and from each battery a thin line leads to the module beside it.** To the right of the upper front hangs an empty frame with the outline of a larger model, and a dotted arrow leads to it. Beside the lower front there is no such frame. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `slots`. **Ledger:** 25 slots at the front: data, reserved for new writes, empty. The total is 25 on every step.

| Step | What happens | Data / reserved / empty | Data drives of 15.36 TB hold |
|---|---|---|---|
| 1 | The 1200T for comparison, bought with 12 drives | 12 / 4 / 9 | 184.32 TB |
| 2 | It is filled up | 21 / 4 / 0 | 322.56 TB |
| 3 | The 500T, bought with the same 12 drives | 12 / 0 / 13 | 184.32 TB |
| 4 | It is filled up | 25 / 0 / 0 | 384 TB |
| 5 | More speed is needed. The 1200T could get bigger nodes behind the same drives. For the 500T no such way is listed | 25 / 0 / 0 | 384 TB |

Step 4 makes the claim, and step 2 is there so that it can be seen. Step 5 is the cost. The model that has the most room for data at the front is the one that remains what it is.

## Components, builds and tour

- **Categories:** slots, nodes, memory, battery, internal module, write-cache drives, network card, extra shelves.
- **Builds:** A branch with 12 drives and room for 13 more. A full front with three shelves behind it. A 1200T beside it for a buyer who expects to need more speed in two years.
- **Signature step:** `all-twenty-five`
- **Question:** Why can the smallest PowerStore take four more data drives at the front than the next larger one? A: its drives are narrower. B: it keeps no slots for write-cache drives. C: its case is wider. Answer: B.

## Tests that only this twin has

- The three figures add to 25 on every step.
- The 500T never has a reserved slot, and the 1200T always has four, even though it fills only two of them.
- A write counts as done only when it lies in the memory of both nodes.
- The figure in the last column is always the number of data drives times 15.36 TB.

## Open questions

- What happens to new writes while one node is away for repair? Then there is no second memory to mirror to. The larger models still have their drives. Dell's papers should answer this, and it may be the better step 5.
- Does Dell offer some other exchange for owners of a 500T, such as a trade-in or a move over the network? A second array can join the cluster, and the data can move there.
- Is the 500T still sold beside the newest generation? Dell's page is still up and gives no end date.
