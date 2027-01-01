# PowerSwitch static bundle: trusts every cable that has a light on, and sends a quarter of the traffic to the wrong switch

- **Twin:** `DellStaticPortChannel` · **Family:** network · **Status:** proposed
- **Nearest twin:** The spec for `DellPortChannelMinLinks` shuts a bundle that has grown too weak. `DellLACPFallback` lets in a server that can't talk yet. `DellUplinkFailureDetection` puts out good lights when the way behind is dead. `PhysicsFabric` has a fault that reads green. Here the light is right and the cable leads to somebody else.

## The idea

Several cables can be joined into one thick line between two switches. There are two ways to agree on it. Either the switches talk to each other over each cable, all the time: are you still the one I think you are? Or somebody writes into both settings that these four belong together, and then nobody talks any more. The second way is simpler, and with very old devices it is the only one. It works as long as people plug in correctly. One evening a fourth cable is added. In the cabinet with its two hundred sockets it lands one place too far to the right and ends in another switch. The light comes on, because at the far end there is something. That is enough. The bundle has four cables now, and each gets its quarter. Three quarters of all conversations work. One quarter goes to somebody who doesn't know what to do with it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A static bundle has no way of exchanging anything with the other side. It "starts forwarding packets when one of its links comes up." | quoted from Dell, summarised ([article 000217739](https://www.dell.com/support/kbdoc/en-us/000217739)) |
| It is meant for devices that don't know the protocol LACP | read in the same article |
| With LACP the two sides exchange messages over every cable and keep finding out which ones belong together | read in the same article |
| On Dell's OS6 the two differ in one word, "mode on" or "mode active" | read from Dell, summarised ([article 000121399](https://dell.com/support/kbdoc/000121399/dell-networking-os6-%E2%80%93-konfigurieren-eines-statischen-oder-dynamischen-portkanals)) |
| Dell says to set up the bundle before the cables are connected, or traffic may suffer | read in the same article |
| A conversation always takes the same cable | from memory. `DellPowerSwitchS5448F` shows bundles at work |
| What a cable in the wrong switch does to the traffic | inferred from the way it works. Dell's articles describe no such case |
| 1,200 conversations | illustrative |

**Added up:** 1,200 conversations over three cables are 400 each, and over four they are 300 each. If one of four leads astray, 900 arrive and 300 don't.

## The picture

No address of a picture was seen. Use a drawing of four post chutes in a wall. Do not copy anything.

## The map

Two houses, and between them a wall with pipes. Letters slide through the pipes, and a clerk spreads them evenly. **Over each pipe is a lamp that is lit when the pipe is open at the far end, no matter where.** Three pipes end in the house across the way. **The fourth bends behind the wall and ends in the neighbor's cellar, and its lamp is lit like the others.** In the cellar there is a heap of letters. **On the clerk's desk lies a sheet with four numbers, written by hand, and the ink is years old.** Next to it lies a whistle that nobody uses. In the other drawing of the same picture the clerk blows it into each pipe and listens. Three whistles come back, and at the fourth there is silence or a strange tune, and the clerk puts a board in front of it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `a-lit-lamp-is-enough`. **Ledger:** the 1,200 conversations between the two switches: arrive, vanish, stand still. The total is 1,200 on every step.

| Step | What happens | Arrive / vanish / stand still | Cables in use |
|---|---|---|---|
| 1 | A static bundle of three good cables | 1200 / 0 / 0 | 3 |
| 2 | A fourth is plugged in and ends at the wrong switch. Its light is on | 900 / 300 / 0 | 4 |
| 3 | Somebody complains. The technician tests from their own desk, and it works | 900 / 300 / 0 | 4 |
| 4 | Both sides are changed to LACP. The bundle goes down for a moment | 0 / 0 / 1200 | 0 |
| 5 | They talk over each cable. The fourth doesn't answer properly and is left out | 1200 / 0 / 0 | 3 |

Step 2 makes the claim: more cables, all lights on, and a quarter less arrives. Step 3 shows why it takes so long to find. A conversation always takes the same pipe, so for one person everything fails every time and for three everything is always well. Both are telling the truth. Step 4 costs a moment in which nothing goes at all, and both sides have to be changed together, since one that talks and one that is silent don't make a bundle. After step 5 the cable is still wrong. But now it is an unused cable with a name in a list, and no longer a hole.

## Components, builds and tour

- **Categories:** house, pipe, lamp, clerk, sheet, whistle, board, neighbor's cellar.
- **Builds:** Static and correct. Static with a wrong cable. Talking, with the same wrong cable. One side talking and one silent.
- **Signature step:** `four-lamps-and-a-quarter-missing`
- **Question:** After a fourth cable was added to a bundle, a quarter of all people can't get through. All lights are on. What is likely? A: the switch is too weak. B: the new cable ends at the wrong place, and the bundle doesn't check. C: too many people are at work. Answer: B.

## Tests that only this twin has

- The three figures add to 1,200 on every step.
- A conversation keeps its cable for as long as the number of cables stays the same.
- A static bundle uses every cable that has a light.
- With talking on, no cable is used whose far end doesn't belong.

## Open questions

- What does the wrong switch do with the letters? It may drop them or hand them on by another way, and then things grow stranger and not simply less. The trace takes the simple case.
- Could the wrong cable also make a loop? Possibly, and other guards such as `DellStormControl` belong to that story.
- Dell's two articles are about SONiC and OS6. The same should be looked up for OS10 before a page names it.
- Are the shares really even? Real traffic isn't, and a quarter is the picture and not a measurement.
