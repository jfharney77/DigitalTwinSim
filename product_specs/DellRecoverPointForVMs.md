# RecoverPoint for Virtual Machines: winds a machine back to the minute before the mistake, and a busy day shortens how far back that goes

- **Twin:** [`DellRecoverPointForVMs/`](../DellRecoverPointForVMs/README.md) · **Family:** resilience · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` keeps a copy from each night. `DellCyberDetect` asks which of those nightly copies is the last clean one. This keeps every write in order, so there is no last copy to look for, only a moment to pick.

## The idea

A nightly backup answers "what did it look like last night". RecoverPoint keeps a second copy of the machine and, beside it, a journal: every write, in the order it was made. Writes can be put on the copy or taken off it again, so the copy can be shown as it was at any moment the journal still covers. A table deleted at 14:32 is there at 14:31. The journal is a fixed amount of disk, and that is the catch. It holds as many days as fit. On a day when the machine writes four times as much, four days of history become one, and nothing on the machine looks different.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The copy's journal "receives successive writes that are written to production". Since the order is kept, writes can be applied or undone "so that the copy image can reflect any point in time" | read from Dell, summarised ([copies](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_product_guide_6_0_3/copies?guid=guid-497d7042-fc3b-4735-9308-11b7dee9d31b&lang=en-us)) |
| The copy journal is 10 GB unless changed. "The larger the copy journal, the more history can be saved" | read from Dell, summarised, for version 5.3 ([protect a VM](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_vsphere_html5_administrators_guide/protect-a-vm-in-a-new-group?guid=guid-1344bd56-a1d4-46e6-8e10-724d29d3c5da&lang=en-us)) |
| The copy may lag by 25 seconds by default | read from the same page |
| "It uses the entire Journal to keep as many snapshots as possible" | read from Dell, summarised ([retention article](https://www.dell.com/support/kbdoc/en-us/000208357/recoverpoint-for-virtual-machines-retention-policy-keeps-older-snapshots)) |
| A copy can be started for a test. What the test writes goes to a log, and when that is full, writes fail | read from Dell, summarised ([test a copy](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_vsphere_html5_administrators_guide/test-a-copy?guid=guid-c83b7d8f-5f47-4745-9040-9e72da6b222a&lang=en-us)) |
| That log is a fifth of the journal by default | read in one answer on Dell's forum from 2015, summarised ([forum](https://www.dell.com/community/en/conversations/recoverpoint/recoverpoint-for-vm-image-access-log/647f51cef4ccf8a8deae3c38)). To check with Dell before building |
| Older history can be merged, so that days become one point each | read from Dell, summarised ([snapshots](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_product_guide_6_0_3/snapshots?guid=guid-0ec4c1a8-f799-4a39-9de6-66b4402e5747&lang=en-us)) |
| VMware machines only. Dell has a page for it with "Get Pricing" | read from Dell, summarised ([product page](https://www.dell.com/en-us/lp/dt/data-protection-suite-recoverpoint-for-virtual-machines)) |
| A 100 GB journal, 20 GB of writes on a normal day and 80 on a bad one | illustrative |

## The picture

This is software, and no figure was seen on the pages read. Dell's product guide exists as a PDF on dl.dell.com that could not be opened from here, and it probably has a drawing of the parts. Until one is found the twin ships without the comparison and says so.

## The map

Left to right: the working machine, the piece of software that copies each write, the small helper machines, the line to the other side, **the copy**, and under it **the journal as a tape of fixed length with a mark for "now" and one for the oldest moment it still holds**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `rewind`. **Ledger:** GB of the journal: history, kept for test writes, free. The total is 100 on every step. Beside it: how many days back you can go.

| Step | What happens | History / for tests / free (GB) | Days back |
|---|---|---|---|
| 1 | Protection has just started | 0 / 20 / 80 | 0 |
| 2 | Two normal days | 40 / 20 / 40 | 2 |
| 3 | Two more. From here on the oldest writes make room for the newest | 80 / 20 / 0 | 4 |
| 4 | At 14:32 somebody deletes a table. The copy is wound to 14:31 and the table is there | 80 / 20 / 0 | 4 |
| 5 | A database is rebuilt overnight and writes 80 GB in a day | 80 / 20 / 0 | 1 |

Step 4 makes the claim. Step 5 is the cost: the journal looks the same, full as ever, and three days of history are gone.

## Components, builds and tour

- **Categories:** the journal and its size, copies near and far, how much lag is allowed, bookmarks, merging old history, testing a copy, taking over, the helper machines, copies in a cloud.
- **Builds:** A hospital's booking system where a minute of entries matters, with a journal sized for its worst day and not its average one. A web shop that wants to go back a month, which needs a backup as well: this is not one.
- **Signature step:** `the-minute-before`
- **Question:** A machine writes 20 GB a day and its journal holds four days. One day it writes 80 GB. How far back can you go that evening? A: four days. B: about one day. C: not at all. Answer: B.

## Tests that only this twin has

- History, test space and free add to 100 on every step.
- Days back is the number of most recent days whose writes fit in the history. It is computed and never typed in.
- Picking a moment inside the journal always works, and picking one outside it is refused.
- Winding back changes nothing in the ledger.

## Open questions

- Whether merging old history is on by default. If it is, step 5 loses fine steps first and days later, and the last column needs two figures.
- Two pages are for version 5.3 and two for 6.0.3. Check the 10 GB and the 25 seconds against today's version.
- Whether ransomware that got in five days ago is outside every journal of this size. It is by this arithmetic, and the page should say so and point to `DellCyberDetect`.
- How Dell sells it now. The product page names no price and no end.
