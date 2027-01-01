# Data Domain Instant Access: starts lost machines straight out of the backup, and then they are living in the vault

- **Twin:** [`DellDataDomainInstantAccess/`](../DellDataDomainInstantAccess/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR5715` works out how long it takes to copy a backup back. The spec [`DellPowerProtectDataManager`](DellPowerProtectDataManager.md) is about the moment a backup is made. Here nothing is copied back at first, and the question is what one has then.

## The idea

The storage is dead, and eighty virtual machines with it. The backup is there, whole and tested, in the next rack. Now it has to be copied back, and that takes until tomorrow. Instant Access leaves out the copying. The hosts are shown the backup as if it were a disk, and the machines start from it. People work again while on the old side the screwdrivers are still out. It is a wonderful trick, and it has a second half that is easily forgotten. The machines now run on a box that was built to keep things and not to serve them. It holds a limited number. The backup is standing in for the thing it was meant to secure. And the guest room is booked for seven days. Whoever doesn't move in time stands in the street again.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A machine is started from the backup, and nothing is copied to the production storage for it | read from Dell, summarised ([paper on virtual machines](https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-virtual-machine-backup-and-recovery-1)), in a copy from 2026-12-28 |
| It is "initially available for 7 days". The time can be extended, and the machine can be deleted | read in the same paper |
| It can be moved to production storage while it runs, by hand and with VMware's means | read in the same paper, which speaks of vMotion only |
| Up to 64 machines at the same time | read from Dell, summarised ([data sheet H17926](https://www.delltechnologies.com/asset/en-sg/products/data-protection/technical-support/h17926-dellemc-powerprotect-dd-ds.pdf)) |
| Up to 100,000 requests a second, measured by Dell on the largest model of its time, the DD9900 | read in the same sheet |
| The box has some SSDs of its own to help with it | read in the same sheet |
| Leftovers of earlier starts count towards the limit | read from Dell, summarised, for the related Avamar ([support article](https://www.dell.com/support/kbdoc/en-mz/000063034/vm-instant-access-restore-failed-with-error-reached-the-maximum-number-of-instant-access-sessions-allowed-on-data-domain-system?lang=de)) |
| When the time runs out the machine is gone, with everything written since | inferred. The paper names the period and not its end |
| 80 machines, new storage on the second day | illustrative |

**Added up:** 100,000 requests a second for 64 machines are about 1,560 for each. That is good for most of them and not for a large database. Of 80 machines 16 have to wait on the first day. As soon as 16 have moved out, all of them run.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerProtect` twin for the box, if it is suitable, and a drawing of the guest room. Do not copy anything.

## The map

On the left stands a house with a cracked wall, and beside it scaffolding. On the right is a vault with thick walls and a heavy door. **The door is open, and inside, between the shelves, 64 small machines are at work.** Sixteen stand outside and wait. **On the inside of the door hangs a calendar with seven leaves.** From the vault a path leads to the new house, and on it single machines move, still running. **On the shelves beside them lies the only copy of all that they are.** At the end five small lights are still burning in the vault. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `guest`. **Ledger:** 80 virtual machines: running on production storage, running out of the backup, not running. The total is 80 on every step.

| Step | What happens | Production / backup / not running | Day |
|---|---|---|---|
| 1 | The storage fails | 0 / 0 / 80 | 1 |
| 2 | 64 are started straight from the backup, the most important first | 0 / 64 / 16 | 1 |
| 3 | New storage is ready. 20 have moved to it while running, and the last 16 start in their places | 20 / 60 / 0 | 2 |
| 4 | Nearly all have moved. Five test machines are left, and nobody feels responsible | 75 / 5 / 0 | 4 |
| 5 | The seven days are over | 75 / 0 / 5 | 8 |

Step 2 makes the claim: on the day of the failure 64 machines are running, and not one byte has been copied back. Step 5 is the cost for whoever takes this for the end of the story. The five had been running the whole week, and nobody saw a difference.

## Components, builds and tour

- **Categories:** backup, hosts, start, limit, SSDs, time limit, extension, moving out, cleaning up.
- **Builds:** One deleted machine that is only needed for an hour. A whole array that has failed. A test in which copies of the real machines run for a day and are then thrown away.
- **Signature step:** `running-from-the-vault`
- **Question:** 64 machines have been running from the backup since Monday. What still has to be done? A: nothing, they are restored. B: they have to be moved to real storage before the time runs out. C: they have to be started again. Answer: B.

## Tests that only this twin has

- The three figures add to 80 on every step.
- The second figure is never above 64.
- A machine that moves out runs before, during and after.
- After day 7 the second figure is zero, unless somebody has extended the time.

## Open questions

- What really happens when the time runs out: is the machine deleted, switched off or only reported? The fifth step rests on it.
- Where are the changes kept that a machine writes while it lives in the vault, and do they go along when it moves? The backup itself must not be changed by them.
- What are the limits on the newer DD9410 and DD9910? The sheet read is older than they are.
