# PowerSwitch port mirroring: copies a line into a port of the same speed, and a line is two lines

- **Twin:** [`DellPortMirroring/`](../DellPortMirroring/README.md) · **Family:** network · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** The spec for `DellSFlow` asks a few packets and reckons the rest. It says in one sentence that copying everything needs a second line. This one is about that second line, and why it has to be thicker than the first. `PhysicsFabric` drops packets that were on their way to somebody.

## The idea

Something odd is going on on a line, and someone wants to see every packet, not a sample. A switch can do that. It is told to send a copy of all that passes at port 1 to port 2 as well, and at port 2 stands a computer that writes everything down. Port 1 has 10 gigabits, port 2 has 10 gigabits, so it fits. It doesn't. A line of 10 gigabits carries 10 there and 10 back at the same time. The copy has only one way to go, from the switch to the computer, and that is 10. As long as the line is less than half full, nobody notices. When it gets busy, and that is usually the moment for which the whole thing was set up, the copy has holes. The line itself is fine, every packet arrives. But whoever reads the copy sees packets missing, and will swear that the network is losing them.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The direction can be set to incoming, outgoing or both | read from Dell, summarised, for the older OS9 ([article 000118038](https://www.dell.com/support/kbdoc/en-in/000118038/dell-networking-powerswitch-os9-poortbewaking-configureren?lang=en)) |
| A session has one destination port and can have several sources. All are on the same switch | read in the same article |
| The destination port must be free. It has no address and belongs to no VLAN | read in the same article |
| On OS10 a bundle of two cables can be the source. In a pair of switches each has to have its own session and its own listener, unless the remote kind is used | read in Dell's forum, summarised, a moderator's answer ([thread](https://www.dell.com/community/en/conversations/networking-general/port-mirroring-of-port-channel-s4148t/6800baf4d6362f7d56aaa421)) |
| A line of 100 megabits in both directions can bring 200 to the port that listens, and it can lose half of it. Short bursts are lost even below that | read in another maker's forum, summarised, from 2002 ([thread](https://community.cisco.com/t5/other-security-subjects/port-span-monitor-and-full-duplex-issue/td-p/105537)). It is arithmetic and holds for any switch |
| On eight models of the S4100 series, mirroring together with a VLT pair can bring the link between the two down. It comes back with a restart, and there is no lasting repair yet | read from Dell, summarised ([article 000228204](https://www.dell.com/support/kbdoc/en-uk/000228204/&)) |
| Dell advises for those models to leave mirroring off or to take an S5200 | read in the same article |
| A line of 10 Gb/s, equally busy in both directions | illustrative |

**Added up:** Both directions of a 10 Gb/s line are 20 Gb/s. At 50% load they are 10, and they just fit. At 80% they are 16, and 6 of the 16 are lost, which is 37.5% of the copy. A listener at 25 Gb/s takes all 20.

## The picture

No address of a picture was seen. Use a drawing of a road with two lanes and a camera that has one film. Do not copy anything.

## The map

A road crosses the picture with one lane to the right and one to the left, and on both run small packets in two colours. In the middle is the switch. **Above each packet a pale double comes loose, and all the doubles, from both lanes, go up one single ramp.** At the top of the ramp someone sits and writes. **As long as there are few, they slip in one after the other. When there are many, they push at the foot of the ramp, and some fall off at the side into a basket.** The road below doesn't notice anything. **On the writer's list there is a red gap for each one in the basket, and it looks just like the gap that a real loss would make.** Beside the ramp is a switch with three places: to the right, to the left, both. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `copy`. **Ledger:** 20 Gb/s, which is what the line can carry in both directions: copied, lost from the copy, not there or not asked for. The total is 20 on every step.

| Step | What happens | Copied / lost / not there | Lost on the line itself |
|---|---|---|---|
| 1 | A quiet morning, 3 there and 3 back | 6 / 0 / 14 | 0 |
| 2 | Half full, 5 and 5 | 10 / 0 / 10 | 0 |
| 3 | The busy hour, 8 and 8 | 10 / 6 / 4 | 0 |
| 4 | The same hour, only the incoming half is copied | 8 / 0 / 12 | 0 |
| 5 | The same hour, both halves, with a listener at 25 Gb/s | 16 / 0 / 4 | 0 |

Step 3 makes the claim: a third and more of the copy is gone, and not one packet of the line. Step 4 is whole and shows only one side of the talk. Step 5 is the cost: to watch a line of 10, a port of 25 must be kept free, and it can do nothing else.

## Components, builds and tour

- **Categories:** line, direction, double, ramp, basket, writer, session, free port.
- **Builds:** A listener as fast as the line. One that is faster. One that hears half.
- **Signature step:** `two-lanes-up-one-ramp`
- **Question:** The recording shows that every third packet is missing. Users have noticed nothing. What do you suspect first? A: a broken cable. B: the recording. C: the users. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- The last column is 0 on every step, whatever the copy does.
- Nothing is lost from the copy as long as both directions together are no more than the listener's port.
- One direction alone never loses anything at a port of the same speed.

## Open questions

- Does the switch count the doubles that it couldn't send? If so, the visitor could look it up, and the twin should show where. It wasn't read.
- Does a mirrored line stay wholly untouched on every model? The S4100 article shows a case in which mirroring did do harm, though in another way.
- The article on directions is for OS9. That OS10 has the same three is from memory.
