# DellMonitorP8624QT

A twin of Dell 86 4K Interactive Touch Monitor (P8624QT). Its one idea: **An 86-inch classroom touch monitor with pixels to spare: a whole worksheet is readable from five of 30 seats, because a letter's height and not its sharpness is what the back row runs out of.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMonitorP8624QT.md`](../product_specs/DellMonitorP8624QT.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMonitorP8624QT        # backend :8210, frontend :5383
```

Trace endpoint: `GET /api/rows` (7 steps, the last 5 of them the act, `rows`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-letter-not-the-pixel` (`#tour/the-letter-not-the-pixel`); the beat before it, `a-rule-for-letters`, carries the question.

## The act

The seats in the room, in seats. The rows add to the last column on every step.

| Step | Label | Read easily | Read with effort | Cannot read | The whole class |
|---|---|---|---|---|---|
| 2 | The whole page on the wall | 5 | 0 | 25 | 30 |
| 3 | Twice as large | 10 | 10 | 10 | 30 |
| 4 | Three times | 20 | 10 | 0 | 30 |
| 5 | Five times, and one exercise at a time | 30 | 0 | 0 | 30 |
| 6 | The same on a smaller screen | 20 | 10 | 0 | 30 |

Under the map the reader sets "The page is shown" (6 choices) and "The screen" (4 choices) and "How large a letter must look" (2 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 85.6 inches from corner to corner, 3840 x 2160 dots. The picture is 1,895 mm wide and 1,066 mm high, and one dot is 0.4935 mm. 350 cd/m2, 87 kg, two 20 W speakers, a holder for a small computer and a USB-C port that gives up to 90 W. [Dell 86 4K Interactive Touch Monitor P8624QT data sheet (German)](https://www.delltechnologies.com/asset/de-de/products/electronics-and-accessories/technical-support/dell-86-4k-interactive-touch-monitor-p8624qt-datasheet.pdf), read 2026-12-29.
- $6,399.99, and "temporarily out of stock". (Seen in a stored copy of 2026-10-18.) [Dell 86 4K Interactive Touch Monitor (P8624QT), US shop page](https://www.dell.com/en-us/shop/dell-86-4k-interactive-touch-monitor-p8624qt/apd/210-bjzj/monitors-monitor-accessories), read 2026-12-29.
- The 75-inch P7525QT is newer: $3,999.99, 400 cd/m2, the same number of dots, and also "currently unavailable". (Seen in a stored copy of 2026-12-17.) [Dell Pro 75 Plus 4K Touch Monitor (P7525QT), US shop page](https://www.dell.com/en-us/shop/p/APD/210-BRNF/), read 2026-12-29.

**Read elsewhere**

- Up to 20 fingers and up to 4 pens at once. On the front there are touch keys, a power button and its light. [Dell P8624QT User's Guide, a copy on a price-comparison site](https://gzhls.at/blob/ldb/b/1/6/d/99905a5b4c9492cc54e6ecba2ca8aedcbb5b.pdf), read 2026-12-29.
- How large a letter has to look: a US military standard asks for 15 minutes of arc from the main seat and 10 from the furthest. An ANSI standard asks for at least 16 and advises 20 to 22. [Conceptron, Legibility of projected information](https://conceptron.com/articles/legibility_of_projected_information.html), read 2026-12-29.
- Normal eyesight, 20/20, means seeing strokes one minute of arc wide. [Webvision, Visual Acuity](https://www.webvision.pitt.edu/?p=156), read 2026-12-30.
- In the typeface Arial a capital is 1,467 units high of the 2,048 in the type size, and a line is 2,355. [Capsize font metrics 3.5.0, Arial](https://registry.npmjs.org/@capsizecss/metrics/-/metrics-3.5.0.tgz), read 2026-12-30.

**Worked out from those**

- So a capital in 11-point Arial is 2.8 mm high on paper, and a line of text takes about 1.6 times the height of a capital.
- An A4 page as high as the screen is 3.6 times its size on paper, so a capital is 10 mm high and about 20 dots. Fifteen minutes of arc is 4.4 mm for every metre of distance, so 10 mm reads easily to 2.3 m, and to 3.45 m at the limit.

**Chosen for this example**

- Six rows of five, 2 to 9.5 m away, everybody straight in front, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The two curves across the room are drawn as two bars under the seats, on the same scale of metres, because the shared map has no curves.
- The article does not say whether its figures are for capitals or for small letters. The twin measures capitals, which is the kinder choice for the screen; for small letters the seats run out sooner.
- The page lets the reader change the rule to the stricter ANSI figures, as the spec asked.
- Seats at the side, which see narrower letters, are left out, and so are reflections and bright windows.
- It is not settled whether Dell still makes this model. Its page says temporarily out of stock, and the newer 75-inch model was unavailable as well.
- No picture address was found, so there is no comparison with Dell's own picture.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- thirty seats on every step
- every seat is judged from its own distance
- a whole page has ten millimetre capitals that carry to the first row
- twice the dots change no seat
- larger letters always cost some of the page
- the larger screen is worth the last two rows
- numbers quoted in the prose

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
