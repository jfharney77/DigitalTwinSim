# PowerCool eRDHx: lets a rack breathe its own warm air in a circle, and so gets by without cold water

- **Twin:** [`DellPowerCoolERDHx/`](../DellPowerCoolERDHx/README.md) · **Family:** facility · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIR7000` has this door as one part of its loop, where it catches what the cold plates leave over. It shows that the heat adds up. It does not ask why the door has to be closed, and that is the idea here.

## The idea

A cooler in the back door of a rack is an old invention. The hot air of the servers passes through it on its way into the room. For the room to stay at 25 degrees, the air has to come out at 25, and for that the water must be colder still, around 20. Somebody has to make that water, with a chiller. Dell closes the rack instead. The air goes round inside and never meets the room, so it need not be as cool as people like it. It settles at what servers just bear, near 40 degrees. Air that warm can give its heat to water of 34, and a cooling tower on the roof supplies that nearly everywhere. The price is that the rack is alone with its air. If the door stops, no room is there to help out.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to 80 kW from one rack, with water at 36 °C and air at the servers in ASHRAE class A3 | read from Dell, summarised ([integrated racks](https://www.dell.com/en-us/infohub/articles/dell-integrated-rack-scalable-systems-simplified-reliable-efficient-liquid-cooling-for-modern-data-centers), stored copy of 2026-12-27) |
| Closed on all sides. Fans send the cooled air back to the front | read from the same page |
| Ordinary rear doors need water of 20 °C from a chiller. This one takes 32 to 36 °C, and a cooling tower is enough | read from the same page |
| Up to 60% less energy for cooling, compared with water of 20 °C | read from the same page. A claim by Dell |
| "Up to 8 dense AI servers per rack versus about 2 in air-cooled racks" | read from Dell, summarised ([blog](https://www.dell.com/en-us/blog/cut-ai-cooling-costs-with-dell-powercool-erdhx/)) |
| Class A3 allows air of up to 40 °C | from memory |
| 8 kW of heat for each server, 20 degrees warmer air behind it, a cooler that gets 80% of the way to the temperature of the water, and a room that takes 16 kW from a rack | illustrative |

**Added up:** with water of 34 °C the air in the circle settles where the cooler takes out just what the servers put in: 20 = 0.8 x (inlet + 20 - 34), so the inlet is at 39 °C. An open door with the same water and a room of 25 °C takes 0.8 x (45 - 34) = 8.8 of the 20 degrees, or 44% of the heat.

## The picture

- **The rack from the front:** [Dell's page](https://www.dell.com/en-us/shop/servers/sf/poweredge-power-cooling-servers), [the picture](https://i.dell.com/is/image/DellContent/content/dam/documents-and-videos/dv2/events/en/fy26/dell-technologies-world/shared-assets/imagery/press-releases/dell-ai-factory/dell-enclosed-rear-door-heat-exchanger-perspective-front-far.png?fmt=jpg&wid=3840&hei=2160).
- **The door with the fans open:** [the same page](https://www.dell.com/en-us/shop/servers/sf/poweredge-power-cooling-servers), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/page-specific/category-pages/server/dell-ai-factory-erdhx-fan-access-door-open-rear-door-heat-exchanger-944x560-png-lp-us-carousel-1900x600-png.jpg?fmt=jpg&wid=1900&hei=600).

The addresses come from Dell's page; the pictures were not looked at. Pair the front, the fans and the small screen at the back. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The rack from the side, cut open. Servers in the middle, the cooler behind them, **a passage at the side through which the air returns to the front**. The air is drawn as **a band that is orange behind the servers and yellow in front of them, and closes on itself**. Outside stands a person in a room with a thermometer. A pipe goes to the roof. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `circle`. **Ledger:** the 64 kW of eight servers: taken by the water, given to the room, servers that must stay off. The total is 64 on every step.

| Step | What happens | Water / room / off | Water, °C |
|---|---|---|---|
| 1 | An open rack. The room can take two servers | 0 / 16 / 48 | none |
| 2 | An ordinary door with a chiller behind it. The air leaves the door as cool as the room | 64 / 0 / 0 | 20 |
| 3 | The chiller is switched off to save power. The door catches 44%, and the room allows three servers | 10.6 / 13.4 / 40 | 34 |
| 4 | The closed rack with the same warm water. Inside it is 39 °C at the servers, in the room 25 | 64 / 0 / 0 | 34 |
| 5 | The fans of the door fail. The air stands still, and the servers have to stop | 0 / 0 / 64 | 34 |

Steps 3 and 4 make the claim together, with the same water. Step 5 is the cost.

## Components, builds and tour

- **Categories:** cooler, fans, passage for the air, leak sensors, screen, the rack's controller, water and valves, tower or chiller, servers that bear 40 °C, cold plates for those that make more than air can carry.
- **Builds:** An old hall with a weak air conditioner and one new rack. A new hall with liquid on the chips, where the door takes the last fifth.
- **Signature step:** `warm-water-is-enough`
- **Question:** Why can the closed rack use water of 34 degrees? A: it has more fans. B: its air need not suit the room. C: the water flows faster. Answer: B.

## Tests that only this twin has

- The three figures add to 64 on every step.
- The air at the servers follows from the balance and is not typed in.
- Below 40 °C at the servers the closed rack gives nothing to the room.
- With warmer water the inlet rises by the same number of degrees.

## Open questions

- What the door does when a fan or the water fails. Dell's page says nothing about spares.
- Dell's blog names two dates for the start of sales, December 2025 and April 2026.
- At 36 °C the sum above gives 41 and not 40, so Dell's cooler is better than the one assumed here or the rise is smaller.
