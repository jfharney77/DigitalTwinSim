# Data Domain Retention Lock: keeps a backup even from its owner, so a box locked full can only wait

- **Twin:** [`DellDataDomainRetentionLock/`](../DellDataDomainRetentionLock/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` uses this lock as one step on the way into the vault, and there it only does good. Here the lock is the whole subject, and so is the day on which its owner would like to have it open.

## The idea

Whoever breaks into a company's network goes for the backups first. With the administrator's password they can delete them all. Against this there is a lock that knows no password. A backup gets a date, and until then nobody deletes it: not the thief, not the administrator, not Dell. The date can be made later but never earlier. That is exactly what one wants on the day of the break-in. On every other day it means that the box takes one at one's word. Someone types seven years where seven weeks were meant, for a heap of test data. Nothing happens at first. Weeks later the box is full, and nine tenths of what lies in it must not be touched by anybody for years.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| There are two kinds. Governance locks can be taken back, compliance locks cannot. Each folder tree is one or the other and stays so | read from Dell, summarised ([questions and answers](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en)) |
| A lock can be made longer, never shorter. The shortest is 12 hours, the longest 70 years | read in the same article |
| New files can be locked by themselves after a waiting time | read in the same article |
| "A system can be completely filled with compliance locks", and then neither the administrator nor Dell's support can free the space early. What remains is waiting, adding storage, or erasing everything from a USB stick | read in the same article, in the words of the summary |
| A second clock watches the first. If they drift apart by about two weeks in a year, the file system switches itself off | read in the same article |
| Destroying the file system is not allowed on a compliance system | read in the same article |
| Some steps need a second person, the security officer | read from Dell, summarised ([article on switching it on](https://www.dell.com/support/kbdoc/en-ph/000427580/how-to-enable)) |
| 100 TB, 40 TB of backups and 50 TB of test data | illustrative |
| How often such a mistake happens | not known |

**Added up:** 40 TB of backups and 50 TB of test data are 90 TB under lock, and 10 TB are left. Seven years are 365 weeks, so the slip made the lock 52 times as long as it was meant to be. When the box is full with 98 TB locked, the administrator can free 2.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerProtect` twin for the box, if it is suitable, and a drawing of the locks and the calendar. Do not copy anything.

## The map

In the middle stands a chest with 100 compartments, one for each terabyte. **On every locked compartment hangs a small calendar in place of a keyhole.** Before the chest stand three people: a thief with a stolen key ring, the administrator with a real one, and a man from support. **All three look at the same calendar, and none of the keys fits anywhere.** On the wall are two clocks side by side, and between them a thin wire that goes tight if one runs ahead. At the edge is a slip with a number written on it, a seven, and beside it the word that was chosen from a list. **Next to it is a pointer that can be pushed to the right only.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lock`. **Ledger:** 100 TB: locked, not locked, free. The total is 100 on every step.

| Step | What happens | Locked / not locked / free | What the administrator could free |
|---|---|---|---|
| 1 | 40 TB of backups lie there without a lock | 0 / 40 / 60 | 40 TB |
| 2 | They are locked for a year, in the strict way | 40 / 0 / 60 | 0 TB |
| 3 | A thief with the administrator's password gives the order to delete everything | 40 / 0 / 60 | 0 TB |
| 4 | 50 TB of test data are locked for seven years. Seven weeks were meant | 90 / 0 / 10 | 0 TB |
| 5 | The box is full | 98 / 2 / 0 | 2 TB |

Step 3 makes the claim, and the proof is that nothing in the row has changed. Step 5 is the cost, and it is the same proof read by someone else. The lock does not ask whether the one who wants to delete is a thief or merely sorry.

## Components, builds and tour

- **Categories:** folder trees, dates, strict and mild lock, waiting time, two clocks, security officer, clean-up, extra shelf.
- **Builds:** A bank that must keep records for seven years. A company that locks every backup for 30 days, and whose mistakes are therefore over in 30 days. The mild lock, with which step 5 can be put right and step 3 perhaps not.
- **Signature step:** `nobody-means-nobody`
- **Question:** Test data were locked in the strict way for seven years by mistake. Who can delete them tomorrow? A: the administrator. B: Dell's support. C: nobody. Answer: C.

## Tests that only this twin has

- Locked, not locked and free add to 100 on every step.
- No action of any person makes the locked part smaller. Only time does.
- A date can move only to a later day, and never beyond 70 years.
- In the mild build the administrator can free locked space, and in the strict build never.

## Open questions

- Can a very long lock be forbidden from the start? A longest period can be set for each folder tree, and with a sensible one step 4 would have been refused. Whether that value can be lowered later was not read.
- What does the backup program show when the box is full? It has to be looked up before step 5 is drawn.
- Does the lock on a copy in the cloud follow the same rules? Nothing was read about that.
