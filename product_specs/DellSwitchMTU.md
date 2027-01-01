# PowerSwitch MTU: lets every small packet through and drops the big ones without a word, at the one switch that nobody set

- **Twin:** [`DellSwitchMTU/`](../DellSwitchMTU/README.md) · **Family:** network · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsFabric` loses packets because a line is too full. The spec for `DellPortMirroring` loses copies. The spec for `DellBreakoutCable100To25` is about cables that don't fit. This one loses packets on an empty line, because they are too long.

## The idea

A packet on a network may usually have 1,500 bytes. For storage people like to take 9,000, for then there are six times fewer packets for the same data. It has to be allowed at every place on the way, on the server, at the array and at each port in between. If it is forgotten at one of them, something happens that looks like witchcraft. The server finds the array. The ping works. The sign-in works, the disk appears, one can see its name and its size. Then somebody writes a file, and everything stands still. All that went before was small. A switch is like a low bridge, and it neither shortens the lorry nor sends it back. It lets it vanish, and nobody is told. So a person looks for the fault for two days, at the array, at the server, at the cable. They test with a ping, and the ping, which is as small as a bicycle, comes back every time.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On OS10 the largest packet was 1,532 bytes if nothing was set, and since version 10.5.4.4 it is 9,216 | read from Dell, summarised ([article 000228459](https://www.dell.com/support/kbdoc/en-au/000228459/os10-mtu)) |
| After an update, ports that nobody ever set take the new figure | read in the same article |
| Most of Dell's switches can't cut a packet into pieces. Two series are named as exceptions, the S4200-ON and the S5148-ON | read in the same article |
| A VLAN takes the smallest figure found on it or on its members | read in the same article |
| Larger packets than allowed are dropped | read in the same article |
| PowerStore tests its own network. If a small ping works and one of full size doesn't, it raises an alarm. Dell says that a switch port on the way is then usually too small | read from Dell, summarised ([article 000124926](https://dell.com/support/kbdoc/000124926)) |
| PowerStore can ask the switch for the figure, but it can't know which of two that differ is the right one | read in the same article |
| On an ME5 a ping that must not be cut goes through up to 8,972 bytes and fails at 8,973 | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/powervault/ping-testing-jumbo-frames-not-behaving-as-expected/6b045e43328d50c45ea91b4c)). 28 bytes are the heads, from memory, and make it 9,000 |
| 1,000 MB of a file, on two ways through two switches | illustrative |

**Added up:** A packet of 9,000 bytes holds 8,960 of the file, and one of 1,500 holds 1,460. So 1,000 MB are 111,607 large packets or 684,932 small ones, 6.1 times as many. The two heads of 20 bytes each are from memory.

## The picture

No address of a picture was seen. Use a drawing of a low bridge with a bicycle and a lorry. Do not copy anything.

## The map

A server stands on the left and an array on the right, and two roads lead from one to the other, each under a bridge. **The bridges are the switches, and on each is written how high it is.** Bicycles, vans and lorries are on the way. **The bicycles pass under everything. The lorries pass under the high bridge. In front of the low one they simply become paler and are gone.** There is no wreck, no sign and no noise. **At the edge sits somebody with a bell who sends out a bicycle again and again, and it comes back every time, and each time they tick "road open".** Beside them lies a second bell, much larger, and it is dusty. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `low-bridge`. **Ledger:** 1,000 MB that have to go to the array: arrived in large packets, arrived in small ones, vanished. The total is 1,000 on every step.

| Step | What happens | Large / small / vanished (MB) | Small ping |
|---|---|---|---|
| 1 | Everything allows 9,000 | 1,000 / 0 / 0 | works |
| 2 | One of the two switches was exchanged, and nobody set the new one | 500 / 0 / 500 | works |
| 3 | The second one is exchanged as well | 0 / 0 / 1,000 | works |
| 4 | The server is set to 1,500 so that work can go on | 0 / 1,000 / 0 | works |
| 5 | Both switches are set right, and the server is set back | 1,000 / 0 / 0 | works |

Step 3 makes the claim, and the last column makes it too, for it is the same on every line. Step 2 is the nastiest, because half of it works. Step 4 is a real way out, and its cost is 6.1 times as many packets. In life the server would send the lost packets again and again. The twin shows only the first attempt.

## Components, builds and tour

- **Categories:** server, switch, port, VLAN, array, packet, small bell, large bell.
- **Builds:** Everything at 9,000. One place forgotten. Everything at 1,500.
- **Signature step:** `the-ping-works-and-the-file-does-not`
- **Question:** The array answers a ping, the disk is visible, and every copy hangs. What do you try next? A: another ping. B: a ping of 8,972 bytes that must not be cut. C: a new cable. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- The small ping works on every step.
- The way is as high as its lowest place, whatever is set at the others.
- No packet is ever cut into pieces in this twin.

## Open questions

- Does the switch count the packets that it dropped for being too long, and under what name? The visitor will ask, and it wasn't read.
- A switch on an old version and one on a new one have different figures without anybody having set anything. That follows from Dell's article, and it would make a good second scenario.
- With a router on the way, the sender can be told that a packet was too long. A plain switch sends no such message. That is from memory.
