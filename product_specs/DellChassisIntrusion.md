# PowerEdge chassis intrusion detection: notices that the lid was opened even with the plug pulled out, as long as a coin cell is still alive

- **Twin:** [`DellChassisIntrusion/`](../DellChassisIntrusion/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** The spec for [`DellSafeSupplyChain`](DellSafeSupplyChain.md) seals a server for its journey, and that for [`DellSecuredComponentVerification`](DellSecuredComponentVerification.md) compares the parts after it. This one is a switch under the lid that keeps watch for years, and hangs on a coin cell.

## The idea

Under a server's lid is a small switch. If the lid comes off, it springs up, and the server writes down that it was opened. That is easy as long as the server has power. But whoever wants to open it unseen pulls the plug first. Dell has thought of that. When there is no power, a coin cell keeps the switch awake, the same one that keeps the clock going. When the server is plugged in again, it says that somebody was inside while it was off. So the watch depends on a cell that nobody thinks of. After some years it is flat. The server then reports that it is flat, and that sounds like a trifle, a clock that might be wrong. In truth it is the moment from which one can pull the plug, open the lid, close it again, and nothing will ever say so.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Two different messages: opened while the power was on, and opened while it was off | read from Dell, summarised ([article 000136481](https://www.dell.com/support/kbdoc/en-uk/000136481/poweredge-r&)) |
| Without mains, the coin cell supplies the detection. If it falls below a certain level, that no longer works | read from Dell, summarised ([article 000227413](https://www.dell.com/support/kbdoc/en-us/000227413/poweredge-coin-cell-cmos-battery-changes)) |
| The server says so itself: until the cell is changed, "chassis intrusion detection may not work when main input power is removed" | read in the same article |
| The same cell keeps the clock | read in the same article |
| A loose lid, a loose cable or a loose riser card also sets it off | read in the first article |
| On the R7525 it can't be turned off | words of Dell's staff in the forum, summarised ([thread](https://dell.com/community/en/conversations/rack-servers/dell-r7525-chassis-intrusion-detection/65f22142b93cd3723ca37a18)) |
| Who opened it and what they did | the switch can't know that |
| How long a cell lasts | not known. Five years are assumed for the twin |
| 20 openings of a lid in the life of a row of servers | illustrative |

**Added up:** Of the 20, let 14 be with the power on, for changing fans, and six with it off. As long as all cells are good, all 20 are noted. If in the later years the cells of the servers concerned are flat, the six are lost, and among them would be the one that mattered.

## The picture

No address of a picture was seen. Use a drawing of a lid with a switch under it. Do not copy anything.

## The map

A server is seen from the side, with its lid a hand's breadth open. **Under the edge of the lid is a small switch, and from it two threads run, one to the power supply and one to a coin cell.** **The plug lies on the floor, and the first thread is dark. The second one still glows.** Beside the server lies an open book, and in it is a line for each opening with a small sun or moon, for power on or off. **In a second picture everything is the same, only the cell is grey, and the line in the book is missing.** Above the cell hangs a notice, and on it is drawn a clock and not a lid. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `watch`. **Ledger:** 20 openings: noted with power on, noted with power off, not noted. The total is 20 on every step.

| Step | What happens | Noted, on / noted, off / not noted | What keeps watch without the plug |
|---|---|---|---|
| 1 | All cells are good | 14 / 6 / 0 | the coin cell |
| 2 | The same, but in servers without any detection | 0 / 0 / 20 | nothing |
| 3 | The cells are flat, and the notice was put aside as a matter of the clock | 14 / 0 / 6 | nothing |
| 4 | The cells are changed in the third year, before most of the openings | 14 / 5 / 1 | the new cell |
| 5 | They are changed on a fixed date, before they fail | 14 / 6 / 0 | the coin cell |

Step 1 makes the claim: the plug was out, and it is still in the book. Step 3 is the cost of a small part. The first figure is as good as ever, and so one notices nothing.

## Components, builds and tour

- **Categories:** lid, switch, coin cell, plug, book, two kinds of message, clock, false alarm, locked bezel.
- **Builds:** A server in a locked room. One under the counter of a shop. A row that is eight years old and has never had a new cell.
- **Signature step:** `the-plug-was-out`
- **Question:** Somebody pulls a server's plug, opens the lid, closes it and plugs it in again. How does the server know? A: it doesn't, it was off. B: a coin cell kept the switch awake. C: the drives report it. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- The state of the cell never changes the first figure.
- With a good cell nothing goes unnoted, whether the plug is in or out.
- The book never says who it was.

## Open questions

- Does the message give the time of the opening, or only that there was one? For finding out who was in the room, that makes all the difference.
- How many years does the cell last if the server has mains all the time? Then it hardly has to work, and it could be much longer than five.
- Is one opening while it is off noted once, or each of several? The twin counts each, and that isn't read anywhere.
