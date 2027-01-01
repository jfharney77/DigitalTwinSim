# OpenManage Enterprise inventory: knows what it did itself, and goes on reporting old firmware on servers that somebody else updated last night

- **Twin:** `DellOMEInventoryRefresh` · **Family:** management · **Status:** proposed
- **Nearest twin:** `DellOpenManageEnterprise` works out which servers are behind and closes the gap in one window. `DellDataProtectionAdvisor` compares two lists. `DellTelecomAutomationSuite` undoes what was changed by hand. Here the work is already done, and it is the book that is behind.

## The idea

A program looks after forty servers and keeps a book of what runs on each. If it installs something itself, it looks afterwards and writes the new number down. That is how one gets used to trusting the book. But it isn't the only one with a key. One night a colleague updates ten servers directly, because one of them was in trouble and the others were on the way. They did good work. In the morning the program reports ten servers with old firmware. It doesn't say that it last looked on Sunday. It simply reports. So a second colleague plans the work that the first has already done, and the boss sees a red figure that has been wrong since three in the morning. The book doesn't lie. It answers a question that nobody asked: how were things when I last looked?

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| If firmware is updated by another way, such as the server's own management chip or a tool of Dell's, the program "may continue to display the previous firmware versions." | quoted from Dell, summarised ([article 000510650](https://www.dell.com/support/kbdoc/en-my/000510650/how-to-openmanage-enterprise-inventory-not-reflecting-updated-firmware-after-external-updates?lang=en)) |
| "OME automatically triggers an inventory refresh only when updates are performed through its own update workflow." | quoted from the same article |
| Dell says that this is by design. The program doesn't keep asking the servers between its timed or requested rounds | read in the same article |
| The cure is an inventory run by hand or on a timetable. No server has to restart for it | read in the same article |
| If that doesn't help, the server is taken up into the program anew | read in the same article |
| The same is true of the version that lives inside VMware's console | read in the same article |
| Forty servers, ten of them updated at night | illustrative |

**Added up:** 30 servers were updated by the program and 10 by hand, and that is all 40. The report says 10 are behind, and in truth none is.

## The picture

No address of a picture was seen. Use a drawing of a caretaker with a key board. Do not copy anything.

## The map

A long building with forty windows, and behind each a number on a card. At the entrance sits a caretaker with a large book, in which the forty numbers are written in pencil. **From the book a thread leads to every window, and on each thread hangs a small tag with a day on it.** Thirty tags say today. **Ten say Sunday, and behind these windows the card shows another number than the book.** At the back of the building is a second door, and it stands ajar. **In the yard are the footprints of somebody who came and went in the night with a toolbox.** On the caretaker's desk lies a report for the boss, with a red ten on it. It doesn't mention the tags. Beside the door to the stairs hangs a lamp for going the round, and it isn't lit. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `when-did-you-last-look`. **Ledger:** the 40 servers as the book has them: the book agrees with the server, the book is behind, being asked at the moment. The total is 40 on every step.

| Step | What happens | Agrees / behind / being asked | Servers that the report calls out of date |
|---|---|---|---|
| 1 | New firmware is out, and no server has it yet | 40 / 0 / 0 | 40 |
| 2 | The program installs it on thirty and looks at each afterwards | 40 / 0 / 0 | 10 |
| 3 | At night a colleague updates the last ten by another way | 30 / 10 / 0 | 10 |
| 4 | Somebody has an inventory run over those ten | 30 / 0 / 10 | 10 |
| 5 | The ten have answered | 40 / 0 / 0 | 0 |

Step 3 makes the claim: the report is the same as at step 2, and then it was true. Nothing on the page shows that it has turned false. All forty servers are up to date, and the only thing out of date is the book. Step 4 costs a few minutes and no restart. One could run it every hour and would ask hundreds of questions a night to which the answer is almost always the same as before. So somebody sets a pace, once a day perhaps, and between two rounds the book is a memory. That is all right, as long as the report shows the day on the tag.

## Components, builds and tour

- **Categories:** window, card, book, thread, tag with a day, second door, footprints, report, lamp.
- **Builds:** Everything through the program. Ten by hand and no round. Ten by hand and a round each night. A round after every change.
- **Signature step:** `true-on-sunday`
- **Question:** The program reports ten servers with old firmware, and a colleague says that they were updated last night. Who is right? A: the program, because it is the official list. B: the colleague, and the program hasn't looked since. C: neither. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- The report depends on the book alone and never on the servers.
- An update through the program never leaves the book behind.
- An inventory changes the book and nothing on any server.

## Open questions

- Does the program show on its report when it last asked each server? If it does, half the trouble is one of reading, and the drawing should show where the date stands.
- How often does its timed inventory run as delivered? The article speaks of a schedule and names no pace.
- What happens if somebody starts the update for the ten again? By the program's own logic it may notice only when it gets there. It would be harmless, and it costs a restart.
- Would a lock on the second door be better? `DellIDRACLockdown` is that lock, and it also stops the colleague at three in the morning who had a reason.
