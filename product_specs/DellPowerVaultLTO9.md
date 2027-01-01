# PowerVault LTO-9 Tape Drive: has to get to know every new cartridge, for up to two hours, before it writes the first byte

- **Twin:** `DellPowerVaultLTO9` · **Family:** storage · **Status:** proposed
- **Nearest twin:** the spec for `DellPowerVaultML3` is about the robot and the wait before a file can be read back. This one is about a single drive on the evening on which it is handed a fresh cartridge.

## The idea

A tape is half an inch wide, and with every generation more tracks are laid next to each other on it. At the ninth they are so narrow that the drive can't rely on two cartridges being alike. So it measures each new one from end to end, once, and notes on the tape what it found. From then on every drive knows it. The measuring takes about forty minutes, and sometimes two hours, and nothing on the outside of the cartridge says which it will be. For a backup that has all night this doesn't matter. For one that just fits into the night it does, and it happens on the evening when somebody has put in a new tape and gone home.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The first load of each cartridge takes about 40 minutes on average. "Most finish within 60 minutes, but some can take up to 2 hours" | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000191878/a-new-piece-of-lto9-media-may-take-longer-than-expected-to-become-ready)) |
| Once for each cartridge. Later loads take the normal time in any LTO-9 drive. Putting the tape into another drive doesn't make it faster, and the process "should not be interrupted" | read from the same article |
| Formatting a tape completely brings the process back | read from the same article |
| The reason is the larger number of tracks, which need a reference for each cartridge | read from IBM, which sells LTO-9 too, summarised ([page](https://www.ibm.com/docs/en/STAKKZ/ts4500_cart_initialization.html)). IBM gives 20 minutes on average |
| 18 TB on a cartridge before compression. The half-height drive writes 300 MB a second, the full-height one 400 | read from Dell, summarised ([comparison of generations](https://www.dell.com/support/kbdoc/en-us/000134122)) |
| It reads and writes LTO-8 cartridges as well | read from the same page |
| Older cartridges don't need the measuring | from memory |
| A night of 480 minutes, a backup of 5.4 TB each night and 7.2 TB at the end of the month | illustrative |

**Added up:** 300 MB a second are 18 GB a minute. 5.4 TB take 300 minutes and 7.2 TB take 400. A night has 480, so 80 are spare at the end of the month. An average measuring fits into that and a long one doesn't: 120 + 400 = 520, which is 40 too many, or 0.72 TB.

## The picture

Dell's shop address for this drive led to the home page on 2026-12-28, and no picture address was seen. Look for the drive in Dell's shop under storage. Pair the slot, the button and the light if one is found. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A tape that has been pulled out of its cartridge and laid across the picture, with hair-thin tracks along it. **Above it a head that travels the whole length without writing, and leaves a small ruler behind on the tape.** Next to it a second tape on which the ruler is already there. Below, the night as a bar from ten to six, with the backup as a block in it. **A grey block of unknown length pushes itself in front.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `night`. **Ledger:** the 480 minutes of one night: writing, measuring, spare. The total is 480 on every step.

| Step | What happens | Writing / measuring / spare |
|---|---|---|
| 1 | An ordinary night with a tape that has been used before | 300 / 0 / 180 |
| 2 | An ordinary night with a new tape. Nobody notices | 300 / 40 / 140 |
| 3 | The end of the month with a tape that has been used before | 400 / 0 / 80 |
| 4 | The end of the month with a new tape that takes its two hours. In the morning 0.72 TB are missing | 360 / 120 / 0 |
| 5 | The same night, and the tape was put in once on Saturday and taken out again | 400 / 0 / 80 |

Step 4 makes the claim, and it is the backup's fault as little as the drive's. Step 5 is the cure. It costs an hour or two of the drive for each new cartridge, at a time that somebody has to choose.

## Components, builds and tour

- **Categories:** cartridge, tracks, head, ruler on the tape, half and full height, night, backup program, box of new tapes.
- **Builds:** A practice with one drive and a box of ten new tapes, who should spend a weekend on them. A film archive with six drives, where one is always free to measure.
- **Signature step:** `the-new-tape-takes-the-night`
- **Question:** A new cartridge has been "loading" for fifty minutes. What do you do? A: pull it out and try another drive. B: wait. C: restart the backup. Answer: B. In the other drive it would start again.

## Tests that only this twin has

- The three figures add to 480 on every step.
- A cartridge is measured once, and never again until it is formatted.
- Written bytes are writing minutes times 18 GB.
- A second drive never shortens the measuring.

## Open questions

- What does the backup program show in the meantime? Some give up after a while and report a fault, and this has to be checked for the programs Dell sells.
- Does an interrupted measuring begin from the start?
- Dell says 40 minutes on average and IBM 20. Which drives were these measured on?
