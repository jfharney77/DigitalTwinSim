# PowerStore first replication: begins with its oldest snapshot, and begins again each time that one runs out on the way

- **Twin:** `DellPowerStoreFirstSync` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellReplicationSeeding` drives the first copy over by truck. `DellSRDFAsynchronous` throws away half a set when the first site is lost. `DellPowerScaleSnapshotIQ` has snapshots that hold on to what was deleted. Here a snapshot lets go too early, and what it takes along is the work of hours.

## The idea

Somebody who copies a large thing wants it to hold still. So the storage doesn't copy the volume itself but a picture of it, a snapshot. There are already several, since a careful person has one taken every four hours and keeps each for a few days. The copying begins at the beginning, with the oldest. That is sensible, for the other side is to have them all in the right order. But the oldest is also the one that runs out first. After four hours its time is up, and the storage clears it away, as it was told to. Now the thing that was being copied no longer exists. So the copy is dropped, and the next one begins, again from the front, again with the oldest. That has four hours left. The line is full day and night, the display says "in progress", and nothing ever arrives. Two rules, each of them good, chase each other in a circle. What helps is to tell just one snapshot that it may live a little longer.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The first copy may take very long if there are already snapshots of the volume. They are copied too, the oldest first | read from Dell, summarised ([article 000225371](https://www.dell.com/support/kbdoc/en-us/000225371/powerstore-initial-replication-sync-may-take-a-long-time-due-to-expiration-of-existing-snapshots)) |
| If the oldest runs out on the way, the copy is broken off and starts with the next. "The sync keeps failing until there is a snapshot that does not expire during the sync" | read and quoted from the same article |
| On the screen it looks as if it were going on | read in the same article |
| It can also happen later, for instance after a long pause | read in the same article |
| The ways out: keep the snapshots longer, at least the oldest, or delete those that are there | read in the same article |
| From PowerStoreOS 4.1 on it has been solved | read in the same article |
| That the work already done is thrown away in full | inferred from "starts again". The article doesn't give the amount |
| 10 TB, 1 TB an hour, and a snapshot every 4 hours | illustrative |

**Added up:** 10 TB at 1 TB an hour are 10 hours. Every 4 hours the oldest snapshot runs out, so each try ends at 4 TB. Two tries are 8 hours and 8 TB for nothing. The third has a snapshot that stays, and is ready 10 hours later, at hour 18.

## The picture

No address of a picture was seen. Use a drawing of somebody copying a page while the page is being cleared away. Do not copy anything.

## The map

A copying room with a long table. **On the left lies a pile of old sheets, the oldest at the front, and on each is a small hourglass.** In the middle sits a copyist with a pen and writes from the first sheet on to a large roll. **The copyist has got a little less than half done, and the hourglass on the sheet has just run out.** **Behind the table stands a tidy person with a basket, who takes the sheet away without a word, for that is their task.** Under the table lie two pieces of roll, each written on to the same place and torn off. At the door stands a messenger who is waiting for the finished roll. Over the door a lamp is lit, and it says "work in progress". **On one sheet somebody has turned the hourglass on its side.** On the wall hangs a clock without hands. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `always-from-the-front`. **Ledger:** the 10 TB of the volume: over there, still here. The total is 10 on every step.

| Step | What happens | Over there / still here | Hours so far / sent for nothing |
|---|---|---|---|
| 1 | The copying begins with the oldest snapshot | 0 / 10 | 0 / 0 TB |
| 2 | Almost four hours later | 4 / 6 | 4 / 0 TB |
| 3 | The snapshot runs out. The next one's turn, from the front | 0 / 10 | 4 / 4 TB |
| 4 | That one runs out as well | 0 / 10 | 8 / 8 TB |
| 5 | The next is told to stay for two days, and it gets through | 10 / 0 | 18 / 8 TB |

Step 4 makes the claim: eight hours, eight terabytes over the line, and the other side is as empty as at the beginning. Nobody has made a mistake. The copyist works fast, the tidy one is punctual. What is missing is a word between them, and in later versions they have been given one. Step 5 is a tiny change, and it has to be made before the next hourglass runs out. The snapshot that stays takes up room for two more days. What one should take away from it for other storage too: a first copy needs something that holds still for longer than the copying takes. It is worth working that out before one starts.

## Components, builds and tour

- **Categories:** pile of sheets, hourglass, copyist, roll, tidy person, basket, messenger, lamp.
- **Builds:** No snapshots at the start. One every four hours. A line three times as fast. The oldest kept longer. Version 4.1.
- **Signature step:** `eight-hours-and-as-empty-as-before`
- **Question:** A first copy has been running for days and never gets done. The volume has many short-lived snapshots. What might help? A: more snapshots. B: to let the oldest one live longer than the copying takes. C: a second screen. Answer: B.

## Tests that only this twin has

- The two figures add to 10 on every step.
- If the copying takes less time than the oldest snapshot has left, it succeeds at the first try.
- Without old snapshots the first copy is done after ten hours.
- The display says "in progress" on each of the steps 1 to 4.

## Open questions

- Is really everything thrown away when a snapshot runs out, or does the next try find a part already there? That decides how sad step 3 is. Dell's article says only that the copying starts again.
- Would it end by itself once all the old snapshots are through? By the article yes, with the one that the copying made for itself. In the trace somebody steps in earlier.
- It is solved from 4.1 on. The twin is then about older versions, and the page must say so at the top.
- How was it solved? Probably a snapshot that is being copied may no longer be cleared away. That wasn't read.
