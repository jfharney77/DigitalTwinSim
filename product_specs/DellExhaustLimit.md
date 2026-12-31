# PowerEdge exhaust temperature limit: keeps the air behind the server cool for the people there, and does it only by blowing more of it

- **Twin:** `DellExhaustLimit` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR760Thermal` works out how warm the air is that comes out, and lets it come out as it is. The spec for `DellForeignCardCooling` turns the fans up for a card. `DellPowerEdgeHS5610` spares people the way into the hot aisle. This one is for those who have to go there, and turns the fans up although nothing in the server is too warm.

## The idea

A server is well, and its fans turn slowly. That is what one wants, for it saves current. But slow air stays long in the box and gets hot. Behind the rack it is then 50 °C or more, and there people plug in cables, and there hang the sockets and a switch or two, that don't like it. So one can say in the iDRAC: the air that comes out is to be no warmer than so much. One would think that the server then gives off less heat. It doesn't. It gives off exactly as much as before, for every watt that goes in has to come out. The only thing that can be changed is how much air it is spread over. For half the rise in temperature one needs twice the air. Moving twice the air costs the fans far more than twice the current, and that current becomes heat as well. The room as a whole doesn't get cooler. It only gets less hot at the place where somebody stands.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In the iDRAC a limit can be set for the air that comes out. The fans are then controlled so that it isn't exceeded | read from Dell, summarised ([article 000257346](https://www.dell.com/support/kbdoc/en-us/000257346/poweredge-how-to-change-the-fan-speed-offset)) |
| Which values can be chosen depends on the server | read in the same article |
| It "cannot always be guaranteed under all system operating conditions" | read in the same article |
| It needs an Enterprise or Datacenter licence | read in the same article, which says it of these settings in general |
| Dell gives people in the hot aisle and nearby network and power equipment as the reasons | read from Dell, summarised ([paper on cooling](https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/direct-from-development-multi-vector-cooling-2-0.pdf)) |
| The rise between front and back can be limited too, which helps in planning a hall | read in the same paper |
| Air takes up heat in proportion to its amount and its rise in temperature. The current of a fan grows roughly with the third power of the amount | from memory, physics |
| A server with 760 W without its fans, and 40 W for the fans at the start | illustrative |

**Added up:** 800 W with a rise of 25 degrees. For a rise of 20 the air has to be about 1.25 times as much, and the fans take about 40 × 1.25³ = 78 W. That adds 38 W of heat. So 838 W at a rise of 20 need 1.31 times the air, and then the fans take 90 W. After a few rounds it settles near 1.34 times and 96 W, and the whole server is at 856 W.

## The picture

No address of a picture was seen. Use a drawing of a kitchen with a cooker hood and somebody behind it. Do not copy anything.

## The map

A server is seen from the side. On the left cool air goes in, on the right it comes out, and there stands a person with a cable. **The air is drawn as a belt with little baskets, and into each basket the server puts a portion of heat.** Above the person hangs a thermometer, and on it is a pointer that can be set. **If the pointer is lowered, the belt runs faster, and there is less in each basket.** The number of portions a minute doesn't change. **Beside it a fan turns, with a meter for its current, and the meter climbs much faster than the belt.** From the fan itself portions fall on to the belt. **At the end of the hall all the baskets are emptied into one pit, and the pit fills a little faster than before.** Inside the server two lamps show that the processor and the memory were never too warm. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-same-heat-in-more-air`. **Ledger:** 1,000 W that one rack slot has been allotted: for computing, for the fans, unused. The total is 1,000 on every step.

| Step | What happens | Computing / fans / unused | Air at the back, with 25 °C at the front |
|---|---|---|---|
| 1 | At night, little work | 300 / 15 / 685 | 39 °C |
| 2 | Full work, no limit set | 760 / 40 / 200 | 50 °C |
| 3 | The limit is set to 45 °C | 760 / 96 / 144 | 45 °C |
| 4 | It is set to 42 °C as well, which is more than the fans can do | 760 / 160 / 80 | 43 °C |
| 5 | The technician has gone, and nobody has taken the limit off | 760 / 96 / 144 | 45 °C |

Step 3 makes the claim. The air is five degrees cooler, and the server gives off 56 W more heat than before. Step 5 is the cost, for those 56 W run day and night, and in a hall with 1,000 such servers they are 56 kW for a place where nobody is standing. In step 4 the limit isn't kept, as Dell says can happen.

## Components, builds and tour

- **Categories:** belt, basket, portion, pointer, fan, meter, pit, technician.
- **Builds:** A hall in which people often work at the back. One where nobody goes. A rack with a switch that breathes the hot air.
- **Signature step:** `cooler-air-more-heat`
- **Question:** You lower the limit for the air at the back by five degrees. What happens to the heat that the server gives off? A: it falls. B: it stays exactly the same. C: it rises a little. Answer: C.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- Heat given off is always computing plus fans, whatever the limit.
- A lower limit never needs less air.
- The temperature of the processor is never the reason for the change in this twin.

## Open questions

- Which values can be chosen, and which is the default? One of the twins assumes 70 °C. No page read confirms it.
- How strong are the fans of a real server at full speed? Step 4 needs that figure. 160 W is assumed.
- The third power is a rule of thumb. `DellPowerEdgeR760Thermal` has a fan curve, and the two should agree.
