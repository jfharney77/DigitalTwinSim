# PowerEdge 4820 Rack Enclosure: holds six servers more, and doesn't get through the door standing up

- **Twin:** `DellPowerEdge4820Rack` · **Family:** facility · **Status:** proposed
- **Nearest twin:** `DellPowerRack` arrives finished from the factory. The spec for `DellPowerEdgeXE7100` weighs a full rack on its wheels. Here it is neither work nor weight, but 24 centimetres.

## The idea

A rack of the usual height has 42 places. This one has 48 on the same floor. In a computer room where every square metre is paid for each month, that is a seventh more for nothing. The usual rack has another virtue that nobody mentions: it is just under two metres high, and an ordinary door is just over. It can be filled where the van stops and rolled to its place. The tall one can't. It is 24 centimetres higher than the door. So whoever has filled it takes all the servers out again, lays the empty cabinet almost flat, carries it through, stands it up and puts everything back by hand. It happens once, or each time the room moves. The six places are there every day. It is a good bargain for people who measured the door first.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 48 places, 2,273 mm high, 605 wide, 1,070 deep, 143 kg empty | read from Dell, summarised ([rack guide](https://si.cdn.dell.com/sites/doccontent/shared-content/data-sheets/Documents/Rack_Guide_v20.pdf)), in a copy from 2026-12-11 |
| The 42 version is 1,999 mm high and weighs 135 kg | read in the same guide |
| Both may carry 2,500 pounds standing | read in the same guide |
| In its packing for the road, the tall one is 2,430 mm in its longest measure | read in the same guide |
| Neither guide nor page says anything about doors | read in both |
| Dell's shop now shows racks under the name NetShelter SX with 42 and 24 places | read from Dell, summarised ([shop](https://www.dell.com/en-us/shop/povw/rack-enclosures)), in a copy from 2026-11-13. So this model may be off sale. A NetShelter with 48 places was listed there as an offer of its own |
| An ordinary door in the United States is 80 inches high, which is 2,032 mm | from memory |
| 48 servers of one place each | illustrative |

**Added up:** The door leaves 33 mm over the smaller rack, and the tall one is 241 mm too high. A tilted cabinet first gets higher. At 45 degrees its highest point is at 2,364 mm. Only at 62 degrees is it at 2,012 and fits. That is nearly lying down. Six more places on 42 are 14 percent.

## The picture

No address of a picture was seen for this model. Draw both racks beside a door, to scale. Do not copy anything.

## The map

**A wall with a door in it, drawn exactly to scale, and in front of it two racks side by side with a line at the height of the door.** One ends a hand's breadth under the line, and **the other goes above it.** To the left is the van, and to the right the computer room with squares on its floor, each with a price. **Between them stand trolleys.** **The tall rack can be tilted with the mouse, and an arc shows where its upper corner goes.** Over the room hangs a second line, the ceiling with its pipes. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `door`. **Ledger:** 48 servers: in the rack outside, on trolleys, in the rack inside. The total is 48 on every step.

| Step | What happens | Outside / trolleys / inside | Highest point in mm, the door has 2,032 |
|---|---|---|---|
| 1 | The tall rack is filled beside the van | 48 / 0 / 0 | 2,273 |
| 2 | At the door everything has to come out | 0 / 48 / 0 | 2,273 |
| 3 | The empty rack goes through, tilted by 62 degrees | 0 / 48 / 0 | 2,012 |
| 4 | It is stood up inside and filled again by hand | 0 / 0 / 48 | 2,273 |
| 5 | A year later. The rack beside it, with 42, has been full for months | 0 / 0 / 48 | 2,273 |

Step 2 is the cost, and it is 48 servers carried once more. Step 5 makes the claim: on the same square of floor stand six servers for which the neighbour has to rent another.

## Components, builds and tour

- **Categories:** frame, doors, side walls, wheels, feet, places, servers, trolleys, door of the room, ceiling, floor space.
- **Builds:** The tall rack in a house with ordinary doors. The same in a computer centre with doors of 2.40 metres, where it rolls through full. The one with 42, filled at the van.
- **Signature step:** `everything-out-again`
- **Question:** A cabinet is a little too high for the door, and it is tilted a little. What happens to its highest point? A: it goes down at once. B: it goes up at first. C: it stays. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- A rack never passes the door while its highest point is above 2,032 mm.
- It is never tilted while there are servers in it.
- The highest point is always the height times the cosine of the angle plus the depth times its sine.

## Open questions

- Is it still sold? If not, the twin should take the NetShelter with 48 places, once its measures have been read.
- What does the ceiling say? Pipes and cable trays often hang lower than one would like for 2.27 metres.
- Does the lift have the same door? It usually is lower, and then the question comes up twice.
