# PowerEdge with its cover off: allows five minutes, so the new fan has to be in your hand before the lid is

- **Twin:** `DellOpenCoverLimit` · **Family:** server · **Status:** proposed
- **Nearest twin:** The spec for `DellDriveBlank` is about air that goes through a small hole for years. The spec for `DellChassisIntrusion` notices that the lid was off. `DellPowerEdgeHS5610` is changed from the front, so that nobody has to go to the back. This one is about a clock that starts with the lid.

## The idea

One would think that a hot server gets cooler if the lid comes off. A room gets cooler when the window is opened. In a server it is the other way round. The lid is the fourth wall of a tunnel. The fans pull air in at the front and push it past the processors to the back, and it goes there because it can't go anywhere else. Without the lid it goes up and out, right behind the fans, and the processors sit in still air and go on working. So Dell writes a limit into its manuals: not more than five minutes. That is enough to change a fan. It isn't enough to find out which one is broken, go to the storeroom, come back with the wrong one and go again. So the repair is decided before it begins. Whoever comes with the part in hand and knows the slot needs a minute and a half. Whoever opens the lid to have a look has spent the time on looking. And a part that can't be changed while the server runs isn't helped by any five minutes.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Do not operate the system without the cover for a duration exceeding five minutes." Otherwise parts can be damaged | read in Dell's R440 manual at a manuals site, summarised ([page 56](https://www.manualowl.com/m/Dell/PowerEdge-R440/Manual/592792?page=56)). The R250's manual says the same ([page 20](https://www.manualowl.com/m/Dell/PowerEdge-R250/Manual/653039?page=20)) |
| Without the air shroud inside, the server may overheat quickly, turn itself off and lose data | read in the R440 manual, summarised ([page 63](https://www.manualowl.com/m/Dell/PowerEdge-R440/Manual/592792?page=63)) |
| On the T550 the fans can be changed while it runs, one at a time | read in Dell's T550 manual, summarised ([page 47](https://www.manualowl.com/m/Dell/PowerEdge-T550/Manual/653056?page=47)) |
| Every bay and every fan place must be filled, with a part or a blank | read in the R440 manual |
| Dell's general article on changing fans tells people to unplug the server first | read from Dell, summarised ([article 000234366](https://www.dell.com/support/kbdoc/en-us/000234366/poweredge-how-to-remove-and-install-cooling-fans-and-assembly)). It covers models whose fans can't be changed while they run |
| Why it is five minutes: that the air leaves upwards | from memory. The manuals give no reason |
| How long it takes to find a slot, to change a fan and to fetch another | illustrative |

**Added up:** Five minutes are 300 seconds. With the fan in hand, 30 go on finding the place and 60 on the change, and 210 are left. If one has to look first which it is, that takes 120. A walk to the storeroom takes more than all 300.

## The picture

No address of a picture was seen. Use a drawing of a tunnel whose roof can be taken off. Do not copy anything.

## The map

A server is seen from the side, as a tunnel. **At the front the fans turn, and small arrows run in a row past two processors to the back.** **When the lid comes off, the arrows bend upwards right behind the fans, and only a few still reach the processors.** **On the lid's edge sits a clock with 300 marks, and it runs only while the lid is off.** Beside the rack stands a table. **On the one half lies a new fan with a slip on which its place is written. The other half is empty, and from there a long corridor leads to a storeroom.** One of the fans has a small orange light. In front of the memory modules is a sign: not while it runs. If somebody puts the lid back, the arrows lie flat again at once, and the clock goes slowly back to the start. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lid-off`. **Ledger:** the 300 seconds without a lid: spent on finding and fetching, spent on the change, left over. The total is 300 on every step.

| Step | What happens | Finding / changing / left | Minutes the server is off |
|---|---|---|---|
| 1 | The place is known, and the new fan is in hand | 30 / 60 / 210 | 0 |
| 2 | The lid is taken off to see which fan it is. The new one lies ready | 120 / 60 / 120 | 0 |
| 3 | The new one is still in the storeroom. After five minutes the lid goes back on with nothing done | 300 / 0 / 0 | 0 |
| 4 | Two fans, one after the other | 30 / 120 / 150 | 0 |
| 5 | A memory module. The server has to be turned off, and the clock doesn't run | 0 / 0 / 300 | 20 |

Step 1 makes the claim: the work itself is short, and what fills the time is everything that could have been done before. Step 3 shows it from the other side. The server has been warmed for five minutes for nothing. Step 5 is the cost that no preparation takes away, and it is why it matters which parts can be changed while the server runs.

## Components, builds and tour

- **Categories:** tunnel, lid, arrow, fan, clock with 300 marks, table, slip, storeroom.
- **Builds:** A server whose fans can be changed while it runs. One where they can't. A server under little load.
- **Signature step:** `the-part-before-the-lid`
- **Question:** A server is running hot. Does it help to leave the lid off? A: yes, as with a window. B: no, the air then misses the processors. C: it makes no difference. Answer: B.

## Tests that only this twin has

- The three figures add to 300 on every step.
- The clock never runs while the lid is on or the server is off.
- With the lid off the processors never get cooler.
- There is never more than one fan missing at the same time.

## Open questions

- The limit was read for the R440 and the R250, and the change while running for the T550. The build should name one server whose own manual says both.
- Does a server do something about it itself, such as turning the fans up when the lid switch opens? That is likely, and it would belong in the picture. It wasn't read.
- How warm does a processor get in five minutes? No figure was found, and the twin should show the arrows and no degrees.
