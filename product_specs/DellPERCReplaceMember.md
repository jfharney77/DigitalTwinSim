# PERC Replace Member: copies a disk while it is still alive, so the array never stands without protection

- **Twin:** [`DellPERCReplaceMember/`](../DellPERCReplaceMember/README.md) · **Family:** server · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsME5` works out a dead disk from the others. The spec for `DellPERCPatrolRead` looks for bad spots before a disk dies. `DellIDRAC` shows a warning that a part will soon fail. This one is about what one does with such a warning in the hours that are left.

## The idea

Most hard disks don't die suddenly. They begin to make mistakes, mend them, and report it. The usual thing is to wait until the disk is really dead, and then work out its contents from all the others. That takes long, because every other disk has to be read to the end, and during that time none of them may fail. But why wait? The disk still runs. It holds everything one needs, and only one disk has to be read. So the card takes the spare disk and copies the sick one onto it, piece by piece. Only when the copy is complete does it declare the old one dead. The array has never had fewer disks than it should. It is the difference between asking an old man for his recipes and trying to guess them later from the smell in the kitchen. It works as long as he lives. If he dies in the middle, one starts to guess after all, and the hours of asking were for nothing.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| At the first warning from a disk in an array, the card can copy it to a spare. The disk is marked as failed only after that, so the array doesn't lose its protection | read from Dell, summarised ([article 000128053](https://dell.com/SUPPORT/KBDOC/en-in/000128053/dell-perc-controllerens-auto-erc-medlem-udskiftes-ved-forudsigelsesfejl?lang=en)) |
| The target must be a spare disk that would also do for a rebuild | read in the same article |
| It has to be switched on by hand in Dell's OpenManage | read in the same article. It names the cards PERC 6i, H310, H700, H710, H800 and H810, among others |
| If a new disk is put in afterwards, it can be copied back, and the spare is a spare again | read in Dell's PERC 6 guide at a manuals site, summarised ([page 38](https://www.manualslib.com/manual/600037/Dell-6-Series.html?page=38)) |
| Such a warning can also be false, because of the firmware | read from Dell, summarised (article 000126418) |
| One of Dell's helpers advised the opposite in 2019: take the disk out of the array first, so that its bad places aren't copied too | read in [Dell's forum](https://www.dell.com/community/en/conversations/systems-management-general/perccli-commands-to-replace-a-failing-disk/647f8500f4ccf8a8de3e7732), summarised |
| Four disks of 4 TB in RAID 5. The copy takes 5 hours and the rebuild 12. The sick disk lives for 10 hours after the warning | illustrative |

**Added up:** To rebuild, three disks of 4 TB are read, which is 12 TB. To copy, one is read, 4 TB. In the 48 hours after the warning, waiting costs 12 hours without protection, and copying none.

## The picture

No address of a picture was seen. Use a drawing of four books, one of them with a torn spine, and an empty one beside them. Do not copy anything.

## The map

Four disks stand in a row, and a fifth waits at the side. **On one of the four a yellow lamp is lit.** Above them is the card with its two ways of working. **In the first, a single line runs from the yellow disk to the fifth.** Under it a bar shows how much has been copied. **In the second, the yellow disk is dark, and three lines come together in a calculator, and from there one goes to the fifth.** Over the whole hangs a shield. **It stays closed in the first way and is open in the second, with a clock beside it.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `last-hours`. **Ledger:** the 48 hours after the first warning: protected, protected and copying, without protection. The total is 48 on every step.

| Step | What happens | Protected / copying / without (hours) | TB read for it |
|---|---|---|---|
| 1 | One waits. The disk dies after 10 hours, and the spare is filled by rebuilding | 36 / 0 / 12 | 12 |
| 2 | The same without a spare. A new disk comes after a day | 12 / 0 / 36 | 12 |
| 3 | The sick disk is copied at once | 43 / 5 / 0 | 4 |
| 4 | It dies after 3 hours of copying, and the rest is a rebuild | 33 / 3 / 12 | 14.4 |
| 5 | The copy went well, and a new disk is filled from the spare | 38 / 10 / 0 | 8 |

Step 3 makes the claim: a third is read, and there isn't one hour without protection. Step 4 is the cost. If the disk doesn't last, everything has to be done after all, and 2.4 TB were read in vain.

## Components, builds and tour

- **Categories:** warning, sick disk, spare, copy, rebuild, protection, copying back, false alarm.
- **Builds:** With the function switched on and a spare present. Without a spare, where it can't start. RAID 6, where one dead disk leaves some protection anyway.
- **Signature step:** `copied-while-it-still-lives`
- **Question:** A disk in an array reports that it will soon fail. Why does the card copy it now and not wait? A: copying is needed for the warranty. B: because the array keeps its protection that way. C: because the disk is still fast. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- As long as the sick disk is alive and copying goes on, the hours without protection are none.
- Without a spare a copy never begins.
- The old disk is never marked as failed before the copy is complete.

## Open questions

- Do the cards of today do it too, such as the H755 and H965i? The article read names older ones, and the guide for the newer couldn't be searched.
- Who is right, the article or the helper in the forum? If the bad places of the old disk end up in the copy, step 3 isn't free. The card could work these out from the other disks, but whether it does wasn't read.
- How long do disks really live after the warning? The 10 hours are assumed. Some last for months.
