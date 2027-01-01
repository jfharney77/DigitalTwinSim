# Latitude 7350 Detachable: is quicker standing on a table than in your hands, with the same chip and the same work

- **Twin:** [`DellLatitude7350Detachable/`](../DellLatitude7350Detachable/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProRugged12Tablet` shares its heat with the sun. `PhysicsClient` works out what a warm case costs any laptop. Here neither the room nor the case changes. What changes is whether somebody is holding it.

## The idea

A tablet with everything in it, processor, battery and fan, lies behind the glass. On a table it stands on its own leg, with air on both sides, and nobody touches the back. In your hands the same back is against your palm, and a back that is fine for a table is too hot for a hand. So the machine has two characters. It notices how it is used, and in the hand it lets the chip do less and the fan be quieter. Dell gives a figure for the difference, up to 51% more speed as a laptop. You can see it in a long job: carry the tablet to the sofa, and the bar on the screen slows down. Nothing is wrong. It is being polite.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Up to 51% faster in laptop mode, 37% quieter in tablet mode", "based on internal analysis, January 2024" | read in Dell's data sheet at a dealer, summarised ([sheet](https://inquirecontent2.ingrammicro.com/Additional-pdf9/1081065573.pdf)) |
| Faster than what | not said clearly. The sheet names no machine and no test. The twin takes it as "than itself as a tablet", and this has to be checked |
| The chip may take 31 W for a moment and 16 W for long. Measured in the fast setting: 30 W, then 91 degrees in the chip after a minute, then 17 W for good. In the balanced setting 13 W | read in a review, summarised ([Notebookcheck](https://www.notebookcheck.net/Core-Ultra-7-164U-performance-debut-Dell-Latitude-7350-Detachable-review.885931.0.html)) |
| 865 g alone, 395 g for the keyboard. It has a fan, in a bulge on the back | read in the same review |
| 46.5 Wh, all in the tablet. Nearly ten hours in an office test | read in a review, summarised ([StorageReview](https://www.storagereview.com/review/dell-latitude-7350-detachable-review-flexibility-on-the-go)). That it is all in the tablet is from memory |
| The keyboard is sold separately, and the leg makes it hard to use on a lap | read in a review, summarised ([TechRadar](https://www.techradar.com/pro/dell-latitude-7350-detachable-review)) |
| Offered at 2,833 dollars in the United States on 2026-12-14, and as "no longer available" in Britain in October | read from Dell, summarised ([US](https://www.dell.com/en-us/shop/p/spd/latitude7350det), [Britain](https://www.dell.com/en-gb/shop/cty/spd/latitude7350det)) |
| 300 photographs, 150 an hour on the table and 100 an hour in the hand | illustrative, with the factor 1.5 rounded down from Dell's best case |

**Added up:** on the table 300 / 150 = 2 hours. In the hand 300 / 100 = 3 hours. In the trace: 40 minutes at 150 make 100, 60 minutes at 100 make 100, 40 minutes at 150 make 100. Together 2 hours 20.

## The picture

- **Front:** [Dell's page](https://www.dell.com/en-us/shop/p/spd/latitude7350det), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/notebooks/latitude-notebooks/7350/media-gallery/notebook-latitude-13-7350-blue-gallery-12.psd?fmt=png-alpha&pscan=auto&scl=1&hei=402&wid=582&qlt=100,0&resMode=sharp2&size=582,402).

The address comes from Dell's page; the picture was not looked at. Pair the leg, the bulge with the fan, and the contacts for the keyboard. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The tablet from the side, twice. On the left it stands on its leg, and **warm air goes away on both sides of the back**. On the right **two hands lie on the same back, and a small sign on it says how warm it may get**. Between the two a knob that nobody turns, because the tablet turns it itself. Below runs the bar of a long job, **steep, flat, steep again**. The keyboard lies beside it and has nothing to do with the matter. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `develop`. **Ledger:** 300 photographs that have to be worked out: done, left. The total is 300 on every step.

| Step | What happens | Done / left |
|---|---|---|
| 1 | The tablet stands on the table, and the job begins | 0 / 300 |
| 2 | After 40 minutes. 150 an hour | 100 / 200 |
| 3 | Taken to the sofa for an hour. 100 an hour, and hardly a sound | 200 / 100 |
| 4 | Back on its leg. 150 an hour again, and the fan can be heard | 250 / 50 |
| 5 | Finished after 2 hours and 20 minutes. It would have been 2 on the table and 3 on the sofa | 300 / 0 |

Step 3 makes the claim: a third of the speed has gone, and the only thing that changed is two hands. The cost of the other character is in step 4, where it is louder and too warm to hold.

## Components, builds and tour

- **Categories:** chip, bulge with fan, back, leg, hands, sensor for position, settings, keyboard, battery, pen.
- **Builds:** An engineer who signs in a hall by hand and calculates at a desk. Somebody who only reads and writes, and will never see the difference.
- **Signature step:** `two-hands-cost-a-third`
- **Question:** A long job slows down when you pick the tablet up. Why? A: the battery is saving power. B: the back may not get as warm as before. C: the wireless link is weaker. Answer: B.

## Tests that only this twin has

- Done and left add to 300 on every step.
- The speed depends on how it is held and on nothing else in this trace.
- Attaching the keyboard changes nothing by itself.
- In the hand it is never the louder of the two.

## Open questions

- Against what did Dell measure the 51%? If it was against an older model, the factor in this twin has to be found another way.
- How does it know that it is being held: by the leg, by the keyboard or by its position?
- Is it still made? Dell's newer tablets with a keyboard may have taken its place.
