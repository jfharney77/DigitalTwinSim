# Dell 100GbE SR1.2 transceiver: sends light both ways through each fibre, so the glass already in the building carries six links and not one

- **Twin:** [`DellTransceiver100GSR12/`](../DellTransceiver100GSR12/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellBreakoutCable100To25`](DellBreakoutCable100To25.md) splits one port into four. `DellPowerSwitchZ9432F` asks which transceivers the fans can cool. This one is about the fibres in the wall between two switches, and how many a link uses up.

## The idea

Between two rooms lies a bundle of twelve glass fibres. It was laid years ago, and laying a new one means opening ceilings. A usual 100-gigabit transceiver for short distances sends on four fibres and receives on four. That is eight of the twelve, and because its plug takes hold of the whole bundle, the other four are of no use to anybody. The bundle is taken by a single link. The SR1.2 does it with two fibres. Each one carries light in both directions at the same time, in two colours, so that they don't disturb each other. Then six links fit into the same bundle. The price is that both ends must speak the same dialect. Dell itself sells two transceivers that do this, they look alike, and they don't understand each other.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The SR1.2 has a double LC plug and uses light of 850 and 908 nanometres | read from a copy of Dell's optics sheet, summarised ([sheet of 2025](https://andovercg.com/datasheets/dell_EMC_Networking_Optics_Spec_Sheet-2025.pdf)) |
| It reaches 70 m on OM3 fibre, 100 m on OM4 and 150 m on OM5, and takes 3.5 W | read in the same sheet |
| The usual SR4 has an MPO-12 plug, 850 nm only, 70 m on OM3 and 100 m on OM4, and also 3.5 W | read in the same sheet |
| The SR4 can be split into four links of 25 Gb/s. For the SR1.2 no such thing is listed | read in the same sheet |
| The SR1.2 works only with another SR1.2, or with a certain 400 Gb/s transceiver that it can be a quarter of. With Dell's similar "BiDi" it does not work | read in the same sheet |
| $1,782.00 for the SR1.2, $1,500.00 for the SR4, $3,500.00 for the BiDi | read from Dell, summarised (US shop: [SR1.2](https://www.dell.com/en-us/shop/p/APD/407-BCXH/), [SR4](https://www.dell.com/en-us/shop/p/APD/407-BBWV/), [BiDi](https://dell.com/en-us/shop/networkingtransceiver100gbe-qsfp28-bidi-850-900nm-lc-duplex-mmf-customer-kit/apd/407-bbym/wifi-and-networking)), in copies from November and December 2026 |
| Fits, among others, the MX9116n, S4300-ON and Z9664F-ON switches and several servers | read on the SR1.2's page |
| The SR4 uses eight of the twelve fibres of its plug | from memory. It follows from four lanes in each direction |
| Bundles of twelve are common, and a small panel splits them into six pairs | from memory |

**Added up:** Twelve fibres are six pairs. With the SR1.2 that is 6 links, 600 Gb/s in all. With the SR4 it is one link of 100 Gb/s and four dark fibres. For one link both ends cost $3,564 against $3,000. The $564 more save ten fibres.

## The picture

Dell's address is `https://snpi.dell.com/snp/images/products/large/en-us~407-BCXH_v1/407-BCXH_v1.jpg`. The address comes from Dell's page; the picture was not looked at. Pair it with the transceiver in the drawing. Show it live from Dell (skill, step 8). Do not copy it.

## The map

On the left and on the right stands a switch, and between them is a wall that has been cut open. **In the wall lie twelve fibres side by side.** On each side of the wall is a panel. In the upper half of the picture a broad plug takes hold of all twelve, and light runs in eight of them, four to the right and four to the left. The remaining four are grey, and the broad plug covers them. **In the lower half six narrow plugs share them, and in each fibre two colours run towards each other.** **Beside it lie two transceivers that differ only in the lettering, and between them stands a small sign: not together.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `glass`. **Ledger:** 12 fibres in the wall: carrying light, dark and blocked, free for the next link. The total is 12 on every step.

| Step | What happens | Light / blocked / free | Links |
|---|---|---|---|
| 1 | One link with the usual SR4 | 8 / 4 / 0 | 1 |
| 2 | A second link is needed. There is no room for its plug | 8 / 4 / 0 | 1 |
| 3 | The SR4 is replaced by the SR1.2, and a panel splits the bundle into pairs | 2 / 0 / 10 | 1 |
| 4 | Five more links are added | 12 / 0 / 0 | 6 |
| 5 | One transceiver fails. The spare from the drawer is a BiDi, and the link stays dark | 10 / 2 / 0 | 5 |

Step 4 makes the claim: the wall was not touched, and it carries six times as much. Step 5 is the cost. The spare fits into the hole, the plug fits into the spare, and nothing happens.

## Components, builds and tour

- **Categories:** transceiver, plug, colours of light, fibres, fibre class, panel, spare part, switch port, reach.
- **Builds:** An old building with one bundle between two rooms. A new hall where fibres cost little and the SR4 is right, because it can also be split into four. A link of 130 metres on OM5 fibre, which the SR4 does not list.
- **Signature step:** `six-links-in-the-same-glass`
- **Question:** A bundle of twelve fibres lies between two rooms. How many 100 Gb/s links fit into it with a transceiver that uses each fibre in both directions? A: one. B: three. C: six. Answer: C.

## Tests that only this twin has

- The three figures add to 12 on every step.
- An SR1.2 link always uses exactly two fibres and an SR4 link always the whole bundle.
- A link carries data only if both ends are of the same kind.
- No link in the twin is longer than the sheet allows for its class of fibre.

## Open questions

- Does the link need error correction switched on at both ends? For the SR4 the sheet says that it works with and without. For the SR1.2 it says nothing.
- What does the switch show in step 5? Probably only "no link". A message that names the reason would change the step.
- The sheet was read from a reseller's copy. Before a build, the same figures should be found on a page of Dell's own.
