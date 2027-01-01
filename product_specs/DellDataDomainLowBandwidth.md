# Data Domain low-bandwidth optimization: halves what goes over a slow line, and makes a fast one slower

- **Twin:** [`DellDataDomainLowBandwidth/`](../DellDataDomainLowBandwidth/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` and `PhysicsDataDomain` store a piece only once, if they have seen exactly the same before. This one deals with a piece that is almost the same. The spec for `DellPowerScaleSyncIQ` also copies to a second place, and there the question is what is deleted and what is kept, not how thin the line is.

## The idea

Every night the backup is copied to a second house, in case the first one burns. Most of it is there already, because most of it is the same as yesterday. Only what is new goes over the line. For most people that is the end of the story. But some small branch has a line so thin that even the new part isn't through by morning. Look closely at that new part. Much of it isn't really new. It is yesterday's page with one word changed. So the two machines do a little more. They look for a page over there that is similar, and send only the word. That makes it about half. It isn't free, because both sides must search and compare, and that work slows them down. On a thin line this doesn't matter, since they would only be waiting anyway. On a thick one it does. There the line could take the pages faster than the machines can compare them, and the clever way takes longer than the simple one. It is a rare thing to find in a manual: a function with a speed limit above which one should leave it alone.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It helps on lines with less than 6 Mb/s. Above that a gain is unlikely | read from Dell, summarised ([article 000012092](https://www.dell.com/support/kbdoc/en-us/000012092/76082-best-practices-for-directory-and-pool-replication)) |
| Dell advises it if less than 96% of the data is there already, and if both machines have computing power to spare | read in the same article |
| The figure to watch should be 2.00 or more on average over several weeks. If it is less, turn it off | read in the same article |
| If the line isn't used fully, the machines are the limit, and it should be turned off too | read in the same article |
| It is set for each copy and not for the whole machine, and works on all Data Domain systems. On a normal or fast line it makes the copy slower | read from Dell, summarised ([article 000010913](https://www.dell.com/support/kbdoc/en-lv/000010913/79994-mtree-replication-support-of-low-bandwidth-optimization)). The article calls it compression on the way |
| That it sends the difference to a similar piece | the first article calls it "delta replication". How it finds the similar piece is from memory |
| A backup of 1,000 GB, of which 95% is there already. Lines of 5 and 100 Mb/s. While comparing, the machines manage 10 Mb/s | illustrative |

**Added up:** 5% of 1,000 GB are 50 GB. At 5 Mb/s that takes 22 hours, and 25 GB take 11. At 100 Mb/s the 50 GB take 1.1 hours. If the machines manage only 10 Mb/s while they compare, the 25 GB take 5.6 hours, five times as long.

## The picture

No address of a picture was seen. Use a drawing of a page with one word underlined, and a letter with only this word in it. Do not copy anything.

## The map

Two houses stand far apart, joined by a pipe. In the first a pile of pages is waiting. **A clerk takes out all pages that are over there already, and most of the pile is gone. A second clerk holds each of the rest against a similar old page, and cuts out only what differs.** The scraps go into the pipe. In the other house somebody puts them together again. **The pipe can be made thin or thick. When it is thin, the clerks have time. When it is thick, it stands half empty and waits for them.** On the wall hang a clock for the morning and a sign with a 6 on it. **A dial shows how much smaller the scraps are than the pages, and there is a red mark at 2.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `only-the-word`. **Ledger:** 1,000 GB of backup: there already, saved by comparing, sent over the line. The total is 1,000 on every step.

| Step | What happens | There already / saved / sent (GB) | Hours |
|---|---|---|---|
| 1 | The very first copy over 5 Mb/s | 0 / 0 / 1000 | 444 |
| 2 | The next night, only what is new | 950 / 0 / 50 | 22.2 |
| 3 | The same with comparing | 950 / 25 / 25 | 11.1 |
| 4 | The branch gets 100 Mb/s, and comparing stays on | 950 / 25 / 25 | 5.6 |
| 5 | Comparing is turned off | 950 / 0 / 50 | 1.1 |

Step 3 makes the claim: the copy is done by morning, over the same thin line. Step 5 is the cost seen from the other side. Twice as much is sent, and it takes a fifth of the time.

## Components, builds and tour

- **Categories:** new pages, similar pages, difference, line speed, computing power, ratio, limit of 6 Mb/s, first copy.
- **Builds:** A branch with 5 Mb/s. The same with a new line of 100. A branch whose backup is 98% the same every night, where there is hardly anything left to compare.
- **Signature step:** `send-only-the-word`
- **Question:** A branch gets a line twenty times as fast. What should be done with this function? A: leave it on, less data is always better. B: turn it off, because now the machines hold up the line. C: nothing, it turns itself off. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- With comparing on, never more is sent than without it.
- The time is always the longer of two: what the line needs, and what the machines need.
- Below a ratio of 2.00 the twin always advises turning it off.

## Open questions

- The advice in the first article is written for copies of folders and pools, the older kind. For the newer kind, called MTree, the second article says that it works too and gives no figure for the line.
- How fast can a machine of today compare? The limit of 6 Mb/s may be from a time with much weaker ones, and the 10 in the trace are assumed.
- How is the first copy made in real life? Nobody waits 444 hours. Often both machines stand side by side at first, and one is then driven to its place.
