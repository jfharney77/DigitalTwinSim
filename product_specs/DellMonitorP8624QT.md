# Dell 86 4K Interactive Touch Monitor (P8624QT): has pixels to spare for the whole class, and the last row still cannot read a worksheet

- **Twin:** [`DellMonitorP8624QT/`](../DellMonitorP8624QT/README.md) · **Family:** client · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellUltraSharp326K` asks from which distance pixels melt together for one person at a desk. The spec for `DellConferenceMonitorP5525QC` is about power. Here thirty people look at one screen from six distances, and the limit is the letter.

## The idea

A school buys the biggest screen it can hang on the wall, more than two metres across the corner, and shows a worksheet on it. The front row reads it. At the back nobody can, and it is not the screen's fault: every letter is drawn cleanly, with 20 pixels to a capital. It is simply a centimetre high and nine metres away. A letter has to be large enough for the eye of the person who sits furthest off. So the teacher makes it bigger, and less of the page fits. The twin seats a class and counts who can read at each size, and what part of the page is left on the wall.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 85.6 inches, 3840 x 2160. The picture is 1,895 mm wide and 1,066 mm high, a pixel is 0.4935 mm | read from Dell's guide at a price site, summarised ([user's guide](https://gzhls.at/blob/ldb/b/1/6/d/99905a5b4c9492cc54e6ecba2ca8aedcbb5b.pdf)) |
| Up to 20 touches at once and up to 4 pens. 87 kg | read from the same guide |
| $6,399.99, 350 cd/m², "temporarily out of stock" | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/dell-86-4k-interactive-touch-monitor-p8624qt/apd/210-bjzj/monitors-monitor-accessories), stored copy of 2026-10-18) |
| A rule for letters: seen from the main seat a letter should fill 15 minutes of arc, and 10 from the furthest seat | read in an article by audio-visual consultants, who take it from a US military standard, summarised ([Conceptron](https://conceptron.com/articles/legibility_of_projected_information.html)). They also give 16 as an ANSI minimum and 20 to 22 as advised |
| A capital letter in 11 point type is about 2.8 mm high on paper | from memory, for a common typeface |
| Six rows of five, at 2, 3.5, 5, 6.5, 8 and 9.5 m, everybody straight in front | illustrative |

**Added up:** an A4 page at full height is 1,066 / 297 = 3.6 times its size, so a capital is 10 mm. At 15 minutes of arc that is good to 2.3 m, and at 10 to 3.4 m. Twice as large doubles both.

## The picture

- **Front:** the user's guide has a front view with its parts numbered, and Dell's product page has photographs. No address of a picture was seen. Pair the screen, the front buttons and ports and the speakers. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A classroom from above and to scale: the screen on the wall, six rows of seats, **each seat coloured by whether its owner can read**. Beside it **what the wall shows**, with a ruler on one capital letter. Two thin curves cross the room, one for easy reading and one for the limit, and they move when the letters grow. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `rows`. **Ledger:** seats: read easily, read with effort, cannot read. The total is 30 on every step. Beside it: the share of the worksheet that is on the wall.

| Step | What happens | Easily / with effort / not | Page on the wall |
|---|---|---|---|
| 1 | One A4 worksheet, the whole page | 5 / 0 / 25 | 100% |
| 2 | Twice as large | 10 / 10 / 10 | 50% |
| 3 | Three times | 20 / 10 / 0 | 28% |
| 4 | Five times. Everybody reads easily | 30 / 0 / 0 | 10% |
| 5 | The same on a 55 inch screen | 20 / 10 / 0 | 10% |

Step 1 makes the claim and step 4 is its price: one exercise at a time and a teacher who scrolls. Step 5 shows what the big screen is worth. It is the back two rows.

## Components, builds and tour

- **Categories:** screen sizes, letters and distance, seats at the side, brightness and windows, touch and pens, the computer behind it, inputs, sound, how it is hung.
- **Builds:** A class of thirty in a deep room, where the page has to be made for the wall and not for paper. A meeting room for eight, four metres deep, where a 55 inch screen does the same on two fifths of the wall.
- **Signature step:** `the-letter-not-the-pixel`
- **Question:** The back row cannot read the worksheet on an 86 inch 4K screen. Would an 8K screen of the same size help? A: yes, twice as sharp. B: no. C: only with new cables. Answer: B.

## Tests that only this twin has

- Seats add to 30 on every step.
- Every seat is judged from its own distance and the height of the letter. No row is set by hand.
- Doubling the pixels at the same size changes no seat.
- The share of the page falls whenever the letters grow.

## Open questions

- Which rule to use. With the 20 minutes that the same article calls advised, step 3 no longer gives twenty easy seats. The page should let the reader change it.
- Seats at the side see narrower letters. The twin leaves them out and says so.
- Whether Dell still makes this model. The page read calls it out of stock. Its 75 inch sister, the P7525QT, is newer and could take its place with other figures.
