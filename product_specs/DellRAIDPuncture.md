# PERC RAID puncture: goes on with two holes in the data so that the rest is safe again, and no new disk ever closes them

- **Twin:** `DellRAIDPuncture` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellPERCPatrolRead` looks for bad spots in time. The spec for `DellPERCReplaceMember` copies a sick disk before it dies. `PhysicsStorage` times a rebuild. This one is about a rebuild that met a bad spot, and about everything that comes after it.

## The idea

A disk dies, and a new one is put in. The controller works out what was on the old one from all the others. For that it has to be able to read every one of them, and in two places it can't. There another disk has a bad spot. What was there is lost, and there is nothing to be done about it. The controller has two choices now. It can stop, and then the whole array stays without protection for the sake of two small places. Or it can mark the two places as lost and finish the rest. It does the second, and Dell calls that a puncture. It is the better choice. But it leaves something strange. All disks are healthy now, and the array reports that it is in order. The holes, though, aren't in a disk. They are in the array. One can change every single disk, one after the other, and each new one gets its share of the hole copied on to it. Only wiping everything and starting again gets rid of them.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A puncture lets the controller restore the redundancy of the array although data were lost by a double fault. It is also called a rebuild with errors | read from Dell, summarised ([article 000139251](https://www.dell.com/support/kbdoc/en-hk/000139251/poweredge-como-corrigir-falhas-duplas-e-perfura%C3%A7%C3%B5es-em-arrays-raid?lang=en)) |
| A double fault is when data in the same stripe can't be read on more than one disk. Everything in that stripe is lost | read in the same article |
| It can hit empty room, unimportant data or data in use | read in the same article |
| In the course of time punctures can make disks report that they will soon fail, though nothing is wrong with them | read in the same article |
| The remedy deletes the array, creates it anew with a full and not a fast initialisation, and restores from a backup. All data on it are lost in doing so | read in the same article |
| To prevent it, Dell advises a regular consistency check, new firmware and reading the logs | read in the same article |
| That the array reports itself in order after the puncture | inferred: Dell's check needs an array in that state, and the redundancy is restored |
| That a new disk gets the hole copied on to it | inferred from the holes belonging to the stripe |
| An array of five disks and 1,000 stripes, with two bad spots | illustrative |

**Added up:** Of 1,000 stripes 998 can be worked out from the remaining four disks and 2 can't. After the rebuild 998 are protected, and 2 are lost.

## The picture

No address of a picture was seen. Use a drawing of a knitted scarf with two dropped stitches. Do not copy anything.

## The map

Five balls of wool hang side by side, and from all five one broad scarf is knitted. **Each row of the scarf uses a thread from every ball.** When a ball is empty, a new one is hung up, and its thread is worked in again row by row from the pattern of the others. **In two rows a second thread is missing as well. There the needles make a knot with a small flag on it and go on.** Below the knot the scarf is as firm as before. **Over it hangs a green lamp.** Then one ball after the other is changed, until all five are new. **The two flags are still there.** At the side is a pair of scissors with which the whole scarf can be cut off, and beside it a chest with an older scarf. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `knit-past-the-hole`. **Ledger:** 1,000 stripes of the array: whole and protected, readable but unprotected, lost. The total is 1,000 on every step.

| Step | What happens | Protected / unprotected / lost | Disks that are still the first ones |
|---|---|---|---|
| 1 | All is well, as far as anybody knows | 1,000 / 0 / 0 | 5 |
| 2 | A disk dies, and two stripes have a bad spot on another | 0 / 998 / 2 | 4 |
| 3 | A new disk is in, and the rebuild has gone past the two places | 998 / 0 / 2 | 4 |
| 4 | Within a year the other four are changed too, one after the other | 998 / 0 / 2 | 0 |
| 5 | The array is deleted, initialised in full and restored from the backup | 1,000 / 0 / 0 | 0 |

Step 4 makes the claim: not one of the old disks is left, and both holes are. Step 3 shows why it is still right. The alternative was to leave 998 stripes unprotected because of two. Step 5 is the cost: a day without the server, and a backup that has to be older than the holes. In step 1 the bad spots were already there. The controller only hadn't looked.

## Components, builds and tour

- **Categories:** ball of wool, thread, row, needle, knot, flag, lamp, scissors.
- **Builds:** The holes lie in empty room. They lie in a database. An array that is checked every month, where step 2 finds nothing.
- **Signature step:** `five-new-balls-two-old-knots`
- **Question:** After a rebuild with a puncture you replace all the disks. What happens to the holes? A: they go with the old disks. B: they stay. C: they get larger each time. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- Changing a disk never makes "lost" smaller.
- Without a second bad spot in the same stripe there is no hole.
- Only deleting the array sets "lost" to 0.

## Open questions

- What does a program see when it reads such a place? Probably an error. How often it then happens that nobody notices for months isn't known.
- If the lost place is written with new data, is the hole closed there? It would soften the claim for places that are written anew all the time. No page read says so, and it must be asked before building.
- Does PERC 12 or 13 handle this in another way? The article names no generation.
