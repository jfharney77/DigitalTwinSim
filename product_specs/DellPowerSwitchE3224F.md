# PowerSwitch E3224F-ON: reaches the gatehouse that copper can't, and brings it no electricity

- **Twin:** [`DellPowerSwitchE3224F/`](../DellPowerSwitchE3224F/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchE3200` starts up a switch of the same series and names this model in its list, no more. `DellPowerSwitchN2248PX` counts the watts that a switch sends along with the data. Here there are none to count, and that is the point.

## The idea

An ordinary network cable of copper carries data and, if wanted, the electricity for a camera or a telephone. But it ends after a hundred metres. This switch has 24 sockets that take glass fibre and none that take copper. With the right plug in them, light runs for ten kilometres. So the gate, the pump house and the far car park all come onto the same network. What light can't do is feed a camera. On paper every building is connected, and most of them stay dark until an electrician has been there. And afterwards each of them hangs on its own fuse. When the current fails at the gate, the camera at the gate is off, just when somebody would like to look through it. The cameras by the main house, on their short copper cables, go on running from the battery in the cellar.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 24 sockets for 1 Gb/s over fibre, four for 10 Gb/s and two for 100 Gb/s at the back | read from Dell, summarised ([series sheet](https://www.delltechnologies.com/asset/en-ca/products/networking/technical-support/dell-powerswitch-e3200-specsheet.pdf)) |
| No power over the cable. Two sisters in the series can do it, with 30 and 90 watts a socket, over copper | read on the same sheet |
| One supply of 550 watts, a second one as an option. 230 watts at most | read on the same sheet |
| Listed by Dell without a price | seen in [Dell's shop](https://www.dell.com/en-us/shop/ipovw/networking-e3224f-on), in a copy from 2026-10-17 |
| The older name is N3224F-ON | inferred. The sheet of Dell products that this work follows has that name, and Dell's manual covers both series together |
| Dell's plug for 10 km costs 730 dollars. One for 550 m also exists | read in [Dell's shop](https://www.dell.com/en-us/shop/dell-networking-transceiver-sfp-1000base-lx-1310nm-wavelength-10km-reach/apd/407-bboo/networking), in a copy from 2026-11-27, and from the title of another offer. The price of the shorter one was not read |
| Copper ends after 100 metres | from memory of the standard |
| 24 outposts, six of them near the house | illustrative |

**Added up:** 24 outposts, of which six are near and 18 far, so 18 of the 24 sockets are in use. Each line needs a plug at both ends, which makes 36. At 730 dollars each that is 26,280 dollars before anybody has dug a trench. With the shorter plug it should be much less.

## The picture

Dell's shop shows the plug at `https://snpi.dell.com/snp/images/products/large/en-us~407-BBOO/407-BBOO.jpg`. The address comes from Dell's page; the picture was not looked at. No address was seen for the switch itself. Pair it with a drawing of the grounds. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A site from above, with a main house in the middle and **a dotted circle of a hundred metres around it**. Inside the circle are six cameras, joined to the house by brown lines. **Outside it lie 18 more, joined by thin bright lines.** **On each of the brown lines a small flash of lightning travels along with the data. On the bright ones there is only the data.** **At each far outpost stands a box with a socket, drawn empty until the electrician has been.** In the cellar of the house are the switch, a second switch for the copper, and a battery. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `reach`. **Ledger:** the 24 outposts: working, connected but without power, not connected. The total is 24 on every step.

| Step | What happens | Working / no power / not connected | Fed from the house |
|---|---|---|---|
| 1 | Nothing has been laid yet | 0 / 0 / 24 | 0 |
| 2 | Copper goes to all that lie within a hundred metres | 6 / 0 / 18 | 6 |
| 3 | Fibre goes to the other 18. Nobody is out of reach any more | 6 / 18 / 0 | 6 |
| 4 | An electrician has put in 14 sockets. Four outposts are still waiting | 20 / 4 / 0 | 6 |
| 5 | The current fails in the street by the gate | 19 / 5 / 0 | 6 |

Step 3 makes the claim, and shows its limit in the same row: every outpost has a line, and not one more camera is running than before. Step 5 is the cost that stays. The six near ones have not even noticed.

## Components, builds and tour

- **Categories:** switch, fibre sockets, plugs, glass fibre, copper cable, second switch with power, battery, sockets on the spot, cameras, trenches.
- **Builds:** A works site with a fence of two kilometres. A school of four buildings, where the shorter plug is enough. An office, where everything is near and this is the wrong switch.
- **Signature step:** `a-line-and-no-light`
- **Question:** A camera three kilometres away gets a fibre from this switch. What else does it need? A: nothing. B: electricity on the spot. C: a second fibre for power. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step.
- No copper line in the twin is longer than 100 metres.
- An outpost on fibre never works without a socket of its own.
- A failure of the current at one outpost never touches one that is fed from the house.

## Open questions

- What does the plug for 550 metres cost? It decides whether the sum above frightens anybody for good reason.
- Which cameras take a fibre directly? Most need a small converter at the far end, and it needs current too. The twin leaves it out so far.
- Are there cables with fibre and copper wires for power in one? They exist, and with them the idea has an exception.
