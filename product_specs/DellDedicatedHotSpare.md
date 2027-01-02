# PERC dedicated hot spare: waits for one array only, and stays seated when the neighbor has none left

- **Twin:** `DellDedicatedHotSpare` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `PhysicsME5` counts the hours of a rebuild with a spare in place. The spec for `DellPERCReplaceMember` copies a disk before it dies. `DellLogisticsOnlineInventory` has spare parts in a cupboard that somebody must fetch. Here the spares are in the server, they are running, and the only question is for whom.

## The idea

In a server are three groups of disks. Each can bear the loss of one disk. To be on the safe side there are three more, already plugged in, that do nothing but wait. When one dies, a waiting one steps in by itself, at night, without anybody. Now one can say two things to those who wait. Either: you belong to this group here. Or: go wherever you are needed. The first sounds more orderly. Each group has its own, and nobody can take it away. But misfortune doesn't spread itself out evenly. Disks of one group are often of the same age and work equally hard. So it may hit the same group twice. The first time its own spare steps in. The second time the chair is empty, and beside it sit two healthy disks that would fit. They don't get up. They were told for whom they are waiting. If a third one dies now, the group is lost, and in front of it two spares are still sitting.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A global spare stands in for any failed disk on the same controller. A dedicated one belongs to one array | read in Dell's forum, summarised ([conversation](https://www.dell.com/community/PowerEdge-HDD-SCSI-RAID/Global-vs-Dedicated-hotspare/td-p/2933670)) |
| A dedicated spare is "a backup physical disk for the redundant virtual disk to which it is assigned". It takes over without interrupting the system | quoted from Dell's guide for the S130, summarised ([guide](https://www.dell.com/support/manuals/en-us/poweredge-rc-s130/sw130_ug_pub/assigning-the-dedicated-hot-spare-disks?guid=guid-a6b527e9-deee-4f6b-9f07-10f77d16974d&lang=en-us)) |
| A spare must be of the same kind of disk and at least as large as the one it replaces | read from Dell, summarised ([article 000178190](https://www.dell.com/support/kbdoc/en-us/000178190/dell-poweredge-how-to-assign-a-hard-drive-in-global-hot-spare)) |
| An array of three disks with one disk's worth of protection survives one failure and not a second before the rebuild is done | arithmetic |
| Three arrays of three, three spares, and two failures in the same array within a few days | illustrative |
| A dedicated spare can be made a global one while the server is running | inferred. Both can be assigned and taken away in the same menus |

**Added up:** 9 disks at work and 3 waiting are 12. After the second failure in the same array 8 are at work, 2 are waiting and 2 are dead. That is 12, and one array has no protection although 2 are waiting.

## The picture

No address of a picture was seen. Use a drawing of a waiting bench with names on the seats. Do not copy anything.

## The map

Three tables stand in a room, and at each sit three people who together are carrying a heavy plate. If one lets go, the other two can just hold it. Along the wall stands a bench. **On it sit three people in work clothes, and over each hangs a sign: for table one, for table two, for table three.** In the second picture somebody at table one has gone, and the person from the first seat has already sat down there. **In the third picture another chair at table one is empty. Two people are holding the plate, and it is tilting.** **On the bench the first seat is free. On the two others they are sitting upright and ready, and are looking straight ahead at their own tables.** At those tables nobody is missing. **Above the bench is a second bench, drawn in outline, and there is only one sign over it: for all.** On the floor beside it stands a pair of shoes that is too small. Through the door comes somebody with a pencil and looks at the signs. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `not-my-table`. **Ledger:** the server's 12 disks: at work, waiting, dead. The total is 12 on every step.

| Step | What happens | At work / waiting / dead | Can the first array bear a loss? |
|---|---|---|---|
| 1 | Three arrays, and each has its own spare | 9 / 3 / 0 | yes |
| 2 | A disk in the first array dies. Its spare steps in and is filled | 9 / 2 / 1 | yes |
| 3 | A few days later another one dies there | 8 / 2 / 2 | no |
| 4 | In the morning somebody makes one of the other spares global, and it starts | 9 / 1 / 2 | yes, after the rebuild |
| 5 | Two new disks come in and wait, this time for all | 9 / 3 / 0 | yes |

Step 3 makes the claim: two healthy disks are in the server, and the array next to them has no protection. Nothing is missing but the permission. Until somebody comes, it stays so, and the point of a spare was just that nobody has to come. Is the sign "for all" then always better? Not quite. A spare for all goes to the first who calls. That may be the array with the old test data, and the next night the one with the invoices needs it. So dedicated makes sense where one array matters far more than the others. And with either sign a disk that is too small, or of another kind, stays seated, and nobody says so until the night in question.

## Components, builds and tour

- **Categories:** table, plate, people who hold it, bench, sign, work clothes, pencil, shoes that are too small.
- **Builds:** Each array with its own. Three for all. One for all. One important array with two of its own. A spare that is too small.
- **Signature step:** `seated-and-ready-for-someone-else`
- **Question:** A server has three arrays and a dedicated spare disk for each. In the first array two disks fail, one after the other. What happens after the second failure? A: another array's spare steps in. B: nothing, until somebody does something. C: the server turns off. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- A dedicated spare never works in an array that isn't its own.
- With three global spares step 3 reads 9 / 1 / 2, and nobody has to get up.
- A spare that is too small never starts, whatever its sign says.

## Open questions

- Do today's PERC 12 and 13 cards still have both kinds? The facts here come from older guides and a forum. To be read before building.
- On the larger cards a dedicated spare may be shared by several arrays, from memory. Then the signs on the bench can carry two names, and the page should have that as a build.
- Does the server warn that an array has no protection while other spares lie idle? It should report the missing disk. Whether it mentions the spares wasn't read.
- Can a spare's sign really be changed while the array is without protection? It was inferred.
