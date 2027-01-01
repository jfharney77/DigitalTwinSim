# OneFS file names: keep Report and report apart for Linux, and then Windows opens one of the two and can't say which

- **Twin:** `DellOneFSFilenameCase` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerScale` is proud that all see the same files. The spec for `DellNFSSixteenGroups` is about what a computer may say about a person. The spec for `DellPowerStoreFileFilter` goes by the end of a file's name. This one goes by a single letter in it.

## The idea

To a Linux computer "Report" and "report" are two names, as different as Paul and Paula. To Windows they are one name, written by a careful hand and by a careless one. As long as each keeps to itself, both are right. On a file server that serves both, they meet in the same folder. Somebody on Linux saves a second file with a small letter. Nothing forbids it. The storage keeps both, and keeps them cleanly apart. Now somebody on Windows opens the report. Their computer asks for it and gets two answers. It takes one. Perhaps the right one, perhaps last year's, and the next time perhaps the other. No error is reported, for from where each of them stands, none has happened. Worse than a file that can't be found is one that opens and is the wrong one. Dell knows no cure. It advises people not to do it.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Windows doesn't tell capitals from small letters in file names. OneFS keeps names that differ only in that as separate files | read from Dell, summarised ([article 000034267](https://www.dell.com/support/kbdoc/en-us/000034267/microsoft-windows-is-not-case-sensitive)) |
| If both are in one folder, Windows may open the one and show the content of the other. If it is tried again, it may be the other way round | read in the same article |
| The storage's answer does contain both. The choice is made at the Windows end | read in the same article |
| It can happen with folders too. An Office program may then save a file in the wrong one | read in the same article |
| Dell's advice is to avoid such pairs in places that Windows uses | read in the same article |
| A hundred tries, and that half of them go to either file | illustrative. Dell says only that it is random |

**Added up:** A hundred openings. With one file all hundred are right. With two, if chance decides, fifty are right and fifty are wrong. The wrong ones look just like the right ones.

## The picture

No address of a picture was seen. Use a drawing of a shelf with two folders and two people before it. Do not copy anything.

## The map

A shelf stands in the middle, and on it lie two thin folders side by side. **On the one is written "Report", on the other "report", and a little gap lies between them.** On the left stands a person with sharp glasses. **They see two names, reach for one, and always have the one that they meant.** **On the right stands a person for whom capitals and small letters look alike.** They call out the name, and the librarian puts both folders before them. **They take one without a second look, and a coin spins in the air above their hand.** On the folder that they have, the date is last year's. **Nowhere is a lamp lit.** Below the shelf a third folder lies in a tray: it was meant for the one and was put down in the other. On the wall hangs a small note from the librarian: please don't. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-letter`. **Ledger:** a hundred openings of the report: the right file, the other file, an error. The total is 100 on every step.

| Step | What happens | Right / other / error | Files with that name, in any spelling |
|---|---|---|---|
| 1 | One file. Windows asks for it, in any spelling | 100 / 0 / 0 | 1 |
| 2 | Somebody on Linux saves last year's as "report". Windows asks | 50 / 50 / 0 | 2 |
| 3 | Linux asks for "Report" in the same folder | 100 / 0 / 0 | 2 |
| 4 | A Linux script asks for "REPORT" | 0 / 0 / 100 | 2 |
| 5 | The older one is renamed to "report-2025", and Windows asks again | 100 / 0 / 0 | 1 |

Step 2 makes the claim: half of the people read last year's figures, and the last column of errors stays at nothing. Step 4 shows the other side of Linux's strictness. It never opens the wrong one, and it also doesn't open one that anyone else would have found. Step 5 is the whole remedy. Its cost is that somebody must think of it in every folder, for the storage doesn't forbid it.

## Components, builds and tour

- **Categories:** folder, capital letter, sharp glasses, librarian, coin, date, note on the wall.
- **Builds:** Windows only. Linux only. Both in one folder.
- **Signature step:** `two-folders-one-name`
- **Question:** A folder on PowerScale holds "Report" and "report". Somebody on Windows opens the report. What do they get? A: an error. B: one of the two, perhaps the wrong one. C: both. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Linux never opens the other file.
- Windows never gets an error as long as one of the two exists.
- The storage's own list shows both files on every step from the second to the fourth.

## Open questions

- Is it really chance, or does Windows take the first in the list? If it is the first, the same person would get the same wrong file each time, and step 2 is 100 or 0. Dell writes that it can be either.
- A newer Windows can be told to tell the letters apart in a folder. Whether that works on a share from PowerScale wasn't read.
- Can one list all such pairs on a cluster? It would be the most useful tool on this page, and none was seen.
