# PERC foreign disks: two fell out of the array, both call themselves foreign, and only the one that left last still knows today's data

- **Twin:** `DellPERCForeignDisk` · **Family:** storage · **Status:** proposed
- **Nearest twin:** In `DellPowerVaultMD2424` a whole shelf becomes foreign because it moves to another server, and all its disks are of the same age. The spec for `DellRAIDPuncture` is about holes that stay. The spec for `DellPERCReplaceMember` copies a disk in time. This one is about two disks of different age with the same label.

## The idea

Four disks carry an array that can bear the loss of one. Three weeks ago one fell out, for a moment, perhaps because of a loose contact. The array went on, and an amber light came on that nobody saw. Today a second one falls out, and now everything stops. Somebody pulls both and pushes them in again, and both spin up and are healthy. The controller looks at them and calls both foreign, because what stands on them doesn't fit what it has in its book. It offers to take them back. That sounds like the same thing twice, and it isn't. The one from today knows everything up to this morning. The other stopped three weeks ago and doesn't know that it did. Where nothing has been written since, it is right, and where something has, it is wrong, and it reports both with the same certainty. If it is taken back first, the array runs again, and in the midst of good files there is old rubbish. So the question isn't which disk is healthy. It is which one left last, and the answer stands in the log and not on the disk.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A disk is foreign when what stands on it is unknown to the controller or doesn't fit its present settings | read from Dell, summarised ([article 000139205](https://www.dell.com/support/kbdoc/en-us/000139205)) |
| One should look in the log which disk became foreign last, leave that one in and pull the earlier ones, "because it has the latest data on it" | quoted in part from the same article |
| Then the last one is imported. The array runs without protection, and the others are put back afterwards | read in the same article |
| If a disk can't be imported, its foreign mark is cleared and it is made a spare, and the array is rebuilt on to it | read in the same article |
| If several arrays lie on the same disks, all of them count for the decision | read in the same article |
| In the forum experienced people write: import when an array is down, clear when it is running, and nothing brings a cleared one back. To import a wrong disk can ruin the data | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hddscsiraid/raid-5-array-on-perc6i-offline/647f5378f4ccf8a8deccccb5)) |
| First of all comes a backup, and without one people who rescue data for a living | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hddscsiraid/foreign-configuration/647f5692f4ccf8a8de07668d)) |
| That an older disk which is taken back gives old data for whatever was written since | inferred. Newer controllers may refuse such a disk by themselves |
| 100 parts of data, 6 of them changed in three weeks | illustrative |

**Added up:** the array has 100 parts. In three weeks 6 were written anew. With the disk from today 100 are right. With the disk from three weeks ago 94 are right, and for 6 the sums no longer fit.

## The picture

No address of a picture was seen. Use a drawing of four witnesses on a bench. Do not copy anything.

## The map

A bench with four places, and on it four witnesses who can tell a story only together. **Three are enough, and with two nobody understands a word.** Two of them have got up and come back, and each wears the same visitor's badge. **On one of them the calendar that sticks out of the coat pocket shows today, and on the other a day three weeks ago.** Neither looks at the other's pocket. In front of the bench stands a clerk with a list. **Behind the clerk, out of sight, hangs a logbook at the door, and in it are two times at which somebody went out.** On the floor lies a sheet with 100 small squares, and six of them have been written over in fresh ink. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `who-left-last`. **Ledger:** the 100 parts of data in the array: right, wrong, out of reach. The total is 100 on every step.

| Step | What happens | Right / wrong / out of reach | The array |
|---|---|---|---|
| 1 | The first disk falls out, and nobody sees the light | 100 / 0 / 0 | without protection |
| 2 | Three weeks later the second falls out | 0 / 0 / 100 | down |
| 3 | The first one is taken back, because it was the first to turn up | 94 / 6 / 0 | runs, and looks well |
| 4 | Begun again: the log is read, and the last one is taken back | 100 / 0 / 0 | without protection |
| 5 | The first one is cleared and filled anew from the other three | 100 / 0 / 0 | protected again |

Step 3 makes the claim: the array runs, the lights are green, and six parts are wrong without anybody being told. Step 2 is the better state of the two, because there everything is still to be had. Step 4 isn't a way back from step 3. It is the same evening with the other choice. Once the array has run in the state of step 3 and written, the right disk fits no longer. The cost of doing it right is half an hour with a log, while two hundred people ask when it will work again.

## Components, builds and tour

- **Categories:** four witnesses, visitor's badge, calendar, clerk, logbook, six squares, amber light.
- **Builds:** The last disk first. The first disk first. Both at once. An array that can bear the loss of two.
- **Signature step:** `green-lights-and-six-wrong`
- **Question:** Two disks of a RAID 5 are shown as foreign, and the array is down. Which one is taken back first? A: the one in the lowest slot. B: the one that fell out first. C: the one that fell out last. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The last disk to leave never gives a wrong part.
- The number of wrong parts is the number that were written while the disk was away, and no other.
- A disk that was cleared is never read before it has been filled anew.

## Open questions

- Does a PERC of today refuse the older disk or warn of it? The cards keep a count of changes, from memory, and if they use it here, step 3 can't happen so easily. This decides whether the twin is worth building.
- What does the controller do when both are imported in one go? The menu offers it, and nothing was read on which disk then counts.
- `DellPERC13` says that newer cards take foreign disks back by themselves. Does that hold for two of different age?
- The page must say at the start that a backup comes before every step, and that a real case belongs with Dell's support.
