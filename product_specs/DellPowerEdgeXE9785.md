# PowerEdge XE9785: stands ten units tall so that air can cool it, and leaves half the rack empty because the power has run out

- **Twin:** [`DellPowerEdgeXE9785/`](../DellPowerEdgeXE9785/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeXE9785L` puts the same eight graphics chips into three units with liquid, and is about how they are wired together. `DellPowerEdgeXE9780` is about where the network ports sit. This twin steps back and looks at the whole rack.

## The idea

A server with eight of the largest graphics chips can be cooled with air if there is enough air. That takes big heat sinks and twenty fans, and so it takes height, ten units where the version with liquid needs three. That sounds like a waste of room. But put it into an ordinary computer room and count. Two of them, and the rack has used all the power the room gives it. Half the rack is still empty and will stay so. The height that was the price of air costs nothing here, because it would have been empty anyway. It begins to cost on the day the room gets more power, and then the other version pulls ahead.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 10 units high, with 8 AMD MI355X of 1,400 W each, or 8 NVIDIA B300 of 1,100 W | read from Dell, summarised ([technical guide](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9785-technical-guide.pdf)) |
| 15 fans for the graphics chips and 5 for the processors. One may fail | read from the same guide |
| 12 power supplies of 3,200 W, of which six can carry it all | read from the same guide |
| 172.3 kg with the AMD chips | read from the same guide |
| Two EPYC 9005 with up to 192 cores each | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785)) |
| The version with liquid is 3 units high, in a rack of another width | read in the README of `DellPowerEdgeXE9785L` |
| What the whole server draws | not found. The twin uses 15 kW: 11.2 for the graphics chips, 1.0 for two processors and 2.8 for everything else, fans included |
| A rack of 42 units, 2 of them for switches, in a room that gives 35 kW to a rack | illustrative. Many rooms give less |

**Added up:** 8 x 1,400 = 11,200 W. Six supplies give 19,200 W, so 15 kW fits. Two servers draw 30 kW, a third would make 45. In units: 20 + 2 + 20 = 42. Four servers would draw 60 kW and weigh 689 kg without the rack.

## The picture

- **Front:** [Dell's page](https://www.dell.com/en-us/shop/ipovw/poweredge-xe9785), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-enterprise-products/enterprise-systems/poweredge/xe9785/media-gallery/server-xe9785-silver-gallery-1.psd?fmt=pjpg&pscan=auto&scl=1&hei=402&wid=442&qlt=100,1&resMode=sharp2&size=442,402&chrss=full).

The address comes from Dell's page; the picture was not looked at. Pair the wall of openings for air, the drives and the processor part. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A rack from the front with its 42 units numbered. **Beside it stands a second scale of the same height, for kilowatts.** Each server that goes in raises both, and **the scale for power reaches its top when the one for height is in the middle**. Inside one server the way of the air: drives, graphics chips with sinks as tall as a hand, fans. At the edge, small, the version with liquid and the pipe that it needs. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fill`. **Ledger:** the 42 units of the rack: servers, switches, empty. The total is 42 on every step. The kilowatts are shown beside it.

| Step | What happens | Servers / switches / empty |
|---|---|---|
| 1 | A new rack with its two switches. 0 of 35 kW | 0 / 2 / 40 |
| 2 | The first server, lifted in with a machine. 15 kW | 10 / 2 / 30 |
| 3 | The second. 30 kW | 20 / 2 / 20 |
| 4 | There is room for the third and no power for it. It goes back into its box | 20 / 2 / 20 |
| 5 | A year later the room gives 65 kW and moves the heat of it. Two more go in, and now the height is what ends it. 60 kW | 40 / 2 / 0 |

Step 4 makes the claim. A server of three units would have come no further in this room. Step 5 is the cost of air: at 60 kW the rack is full with 32 graphics chips, and the version with liquid would have used a third of the height for them.

## Components, builds and tour

- **Categories:** graphics chips, heat sinks, fans, supplies, processors, rack, power for the rack, room air, floor.
- **Builds:** A university with an ordinary computer room and no pipes in it. A new hall that is built for liquid, in which this version makes no sense.
- **Signature step:** `room-but-no-power`
- **Question:** A rack gives 35 kW and has 42 units. A server needs 10 units and 15 kW. How many fit? A: 4. B: 3. C: 2. Answer: C.

## Tests that only this twin has

- The three figures add to 42 on every step.
- The number of servers is the smaller of what the height allows and what the power allows.
- No step draws more than the room gives.
- With servers of half the height, steps 1 to 4 still end with two of them.

## Open questions

- What does Dell's calculator give for a full load? The 2.8 kW for fans and the rest are our estimate, and the fans could take more.
- How many does Dell itself put into a rack, and does the floor carry four?
- How warm may the room be? Dell names 10 to 35 degrees, and exceptions for the largest parts are likely.
