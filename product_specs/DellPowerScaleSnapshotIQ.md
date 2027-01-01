# PowerScale SnapshotIQ: keeps for a week whatever you delete, so clearing out a full cluster frees nothing today

- **Twin:** [`DellPowerScaleSnapshotIQ/`](../DellPowerScaleSnapshotIQ/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellMainframeZDP`](DellMainframeZDP.md) is about how close together pictures of a disk should be. [`DellPowerScaleSmartQuotas`](DellPowerScaleSmartQuotas.md) counts what each person takes up. This one is about the difference between deleted and gone.

## The idea

A snapshot is a promise: whatever is in this folder now, you can have back for a week. It costs almost nothing on the day it is made, because nothing is copied. It only holds on to what is there. That shows on the day someone deletes. The file vanishes from the folder, and the space stays taken, because the snapshot still has its hand on it. For the person who slipped, this is a rescue. For the person who cleared out 40 terabytes because the cluster is nearly full, it is a riddle. They have done the right thing, and the display has not moved. The reflex then is to delete a few snapshots, best of all the new ones. That doesn't help either, since the old ones hold the same files. The promise has to run out, or one has to break it from the oldest end.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Newer snapshots mostly point to older data. Deleting the oldest is the surest way to win space | read from Dell, summarised ([paper H15048](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf)) |
| On deletion the blocks go over to the snapshot and are not copied | read in the same paper, which names two ways of writing. This is the one for larger changes |
| A deleted snapshot is first only marked. A job clears it away, and this runs only if no disk and no node is missing | read in the same paper |
| By a hidden folder named `.snapshot` each person can fetch their files back | read in the same paper. That every user may do so depends on the settings |
| Snapshots need no space set aside, and what they take up is not limited | read in the same paper |
| Up to 20,000 in a cluster, and 1,024 for each folder are recommended at most | read in the same paper |
| For a daily snapshot Dell suggests keeping it a week, so seven at a time | read in the same paper |
| Whether bringing back a file out of a snapshot takes up space a second time | assumed here, as with any copy. OneFS may be able to share the blocks |
| 200 TB, of which 180 are in use, and 40 are deleted | illustrative |

**Added up:** 180 TB in use and 20 free are 200. After 40 TB have been deleted, 140 are in use, 40 are held and still 20 are free. After a week it would be 60. If 10 TB of it are fetched back, only 10 are free for that week, and 50 after it.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerScale` twin for the nodes, if it is suitable, and a drawing of the shelf. Do not copy anything.

## The map

In the middle is a shelf with 200 compartments. In front of it hangs a list, and on it stand the files that people see. **A line crossed out on the list, and the file behind it is still in its compartment.** Above the shelf hang seven transparent sheets, one for each day. **From each sheet seven thin threads lead to the same crossed-out file.** If one cuts the thread of the topmost sheet, the file stays where it is. **Only when the last sheet has gone does the compartment become empty.** At the side stands a cleaner with a broom, who only comes in when all the shelves are standing upright. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `hold`. **Ledger:** 200 TB: in the folders, only in snapshots, free. The total is 200 on every step.

| Step | What happens | Folders / only in snapshots / free | Day |
|---|---|---|---|
| 1 | The cluster is nearly full. There are seven daily snapshots | 180 / 0 / 20 | Monday |
| 2 | Someone clears out 40 TB of old projects | 140 / 40 / 20 | Monday |
| 3 | A colleague misses one of them and fetches back 10 TB | 150 / 40 / 10 | Tuesday |
| 4 | The three newest snapshots are deleted by hand | 150 / 40 / 10 | Tuesday |
| 5 | A week later the last snapshot with the old files has run out, and the cleaner has been round | 150 / 0 / 50 | next Tuesday |

Step 2 makes the claim. 40 TB have been deleted, and the last figure is the same as before. Step 3 is the reason why one wants it so. It is at the same time the cost, for the rescue makes the full cluster fuller. Step 4 is the mistake that almost everybody makes once.

## Components, builds and tour

- **Categories:** schedule, lifetime, hidden folder, deletion job, order of deletion, limit for each folder, reserve, copy to another cluster.
- **Builds:** A drawing office with much deletion and a week's snapshots. A film archive in which hardly anything is ever deleted, and snapshots cost nothing. A cluster with a dead disk, where the cleaner doesn't come.
- **Signature step:** `deleted-is-not-gone`
- **Question:** The cluster is full, and 40 TB have been deleted. Which snapshot has to go for the space to become free? A: the newest. B: any one. C: all that still hold the files, beginning with the oldest. Answer: C.

## Tests that only this twin has

- The three figures add to 200 on every step.
- Deleting files never raises the free figure while a snapshot holds them.
- Deleting the newest snapshot frees nothing that an older one also holds.
- With a disk missing, no space becomes free, even when the time has run out.

## Open questions

- Does fetching a file back really take up space again? If OneFS can make a copy that shares its blocks, step 3 is milder and the second row has to change.
- What does the display of the cluster show in step 2? If it names the space held by snapshots plainly, the riddle is smaller than told here.
- With copying to another cluster, that program keeps snapshots of its own. Do they also hold on to what was deleted?
