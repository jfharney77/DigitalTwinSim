# PowerSwitch sFlow: looks at one packet in 32,768, and that is enough to know who fills the line, but not who knocked

- **Twin:** [`DellSFlow/`](../DellSFlow/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsFabric` knows everything about each flow, because it made them up. The spec for `DellStormControl` counts packets and drops some. This one lets all of them pass and guesses.

## The idea

A switch passes on more in a second than anyone could write down. If you want to know whose traffic it is, there are two ways. You can copy everything, and for that you need a second line as thick as the first. Or you can do what is done before an election, and ask a few. The switch lets 32,767 packets go by, takes the next one, cuts off its first bytes, and sends them to a computer that keeps the count. It sounds careless. But if 700 of 1,000 such packets belong to the backup, then the backup is about 70 percent of the traffic, and one can say how far that may be wrong. It doesn't depend on how many went by. It depends on how many were looked at. So a busy line is known after half a minute, and a quiet one never quite. And one kind of question it can't answer at all. If somebody knocked at a door last night with 20 packets, then the chance that one of them was looked at is one in 1,600.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The sample rate is the number of packets passed over before one is taken. On OS10 it is 32,768 if nothing is set, and it can be 4,096 to 65,535 | read in Dell's guide to OS10 at a manuals site, summarised ([page 783](https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=783)) |
| 128 bytes of the packet are sent on if nothing is set. Besides, the switch sends its counters every 20 seconds | read in the same guide |
| On Dell's switches with SONiC the usual rate follows the speed: 1 in 10,000 at 10G, 1 in 100,000 at 100G. Dell advises leaving it alone. There can be two collectors | read from Dell, summarised ([article 000218295](https://www.dell.com/support/kbdoc/en-us/000218295/dell-networking-sonic-sflow-configuration)) |
| The accuracy depends on how many samples fall on the thing asked about, and not on all the packets | read at [sFlow.org](https://sflow.org/packetSamplingBasics/), summarised |
| For a share of 70%, the usual error is 1.96 times the root of 0.7 times 0.3, divided by the number of samples | from memory, ordinary statistics |
| A line of 10 Gb/s that is full, packets of 1,000 bytes, 70% of it backup | illustrative |

**Added up:** 10 Gb/s with 1,000 bytes a packet are 1.25 million packets a second. 1,000 samples need 32.8 million packets, or 26 seconds. The error is then 3 points, with 100 samples 9, and with 10,000 less than 1. Twenty packets are seen with a chance of 20 in 32,768, or 0.06%.

## The picture

No address of a picture was seen. Use a drawing of a river with a small sieve in it. Do not copy anything.

## The map

A broad stream of packets in two colours runs through a switch from left to right, too fast to count. **Above it a wheel turns with 32,768 teeth, and once in a turn a small hand comes down and takes one packet.** It cuts off a strip and lets the packet itself go on. **The strips fall into a tray, and beside the tray stands a bar in two colours with a blurred part in the middle. With every strip the blur gets narrower.** At the edge of the stream 20 packets in a third colour swim by. **The hand comes down far away from them, and the bar knows nothing about it.** Below, a second line shows what it would take to copy all of it: a pipe as wide as the stream. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ask-a-few`. **Ledger:** 100 percent of the traffic: surely backup, surely something else, can't yet be said. The total is 100 on every step.

| Step | What happens | Backup / something else / can't be said | Packets that went by |
|---|---|---|---|
| 1 | Nobody looks | 0 / 0 / 100 | 0 |
| 2 | 100 samples | 61 / 21 / 18 | 3.3 million |
| 3 | 1,000 samples | 67 / 27 / 6 | 33 million |
| 4 | 10,000 samples | 69 / 29 / 2 | 328 million |
| 5 | A stranger sends 20 packets | 69 / 29 / 2 | 328 million and 20 |

Step 3 makes the claim: after half a minute, and with one packet in 32,768, the answer is good enough to act on. Step 5 is the cost. The picture doesn't change, and it doesn't say that something is missing either.

## Components, builds and tour

- **Categories:** sample rate, strip of the packet, collector, counters, error, busy line, quiet line, rare visitor.
- **Builds:** OS10 with one rate for all. SONiC with a rate for each speed. A copy of everything to a second port, for comparison.
- **Signature step:** `one-in-32768-is-enough`
- **Question:** You want to know whether a certain computer sent a single message last night. The switch has recorded sFlow. Will you find it? A: surely. B: almost surely not. C: only if the line was busy. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Four times as many samples halve the part that can't be said, whatever the speed of the line.
- No packet is held up or dropped because of the sampling.
- The chance of finding a visitor grows with the number of the visitor's packets, and never with everybody else's.

## Open questions

- Is it exactly every 32,768th packet, or one at random with that average? The guide speaks of packets skipped. If it were exact, traffic with a steady beat could hide from it.
- The two switch systems of Dell differ widely at 100G: one in 32,768 against one in 100,000. Say which system is shown.
- What is lost if the switch takes more samples than its processor can send? The guide shows a counter for dropped ones, and no figure.
