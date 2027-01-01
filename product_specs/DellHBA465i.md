# PowerEdge HBA465i: hands you the drives just as they are, and all the care for them as well

- **Twin:** [`DellHBA465i/`](../DellHBA465i/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPERC13` is the controller that takes this care over. The spec for [`DellPERCS160`](DellPERCS160.md) is RAID done by software on the server itself. This card does no RAID at all, and people buy it for that.

## The idea

A RAID controller stands between the server and its disks. It shows the server one large disk that doesn't exist and keeps to itself that there are sixteen behind it, and that one of them died last night. For a single server this is what one wants. For software that spreads its data over several servers it is in the way. Such software wants to know each disk, see how it is doing, and decide by itself where the second copy goes. If something in between does the same work, it is done twice and seen by nobody. This card does nothing. It has no memory, no battery and no opinion. Sixteen disks go in, and sixteen come out. With the right software above, that is ideal. Without it, each disk stands alone. The card won't tell anyone so, and on the day of the first dead disk one finds out what one had really bought.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The HBA465i has no RAID and no cache. It takes 16 drives directly, SAS up to 22.5 Gb/s and SATA | read from Dell, summarised ([list of controllers](https://www.dell.com/support/article/SLN292279)) |
| Its sister PERC H965i has the same speeds for these drives, 8 GB of cache and RAID 0, 1, 5, 6, 10, 50 and 60 | read in the same list |
| For vSAN in its older form, VMware strongly recommends passing the disks through, so that vSAN can manage each of them itself | read at Broadcom, summarised ([article 424920](https://knowledge.broadcom.com/external/article/424920)), in a copy from 2026-10-26 |
| For Windows Storage Spaces Direct, disks behind a RAID controller were refused even when set to "non-RAID" | a customer's words in Dell's forum, summarised ([thread](https://dell.com/community/en/conversations/poweredge-hddscsiraid/storage-spaces-direct-on-r6525/647f9ff4f4ccf8a8de4e39fc)). That was one model of controller |
| The model for outside, HBA465e, costs $2,399 | read from Dell, summarised ([shop page](https://www.dell.com/en-us/shop/p/APD/405-BBDD/)), in a copy from 2026-12-08. For the HBA465i no price was seen |
| Nothing of the card's own is written on the disks, so that any other of its kind can take its place | from memory |
| 16 disks of 4 TB in each server | illustrative |

**Added up:** 16 x 4 are 64 TB. With RAID 6, two disks are spent on protection, and 56 TB are left. With software that keeps everything twice on different servers, each server has 32 TB of its share and 32 of others' copies.

## The picture

No address of a picture was seen. Use a drawing of a counter with and without a clerk. Do not copy anything.

## The map

A server is cut open three times. Below stand sixteen disks in a row. **In the first picture a clerk stands between the disks and the server and shows a single large disk on a board.** **In the second the counter is empty, and sixteen threads run straight through, from each disk to the top.** Nobody stands above, and the threads hang loose. **In the third the same threads run through and are held by a program that reaches over to a second and a third server.** One disk is dark in each picture. In the first the clerk works on it, in the second nobody does, and in the third the program does. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `through`. **Ledger:** the 64 TB of one server: data that survives the death of a disk, data that doesn't, space for protection or lost. The total is 64 on every step.

| Step | What happens | Safe / unprotected / protection or lost | Who looks after the disks |
|---|---|---|---|
| 1 | With a RAID controller and RAID 6 | 56 / 0 / 8 | the controller |
| 2 | With the HBA, and each disk used by itself | 0 / 64 / 0 | nobody |
| 3 | One disk dies | 0 / 60 / 4 | nobody |
| 4 | With the HBA and software across several servers | 32 / 0 / 32 | the software |
| 5 | The card itself dies and is changed for a new one | 32 / 0 / 32 | the software |

Step 4 makes the claim: the card does just as little as in step 2, and now that is right. Step 3 is the cost, if one takes it for a cheaper RAID controller.

## Components, builds and tour

- **Categories:** card, disks, threads, clerk, software, second server, copies, cache, exchange.
- **Builds:** Three servers with vSAN. A single server on which someone has ticked the wrong card. A server with tape drives outside, for which the sister model is made.
- **Signature step:** `the-same-nothing-is-now-right`
- **Question:** A single server has an HBA465i and sixteen disks, each with its own files. One disk dies. What does the card do? A: it rebuilds the disk from the others. B: nothing. C: it switches to its cache. Answer: B.

## Tests that only this twin has

- The three figures add to 64 on every step.
- The card never changes a figure. Only what lies above it does.
- The number of disks that the server sees is always the number that are in it.
- After a change of card nothing has to be imported.

## Open questions

- Can today's PERC cards pass disks through so that all such software accepts them? The forum shows one that couldn't. If the newest can, the card loses half its reason.
- NVMe drives don't need this card at all. How many buyers are left who use SAS or SATA under such software?
- Is it true that nothing is written on the disks? Step 5 rests on it, and it is from memory.
