# PowerSwitch N3208PX-ON: can power two hungry devices by itself and all eight with two bricks beside it

- **Twin:** `DellPowerSwitchN3208PX` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchN2248PX` has the same switch on two wall outlets and lets the outlet set the budget. This one gives the same figure on any outlet. What changes the budget is how many power bricks were ordered with it.

## The idea

This is a half-width switch with eight sockets, small enough to hang on a wall near the cameras and access points it feeds. Each socket is allowed to give a device 90 watts, the most the standard has. Eight of those are 720 watts, and the supply inside the case leaves 193 for devices. So the box in the picture, bought alone, runs two such devices and not eight. Dell's answer is outside the box: one or two power bricks that plug into the back and add 300 watts each. The switch stays small for people who need little, and the people who need all of it find room for two bricks as well.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Watts for devices: 193 with the inner supply, 493 with one external adapter, 793 with two. The same on high and low mains voltage | read from Dell, summarised ([PoE budgets](https://www.dell.com/support/manuals/en-us/networking-n3200-series/n3200-on_e3200-on_install_pub/poe-budget-specifications?guid=guid-20cfc11e-210e-4984-85ad-82e8110525d1&lang=en-us)) |
| Four 1 Gb/s sockets and four 5 Gb/s sockets, each up to 90 W, and two 10 Gb/s SFP+ ports. One fixed supply, one fixed fan | read from Dell, summarised ([introduction](https://www.dell.com/support/manuals/en-us/networking-n3200-series/n3200-on_e3200-on_install_pub/introduction?guid=guid-88da49e2-d1fe-4f6d-b7b8-7b2c2a12d82a&lang=en-us)) |
| The adapters sit in a holder. In a two-post rack, two of them take a second rack unit above the switch. The mounting parts are ordered separately | read from Dell, summarised ([external power adapter](https://www.dell.com/support/manuals/en-us/networking-n3200-series/n3200-on_e3200-on_install_pub/external-power-adapter?guid=guid-2693e3ea-aa88-4cd9-9782-4bf98338145a&lang=en-us)) |
| It can hang on a wall or a ceiling | read from the contents of the same guide |
| The inner supply is 320 W. The case is 11 inches wide | read from a dealer, summarised ([xByte](https://www.xbyte.com/products/n3208px-on/)) |
| Which device loses its power when the budget shrinks | inferred: the ones with the lowest priority. To check with Dell before building |
| Eight devices that each draw the full 90 W | illustrative. Most draw far less |

**Added up:** 320 less 193 leaves 127 W for the switch itself and for losses, if the dealer's 320 is right. At 90 W a device, 193 feeds two, 493 feeds five and 793 feeds all eight, with 73 to spare. The sockets can take in 4 + 20 = 24 Gb/s and the two ports up carry 20, so its way out is 1.2 to 1.

## The picture

- **Front:** [Dell's page](https://www.dell.com/support/manuals/en-us/networking-n3200-series/n3200-on_e3200-on_install_pub/introduction?guid=guid-88da49e2-d1fe-4f6d-b7b8-7b2c2a12d82a&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/n3200-on_e3200-on_install_pub/images/GUID-0A2A4B80-F3BA-4442-8FAD-AA6F78E75F1F-low.jpg).
- **Back:** the same page, [the picture](https://dl.dell.com/content/guides/public/Html/n3200-on_e3200-on_install_pub/images/GUID-C929B01A-250F-42F3-947B-ED16FD366F34-low.jpg).

The addresses come from Dell's page; the pictures were not looked at. The guide covers the whole series, so check first that these two show this model and not its full-width sisters. Pair the eight sockets, the two ports up, the mains inlet and the two inlets for adapters. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The case from above, front edge at the bottom: four slow sockets, four fast ones, two ports up. Behind them the switching chip, the part that feeds power into the cables, **the inner supply** and one fan. At the back edge **two inlets for adapters**. Beside the case, drawn to the same scale, **the two bricks**. Eight devices hang below the sockets. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `bricks`. **Ledger:** watts the eight devices ask for: given, refused. The total is 720 on every step. Beside it: devices running, and the budget.

| Step | What happens | Given / refused (W) | Running | Budget (W) |
|---|---|---|---|---|
| 1 | Eight 90 W devices plugged in, the switch still off | 0 / 720 | 0 | 0 |
| 2 | Mains on, inner supply only | 180 / 540 | 2 | 193 |
| 3 | One adapter added | 450 / 270 | 5 | 493 |
| 4 | A second one | 720 / 0 | 8 | 793 |
| 5 | Somebody pulls one adapter out to use its socket. The switch stays up, and so does its network | 450 / 270 | 5 | 493 |

Step 4 makes the claim. Step 5 is the cost: the watts now live in two extra bricks with cords of their own, and three devices go dark because of a plug that is not on the switch.

## Components, builds and tour

- **Categories:** supply and adapters, power classes, sockets by speed, ports up, mounting on wall, ceiling or rack, noise from one fan, which device goes first, operating system, the larger sisters.
- **Builds:** A shop with three access points and four small cameras, about 25 W for the hungriest, which never needs a brick. A meeting floor with four 90 W screens and four fast access points, which needs both, a shelf for them and three sockets on the wall.
- **Signature step:** `the-bricks-are-the-budget`
- **Question:** The switch has eight sockets, each good for 90 W. You buy only the switch. How many 90 W devices run? A: eight. B: four. C: two. Answer: C.

## Tests that only this twin has

- Given and refused add to 720 W on every step.
- Devices running is the budget divided by 90, rounded down, and never more than eight.
- The budget is 193 plus 300 for each adapter, and changing the mains voltage does not change it.
- Pulling an adapter never turns the switch itself off.

## Open questions

- Whether the switch keeps its own power when the inner supply fails and an adapter is still connected. If it does, a brick is also a spare, and the twin gains a step.
- The rating of an adapter. Dell's budget rises by 300 W, and what is printed on the brick was not found.
- One dealer lists two hot-plug supplies for this model. Dell's guide says one fixed supply, and the spec follows Dell.
- Whether Dell still sells it. A dealer shows limited stock, and no shop page of Dell's was seen.
