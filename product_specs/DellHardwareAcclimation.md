# PowerStore and PowerMax acclimation: has to stand in the room for up to sixteen hours before anyone may switch it on

- **Twin:** `DellHardwareAcclimation` · **Family:** facility · **Status:** proposed
- **Nearest twin:** `DellPowerRack` has all its cables done at the factory, so that it works soon after it arrives. `PhysicsCDU` keeps cooling water warm enough that nothing gets wet. `DellSafeSupplyChain` looks at whether a box was opened on the way. This one is about a box that is whole, paid for, in the right place, and not ready.

## The idea

Whoever comes in from the cold with glasses on sees nothing for a while. The water was in the warm air and settles on whatever is colder than the air. With a storage array it is the same, only that it has no nose on which one could see it. It has been standing in a truck all night. In the computer room it is unpacked, the outside soon feels dry and warm, and inside, between the boards, it is still cold or still damp. If one turns on the power now, there may be water where there should only be current. So Dell has a table. It asks what it was like on the way, and answers with hours. One hour, four, eight or sixteen. And for the case in which nobody knows what it was like, the table has a line too, and it is the longest. That is the remarkable part. One pays for not knowing with a whole night, and a cheap little recorder in the box would have saved it.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Units must get used to the room before power is put on. It can take up to 16 hours | read in Dell's PowerStore service guide, summarised ([hardware acclimation times](https://www.dell.com/support/manuals/en-lc/powerstore-1000/pwrstr-isg/hardware-acclimation-times?guid=guid-1049662c-ea55-4a19-9dfc-82e6f441cd15&lang=en-us)) |
| From ordinary conditions, about 20 to 22 °C and 40 to 55% humidity: up to one hour. From the cold: 4 hours | read on the same page |
| From the heat: 4 hours if it was dry, 8 at 45 to 60% humidity, and 16 above that | read on the same page |
| If nobody knows how it was: 16 hours | read on the same page |
| If one can still see moisture afterwards: 8 hours more | read on the same page |
| The same table is in the site planning guide for PowerMax | read, summarised ([PowerMax](https://www.dell.com/support/manuals/en-us/powermax-8000/pmax_plang/hardware-acclimation-times?guid=guid-1049662c-ea55-4a19-9dfc-82e6f441cd15&lang=en-us)) |
| That the danger is water on live parts | from memory. The guide speaks of avoiding condensation |
| A delivery at 8 in the morning | illustrative |

**Added up:** From 8 in the morning 16 hours last until midnight. Of the first 24 hours 8 are left for work. Had one known that the trip was mild, it would have been 23.

## The picture

No address of a picture was seen. Use a drawing of fogged glasses in a doorway. Do not copy anything.

## The map

A computer room, and in the middle of it an array without its carton. **It stands alone, and its plug lies beside it on the floor, coiled up, with a tag.** On the left an outline shows the truck it came in, with a question mark on the side. **In a cut through the housing one sees tiny drops on a board, far inside, where no hand can reach.** The outer wall is dry, and somebody has laid a palm on it and is nodding. **On the wall hangs a clock with one broad slice of it colored in, from eight in the morning until midnight.** Beside it is the table with its lines: mild, cold, hot and dry, hot and damp. **The last line says "not known", and its bar is as long as the longest.** At the edge, in an open carton, lies a small recorder with a curve on it. It belongs to another delivery. At the door a group of people with laptops looks at the clock. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `standing-and-waiting`. **Ledger:** the first 24 hours in the room: waited, at work, still to come. The total is 24 on every step.

| Step | What happens | Waited / at work / to come | Is it sure to be dry inside? |
|---|---|---|---|
| 1 | Eight in the morning. It is unpacked, and nobody knows how it was on the way | 0 / 0 / 24 | no |
| 2 | Noon. The outside feels warm and dry, and the team would like to start | 4 / 0 / 20 | no |
| 3 | Eight in the evening. The team has gone home | 12 / 0 / 12 | no |
| 4 | Midnight. Now it may be switched on | 16 / 0 / 8 | yes, by Dell's table |
| 5 | Eight in the morning. It has been working for a night | 16 / 8 / 0 | yes |

Step 2 makes the claim: everything one can touch says yes, and the answer is still no. Had the array come from a cold truck, noon would have been right. Had it come from a hot and damp one, it wouldn't. The two look the same from outside. So the twelve hours after noon aren't paid for the cold, nor for the damp. They are paid for the question mark. Step 4 costs somebody their sleep or the project a day. Planned for, it costs nothing: one has it delivered a day earlier and goes home.

## Components, builds and tour

- **Categories:** array, plug with tag, truck, drops, housing, clock, table, recorder.
- **Builds:** A mild trip. A cold one. A hot and damp one. One of which nobody knows anything. Moisture still to be seen after the time is up.
- **Signature step:** `paid-for-the-question-mark`
- **Question:** An array has come by truck, and nobody knows how warm or damp it was on the way. How long does Dell want it to stand before it is switched on? A: an hour. B: sixteen hours. C: until the housing feels warm. Answer: B.

## Tests that only this twin has

- The three figures add to 24 on every step.
- No power before the time in the table is up, whatever the outside is like.
- "Not known" is never shorter than any known case.
- A recorder in the box can shorten the wait and can't lengthen it beyond sixteen hours.

## Open questions

- Why does damp heat take longer than the cold, when glasses fog in the other case? Perhaps because moisture has got into the material and must come out. The guide gives no reason, and the page shouldn't invent one.
- Is there such a table for PowerEdge servers? None was found. Until then the twin speaks only of the storage.
- Has Dell ever put a recorder into a shipment? It is an idea of this spec and must be marked as one.
- What happens if somebody doesn't wait? Mostly nothing, probably. That belongs on the page, or else it frightens people without need.
