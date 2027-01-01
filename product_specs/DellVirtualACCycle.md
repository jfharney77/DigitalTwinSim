# PowerEdge virtual AC cycle: pulls the server's plug from another city, because switching it off leaves some of it on

- **Twin:** `DellVirtualACCycle` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellIDRAC` shows that the management chip is awake while the server is off. The spec for `DellRTCReset` cures a laptop with its power button. The spec for `DellOneTimeBoot` is about what a server starts from. This one is about the part that no restart reaches.

## The idea

A network card has got stuck. Somebody restarts the server, and it is still stuck. They switch it off properly, wait, and switch it on, and it is still stuck. That seems impossible. What can a part remember if it was off? It wasn't off. A server that is switched off still has its cords in the wall, and a small part of it goes on running: the management chip, and a corner of some cards, so that they can be woken. If the trouble sits there, no button helps. It needs somebody who pulls both cords, holds the power button for ten seconds, until the last of the current is gone, and plugs them in again. If the server is two hours away, that is a drive of two hours for ten seconds. So Dell's newer servers can do it to themselves. An order comes in, and the server cuts itself off from its own cords for a moment, management chip and all. It is the one order after which nobody can ask how it is going.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| By hand: switch off, pull all cords, hold the power button for at least ten seconds, plug in, and wait about two minutes for iDRAC before switching on | read from Dell, summarised ([article 000175625](https://www.dell.com/support/kbdoc/en-us/000175625)) |
| It is meant for parts such as iDRAC that stay powered through an ordinary restart and don't answer | read in the same article |
| The virtual one goes by an order to iDRAC. It needs a 15th-generation server or newer and iDRAC firmware 7.00.60.00 or newer | read in the same article |
| The server must be switched off first. If the order comes while it runs, it is refused and nothing happens | read in the same article |
| With iDRAC9 there is a second way, a BIOS setting named Full Power Cycle that takes effect at the next restart | read in the same article |
| On VxRail that way is used for a node. The link to iDRAC is lost for a short time | read from Dell, summarised ([article 000020620](https://www.dell.com/support/kbdoc/en-us/000020620)) |
| Ten parts in a server, two of them on standby power, one of these stuck, and a drive of two hours | illustrative |

**Added up:** Ten parts. An ordinary off and on reaches the eight that hang on the main power. Two hang on standby, and the stuck one is among them. Only without a cord, real or virtual, are all ten without power.

## The picture

No address of a picture was seen. Use a drawing of a house with a main switch and a night light. Do not copy anything.

## The map

A house with ten lamps is cut open, and two thick cords lead to it from the wall. **Behind the front door hangs the big switch, and eight of the lamps hang on it.** **Two small ones are wired before the switch and burn day and night.** One of these belongs to the caretaker, who answers the telephone. **The other belongs to a small machine with its hand caught, and its lamp flickers.** If somebody throws the big switch, the house goes dark, and the small machine still has its hand caught. **Outside at the cords stands a person who has driven two hours, and who pulls them out and counts to ten.** **Beside the cords sits a second, hidden switch with a wire to the telephone.** If it is thrown, the caretaker goes dark as well, in the middle of a sentence. After a short time all ten lamps come on, and the hand is free. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `before-the-switch`. **Ledger:** the server's ten parts: begun afresh, carried on as they were, stuck. The total is 10 on every step.

| Step | What happens | Afresh / carried on / stuck | Minutes until it is well |
|---|---|---|---|
| 1 | The server runs, and the small machine is stuck | 0 / 9 / 1 | never |
| 2 | It is switched off and on | 8 / 1 / 1 | never |
| 3 | Somebody drives there and pulls the cords | 10 / 0 / 0 | 130 |
| 4 | The virtual order is sent instead, while the server is running. It is refused | 0 / 9 / 1 | never |
| 5 | The server is switched off first, and then the order is sent | 10 / 0 / 0 | 8 |

Step 2 makes the claim by failing: eight parts have begun afresh, and the one that matters hasn't. Step 5 does the same as step 3 without the drive. Its cost is that the caretaker goes dark as well. For some minutes nobody knows whether the server is coming back, and if it doesn't, somebody has to drive there after all.

## Components, builds and tour

- **Categories:** cord, big switch, standby lamp, caretaker, caught hand, hidden switch, ten seconds.
- **Builds:** Off and on. Cords pulled by hand. The virtual order on a 15th-generation server.
- **Signature step:** `two-lamps-before-the-switch`
- **Question:** A server has been switched off and on, and its network card is still stuck. Why can that be? A: the card is broken for certain. B: part of it was never without power. C: the server was off too briefly. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- The big switch never reaches a part on standby power.
- The order never works while the server is running.
- After the virtual order the management chip is always among the parts that begin afresh.

## Open questions

- How long is a server really away after the virtual order? The eight minutes are made up. Dell names only the two minutes that iDRAC needs by hand.
- Which parts hang on standby power in a given model? Two of ten is a drawing and no count. The build should name one server and its cards.
- Does the BIOS setting stay on after it has been used once? If it does, every restart would take longer from then on. It wasn't read.
