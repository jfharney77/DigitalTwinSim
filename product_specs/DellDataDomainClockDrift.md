# Data Domain security clock: books every day the store stands still as if somebody had been at the clock, and shuts it after two weeks

- **Twin:** `DellDataDomainClockDrift` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellDataDomainRetentionLock` is about a lock that opens only on its date, and it names the second clock in passing. The spec for `DellOneFSClockSkew` is about five minutes and a password. The spec for `DellVaultClockChange` is about one hour in autumn. This one is about a store that has been moved house.

## The idea

Backups can be locked until a date. Before that nobody deletes them, not even the administrator. Then only one way is left for a thief, and that is to move the date. Whoever sets the store's clock forward by ten years opens every lock at once. So the store keeps a note of its own of what time it was last, and compares. If the clock has made a jump, it writes the jump down and adds it to the earlier ones. Two weeks in all are allowed, and if it is more, it shuts itself. That is well thought out against a thief. But now a data hall is moved. The store is switched off, goes on a lorry, waits for the new power line and is switched on again. Its last note is from twelve days ago, and the clock on the wall is right. To the store this looks exactly the same as a clock that somebody has set forward by twelve days. It can't know that it was asleep. Together with a few days from the spring it is too much, and a healthy store with all its backups refuses to serve, in the week in which everybody is nervous anyway.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| This holds for stores with the strict kind of lock, called compliance. They keep close watch on date and time | read from Dell, summarised ([article 000202756](https://www.dell.com/support/kbdoc/000202756/data-domain-retention-lock-compliance-enabled-system-shows-alert-for)) |
| If the file system is down for more than 15 minutes, this "is treated as (and accounted for) clock skew". Dell calls it the likeliest cause | quoted from the same article |
| The differences add up. The limit is 14 days as delivered. Beyond it there is an alert, and the file system is shut down for safety | read in the same article |
| The store compares its clock with a time that it keeps in its own files. A difference of more than 15 minutes is written down, and more than two weeks in all shuts the file system. It takes the security officer's credentials to go on | read from Dell, summarised ([paper on retention lock](https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-retention-lock)) |
| `system retention-lock compliance status` shows how much has been used | read in the first article |
| Afterwards one checks the clock, clears the alert and turns the file system on again with `filesys enable` | read in the first article |
| The DM5500 appliance can report the same alert and stay shut | read from Dell, summarised ([article 000404191](https://www.dell.com/support/kbdoc/ar-bh/000404191/ppdma-dm5510-evt-filesys-00025)) |
| That being switched off counts like a file system that is down | inferred from the two sentences above |
| The move, its 12 days and the 3 days from the spring | illustrative |

**Added up:** 3 days from the spring and 12 from the move are 15, and 14 are allowed. With ten days, as planned, it would have been 13.

## The picture

No address of a picture was seen. Use a drawing of a watchman with a notebook beside a large clock. Do not copy anything.

## The map

A strongroom with a heavy door, and beside it a clock on the wall. **In front of the clock sits a watchman who looks at it every quarter of an hour and writes the time into a notebook.** Under the last line in the book there is a large gap. **The watchman's eyes have only just opened, and from the chair they look from the last line to the clock and shake their head.** Behind them stand two figures side by side and cast the same shadow. **One has a hand on the clock's hands, and the other holds a lorry's loading paper.** On the wall hangs a strip with 14 small squares, 3 of them filled in long ago. The strongroom's door has just fallen shut, and inside everything lies in order. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `asleep-or-cheated`. **Ledger:** the 30 days from the start of the move: still to come, serving, not serving. The total is 30 on every step.

| Step | What happens | Still to come / serving / not serving | Booked, in days |
|---|---|---|---|
| 1 | The store is switched off for the move. Three days stand in the book from the spring | 30 / 0 / 0 | 3 |
| 2 | Ten days have gone by, and the new power line isn't ready | 20 / 0 / 10 | 13 |
| 3 | On day 12 it is switched on. It is healthy, and it shuts itself | 18 / 0 / 12 | 15 |
| 4 | It takes until day 15 to find the cause and the security officer | 15 / 0 / 15 | 15 |
| 5 | It serves again until the end of the month | 0 / 15 / 15 | settled |

Step 3 makes the claim: nobody touched the clock, and the store is shut for the sake of the clock. One look at the count before the move would have shown that only 11 days were left. The cost of a milder rule would be a gap for the thief, who could then switch the store off and say that it had slept. So the store takes the side of caution, and the move has to bring the second person along.

## Components, builds and tour

- **Categories:** clock, watchman, notebook, gap, lorry, hand on the clock, 14 squares, strongroom.
- **Builds:** A move of ten days. A move of twelve days. A clock that somebody sets forward. A store without the strict lock.
- **Signature step:** `it-cannot-know-it-slept`
- **Question:** A Data Domain with the strict lock is switched on after two weeks in a lorry and a store room, and its file system stays shut. What is the likeliest reason? A: the disks were damaged on the way. B: it takes the gap for a change of the clock. C: the licence has run out. Answer: B.

## Tests that only this twin has

- The three figures add to 30 on every step.
- The days that are booked never go down without a person.
- A gap of less than 15 minutes is never booked.
- No backup is lost on any step, and none becomes deletable before its date.

## Open questions

- Does the count start again after a year, or never? The built twin for the lock says "within a year", and the article that was read says nothing of it.
- Dell writes of 14 days "consecutively" in one place and of a sum in another. The trace takes the sum.
- Is the security officer needed each time? The paper says so, and the article's steps don't mention it.
- Can one tell the store beforehand that it is about to be moved? No such command was found, and a move of more than two weeks would need it.
