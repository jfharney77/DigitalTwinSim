# PowerSwitch LACP fallback: lets a server without an operating system in by one of its two cables, and chooses that cable only once

- **Twin:** [`DellLACPFallback/`](../DellLACPFallback/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS5448F` shows two switches that a server sees as one. The spec for `DellOS10ZeroTouch` is about a switch that sets itself up. Here it is the server that is new, and the switch won't let it in.

## The idea

Two cables from a server can be joined so that they act as one. For that, both ends talk to each other all the time, and the switch opens the pair only when it hears the right words. This is a good rule, since it keeps out a wrongly plugged cable. But a server fresh from the box has no operating system. It wants to fetch one through the network, and it can't say the right words, because the program that says them is in the system it wants to fetch. So the switch waits for the server, and the server waits for the switch. The way out is a little patience and then an exception. If the switch has heard nothing for 15 seconds, it opens one of the two cables and treats it as an ordinary one. The server gets its system, starts to speak, and the exception ends. The catch is the choice. The switch can't know by which cable the server is asking. It takes the one with the lowest number, and if that is the wrong one, it doesn't try the other.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A joined pair needs the other end to send LACP messages, and a server starting from the network can't send them, so the switch keeps the pair closed | read from Dell, summarised ([article 000184053](https://www.dell.com/support/kbdoc/en-ai/000184053/dell-emc-networking-os10-lacp-link-aggregation-pxe-boot-servers)) |
| With fallback a timer runs, 15 seconds if nothing else is set. After it one port of the pair is opened | read in the same article |
| The port with the lowest LACP priority value is taken, and between equals the one with the lowest name. With two switches in a pair and the same name on both, it is the switch with the lower system MAC address | read in the same article |
| The choice is made only once. A new one comes when all the cables of the pair go down and up again, usually through a cold start of the server | read in the same article |
| When the messages begin to arrive, the switch goes back to the ordinary rule by itself | read in the same article |
| It must be set on both switches of a pair, and only on an untagged VLAN | read in Dell's guide to OS10 at a manuals site, summarised ([page 171](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=171)) |
| From OS10 10.5.3.0 there is another function, LACP individual, that opens every port of the pair by itself. The two can't be used on the same pair | read from Dell, summarised ([article 000238082](https://www.dell.com/support/kbdoc/en-qa/000238082/dell-networking-os10-how-to-configure-lacp-individual)) |
| 40 new servers with two cables each. In three of them the cables are swapped, so that they ask by the other one | illustrative |

**Added up:** 40 servers with two cables are 80 cables. After 15 seconds 40 are open, one for each server. For 37 of them it is the right one. When all is done, all 80 are in use.

## The picture

No address of a picture was seen. Use a drawing of a door with two bells and a porter with an hourglass. Do not copy anything.

## The map

Below stands a server with nothing in it, only a small voice that asks for a system. **Two cables go up from it to a gate that has a listening ear. Beside the gate stands an hourglass for 15 seconds.** Behind the gate is a shelf with systems to fetch. **When the sand has run out, the left half of the gate opens, and the right half stays shut.** In a second picture the server has swapped cables. **Its voice comes to the right half, and the left half stands open with nobody there.** A label over the gate shows which cable has the lower number. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `first-words`. **Ledger:** 40 servers: no way in, in by one cable, in by both. The total is 40 on every step.

| Step | What happens | No way in / by one cable / by both | Cables carrying traffic |
|---|---|---|---|
| 1 | All 40 are turned on, and the switch waits for words | 40 / 0 / 0 | 0 |
| 2 | After 15 seconds the first cable of each pair is opened | 3 / 37 / 0 | 37 |
| 3 | 37 have their system and speak | 3 / 0 / 37 | 74 |
| 4 | The other cable is given a better number, and the three are started again | 0 / 3 / 37 | 77 |
| 5 | They have their system too | 0 / 0 / 40 | 80 |

Step 2 makes the claim: 37 servers get in without having said a word. Step 3 is the cost, because three are still waiting in front of the wrong half of the gate, and nothing happens until someone comes.

## Components, builds and tour

- **Categories:** joined pair, LACP messages, timer, chosen port, priority, network start, second switch, the newer function.
- **Builds:** One switch. Two switches joined by VLT, with the function set on both. The newer LACP individual, where both cables open.
- **Signature step:** `one-door-chosen-once`
- **Question:** The switch has opened one cable for a new server, but the server is asking by the other. What does the switch do after another 15 seconds? A: it opens the other. B: nothing. C: it opens both. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- Before the timer has run out, no server without a system has a way in.
- A server with swapped cables never gets in until its cables have all gone down and up again.
- As soon as a server speaks LACP, both its cables carry traffic.

## Open questions

- How long does the server ask before it gives up? If that is less than 15 seconds, the exception comes too late. No figure for a Dell server was read.
- With LACP individual both cables open, which would solve the swapped ones. Is there any reason left to use the older function on a switch with new software?
- The guide says that adding a port with a better number makes the switch choose again. Whether changing the number of a port that is already there does so without a cold start wasn't read, and step 4 assumes that it doesn't.
