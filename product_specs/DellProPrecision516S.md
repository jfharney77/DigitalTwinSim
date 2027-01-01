# Dell Pro Precision 5 16S (PW516260): runs twice as long as its bigger sister on a smaller battery, because it leaves the hungry parts out

- **Twin:** [`DellProPrecision516S/`](../DellProPrecision516S/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProPrecision5` is about changing the memory of the 16-inch model that has a graphics card. `DellXPS14` saves by letting big cores sleep. This laptop saves by not having something, and the ledger is about what that buys and what it costs.

## The idea

Two workstations of the same size stand side by side on battery and do the same office work. One carries 96 watt-hours, the other 70. The one with less battery is still running when the other has been dark for thirteen hours. It has no graphics card of its own, no OLED screen with 120 pictures a second and only one drive. What isn't there can't draw current, even while it waits. That looks like something for nothing until the evening, when a scene has to be drawn for the client. Then the missing card is missing, and the wait is almost three times as long.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Tested with a 70 Wh battery, a Core Ultra X9 388H and its built-in Arc Pro B390 graphics: 24 hours 43 minutes in PCMark 10 Modern Office, Balanced mode, screen at 50% | read in a review, summarised ([StorageReview](https://storagereview.com/review/dell-pro-precision-5-16s-intel-review-24-hours-of-battery-in-a-16-inch-workstation)) |
| The Pro Precision 7 16 with 96 Wh and an RTX PRO 3000: 11 hours 43 minutes in the same test | read in a review, summarised ([StorageReview](https://storagereview.com/review/dell-pro-precision-7-16-intel-review-rtx-pro-3000-blackwell-in-a-tandem-oled-workstation)) |
| Why, in the reviewer's words: "A discrete GPU, a 4K OLED at 120Hz, and two Gen5 drives all draw power from the same battery" | read from the same review |
| Screen of the tested 16S: 2,560 x 1,600, IPS, 500 nits | read from the first review |
| Blender on graphics: 572.84 samples a minute against 1,555.53. On processor work the two are level | read from the first review |
| Weight from 4.20 lb against 4.78 lb. Adapter 100 W against 165 W | read from the two reviews |
| Dell offers this model only with graphics inside the processor. The batteries differ by country: 57 or 70 Wh in Australia, 70 Wh in the United States | read from Dell, summarised ([Australia](https://www.dell.com/en-au/shop/cty/pdp/spd/dell-pro-precision-pw516260-laptop), [United States](https://www.dell.com/en-us/shop/cty/pdp/spd/dell-pro-precision-pw516260-laptop)) |
| How much of the difference is the card, and how much the screen and the second drive | not measured by anyone we read. The twin must say so |
| Both draw evenly all day | illustrative. The figures are averages over the whole test |

**Added up:** 70 / 24.72 hours = 2.83 W on average. 96 / 11.72 hours = 8.19 W, which is 2.9 times as much. When the bigger one stops, the small one has used 2.83 x 11.72 = 33.2 Wh and has 36.8 left. 1,555.53 / 572.84 = 2.7.

## The picture

- **Front:** [Dell's page](https://www.dell.com/en-us/shop/cty/pdp/spd/dell-pro-precision-pw516260-laptop), [the picture](https://i.dell.com/assetlink/img/global/notebook-precision-pw516260-fpr-8mp-ir-camera-wwan-gray-gallery-1-dl11084r-large.png?fmt=png-alpha&pscan=auto&scl=1&hei=402&wid=503&qlt=100,0&resMode=sharp2&size=503,402).
- **Inside:** the review shows the battery and the memory module.

The address comes from Dell's page; the picture was not looked at. Pair the screen, the keyboard and the battery. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Two open laptops, one above the other, with the same outline. In the lower one the graphics card, the second drive and the OLED screen are drawn solid. **In the upper one their places are empty, with a dotted line.** Each has a battery drawn to scale, 70 and 96, and **a thin and a thick stream leaving them**. A clock runs above both. At the right a scene to be drawn, with two progress bars. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `day`. **Ledger:** the 70 Wh in the 16S: used, left. The total is 70 on every step. The bigger sister's battery is shown beside it, with its own total of 96.

| Step | What happens | Used / left |
|---|---|---|
| 1 | Both chargers are pulled at the same second | 0.0 / 70.0 |
| 2 | After 4 hours. The 7 16 has used 32.8 of its 96 | 11.3 / 58.7 |
| 3 | After 8 hours. The 7 16 has 30.5 left, and is already below the small one | 22.7 / 47.3 |
| 4 | After 11 hours 43 minutes. The 7 16 goes dark | 33.2 / 36.8 |
| 5 | After 24 hours 43 minutes the 16S stops too. Next day, on the mains, a scene that the 7 16 draws in 10 minutes takes it 27 | 70.0 / 0.0 |

Step 4 makes the claim, and more than half the battery is still there. The second half of step 5 is what the missing card cost.

## Components, builds and tour

- **Categories:** processor, graphics inside it, screen, drive, battery, adapter, memory module, the empty places.
- **Builds:** An engineer who opens drawings at customers all day and has them calculated on a server at home. A film editor who sits by a socket, for whom this is the wrong one of the two.
- **Signature step:** `the-smaller-battery-lasts`
- **Question:** Two laptops do the same office work. One has 70 Wh and lasts 24.7 hours, the other has 96 Wh and lasts 11.7. How much more does the second one draw? A: about 1.4 times. B: about 2.1 times. C: about 2.9 times. Answer: C. The hours alone say 2.1, and the bigger battery adds the rest.

## Tests that only this twin has

- Used and left add to 70 on every step, and the sister's two figures to 96.
- The average draw times the measured hours gives the battery back, for both machines.
- No sentence gives the whole difference to the graphics card alone.

## Open questions

- Which graphics does the shop's version have? The review unit has Arc Pro B390, while Dell's US page listed "Intel UHD Graphics" on 2026-12-14. A smaller one draws scenes more slowly still.
- The two reviews are the only measurement. Is there one of the 16S with a 57 Wh battery?
- What does the 7 16 draw with its card switched off and a plain screen? That would separate the parts.
