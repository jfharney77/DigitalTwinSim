# PowerVault ML3: takes a minute or two to find the first byte and then reads faster than a disk

- **Twin:** `DellPowerVaultML3` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerProtect` keeps an unreachable copy. This twin is about what it takes to read one back.

## The idea

A tape library is a robot, a wall of cartridges and a few drives. A cartridge on its shelf uses no power and no attacker can reach it over a network. To read it, the robot fetches it, the drive threads it and winds to the right place. That wait is the same for a small file and a large one. After it, tape streams quickly. The twin counts the seconds.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 3U base with 40 slots | from memory |
| Grows with stacked modules to well over 200 slots | to check with Dell before building |
| LTO-9: 18 TB and 400 MB/s a drive before compression | from memory |
| Load and find times, around a minute together | to check with Dell before building |

## The picture

User's guide: front view, rear view, and the inside with the robot and magazines. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **left magazine**, **right magazine**, **robot**, **tape drives**, mail slot, control panel, supplies. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `restore`. **Ledger:** Seconds: robot, load, wind, read. The sum is the wait for the whole file.

| Step | What happens | Ledger |
|---|---|---|
| 1 | A cartridge on its shelf | 0 W, no connection |
| 2 | The robot fetches it | robot |
| 3 | Threaded and wound | robot + load + wind |
| 4 | A 10 MB file | almost all waiting |
| 5 | A 10 TB backup | almost all reading |

## Components, builds and tour

- **Categories:** tape drives, cartridges, magazines, expansion modules, host links, software, off-site handling.
- **Builds:** A film archive that restores whole projects. A helpdesk that restores single files, which needs disk in front of the tape.
- **Signature step:** `the-wait-before-the-stream`
- **Question:** A 10 MB file and a 10 TB backup are each restored. For which is the robot most of the time? A: the file. B: the backup. C: both alike. Answer: A.

## Tests that only this twin has

- The four rows add to the total for any size.
- The wait does not depend on size.
- The read row equals size over speed.
- A shelf cartridge is lit in no step that reads.

## Open questions

- Dell's published load, position and robot times for this library.
- The largest size with every module, and the LTO generations Dell sells for it.
