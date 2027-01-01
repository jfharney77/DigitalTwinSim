# Networking MXG610s: is a switch that says it is not one, so that sixty chassis fit into a network with 56 seats

- **Twin:** `DellNetworkingMXG610s` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellConnectrixDCX7` shows a server that logs in and may speak only to what it was zoned with. The spec for `DellPowerSwitchMX9116n` is about the Ethernet side of the same chassis. This one is about how many switches a storage network can bear at all.

## The idea

In a Fibre Channel network every switch has a number and every switch knows all others. That has a limit, and Brocade supports 56. It sounds like plenty until the servers come in chassis, each with switches of its own. Sixty chassis would need sixty seats in each of the two networks. So this module has a second way to behave, and it is delivered in it. As an "access gateway" it takes no number. Towards the core it looks like a server card with many addresses, and the servers behind it log in through it. The core sees sixteen servers and no switch. What it gives up is a will of its own. Without the core it can do nothing, not even for two devices that are plugged into the same module.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 16 ports inside for the servers. Outside 8 single ports and 2 that split into four. 32 Gb/s each, paid for in lots of eight | read in Dell's spec sheet at a reseller, summarised ([spec sheet](https://cdn.blueally.com/sanstorageworks/datasheets/poweredge/dell-networking-mxg610s-specsheet.pdf)) |
| Access Gateway is the mode it comes in. Some services of a full switch are missing in it | read from the same sheet |
| A chassis needs two of them, one for each network | read from Dell, summarised ([deployment guide](https://www.dell.com/en-us/infohub/articles/dell-poweredge-mx-networking-deployment-guide-1)) |
| A gateway takes no domain number, and adding more of them does not raise the count | read in Brocade's guide at Fujitsu, summarised ([Access Gateway guide](https://jp.fujitsu.com/platform/server/primergy/products/note/other/fos-810-accessgateway.pdf)) |
| Each server is tied to one way out. If that fails, it moves to another, and this is on by default | read from the same guide |
| 56 full switches in one network, or up to 300 gateways | read from Broadcom, summarised ([scalability guide](https://docs.broadcom.com/doc/SAN-Scalability-FOS9x-UG)) |
| Sixty chassis, and four switches in the core of each network | illustrative |

**Added up:** 56 - 4 = 52 chassis fit as full switches. 60 - 52 = 8 do not. As gateways the network has 4 numbers in use, however many chassis there are.

## The picture

The spec sheet has pictures of the module, and no address of one was seen. Pair the single ports, the two wide ports, the small management port and the handle. Show it live from Dell (skill, step 8). Do not copy it.

## The map

In the middle the core, four switches. Around it sixty chassis as small tiles, each with a line to the core. On the left **a board with 56 hooks, and a tag on each hook that is taken**. One chassis is drawn large, with sixteen servers and **the module, which wears either a tag or none**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `gateway`. **Ledger:** chassis: connected, not yet built, without a network. The total is 60 on every step. Beside it: numbers in use out of 56.

| Step | What happens | Connected / not built / without | Numbers |
|---|---|---|---|
| 1 | Every module is set up as a full switch. Forty chassis are running | 40 / 20 / 0 | 44 |
| 2 | The other twenty arrive. After twelve the board is full | 52 / 0 / 8 | 56 |
| 3 | All are set back to the gateway they came as | 60 / 0 / 0 | 4 |
| 4 | One way out of one module fails. Its servers log in again through another | 60 / 0 / 0 | 4 |
| 5 | One chassis loses all its ways to the core. A full switch would still have joined what is plugged into it. A gateway joins nothing | 59 / 0 / 1 | 4 |

Step 3 makes the claim: sixty switches more, and not one that the network has to know. Step 5 is the cost.

## Components, builds and tour

- **Categories:** ports inside and outside, optics, lots of ports, the two modes, numbers and names, which server goes which way, zoning in the core, the second network, other makers in the core.
- **Builds:** A bank with sixty chassis and a Cisco core, where the gateway also avoids the question whether two makers understand each other. A laboratory with one chassis, one array and no core, which needs the full switch.
- **Signature step:** `takes-no-seat`
- **Question:** You add ten chassis in gateway mode. How many numbers do they use? A: twenty. B: ten. C: none. Answer: C.

## Tests that only this twin has

- Chassis add to 60 on every step.
- Numbers in use never pass 56.
- In gateway mode the number of chassis does not change the count.
- With the core gone, no gateway connects two devices.

## Open questions

- Whether the module is still sold. It came in 2018, and a page of Dell's for the newest server in this chassis was found, but none for this module.
- The limit of 56 is what Broadcom supports. The rules of the protocol allow far more, and the page should name both and say which one counts.
- Servers with virtual machines log in many times. How many logins one way out can take is another limit, and the sum should be made for a real case.
