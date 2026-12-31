# PowerVault tape cleaning: is best left to the drive, because every cleaning wears the head and uses one of fifty

- **Twin:** `DellTapeCleaning` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellPowerVaultLTO9` is about the first evening with a new cartridge. The spec for `DellPowerVaultML3` is about the robot that fetches the tapes. The spec for `DellDesktopDustFilter` is about dirt that somebody has to take out in time. This one is about a cleaning that does harm if it is done too eagerly.

## The idea

A tape runs over a head, and each time it leaves a little of itself behind. If too much collects, the drive makes more mistakes and has to read places again. So there is a cartridge with a tape that is rough on purpose. It goes over the head once, takes the dirt with it and comes out. One would think that this can't be done too often. But rough is rough. If there is no dirt on the head, the tape works on the head. That is why the drive decides for itself when it wants to be cleaned. It counts its mistakes and what has gone through it, and then it shows a letter. Somebody who cleans every Friday because that is tidy uses up the cartridge in a year, wears the head, and then has nothing left on the day the drive really asks. For the cartridge counts as well. After fifty times it is done, and the drive throws it out.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The drive decides when it needs cleaning, and Dell advises leaving it to the drive, because too much of it harms the head | read in Dell's LTO-8 guide, summarised ([page 10](https://www.manualslib.com/manual/1509442/Dell-Emc-Lto8.html?page=10)) |
| The display shows a C, and it stays until the drive has been cleaned or turned off and on | read on the same page |
| There are two kinds of request: clean now, and clean at the next chance | read on the same page |
| A cartridge does 50 cleanings | read on the same page, and in Dell's article on handling tapes ([000122049](https://www.dell.com/support/kbdoc/en-au/000122049/how-to-handle-backup-tapes)) |
| A cartridge that is used up isn't run. The drive shows a 7 and asks for a new one | read in the same guide ([page 11](https://www.manualslib.com/manual/1509442/Dell-Emc-Lto8.html?page=11)) |
| Dell recommends letting the library or the backup software do it by itself | read in the same article |
| Some drives refuse a cleaning they haven't asked for, or one that comes too soon | read in a paper by Fujifilm, summarised ([FAQ](https://asset.fujifilm.com/www/br/files/2020-03/eb312d1d01f9bf512ce9a708d7e9329d/LTO_Drive_Cleaning_FAQ.pdf)) |
| From LTO-3 on the drive also asks after a certain amount of data. A small brush goes over the head at each loading as well | read in Dell's forum, written by somebody from Dell, summarised ([thread](https://www.dell.com/community/PowerVault/TL4000-Auto-Cleaning/td-p/2863709)) |
| Ten requests from a drive in a year | illustrative |

**Added up:** At ten a year one cartridge lasts one drive for five years. Every Friday it lasts 50 weeks. The year has 52.

## The picture

No address of a picture was seen. Use a drawing of a tape drive cut open from the side. Do not copy anything.

## The map

The drive is seen from the side, cut open. **In the middle sits the head, a small dark block, and a tape runs over it.** Behind the tape a grey layer grows on the block, thinner than a hair. **Beside it stands a counter that counts mistakes, and when it reaches a line, a window at the front shows a C.** **On a shelf lies a yellow cartridge with fifty notches, and one is broken off each time.** When it runs, the grey layer goes. **If there is no grey layer, a shaving of the dark block goes instead.** On the wall hangs a calendar with every Friday ringed in red, and it doesn't look at the window. The last notch is followed by a 7. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fifty-notches`. **Ledger:** the fifty cleanings in one cartridge: used when a drive asked, used when none asked, still there. The total is 50 on every step.

| Step | What happens | Asked for / not asked for / left | Requests with no answer |
|---|---|---|---|
| 1 | A new cartridge lies in the library | 0 / 0 / 50 | 0 |
| 2 | A year in which the drive asks and the library answers | 10 / 0 / 40 | 0 |
| 3 | A year with a cleaning every Friday instead. Ten fall when the drive would have asked anyway | 10 / 40 / 0 | 0 |
| 4 | Week 51. The drive asks, and the cartridge has no notch left | 10 / 40 / 0 | 1 |
| 5 | The library with four drives and a new cartridge. Each asks ten times | 40 / 0 / 10 | 0 |

Step 3 makes the claim: four out of five cleanings had nothing to clean and were done to the head. Step 4 is what follows from being tidy. Step 5 shows the cost of leaving it to the drives. Four of them share one cartridge, and it is nearly empty after a year without anybody having touched it. Somebody still has to look at the number.

## Components, builds and tour

- **Categories:** head, grey layer, shaving, counter, window, yellow cartridge, notch, calendar.
- **Builds:** One drive on a desk. A library that answers by itself. A calendar.
- **Signature step:** `forty-times-for-nothing`
- **Question:** When should an LTO drive be cleaned? A: once a week. B: when the drive asks for it. C: before each backup. Answer: B.

## Tests that only this twin has

- The three figures add to 50 on every step.
- A cleaning without a grey layer always costs the head something.
- With no notch left, the C stays.
- Turning the drive off takes away the C and leaves the grey layer.

## Open questions

- How often does a drive ask in a year? Ten is made up. In a clean room it may be once or never, and then step 5 becomes harmless.
- Would today's drives take a cleaning every Friday at all? Fujifilm says that some refuse. If Dell's do, step 3 only happens on older ones, and the build should name the drive.
- What a cleaning too many costs the head in hours of life wasn't read anywhere. The twin should show the shaving without a figure.
