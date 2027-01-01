# iDRAC shared network port: saves one cable for each server, and goes quiet together with the server it is there to help

- **Twin:** [`DellIDRACSharedPort/`](../DellIDRACSharedPort/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS3248T` is about a network of its own for the emergency entrance, with a switch and a cable for each. This one is about the wish to save exactly that.

## The idea

In each PowerEdge there is a second small computer, the iDRAC. It is on when the server is off, and with it one can see what is wrong from a distance and switch it on again. It has a network socket of its own. In a rack with twenty servers that makes twenty more cables and twenty more ports on a switch. In the settings there is a way to avoid it. The iDRAC can use the server's ordinary socket, and then one cable carries both. On every normal day there is no difference. The difference comes on the day one needs it. If the switch is broken, if somebody has made a mistake in its settings, or the cable is loose, the server can't be reached. That is when one would like to look in through the back door. But it was the same door.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Dedicated" uses the iDRAC's own socket, "LOM1" to "LOM4" one of the server's | read from Dell, summarised ([network settings](https://www.dell.com/support/kbdoc/en-us/000177212/idrac-user-guide)) |
| A second socket of the server can be named to step in. With "Dedicated" this can't be set | read in the same article |
| The server itself can't reach its own iDRAC over the shared socket if both are in the same VLAN, because the switch doesn't send a packet back where it came from | read from Dell, summarised ([article 000139059](https://www.dell.com/support/kbdoc/en-us/000139059)) |
| The way out is a VLAN of its own for the iDRAC on the same cable | read in the same article |
| On the C6520 and C6620 the iDRAC can drop off the network when the server is off. The shared socket then goes down to 10 or 100 megabits, and some switch ports can't go that slow | read from Dell, summarised ([article 000215514](https://www.dell.com/support/kbdoc/en-za/000215514/poweredge-c6520-c6620-&)). Dell calls it "working as designed" |
| Newer servers have the iDRAC's own socket as a rule | from memory |
| 20 servers with one network cable each | illustrative |

**Added up:** 20 servers with two cables each take 40 ports, with a shared one 20. That is nearly half of a switch with 48 ports, and 20 cables that nobody has to label. The loss is in no list. It is one single fault that now takes away both at once.

## The picture

No address of a picture was seen. Use a drawing of a house with one or two doors. Do not copy anything.

## The map

Twenty narrow houses stand side by side, and each is a server. **In each cellar burns a small light, even if the house is dark. That is the iDRAC.** On the left half of the picture each house has two doors, the front door and one to the cellar, and from them two paths lead to two different roads. **On the right half there is only one door, and behind it stairs lead up and down.** **At the end of the one road lies a tree, and no one gets to the houses on the right, not even to the cellar.** On the left one comes to the cellar by the other road. Below, two bars count the paths. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `door`. **Ledger:** 20 servers: server and iDRAC answer, only the iDRAC answers, neither answers. The total is 20 on every step.

| Step | What happens | Both / only iDRAC / neither | Ports in use |
|---|---|---|---|
| 1 | Each iDRAC has its own cable | 20 / 0 / 0 | 40 |
| 2 | All are set to share, and 20 cables come out | 20 / 0 / 0 | 20 |
| 3 | Five servers are switched off at night, on ports that can't go slow | 15 / 0 / 5 | 20 |
| 4 | In the morning a wrong setting takes the switch off the network | 0 / 0 / 20 | 20 |
| 5 | The same fault, with cables of their own and a second switch | 0 / 20 / 0 | 40 |

Step 2 makes the claim, and it is true: 20 ports less, and everything answers. Step 4 is the cost. The first column would be the same with either way of cabling. The other two have changed places.

## Components, builds and tour

- **Categories:** iDRAC, own socket, server's sockets, VLAN, stepping in, switch, second switch, energy saving, licence.
- **Builds:** A branch with two servers and a switch that is full. A hall with a network of its own for management. A sled server that is often switched off.
- **Signature step:** `the-same-door`
- **Question:** The iDRAC shares the server's network socket. The cable to it breaks. How does one now get to the iDRAC? A: as always, it has a way of its own. B: not at all over this cable, unless a second socket was named to step in. C: over the server. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- With one shared socket, a fault of the switch or the cable always leaves the middle figure at zero.
- With sockets of their own, a fault of the server's switch never silences an iDRAC.
- From the server's own system the shared iDRAC can't be reached without a VLAN.

## Open questions

- Does the socket that steps in help if it leads to another switch? It should, and then step 4 is milder for anyone who has two.
- Which of today's servers still offer sharing? With network cards on an OCP card instead of the board it may depend on the card.
- Does step 3 happen on other models as well? Dell's article names two.
