# Alienware 25 560Hz QD-OLED (AW2527HX): makes the target a third wider by showing less of the world

- **Twin:** [`DellAlienware25QDOLED/`](../DellAlienware25QDOLED/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellAlienware25` is about the cable that sets how often the picture changes. `DellAlienware27QDOLED` weighs fine detail against speed. Both take the picture as it is. This one changes its shape.

## The idea

There is a button on the back of this monitor for something that looks like a fault. It takes a picture in the old, almost square shape and pulls it wide until it fills the screen. Everybody in it is a third too fat. Many professional players want exactly that, since a wider target is easier to hit. What the button gives, the game has taken away before. In the square shape it shows 90 degrees of the world, and in the wide one 106. The sixteen degrees at the edges are gone, eight on each side, and with them whoever is standing there. And the fat target also crosses the screen a third faster.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 24.5 inches, 1920 x 1080, 560 Hz, QD-OLED. A button on the back stretches a picture of 1280 x 960 over the whole panel | read in a report from the IFA fair, summarised ([Club386](https://www.club386.com/alienware-aw2527hx-hands-on-ifa/)) |
| "Dedicated esports button for 4:3 and 3:2 stretched aspect ratios" | read in Alienware's fact sheet at a news site, summarised ([fact sheet](https://www.mobiflip.de/wp-content/uploads/2026/09/aw2527hx_fact-sheet.pdf)) |
| Not on sale yet. Expected in the first quarter of 2027, without a price | read in the same report |
| About 70 to 75% of the professionals in Counter-Strike 2 play a stretched picture, and about half use 1280 x 960 | read at a site that collects their settings, summarised ([ProSettings](https://prosettings.net/blog/cs2-resolutions/)) |
| The wide picture shows more at the sides, and top and bottom stay the same | read in an article, summarised ([lurppis](https://medium.com/@lurppis/the-16-9-vs-4-3-aspect-ratio-argument-667bd771b342)) |
| 90 degrees in the square shape | from memory, for Counter-Strike. Check before building |
| A target that is 40 dots wide in the normal picture | illustrative |

**Added up:** with the same height, 90 degrees in 4:3 become 2 x atan(4/3) = 106 in 16:9. Across, a dot is stretched 1920 / 1280 = 1.5 times, and in height 1080 / 960 = 1.125. The one divided by the other is 1.33. 1280 x 960 is 59% of the dots of 1920 x 1080, so the graphics card has less to do.

## The picture

The monitor is not on Dell's shop pages that were read, and the fact sheet has pictures whose addresses were not seen. Pair the screen, the button on the back, the stand with its marks and the hanger for the headset once there is a product page. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Above, a player from above with **a fan of 106 degrees in front, and in it a darker one of 90**. Three opponents stand in it, one of them in the outer strip. Below, the screen as the player sees it, with **the target and a ruler over its width**. A button switches between the shapes, and fan and screen change together. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `stretch`. **Ledger:** degrees of the wide view: on the screen, cut off. The total is 106 on every step. Beside it: width of the target.

| Step | What happens | On the screen / cut off | Target (dots) |
|---|---|---|---|
| 1 | The normal wide picture | 106 / 0 | 40 |
| 2 | The square shape with black bars. Less is seen, and nothing is gained | 90 / 16 | 40 |
| 3 | The button. The bars go and the target grows | 90 / 16 | 53 |
| 4 | The target runs. It covers a third more dots in the same time, and is a third longer under the cross. The two cancel out | 90 / 16 | 53 |
| 5 | An opponent stands 47 degrees to the left. In the wide picture there would be a shoulder | 90 / 16 | not seen |

Step 3 makes the claim. Step 5 is the cost. Step 4 is the honest part: for a target that runs across, the gain is an illusion, and it is real only for one that stands still or comes closer.

## Components, builds and tour

- **Categories:** panel, 560 pictures a second, shapes of the picture, who does the stretching, the cable, wear of the pixels, the stand and the low position, the mode that makes colours paler.
- **Builds:** A player who holds one corner and waits, for whom the width is worth it. A player who enters rooms first and needs to see who stands beside the door.
- **Signature step:** `wider-target-narrower-world`
- **Question:** Stretching makes a target a third wider. What does it do to one that runs across the screen? A: easier to hit by a third. B: about the same. C: slower. Answer: B.

## Tests that only this twin has

- The two figures add to 106 on every step.
- The width of a target follows from the two shapes alone, and is never typed in.
- The time a running target stays under the cross is the same in steps 1 and 3.
- An opponent beyond 45 degrees is never drawn in the square shape.

## Open questions

- Not every game cuts the sides. Some cut top and bottom, and for those the ledger is another one. The page should name the game.
- Whether the button does anything that the graphics card cannot. Stretching has long been a setting there. The gain may be only that it is quick to reach.
- Price, date and Dell's own page. Wait for them before the build.
