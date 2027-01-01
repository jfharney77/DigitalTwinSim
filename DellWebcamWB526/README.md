# DellWebcamWB526

A twin of Dell Pro 5 Webcam 2K WB526. Its one idea: **A webcam that bends down to show the paper on your desk and pulls the slanted picture straight: the far edge gets bigger and no sharper, and you are gone meanwhile.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellWebcamWB526.md`](../product_specs/DellWebcamWB526.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellWebcamWB526        # backend :8364, frontend :5537
```

Trace endpoint: `GET /api/bow` (7 steps, the last 5 of them the act, `bow`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `straight-but-not-sharper` (`#tour/straight-but-not-sharper`); the beat before it, `a-road-into-the-distance`, carries the question.

## The act

What the sent picture shows, in %. The rows add to the last column on every step.

| Step | Label | You | The paper | Anything else | The whole picture |
|---|---|---|---|---|---|
| 2 | The call begins | 40 | 0 | 60 | 100 |
| 3 | The camera is tipped forward | 0 | 35 | 65 | 100 |
| 4 | Four corners, and the sheet is straight | 0 | 80 | 20 | 100 |
| 5 | A hand points at a line | 0 | 70 | 30 | 100 |
| 6 | Tipped back up | 40 | 0 | 60 | 100 |

Under the map the reader sets "The camera" (3 choices) and "The slanted sheet fills" (4 choices) and "The sheet and its print" (6 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- $119.99. It has a Sony sensor and signs you in to Windows by your face. Document View is on this one and on the 4K model, the Pro 7. [Dell blog, Dell Pro webcams](https://www.dell.com/en-us/blog/dell-pro-webcams-ai-imaging-secure-login-smarter-collaboration/), read 2026-12-30.

**Read elsewhere**

- For Document View, "tilt the webcam down 60 degrees toward your desk". Then take a picture, "adjust the 4 dots to align with the document boundaries" and apply. If the sheet is moved, do it again. [Dell Pro 5 Webcam 2K WB526 user's guide, a copy at a dealer](https://cdn.iceshop.nl/objects/mmo_148400043_1783011703_1193_3731819.pdf), read 2026-12-30.
- 2K QHD at 30 pictures a second, Full HD at 30, HD at 30 or 60. A view of 65 or 78 degrees. [Dell Pro 5 Webcam 2K WB526 user's guide, a copy at a dealer](https://cdn.iceshop.nl/objects/mmo_148400043_1783011703_1193_3731819.pdf), read 2026-12-30.
- It tips forward by up to 90 degrees, and Document View can be set to come on by itself at 60. The cable is fixed and stiff enough to move the camera. [Tom's Hardware, Dell Pro 5 Webcam 2K review](https://www.tomshardware.com/peripherals/webcams/dell-pro-5-webcam-2k-review), read 2026-12-30.
- "If you accidentally tug on the wire a little, the webcam will slide". This review gives 60 pictures a second at 2,560 × 1,440. Dell's guide says 30, and the twin follows the guide. [PC Gamer, Dell Pro 5 Webcam review](https://www.pcgamer.com/hardware/webcams/dell-pro-5-webcam-review/), read 2026-12-30.
- A small letter without a stem, such as an x, is 0.52 of the type size in Arial and 0.45 in Times New Roman. [Legge and Bigelow, Does print size matter for reading?](https://pmc.ncbi.nlm.nih.gov/articles/PMC3428264), read 2026-12-31.
- Reading needs a grid of at least 4 by 4 points for each letter, by tests with readers. [Legge and Cheung, Psychophysics of reading: implications for displaying text](https://legge.dl8.umn.edu/sites/legge.psych.umn.edu/files/2020-08/Legge%20Cheung%202004%20Psychophysics%20of%20reading-%20Implications%20for%20displaying%20text.pdf), read 2026-12-31.

**Worked out from those**

- 2,560 × 1,440 is 3,686,400 points. The sheet in the story has a near edge of 1,792 points and a far edge of 896 and stands 960 high. That is 1,290,240 points, 35% of the picture.
- An A4 sheet is 297 mm wide, so there are 6 points to the millimeter at the near edge and 3 at the far edge.
- A straight A4 sheet is less wide than the picture, so it fills 80% of it at most. That the software makes it that large, and still sends 2,560 × 1,440, is assumed. Dell doesn't say.
- A type size of one point is 0.353 mm, so a small letter in Arial is 2.6 mm high in 14-point print, 1.8 mm in 10-point and 1.1 mm in 6-point.

**Chosen for this example**

- That five points across are needed here and not four, to be on the safe side.
- The slant of the sheet, how much of the picture the person and the hand fill, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The panel for trying your own sheet asks what the camera does, and its ledger has the same three rows as the trace. What decides about reading is in the sentence beside it: pulling the sheet straight never changes it.
- The spec has the straightened sheet fill the whole picture. An A4 sheet has another shape than the picture, so here it fills 80% and a bar stays free at each side. With a hand on it, 70%.
- The points under the hand follow from that: 1.13 million are left, where the spec says 1.10.
- The spec asked whether the sheet arrives the right way up for the others. Neither Dell's guide nor the two reviews say, so the twin leaves it open.
- The spec's inches are millimeters here: 6 points to the millimeter at the near edge and 3 at the far one.
- The monitor isn't drawn. A bar shows how far the camera is tipped, because blocks can't be drawn at a slant.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the picture is one hundred parts on every step
- you and the paper are never in the picture together
- the squares agree with the points
- straightening changes the share and never the measured points
- the far edge is where it is stretched most
- a hand covers an eighth
- only filling more of the picture gives more points

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
