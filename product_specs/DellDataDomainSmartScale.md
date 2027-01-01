# Data Domain Smart Scale: gives several backup boxes one name, so that a full one can be emptied while nobody has to be told

- **Twin:** `DellDataDomainSmartScale` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** the spec [`DellPowerProtectDDReadyNode`](DellPowerProtectDDReadyNode.md) is about a second box that stores again what the first already has. `DellPowerScale` grows as one file system. Here the boxes stay separate, and only their address becomes one.

## The idea

A company has four backup boxes, and each backup job has the name of one of them written into it. One box is nearly full, the others are half empty. Moving some of the backups would be easy, if it were not for the hundred jobs that then point to the wrong place. Smart Scale puts a doorman in front. The jobs know only the doorman. When one of them comes, he says: today, over there, third door. Then the data flows straight to that box and not through him. If something is moved in the night, he alone has to know. The boxes themselves remain strangers to each other, though. What is moved leaves behind the pieces that other backups there still need, and takes them along all the same. So the room that is won is smaller than what was moved. And if the doorman is ill, a hundred jobs stand before the house.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Several systems form a pool, and a rule for backups names the pool. Where the copy lands is hidden from the client | read from Dell, summarised ([administration guide 7.9](https://www.dell.com/support/manuals/en-us/idp-other/dd_p_ddmc_user_guide/smart-scale?guid=guid-7a645403-05fe-4d8a-b83f-b8e467eeac03&lang=en-us)) |
| Up to 32 systems in a data centre, with four pools at most recommended | read in the same guide |
| What moves is a "mobile storage unit", which lies whole on one system | read in the same guide |
| The coordinator only arranges the way. The data goes directly from the client to the box | read in a blog, summarised ([nsrd.info](https://nsrd.info/blog/2022/05/09/what-is-smartscale/)), from 2022 |
| The coordinator runs as virtual machines and needs VMware with a second host to take over | read in the guide |
| Units move without interrupting the clients, which are sent to the new place by themselves. A guide in the program suggests what to move and where | read from Dell, summarised ([brief](https://www.delltechnologies.com/asset/en-au/products/data-protection/briefs-summaries/smart-scale-for-dell-powerprotect-appliances.pdf), [analyst paper for Dell](https://www.delltechnologies.com/asset/en-us/products/data-protection/industry-market/esg-first-look-smart-scale-for-dell-powerprotect-appliances.pdf)) |
| Named for the DD9900, DD9400 and DD6900, later also for the DD6400 and the virtual edition, at no extra cost | read in the guide and in the brief |
| Each box saves repeated pieces only within itself | inferred from the way the units move. To be checked |
| Four boxes of 100 TB and how full they are | illustrative |

**Added up:** 95, 40, 60 and 45 TB make 240 of 400 in use, 60%, and yet the first box is full tomorrow. A unit of 30 TB moves from the first to the second. 10 TB of it are also needed by backups that stay, so only 20 are freed. Afterwards it is 75, 70, 60 and 45, together 250.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerProtect` twin for the boxes, if it is suitable, and a drawing of the doorman. Do not copy anything.

## The map

At the top stand many small clients in a row, each with a letter in its hand. **All the letters carry the same address.** In the middle is a doorman at a desk with a small book. **From him thin lines lead to the clients, and thick ones run from the clients past him to four boxes.** The boxes stand below, side by side, each with a level like a glass of water. **From the first a parcel moves to the second, and at the first some of its pieces stay behind, because they have threads to others.** Under the doorman's desk is a second doorman, asleep. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `pool`. **Ledger:** 400 TB in four boxes: in use, held twice during a move, free. The total is 400 on every step.

| Step | What happens | In use / twice / free | Fullest box | Jobs that must be changed |
|---|---|---|---|---|
| 1 | Four boxes, each with its own name | 240 / 0 / 160 | 95 TB | 0 |
| 2 | The pool gets one name, and the jobs are pointed to it for the last time | 240 / 0 / 160 | 95 TB | 100 |
| 3 | A unit of 30 TB is copied from the first box to the second | 240 / 30 / 130 | 95 TB | 0 |
| 4 | The move is done, and the first box has been cleaned | 250 / 0 / 150 | 75 TB | 0 |
| 5 | The host with the coordinator fails. The second takes over, and for that time nobody finds the way | 250 / 0 / 150 | 75 TB | 0 |

Step 4 makes the claim with its last figure: 30 TB have moved, and no job was touched. The first figure is the price, 10 TB more in all. Step 5 is the other price. Four boxes that could each be reached alone now have one thing in common.

## Components, builds and tour

- **Categories:** pool, unit, coordinator, second host, boxes, backup programs, move, clean-up, forecast.
- **Builds:** Four boxes filled unevenly. Two boxes, where one can still move things by hand. A pool of 32 with three backup programs.
- **Signature step:** `moved-and-nobody-told`
- **Question:** A unit with 30 TB moves from box one to box two. How many of the hundred backup jobs have to be changed? A: all that used it. B: none, because they know only the name of the pool. C: one for each terabyte. Answer: B.

## Tests that only this twin has

- In use, twice and free add to 400 on every step.
- The four levels always add to the first figure.
- After step 2 no move ever changes a job.
- No backup data goes through the coordinator.

## Open questions

- Do the newest boxes, the DD9410 and DD9910, work with it? The pages read name only the models before them. If Dell no longer develops it, the spec should say so.
- How long does step 5 last, and do backups that are already running go on? By the way it is built they should, since the data takes its own road.
- Is it right that shared pieces are copied and also stay? The papers praise the saving across the pool but were not seen to explain how. This must be settled first, because it carries 10 TB of the ledger.
