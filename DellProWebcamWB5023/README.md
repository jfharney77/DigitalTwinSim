# DellProWebcamWB5023

A twin of Dell Pro Webcam WB5023. Its one idea: **A webcam that follows a face by cutting the picture smaller: up to 1.33 times zoom every pixel of a 1080p call is still from the lens, and at 4 times only one in nine is.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProWebcamWB5023.md`](../product_specs/DellProWebcamWB5023.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProWebcamWB5023        # backend :8221, frontend :5394
```

Trace endpoint: `GET /api/follow` (7 steps, the last 5 of them the act, `follow`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-first-zoom-is-free` (`#tour/the-first-zoom-is-free`); the beat before it, `the-cut-follows`, carries the question.

## The act

The pixels in every frame that is sent, in pixels. The rows add to the last column on every step.

| Step | Label | From the lens | Made up | One frame of the call |
|---|---|---|---|---|
| 2 | The whole view, shrunk to fit | 2,073,600 | 0 | 2,073,600 |
| 3 | You lean aside, and the cut goes with you | 2,073,600 | 0 | 2,073,600 |
| 4 | 1.33 times: exactly enough | 2,073,600 | 0 | 2,073,600 |
| 5 | Twice, by hand | 921,600 | 1,152,000 | 2,073,600 |
| 6 | Four times, as far as it goes | 230,400 | 1,843,200 | 2,073,600 |

Under the map the reader sets "Zoom" (8 choices) and "Size of the call" (3 choices) and "The camera's picture" (2 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Digital zoom of up to 4 times, a view of 65 or 78 degrees, autofocus, and pictures of "2K QHD" at 24 or 30 a second and "Full HD" at up to 60. [Dell Pro Webcam WB5023 product guide](https://www.delltechnologies.com/asset/en-in/products/electronics-and-accessories/technical-support/dell-pro-webcam-wb5023-product-guide.pdf), read 2026-12-30.
- Framing can wander when the user is more than 2 m away or looks down, so that the eyes are not seen. [Dell support, Dell Webcam Unwanted Moving or Zoom In-out When Using AI Autoframing](https://www.dell.com/support/kbdoc/en-in/000203050/&), read 2026-12-30.
- On the 4K model WB7022, framing works only while the camera is set to its full picture at 24 or 30 a second, and "Auto Framing zoom-in will stop working at Full-HD resolution". Nothing of the kind was found for the WB5023. [Dell support, WB7022 UltraSharp Webcam Usage and Troubleshooting Guide](https://www.dell.com/support/kbdoc/en-us/000189066), read 2026-12-30.
- $119.99 in the United States. The sensor is named, a Sony STARVIS, and its number of points is not. [Dell shop page, Dell Pro Webcam WB5023](https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-webcam-wb5023-2k-qhd/phk58/-), read 2026-12-30.

**Read elsewhere**

- In pixels these are 2,560 × 1,440 and 1,920 × 1,080. USB 2.0 carries no more than Full HD at 60 a second. [Notebookcheck, Dell Pro 2K Webcam WB5023 review](https://www.notebookcheck.net/Dell-Pro-2K-Webcam-WB5023-review-Zoom-and-Teams-certified-webcam-with-HDR-and-AI-Auto-Framing.654152.0.html), read 2026-12-30.
- If the user is within 2 meters, the camera follows one person. Lens, sensor, microphone, light, clip and tripod thread are the parts Dell labels. [Dell Pro Webcam WB5023 user's guide, a copy on a price-comparison site](https://gzhls.at/blob/ldb/8/4/2/2/85a0b056564f99d1df279c86eb8bbd4c188a.pdf), read 2026-12-30.
- "There are few seconds of delay between the subject moving and the camera adjusting the framing." [Notebookcheck, Dell Pro 2K Webcam WB5023 review](https://www.notebookcheck.net/Dell-Pro-2K-Webcam-WB5023-review-Zoom-and-Teams-certified-webcam-with-HDR-and-AI-Auto-Framing.654152.0.html), read 2026-12-30.

**Worked out from those**

- At zoom z the cut holds 2,560 × 1,440 / z² points. A Full HD frame needs 1,920 × 1,080. The two are equal at 1,440 / 1,080, which is 1.33. At 4 times the cut is 640 × 360, a ninth of the frame.
- That framing and zoom cut a piece out of the picture is inferred: the zoom is digital and no drawing shows a moving part. If the sensor has more points than the 2,560 × 1,440 it reports, more of the zoom is free than shown here.
- "Made up" means that the frame has more pixels than the cut has points. How Dell's chip fills the difference is not published. It does not matter whether the camera or the call program does the resizing: the count is the same.
- Going from 78 to 65 degrees narrows the view 1.27 times. If the camera does that by cutting too, which Dell does not say, it uses up most of the free 1.33.

**Chosen for this example**

- The person in the story, where they lean, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Steps 4 and 5 are zoomed by hand and not by the framing. Dell says of the 4K model WB7022 that its framing stops zooming in at Full HD, so the WB5023's framing may well stop at 1.33 too. Dell does not say so for this model.
- The spec's side panel for calls at 2,560 × 1,440 is a line in every step's readings and a choice in the what-if panel, because its total is different.
- Dell's labelled drawing of the camera exists only in a PDF, so the page has no picture to compare with.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the five steps read as the spec has them
- lens and made up are the whole frame and the lens never gives more
- free up to a third closer and not a hair further
- a call at full size has no free zoom
- a 4k camera is free up to twice
- the cut stays inside the picture and cannot move without zoom
- the squares drawn are the points counted

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
