# Dell Repository Manager: packs a suitcase of updates for servers that may never go online

- **Twin:** [`DellRepositoryManager/`](../DellRepositoryManager/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellOpenManageEnterprise` compares servers with a baseline and closes the gaps at an agreed hour. The spec for `DellOpenManageVMware` does it for a whole cluster. Both assume that the updates are to hand. Here they have to be carried in.

## The idea

A hall whose servers may not reach the internet is safe from much, and also from repairs. New firmware has to be brought in by hand. Dell's shelf holds packages for every server it has made in years, and a few dozen of them fit yours. This program holds the list of your servers against the shelf and packs what fits and is newer than what they have. The result is a folder or a disc that a server can start from. A person carries it through the door. The suitcase is right on the day it is packed. Dell changes the shelf every Monday, and the list of servers is only as good as the last one who wrote it.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It builds collections of update packages, by hand or from the inventory in OpenManage Enterprise, iDRAC, VMware or Microsoft tools. It needs no licence | read from Dell, summarised ([KB 000177083](https://www.dell.com/support/kbdoc/000177083)) |
| Out come a catalogue, scripts, or a disc from which a server can start | read in the same article |
| Dell's catalogues are renewed on Mondays | read in the same article |
| Firmware for power supplies and for the small control chips called CPLD is not in its catalogue | read in the same article |
| It is alive: 3.5.0 came on 10 February 2026, and 3.5.3 is the latest named | read in the same article |
| 4,000 packages on the shelf, 40 servers, 60 packages that fit | illustrative |

**Added up:** 60 + 3,940 = 4,000. With a new kind of server that needs 8 more, 68 + 3,932.

## The picture

This is software. Dell's article has no pictures of it. The twin draws its own. Pair nothing with it. If a screen is found, show it live from Dell (skill, step 8). Do not copy it.

## The map

On the left a wall of shelves with thousands of small boxes. On the right a hall with a thick door and no cable. Between them **a table with a list and an open suitcase**. **From each server on the list a thread leads to its boxes, and only those go into the suitcase.** Over the shelves hangs **a calendar with the Mondays marked**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `suitcase`. **Ledger:** the 4,000 packages on the shelf: packed and needed, packed for nothing, rightly left, missing in the hall. The total is 4,000 on every step.

| Step | What happens | Needed / for nothing / left / missing |
|---|---|---|
| 1 | Somebody copies the whole shelf, to be safe | 60 / 3,940 / 0 / 0 |
| 2 | The list of servers is held against it | 60 / 0 / 3,940 / 0 |
| 3 | In the hall stands a new kind of server that is not on the list | 60 / 0 / 3,932 / 8 |
| 4 | The list is put right, and the suitcase is packed again | 68 / 0 / 3,932 / 0 |
| 5 | It takes until Wednesday of the next week to get a date for the door. On Monday three packages have been replaced | 65 / 3 / 3,929 / 3 |

Step 2 makes the claim. Steps 3 and 5 are the cost, once by a list and once by a calendar. What the suitcase never holds, such as firmware for power supplies, has to be thought of apart.

## Components, builds and tour

- **Categories:** shelf, inventory, comparing, collections and their older versions, ways out, checking that a package is genuine, a timetable for looking again, who installs, what is not included.
- **Builds:** A power station whose control room has no line to the outside. A firm with forty servers on the internet, for which OpenManage Enterprise fetches things itself.
- **Signature step:** `only-what-fits`
- **Question:** The suitcase was packed ten days ago and the servers have not changed. Is it still right? A: yes. B: perhaps not, because the shelf has changed. C: no, packages spoil after a week. Answer: B.

## Tests that only this twin has

- The four figures add to 4,000 on every step.
- A server that is not on the list never brings a package into the suitcase.
- Without a Monday between packing and use nothing is out of date.
- Firmware for power supplies never appears in any column.

## Open questions

- How many packages are really on the shelf, and how large they are. With sizes the first step would show a truck and not a suitcase.
- How the hall checks that what it is given is genuine. Dell signs its packages, from memory.
- Dell's support article names update tools that overlap with this one. Which one Dell advises today was not read.
