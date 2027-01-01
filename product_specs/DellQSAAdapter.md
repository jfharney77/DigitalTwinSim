# Dell QSA adapter: lets a small plug into a large port, and puts three quarters of the port to sleep

- **Twin:** [`DellQSAAdapter/`](../DellQSAAdapter/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellBreakoutCable100To25`](DellBreakoutCable100To25.md) splits a port into four and is about the one plug they share. [`DellTransceiver10GBaseT`](DellTransceiver10GBaseT.md) turns a cage for fibre into a copper socket. This one is about what stays empty.

## The idea

A new switch has large ports, for 100 gigabits. In the cupboard next door there is still a device with a small plug: a firewall, a clock, an old storage box, a line to the building across the road. The two don't fit together. For 265 dollars there is a metal sleeve that does it. It is as large outside as the port, and inside it has room for the small plug. It converts nothing. A large port is four lanes side by side, and the sleeve passes one through and leaves the other three unconnected. The device doesn't mind. The switch does, for a port with one lane in use is a full port. If one does that four times, half of a small switch is used up for as much traffic as a single port could carry.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "QSA Adapter, QSFP+/QSFP28 to SFP/SFP+/SFP28 for select optics only", $265 | read from Dell, summarised ([product page 407-BBZL](https://www.dell.com/en-us/shop/transceivers/apd/407-bbzl/wifi-and-networking)), in a copy from 2026-12-28 |
| It is listed for about a dozen PowerSwitch models, among them the S5232F and the Z9664F | read on the same page |
| In NVIDIA's adapter of the same kind one of the four lanes is connected and the other three are not | read from NVIDIA, summarised ([product brief](https://network.nvidia.com/pdf/prod_cables/PB_MAM1Q00A-QSA28_QSFP28_to_SFP28_Adapter.pdf)). That Dell's works in the same way is inferred from the plugs |
| That one passes 25, 10 or 1 gigabit and needs 0.1 W at most | read in the same brief |
| Which modules "select optics" are | not known. Dell's page doesn't say |
| A breakout cable makes four ports of 25 out of one of 100 | taken from the spec for the breakout cable |
| Eight ports of a switch, four of them taken by links to other switches | illustrative |

**Added up:** Eight ports have 32 lanes. Four links of 100 use 16. Four adapters use 4 and leave 12 dark, and the switch is full with 20 of 32 lanes in use. A breakout cable carries the same four devices on 4 lanes of a single port, and three ports stay free. Four adapters cost $1,060.

## The picture

`https://snpi.dell.com/snp/images/products/large/en-us~407-BBZL_v2/407-BBZL_v2.jpg`

The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the lanes. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The front of a switch with eight ports, each drawn as a gate with four lanes side by side. **In four of the gates light runs in all the lanes.** In front of the fifth lies the sleeve, cut open. **Inside it one lane goes through, and the other three end at a wall.** Behind it the small plug sits in the middle of the large opening like a bicycle in a lorry's bay. **Over the gate hangs the same sign as over the full ones: taken.** On the right, for comparison, a cable with four ends hangs from a single gate, and all its lanes are lit. A line leads out of the picture to a building a long way off, and to that one only the sleeve can reach. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `lanes`. **Ledger:** 32 lanes in eight ports: in use, dark behind an adapter, free. The total is 32 on every step.

| Step | What happens | In use / dark / free | Ports still free |
|---|---|---|---|
| 1 | Four links to other switches | 16 / 0 / 16 | 4 |
| 2 | A firewall with a small plug gets an adapter | 17 / 3 / 12 | 3 |
| 3 | Three more devices follow, each with one | 20 / 12 / 0 | 0 |
| 4 | A ninth cable arrives, and there is no place for it | 20 / 12 / 0 | 0 |
| 5 | The four small devices move to one breakout cable | 20 / 0 / 12 | 3 |

Step 2 makes the claim: a device that doesn't fit is on the network, and one lane has cost four. Step 4 is where it hurts. Twelve lanes are dark and none is free. Step 5 works only if all four devices are within reach of the cable's ends. For the building across the road the sleeve remains the right answer.

## Components, builds and tour

- **Categories:** port, lanes, sleeve, small module, breakout cable, port settings, distance, list of permitted modules.
- **Builds:** One old firewall on a new spine switch. A small switch that is half full of adapters. A line of ten kilometres that needs a small module.
- **Signature step:** `one-lane-costs-four`
- **Question:** A 100-gigabit port holds an adapter with a 25-gigabit module. How much more can that port carry for another device? A: 75 gigabits. B: 25. C: nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 32 on every step.
- Each adapter makes exactly three lanes dark.
- A port with an adapter is never counted as free.
- Replacing four adapters by one breakout cable leaves the first figure as it is.

## Open questions

- Must the port be set to the lower speed by hand, and do its neighbours have to follow? On some switches ports change speed only in groups, and then an adapter costs even more.
- Which small modules does Dell allow in it? The name says "select", and someone who buys the wrong one has two parts that fit and don't work.
- Is anything known about modules for longer distances, which get warmer? One of these would be the best reason to buy the sleeve.
