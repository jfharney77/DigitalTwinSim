# Connectrix DS-8820B: goes twice as fast with the newest optics, and those optics cannot talk to the oldest servers

- **Twin:** [`DellConnectrixDS8820B/`](../DellConnectrixDS8820B/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellConnectrixDS7710B` pairs two switches so that a SAN has two ways. `DellConnectrixDCX7` is about who may talk and who is too slow to listen. This one is about age: which generations can still speak to each other.

## The idea

A storage network lives longer than anything on it. In one rack there may be servers from four generations, at 16, 32, 64 and 128 gigabits. The new switch supports all four, as its data sheet says. But a port is as able as the small optical part in it, and each part knows three speeds: its own and the two before. The 128 part goes down to 32. A server at 16 finds no speed in common, and its light stays off. The 64 part goes down to 16 and cannot reach 128. So nobody can order one kind of optic for all. Somebody has to know what is at the other end of every cable, and the switch cannot tell them beforehand.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| One rack unit, 24 ports and up to 56, up to 128 Gb/s | read from Dell, summarised ([Connectrix switches](https://www.dell.com/en-us/lp/dt/storage-connectrix-switches)) |
| "A 128G optical transceiver can autonegotiate to 128G, 64G, or 32G" and "a 64G optical transceiver can autonegotiate to 64G, 32G, or 16G" | read from Broadcom, summarised ([Brocade G820, device overview](https://techdocs.broadcom.com/us/en/fibre-channel-networking/switches/g820-switch/1-0/device-overview-g820.html)) |
| A link runs at the highest speed that both ends know | read from the same page |
| The ports as such know 16, 32, 64 and 128. They grow from 24 by eights | read from Broadcom, summarised ([product brief](https://docs.broadcom.com/doc/G820-Switch-PB)) |
| 262 W with 28 of the 128 optics at half traffic, 336 with 56 | read from the same brief |
| The DS-8820B is Dell's name for the Brocade G820 | inferred from the same size, ports and speed. Dell's other models of this line are Brocade switches. To check with Dell before building |
| 48 cables: 8 storage ports at 128, 16 servers at 64, 16 at 32 and 8 at 16 | illustrative |

**Added up:** 8 + 16 + 16 + 8 = 48 cables, which is the switch with three of its four steps of eight added to the first 24.

## The picture

Dell's page has a table and no picture whose address was seen. Take the front view from Dell's product page once it is found, and pair the ports, the management port and nothing else. The optics are small and can be pointed at only in a close view. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The front of the switch with **56 openings, each holding an optic in one of two colours**. From 48 of them a cable runs to a device, grouped by age. On every cable stands **the speed that both ends settled on**, and a dark one is drawn in grey. Beside it, small, **a ladder with four rungs and two brackets of three**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `negotiate`. **Ledger:** cables by the speed they run at: 128, 64, 32, 16, dark. The total is 48 on every step.

| Step | What happens | 128 / 64 / 32 / 16 / dark |
|---|---|---|
| 1 | The new switch with 64 optics in every port. Everybody is connected, and the new storage runs at half its speed | 0 / 24 / 16 / 8 / 0 |
| 2 | All of them changed for 128 optics. The storage is at full speed, and eight servers have gone dark | 8 / 16 / 16 / 0 / 8 |
| 3 | Eight of the 64 optics go back in, for those eight servers | 8 / 16 / 16 / 8 / 0 |
| 4 | A year later the eight old servers are replaced by new ones, and their optics with them | 16 / 16 / 16 / 0 / 0 |
| 5 | A server at 32 reads from the storage at 128. Each cable keeps its own speed, and the server gets no more than 32 | 16 / 16 / 16 / 0 / 0 |

Step 2 makes the claim. Step 3 is what it costs: two kinds of optic, a list of which port has which, and eight ports of the fastest switch in the house at an eighth of its speed.

## Components, builds and tour

- **Categories:** optics and what each can speak, ports added by eights, generations of cards in servers, storage ports, links between switches, power with full ports, security, moving from an older switch.
- **Builds:** A hospital that adds one fast array to a network with servers from 2016. A new data hall where everything is bought in the same month and one kind of optic is right.
- **Signature step:** `three-speeds-back-no-further`
- **Question:** A server from 2016 has a 16G card. You plug its cable into a port with a 128G optic. What happens? A: it runs at 16. B: it stays dark. C: it runs at 32. Answer: B.

## Tests that only this twin has

- The five figures add to 48 on every step.
- Every speed is worked out from the two lists of speeds at its ends. None is typed in.
- No optic connects more than two generations back.
- Changing an optic changes one cable and no other.

## Open questions

- Whether Dell sells the 64 optics for this switch and supports 16G servers on it. Broadcom's pages say what works, and Dell's support list says what is allowed.
- Whether a dark port says why. If the switch names the cause, step 2 is found in a minute, and the page should show that message.
- Other makers sell optics with other brackets. The twin keeps to the two that were read.
