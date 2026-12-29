# Dell Peak Shift: takes a plugged-in laptop off the mains in the dearest hours, and hands it back half empty

- **Twin:** [`DellPeakShift/`](../DellPeakShift/README.md) · **Family:** client · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellChromebook14` charges thirty laptops on one circuit and asks what the fuse can bear. `DellXPS14` follows a battery through a day away from the socket. Here the laptop is at the socket all day and doesn't use it.

## The idea

On hot afternoons electricity is dearest and hardest to come by, and offices are full of laptops, each with a charged battery inside that nobody needs just then. Peak Shift is a setting in the laptop itself. It has three times of day. From the first to the second the laptop runs on its battery although the cable is plugged in. From the second to the third it takes current again but leaves the battery as it is. Only from the third on does it charge, at night, when current is cheap. For a thousand laptops that is ten kilowatts less in the worst three hours. It is little, and it costs nothing to set up. What it does cost is noticed by the person who unplugs at half past four and goes to the train. The laptop was at the socket the whole day, and its battery is half empty.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Between start and end the laptop runs on its battery, though it is plugged in, until a set level is reached. Then it goes back to the mains without charging | read from Dell, summarised ([article on Peak Shift](https://www.dell.com/support/kbdoc/en-is/000146348/dell-command-powershell-provider-peak-shift-feature)) |
| Between end and "charge start" it uses the mains and doesn't charge | read in the same article |
| The level can be set from 15 to 100 percent | read in the same article |
| Each day of the week has its own three times, and they must come in the right order | read in the same article |
| It is a setting in the BIOS. With Dell Command PowerShell Provider it can be set for many laptops from afar | read in the same article |
| That tool is kept up. Version 2.10.2 is from July 2026 | read from Dell, summarised ([article on the tool](https://www.dell.com/support/kbdoc/en-us/000177240/dell-command-powershell-provider)), in a copy from 2026-10-14 |
| Which laptops have the setting | the article names none. To check with Dell before building |
| A battery of 60 Wh, a laptop that draws 10 W on average, nine hours of work | illustrative |
| Of what goes into the charger, 88 percent arrives in the battery | assumed for the twin |

**Added up:** Nine hours at 10 W are 90 Wh. Three hours of it are 30 Wh, which is half of the 60 in the battery. To put 30 Wh back, 34 have to come out of the wall. So the day costs 94 Wh and not 90. A thousand laptops take 10 kW less for three hours, which is 30 kWh. If the current costs 15 cents less at night, that saves less than five dollars a day, and with the loss a little less still. 250 working days with half a battery each are 125 full charges a year.

## The picture

No address of a picture was seen. It is a page in the laptop's settings with three times for each day. Draw a clock with three hands in the twin's own words, and say that it is a drawing. Do not copy anything.

## The map

A desk with a laptop and a cable that goes to the wall. **In the cable is a small gate, and in the battery's lead is a second one.** **Over the desk hangs a clock face of 24 hours with three marks, and between them it is red, yellow and green.** The battery is drawn as a glass with a line at the lowest level allowed. On the wall behind it is a curve with the price of the hours, high in the afternoon. **To the right is the door, and a figure with a bag stands in it and looks at the glass.** Far behind stand the other 999 laptops as dots. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `shift`. **Ledger:** the 90 Wh that the laptop needs in its working day: taken from the wall, taken from the battery, still to come. The total is 90 on every step.

| Step | What happens | Wall / battery / to come | Battery |
|---|---|---|---|
| 1 | Eight o'clock. The laptop is plugged in and full | 0 / 0 / 90 | 100 % |
| 2 | One o'clock. Until now everything came from the wall | 50 / 0 / 40 | 100 % |
| 3 | Four o'clock. For three hours the wall gave nothing, though the cable was in | 50 / 30 / 10 | 50 % |
| 4 | Five o'clock. The wall gives again, but not to the battery. Someone wants to leave | 60 / 30 / 0 | 50 % |
| 5 | Five the next morning. It has been charged since ten in the evening | 60 / 30 / 0 | 100 % |

Step 3 makes the claim: a third of the day's work was done without the wall, in the three hours that count. Step 4 is the cost, and it falls on somebody who saves nothing by it. The bill in step 5 is 34 Wh for the 30.

## Components, builds and tour

- **Categories:** battery, charger, cable, BIOS setting, clock, lowest level, PowerShell tool, price of current, fleet.
- **Builds:** An office where the laptops stay on the desk. A sales team that leaves at four, for whom the setting is wrong. An office with a contract that charges for its highest quarter of an hour, where ten kilowatts are worth more than the current itself.
- **Signature step:** `plugged-in-and-not-drawing`
- **Question:** At five o'clock a laptop has been plugged in all day. Peak Shift ran from one to four, and charging starts at ten. How is the battery? A: full. B: about half. C: empty. Answer: B.

## Tests that only this twin has

- The three figures add to 90 on every step.
- Between start and end the wall gives nothing, as long as the battery is above its lowest level.
- The battery never rises between "end" and "charge start".
- What is taken for charging is always more than what the battery gains.

## Open questions

- Which of today's laptops have the setting, and does it still have this name?
- Does it make sense with the battery's wear? 125 charges a year for a few cents is a bad trade, if nobody pays for the peak itself. The twin should show both sums side by side.
- Can the person at the laptop override it for one day? The article doesn't say so.
