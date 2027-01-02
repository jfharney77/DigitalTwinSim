# Avamar checkpoint: keeps the old state while the cleaning is done, so a big cleaning makes the store fuller first

- **Twin:** `DellAvamarCheckpoint` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** The spec for `DellPowerStoreWriteProtect` has storage that is full and needs room to make room. `DellPowerScaleSnapshotIQ` gives nothing back until the last picture has run out. `DellAvamar` asks about each piece. This one is about a store that isn't full yet, and about somebody who wants to do it good and deletes too much at once.

## The idea

A backup store has two figures for how full it is. The first counts the backups, and everyone looks at that one. The second counts what really lies on the disks, and that is more. For each day the store sets a mark, a checkpoint, to which it can return if something breaks. As long as nothing changes the mark costs nothing. But as soon as a container is altered, its old form must be kept for the mark. So each change takes up room, and it doesn't matter whether something was added or taken away. Now somebody sees the first figure rising and tidies up. Two years of old backups are released in one go. At night the cleaning starts, opens nearly all the containers, takes out what is no longer needed and closes them again. Of each of them there are now two, the new one and the old one for the mark. In the morning there is less in the store and more on the disks. If the second figure goes over eighty-nine percent, the cleaning itself no longer runs.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A checkpoint is a picture of the live data that takes no room at first. When something changes, it keeps the old form, and the need for room grows | read from Dell, summarised ([article 000169014](https://www.dell.com/support/kbdoc/en-gb/000169014/avamar-os-capacity-resolution-path?lwp=rt)) |
| "When a large amount of data is added or removed, the checkpoint becomes larger and consumes extra space in the OS." | quoted from Dell, summarised ([article 000040861](https://www.dell.com/support/kbdoc/en-us/000040861/avamar-maintenance-tasks-fail-with-msg-err-diskfull-due-to-data-partition-os-capacity-85)) |
| Above 89% the cleaning fails. Above 96% no further checkpoint can be set | read in the same article |
| Above 90% backups can fail too, if they need a new container | read in article 000169014 |
| There should be two or three checkpoints, one of them checked within a day. Without a check the old ones don't go | read in article 000169014 |
| The store takes no more backups when the data reach 65% of a disk | read from Dell, summarised ([article 000079977](https://www.dell.com/support/kbdoc/en-us/000079977/avamar-capacity-management-concepts-and-training)) |
| A disk of 100 parts, a cleaning that takes out 20 and moves 10 more | illustrative |

**Added up:** 64 parts of data and 11 for the marks are 75. The cleaning takes out 20, and 6 come in that day: 50. Of the containers it opened, 30 parts stay in their old form: 11 and 30 are 41. 50 and 41 are 91, though there is less in the store.

## The picture

No address of a picture was seen. Use a drawing of somebody who tidies a cellar and must first photograph each box life-size. Do not copy anything.

## The map

A cellar with a long wall of shelves, and at the front a mark at 89. On the shelves stand boxes, each half full of useful and of old things. **Somebody in an apron takes things out of a box and closes it again. Beside it stands the same box once more, made of glass, with everything in it as it was yesterday.** **The further the person gets, the more glass boxes there are, and they are as large as the real ones.** Outside stand full bags of rubbish, and the person wipes their forehead with satisfaction. **On the wall hang two dials. The large one says "backups" and has gone down. The small one behind the door says "shelves", and it has gone past the red mark.** The person's broom lies there, locked to the wall by a chain. On a chair sits an inspector with a lamp who is looking through the glass boxes. **Beside them is a stamp, and as soon as it comes down the oldest glass boxes dissolve into air.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fuller-from-tidying`. **Ledger:** a disk of 100 parts: data, kept for the marks, free. The total is 100 on every step.

| Step | What happens | Data / marks / free | Does the cleaning run? |
|---|---|---|---|
| 1 | An ordinary day | 64 / 11 / 25 | yes |
| 2 | Two years of old backups are released. On the disk nothing happens yet | 64 / 11 / 25 | yes |
| 3 | The night's cleaning takes out 20, and 6 new ones come in | 50 / 41 / 9 | yes, and for the last time |
| 4 | The next night. 91% are taken, and it refuses | 50 / 41 / 9 | no |
| 5 | The new mark has been checked, and the oldest one goes | 50 / 12 / 38 | yes |

Step 3 makes the claim: there are 14 parts fewer in the store and 16 parts fewer are free. Both are true, and the person who tidied up sees only the first. In step 4 it is tempting to release still more, as the store seems so full. That would be just the wrong thing. What helps is to wait until the check is done. If it isn't done, because it fails or somebody has turned it off, the glass boxes stay, and then the matter gets serious. Step 5 is the reward, and it is a good one: 38 free in place of 25. The same could have been had without the fright, with a month of old backups each night. And the marks aren't rubbish. On the day a disk breaks they are the only thing one can go back to.

## Components, builds and tour

- **Categories:** shelves, box, glass box, apron, broom, two dials, inspector, stamp.
- **Builds:** Everything released at once. A month each night. The check doesn't get done. Six marks kept in place of two.
- **Signature step:** `less-inside-and-more-taken`
- **Question:** From a backup store that is fairly full a great deal is deleted in one night. In the morning its disks are fuller than before. Why? A: the deleting failed. B: the old state is still being kept for the last checkpoint. C: dust has got in. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The cleaning never runs while less than 11 parts are free.
- A day without any change lets the marks take up nothing.
- With a month each night the store never goes above 89.

## Open questions

- How much is really kept in such a night? That depends on how many containers are touched. The 30 parts here are made up, and Dell's articles have no example with figures.
- Does this still concern many people? Stores that send their data to a Data Domain keep little on the Avamar itself. Then only the smaller, older kind is affected, and the page must say so.
- Does the cleaning stop by itself before it goes above 89, if it is running already? It is told here that it doesn't.
- Dell's articles say that one shouldn't delete checkpoints on one's own. The page should say that as well, and give no command.
