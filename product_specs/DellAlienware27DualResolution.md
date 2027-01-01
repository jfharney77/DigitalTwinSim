# Alienware 27 4K Dual-Resolution (AW2725QF): gives up three quarters of its picture to show it twice as often

- **Twin:** [`DellAlienware27DualResolution/`](../DellAlienware27DualResolution/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellAlienware27QDOLED` puts a sharp screen and a fast one side by side, and you must choose at the shop. This one is both, and the choice is made with a thumb. `NvidiaDLSS` also draws fewer dots than it shows, and there the missing ones are guessed.

## The idea

The screen has 8.3 million dots and shows 180 pictures a second. Hold its joystick for two seconds and it becomes a screen of 2.1 million that shows 360. No dot goes dark: each one of the picture now covers four of the panel's. A graphics card has only half as much to draw each second, because a quarter of the dots twice as often is a half. The processor gets no such relief. It has to prepare every picture whatever its size, and now it has half the time.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 3840 x 2160 at up to 180 Hz, or 1920 x 1080 at up to 360 Hz; $499.99, on sale | read from Dell, summarised, stored copy of 2026-12-25 ([shop](https://www.dell.com/en-us/shop/monitors/apd/alienware-27-4k-dual-resolution-gaming-monitor-aw2725qf/aw2725qf_monitor/-)) |
| As delivered the limits are 165 and 330 Hz. The menu's overclock setting, off by default, raises them to 180 and 360 | read from Dell's user guide, summarised, on a price site ([user guide](https://gzhls.at/blob/ldb/d/b/c/7/744b8eb4bc6eb901f72d665b2664a2699663.pdf)) |
| Hold the joystick about two seconds to switch. The monitor asks you to close the game first | read from the same guide |
| A second picture beside or inside the first works in 4K only | read from the same guide |
| 27.00 inches, 0.1554 mm from dot to dot, 163 to the inch; two HDMI 2.1 and one DisplayPort 1.4 | read from the same guide |
| In the fast mode the picture is "a little softer" | read in a review, summarised ([Tom's Hardware](https://www.tomshardware.com/monitors/gaming-monitors/alienware-aw2725qf-27-inch-4k-dual-mode-gaming-monitor-review)) |
| Each picture dot covers a square of exactly four panel dots | inferred: 1920 x 1080 is half of 3840 x 2160 each way |
| A game whose processor needs 4 ms for each picture | illustrative |

## The picture

- **Front view:** on Dell's shop page above. No address of a single picture was seen in the page.
- **Ports and joystick:** in Dell's user guide, a PDF on dl.dell.com that could not be opened from here.
- No figure of the inside was found, and the idea does not need one.

The pictures were not looked at. If the shop page yields no steady address, the twin ships without the comparison and says so. Do not copy Dell's pictures.

## The map

Left to right: processor, graphics card, cable, **panel**, eye. The panel has **a magnified patch of 8 x 8 dots**, where a picture dot is one square in one mode and a block of four in the other. Below it, **two strips of time**, one second long, with 180 and 360 marks. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `switch`. **Ledger:** the panel's dots: those that carry something of their own, and those that repeat a neighbour. The total is 8,294,400 on every step. Beside it: pictures a second, how long each stays, and millions of dots drawn a second.

| Step | What happens | Own / repeated (dots) | Hz | Each stays | Drawn |
|---|---|---|---|---|---|
| 1 | A slow, beautiful game in 4K | 8294400 / 0 | 180 | 5.6 ms | 1,493 M |
| 2 | The game is closed and the joystick held. Same speed, fewer dots | 2073600 / 6220800 | 180 | 5.6 ms | 373 M |
| 3 | The refresh rate is set to 360 | 2073600 / 6220800 | 360 | 2.8 ms | 746 M |
| 4 | A game whose processor needs 4 ms a picture. It manages 250 and the rest of the 360 goes unused | 2073600 / 6220800 | 250 | 4.0 ms | 518 M |
| 5 | Back to 4K for work, with a second computer beside the first | 8294400 / 0 | 180 | 5.6 ms | 1,493 M |

Step 3 makes the claim: a quarter of the dots, twice the pictures, half the drawing. Step 4 is the catch: a faster graphics card would not help there.

## Components, builds and tour

- **Categories:** the two modes, overclock setting, ports and cables, adaptive sync, HDR, second picture, USB ports, stand.
- **Builds:** One player with story games at the weekend and a ranked shooter on weeknights, who would otherwise buy two screens. A designer who never switches, who should pay for a better 4K panel and not for the second mode.
- **Signature step:** `four-dots-act-as-one`
- **Question:** The screen goes from 4K at 180 Hz to 1080p at 360 Hz. What happens to the dots the graphics card must draw each second? A: they double. B: they halve. C: they stay the same. Answer: B.

## Tests that only this twin has

- Own and repeated dots add to 8,294,400 on every step.
- In the fast mode, repeated is exactly three times own.
- Drawn is own dots times pictures a second, and the ratio of step 3 to step 1 is one half exactly.
- A second picture is refused in the fast mode.
- With 4 ms of processor work, no setting on the monitor gives more than 250 pictures a second.

## Open questions

- Whether step 2's in-between state, 1080p still at 180 Hz, is what a computer really does on switching. If the computer goes straight to the top rate, join steps 2 and 3.
- Whether the monitor repeats each dot plainly or smooths the edges between them. The ledger holds only for plain repeating.
- How long the panel's dots take to change colour. At 2.8 ms a picture it matters whether they finish in time, and Dell's 0.5 ms is a best case.
- Whether 4K at 180 Hz is compressed on DisplayPort 1.4. The guide lists compression and gives no link speed.
