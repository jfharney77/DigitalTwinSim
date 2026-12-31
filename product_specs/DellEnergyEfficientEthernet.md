# PowerSwitch Energy Efficient Ethernet: puts a port to sleep between two packets, and waking it takes longer than sending the packet

- **Twin:** `DellEnergyEfficientEthernet` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchN2248PX` counts the watts that a switch gives to others. The spec for `DellControlledTurbo` gives up a little speed for a steady time. `PhysicsFabric` works out queues on a full line. This one is about a line that is nearly always empty, and what it costs to be ready.

## The idea

Between a PC and a switch runs a cable, and on most days next to nothing goes over it. Still both ends are fully awake. They call to each other all the time, and say nothing, so that they don't lose step. That costs power, on every port, day and night. So one can let them sleep. When there is nothing to say, both ends lie down. If a packet comes, they get up, send it and lie down again. It sounds as if that must always pay. But lying down takes time, and getting up too. At one gigabit a large packet is on the line for 12 microseconds. Lying down takes 182, and getting up 16. During both the port uses nearly as much power as when it is awake. So with one packet now and then it pays splendidly. If a small packet comes ten times as often, it doesn't get to lie down between them at all, though the line is still nearly empty. And each packet that finds it asleep waits longer for the getting up than for its own journey.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A port that has nothing to send goes into a low-power idle. Both ends must be able to do it, and they agree on it when the link comes up | read in Dell's guide for OS10 10.4.0, summarised ([page 89](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591962?page=89)) |
| Under OS10 it is off by default | read in the same guide |
| On the N1100 it is a setting for each port, and the times for lying down and getting up can be set | read in Dell's guide for the N1100, summarised ([page 442](https://www.manualslib.com/manual/1285675/Dell-N1100-On.html?page=442) and page 443) |
| In Dell's PCs it is on in most models. Dell describes how to turn it off if the network makes trouble | read from Dell, summarised ([article 000134483](https://dell.com/support/kbdoc/en-uk/000134483/resolving-issues-with-energy-efficient-ethernet-eee-or-green-ethernet)) |
| At one gigabit: at least 182 microseconds to lie down and 16 to get up, against 12 for a packet of 1,500 bytes | read in a paper from the University of South Florida, summarised ([IEEE letter](https://cse.usf.edu/~kchriste/energy/ieeeCommLetter11_1.pdf)) |
| While it does so, the port draws nearly as much as when it is awake. Collecting packets into bunches is proposed as a remedy | read in the same paper |
| One thousandth of a second with one packet, or with ten | illustrative |

**Added up:** A thousandth of a second has 1,000 microseconds. One packet takes 12, lying down and getting up 198, and 790 are left for sleep. Ten packets spread evenly come every 100, and the 88 between them aren't enough for 198. In one bunch they take 120, and 682 are left.

## The picture

No address of a picture was seen. Use a drawing of two beds joined by a cable. Do not copy anything.

## The map

A cable runs across the picture, and at each end stands a bed with somebody in it. **As long as both are awake, they call "still here" to each other without a pause, and a small counter beside each bed turns.** **When there is nothing to say, both lie down, and the counter nearly stops.** **On the floor lies a long carpet with 182 stripes that leads to the bed, and a short one with 16 that leads away from it.** On the way, over either carpet, the counter turns as fast as ever. **A packet arrives and stands at the end of the bed until somebody is up. The packet itself is only 12 stripes long.** Then ten packets come, one behind the other, with a small gap each time. **Whoever wants to lie down gets as far as the carpet and has to go back.** Beside the bed stands a basket in which packets can be collected. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lie-down-get-up`. **Ledger:** 1,000 microseconds of one port: sending, awake or on the way with nothing to send, asleep. The total is 1,000 on every step.

| Step | What happens | Sending / awake for nothing / asleep | Longest wait of a packet, in microseconds |
|---|---|---|---|
| 1 | The function is off. One packet comes | 12 / 988 / 0 | 0 |
| 2 | It is on. One packet comes | 12 / 198 / 790 | 16 |
| 3 | It is on. Ten packets come, one every 100 | 120 / 880 / 0 | 0 |
| 4 | The same ten are collected and sent as a bunch | 120 / 198 / 682 | 916 |
| 5 | It is on, and nothing comes | 0 / 0 / 1,000 | none |

Step 2 makes the claim: nearly four fifths of the time is slept away, and the packet pays with a wait longer than its own journey. Step 3 is the surprise. The line is only 12% full, and the saving is nil. Step 4 brings it back and shows the cost plainly, for the first packet of the ten now waits nearly a thousandth of a second.

## Components, builds and tour

- **Categories:** bed, counter, call, long carpet, short carpet, packet, basket.
- **Builds:** Off. On at a quiet desk. On at a port with many small packets.
- **Signature step:** `the-carpet-is-longer-than-the-packet`
- **Question:** A port is 12% busy with small gaps between its packets, and Energy Efficient Ethernet is on. How much does it save? A: about 88%. B: perhaps nothing, because the gaps are too short. C: 12%. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- The port never sleeps in a gap shorter than both carpets together.
- With the function off no packet ever waits for the port to wake.
- If only one end can do it, neither lies down.

## Open questions

- How many watts does a port of a Dell switch save? No figure was found, so the twin counts time and not watts.
- Step 3 assumes that the port doesn't try in a gap that is too short. A real one may set out and turn back, and then the packets wait as well. The waiting time that can be set on the N1100 has to do with it.
- The times are the smallest ones in the standard, read from the paper. Dell's own defaults weren't in the pages that could be read.
