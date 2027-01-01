# DellUniversalDockD6000S

A twin of Dell Universal Dock D6000S. Its one idea: **A dock that puts three screens on any USB socket by having the laptop's processor squeeze and send only what changed: nearly free for office work, and not for a film on every screen.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellUniversalDockD6000S.md`](../product_specs/DellUniversalDockD6000S.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellUniversalDockD6000S        # backend :8275, frontend :5448
```

Trace endpoint: `GET /api/patches` (7 steps, the last 5 of them the act, `patches`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `only-what-moved` (`#tour/only-what-moved`); the beat before it, `a-quiet-page`, carries the question.

## The act

The points of one second, in million points. The rows add to the last column on every step.

| Step | Label | Sent to the dock | Not sent | Every point the screens show |
|---|---|---|---|---|
| 2 | A finished page, and nothing moves | 0 | 497.7 | 497.7 |
| 3 | Somebody types | 0.5 | 497.2 | 497.7 |
| 4 | A film in a quarter of the screen | 49.8 | 447.9 | 497.7 |
| 5 | A long page is scrolled fast | 497.7 | 0 | 497.7 |
| 6 | The laptop starts again | 0 | 497.7 | 497.7 |

Under the map the reader sets "On every screen" (5 choices) and "4K screens" (3 choices) and "The driver" (2 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Two DisplayPort sockets and one HDMI. Over USB-C up to three screens, two at 60 pictures a second and the third at 30; over USB-A up to two. It needs the DisplayLink driver and gives the laptop up to 65 W, over USB-C only. [Dell Universal Dock D6000S spec sheet](https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-universal-dock-d6000s-spec-sheet.pdf), read 2026-12-30.
- Dell on the D6000, the model it was made from: the squeezing uses "the CPU process power but not" the graphics card, the way to the dock "is capped at USB 3.1 Gen1 (5Gbps)", and "video is not available outside the operating system". [How to Use and Troubleshoot Dell Universal Dock D6000](https://www.dell.com/support/kbdoc/en-bo/000132058/how-to-use-and-troubleshoot-dell-universal-dock-d6000), read 2026-12-30.
- Dell counts the D6000S among its universal docks beside the D6000 and the UD22. For a laptop of any maker its guide suggests the UD22 or the D6000. [Guide to Dell Docking Stations](https://www.dell.com/support/kbdoc/en-gy/000124295/guide-to-dell-docking-stations), read 2026-12-30.
- The UD22 works with the driver and also without it, then with two screens. [Dell Universal Dock UD22 product guide](https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-universal-dock-ud22-product-guide.pdf), read 2026-12-30.

**Read elsewhere**

- "Only changes to the screen content need to be transmitted", and the dock's chip keeps the current picture in a memory of its own. Lag may show in games and film editing. Protected films may stay dark. Newer chips let the graphics chip do most of the squeezing. [Plugable, What is DisplayLink technology?](https://plugable.com/blogs/news/what-is-displaylink-technology), read 2026-12-30.
- Sold at about 250 dollars. Dell's own shop page for it now shows other accessories, so ask before you order many. [Dell D6000S, at Best Buy](https://www.bestbuy.com/product/dell-d6000s-usb-c-or-usb-a-universal-docking-station-black/J3K4L67T7J/sku/12830529), read 2026-12-30.
- The squeezing "is adaptive, adjusting dynamically based on the content and available USB bandwidth". [Plugable, What is DisplayLink technology?](https://plugable.com/blogs/news/what-is-displaylink-technology), read 2026-12-31.

**Worked out from those**

- 3,840 x 2,160 x 60 is 497.7 million points a second for one 4K screen. With 24 bits each that is 11.9 Gb/s, and the cable carries 5.
- A film in a quarter of the screen changes 1,920 x 1,080 points 24 times a second: 49.8 million, or 1.2 Gb/s before squeezing.

**Chosen for this example**

- That fast scrolling over a whole screen may stutter. Dell gives no figure for how strongly the driver squeezes, so the twin shows what comes before.
- Typing: 5 strokes a second, each repainting 100,000 points. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The tour asks how much has to be sent while somebody types, and not which work costs most, because the question has to be answered by the next beat, and that is the one about typing.
- Whether Dell still sells the dock stays open. No Dell page calls it ended, Dell's guide to docks still lists it, and two shops sell it, but Dell's own shop address for it now shows other accessories.
- Dell's words on the processor, the 5 Gb/s and the dark start-up screen are about the D6000. No page says them of the D6000S by name, and the facts say so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for the points of one second
- the five steps send what the spec says
- a still picture sends nothing on any number of screens
- typing changes one point in a thousand
- the cable never carries more than 5
- one whole screen of film fits and two do not
- without the driver no screen shows anything
- the drawn film is a quarter of the picture

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
