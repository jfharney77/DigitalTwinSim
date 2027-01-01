# PowerSwitch spanning tree: holds a good cable back on purpose, so that the ring isn't a ring

- **Twin:** [`DellSpanningTree/`](../DellSpanningTree/README.md) · **Family:** network · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS5448F` makes two switches look like one so that no cable has to be held back. The spec for `DellStormControl` stands in the middle of the storm with a counter. This one sees to it that there is no storm, and pays with a cable.

## The idea

Three switches, and each is joined to both of the others. That is sensible, for if a cable breaks, there is another way round. But a network that is a ring has an illness. A question to everybody goes round, comes back, goes round again, and nothing in it ever grows old and dies. After a few seconds the lines are full of the same question. So the switches agree among themselves, without anyone's help, to leave one of the three cables unused. It is plugged in, its light is on, it would work at once. It carries nothing. If another one breaks, it is opened, and then it is suddenly the most important cable in the building. The odd thing is how they choose. They elect a head, and every switch keeps its shortest way to the head. If nobody has said who that is to be, the number decides that was printed on the switch in the factory. So the oldest box from the storeroom may become the head of the network.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On OS10 it is on if nothing is set, in the kind called RPVST+, which makes a tree of its own for each VLAN | read from Dell, summarised ([article 000317735](https://www.dell.com/support/kbdoc/en-us/000317735/smartfabric-os10-spanning-tree-protocol-mit-vlt?lang=en)) |
| The switch with the lowest number becomes the head. The number is a priority, 32768 if nothing is set, followed by the switch's own address | read in Dell's guide to spanning tree, summarised ([guide](https://www.dell.com/en-us/infohub/articles/dell-emc-spanning-tree-interoperability-reference-guide-1)) |
| Without it, a ring can cause a storm that cripples the network | read in the same guide |
| The old kind needs 30 to 50 seconds to get over a change, the newer about six, and milliseconds if a cable is plainly gone | read in the same guide |
| In Dell's own test the port that had been held back opened at once when the other failed | read in the same guide |
| Since each VLAN has its own tree, different VLANs can use different cables | read in the same guide |
| A port for a computer can be excused from the wait and then works about 30 seconds sooner | read in a copy of the guide to the S6100 with the older OS9, summarised ([page 820](https://www.manualslib.com/manual/1289224/Dell-S6100.html?page=820)) |
| In a pair with VLT it is still useful for ports outside the pair | read in the article |
| That switches with a lower address are often the older ones | from memory, and only a tendency |
| Three switches A, B and C, with three cables of 100 Gb/s | illustrative |

**Added up:** Three cables are 300 Gb/s, bought and paid for. One tree uses 200 of them. With two trees that hold back different cables, every cable carries something, but for each single VLAN it is still two out of three.

## The picture

No address of a picture was seen. Use a drawing of three islands with three bridges and a barrier on one. Do not copy anything.

## The map

Three islands lie in a triangle, and three bridges join them. **On one bridge stands a barrier. The bridge is whole, a lamp burns on it, and nobody crosses.** On one island a flag flies. **From every other island the shortest way to the flag is painted yellow, and the bridge that is on nobody's shortest way gets the barrier.** A button takes the barrier away. **Then a single messenger sets out, meets himself, and there are two, then four, until the bridges are black with them.** With another button the visitor breaks a bridge, and the barrier goes up. **On each island is a plate with a number, and if the visitor brings a small old island with a lower number, the flag moves there and the barrier to another bridge.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `barrier`. **Ledger:** 300 Gb/s in three cables: usable, held back, broken or drowned. The total is 300 on every step.

| Step | What happens | Usable / held back / gone | Cables from A to B |
|---|---|---|---|
| 1 | No tree, and somebody asks a question | 0 / 0 / 300 | drowned |
| 2 | One tree with A as its head. The cable from B to C is held back | 200 / 100 / 0 | 1 |
| 3 | The cable from A to C is torn, and the one held back opens | 200 / 0 / 100 | 1 |
| 4 | Mended, and half of the VLANs get C as their head | 300 / 0 / 0 | 1 for one half, 2 for the other |
| 5 | One tree, and an old switch behind C has the lowest number | 200 / 100 / 0 | 2 |

Step 2 makes the claim: a third of what was paid for stands still, and that is the service. Step 3 is what it is kept for. Step 5 has the same figures as step 2, and yet from now on everything between A and B goes the long way, because of a box that somebody wanted to try out.

## Components, builds and tour

- **Categories:** switch, cable, barrier, head, number, VLAN, question to all, port for a computer.
- **Builds:** One tree. Two trees. No tree, for five seconds.
- **Signature step:** `whole-lit-and-empty`
- **Question:** A cable is plugged in, both lights are green, and nothing goes through it. What is the most likely reason? A: it is broken. B: it is held back on purpose. C: it is the wrong kind. Answer: B.

## Tests that only this twin has

- The three figures add to 300 on every step.
- With a tree, there is never more than one way between two switches in the same VLAN.
- If any one cable breaks, all three switches still reach each other.
- The head is always the one with the lowest number, never the fastest.

## Open questions

- How does one see on OS10 which cable is held back, and which switch is the head? The command should be on the last step, and it wasn't read.
- What does OS10 do today if a strange switch with a lower number arrives? There are guards against it, and which are on by default wasn't read.
- In a pair with VLT the triangle disappears. The twin should end with that, since `DellPowerSwitchS5448F` begins there.
