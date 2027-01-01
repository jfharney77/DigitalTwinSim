# Alienware 34 QD-OLED (AW3426DW): sets its red, green and blue side by side, so black letters lose their pink and green edges

- **Twin:** [`DellAlienware34QDOLED/`](../DellAlienware34QDOLED/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellAlienware27QDOLED` asks whether more pixels or more frames show more. `DellAlienwareOLED39` is about pixels that make their own light and age by it. This one looks inside a single pixel, at the order of its three lamps.

## The idea

A pixel is three small lamps. On most monitors they stand next to each other like three books on a shelf. On most earlier QD-OLED monitors they sit in a triangle, green above and red and blue below. Films and games look the same either way. Letters do not. Along the top of a black letter one colour ends before the others, along the bottom another one does, and small text gets a thin pink line above and a green one below. This panel puts the three lamps in a row again. The lines are gone, and the trick that Windows has used for twenty years to sharpen letters fits once more, because it was made for lamps in a row. The number of pixels is the same as before.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "QD-OLED Penta Tandem technology and RGB stripe subpixels", 3440 x 1440 at 280 Hz, 300 cd/m² typical, 1,300 at its peak, $799.99 | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/alienware-34-280hz-qd-oled-gaming-monitor-aw3426dw/apd/210-bwfr), stored copy of 2026-12-15) |
| The lamps stand upright side by side, in place of the usual triangle | read from TFTCentral, summarised ([news](https://tftcentral.co.uk/news/samsung-display-announce-mass-production-of-new-34-qd-oled-panel-with-v-stripe-sub-pixel-layout)), about Samsung's 34-inch panel |
| "You will not see the pink and green fringing artifacts that appeared on earlier QD-OLED monitors". Text is like that of an LCD with as many pixels to the inch | read from TechSpot's test of this monitor, summarised ([review](https://www.techspot.com/review/3145-dell-alienware-aw3426dw/)) |
| In the triangle green sits above red and blue. Dark letters get magenta along the top and green along the bottom | read from a reference site, summarised ([CinemaConfig](https://cinemaconfig.com/reference/qd-oled-triangular-subpixel)) |
| Windows sharpens text by lighting the lamps of a pixel one by one, and by default it expects red, green, blue from left to right | from memory. Check with Microsoft's pages before building |
| What that does on a triangle | inferred: it helps the upright edges and not the level ones |
| A capital E, 10 pixels wide and 14 high, with strokes 2 thick | illustrative |

**Added up:** walk round that E and count. Level edges: 10 + 8 + 8 above the three bars, and 8 + 8 + 10 below them, 52. Upright edges: 14 on the left, 6 at the ends of the bars, 8 between them, 28. Together 80.

## The picture

No picture from Dell that shows the lamps was found, and a photograph of the front does not show them. The map is a drawing, and the twin says so. For the monitor itself, take a front view from Dell's product page and pair the panel and the stand. TFTCentral's page has two pictures of the panel and its pattern to check the drawing against. Show Dell's live from Dell (skill, step 8). Do not copy any of them.

## The map

One capital E, drawn in **pixels large enough to show the three lamps in each**. Beside it the same E on the older pattern. **Every edge has a colour**: grey when clean, pink, green, or red and blue. A switch for the sharpening in Windows. Below, small and to scale, the E as the eye sees it at a desk. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `letter`. **Ledger:** pixel edges of one capital E: level edges with a coloured line, upright edges with a coloured line, clean. The total is 80 on every step.

| Step | What happens | Level, coloured / upright, coloured / clean |
|---|---|---|
| 1 | A black E on white, on the triangle | 52 / 28 / 0 |
| 2 | Sharpening switched on. It was made for lamps in a row and helps the upright edges only | 52 / 0 / 28 |
| 3 | The new panel, sharpening off. The level edges are clean, since all three lamps end at the same height | 0 / 28 / 52 |
| 4 | Sharpening on | 0 / 0 / 80 |
| 5 | The same panel with a film. The letter is still clean, and the picture is no better for it than on the old one | 0 / 0 / 80 |

Step 4 makes the claim. Step 5 is the limit: nobody who only plays and watches gains from the new order. And 3440 x 1440 on 34 inches is about 110 pixels to the inch, as before, so the letters are clean and no finer.

## Components, builds and tour

- **Categories:** the order of the lamps, pixels to the inch, sharpening in Windows and elsewhere, brightness, the five light-making layers, reflections, wear, ports and refresh rate.
- **Builds:** Somebody who writes code all day and plays in the evening on one monitor, who is the reason for the change. Somebody who only plays and has last year's model, who gains brightness by one test and nothing in this ledger.
- **Signature step:** `three-lamps-in-a-row`
- **Question:** Why did black text on older QD-OLED monitors have a pink line on top? A: too few pixels. B: the green lamp sits higher than the other two. C: a bad cable. Answer: B.

## Tests that only this twin has

- The three figures add to 80 on every step.
- The 80 edges are counted from the drawn letter. Changing the letter changes the total.
- The colour of an edge is worked out from where the lamps are, and no step names one.
- The number of pixels is the same in every step.

## Open questions

- Whether step 2 is right. The sharpening on a triangle may add errors of its own. A close-up photograph of one letter would settle it.
- Reviewers call the coloured lines small, and many people never saw them. The page should show the E at its real size too, so that it does not sell a flaw.
- Whether the monitor in the shops always has this panel. There are two 34-inch models this year, AW3426DW and AW3426DWM, and only the first was read.
