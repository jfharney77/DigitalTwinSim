# Dell Pro Webcam (WB5023): keeps you in the middle by cutting the picture smaller, and past 1.33 times zoom it has to make up the pixels it lost

- **Twin:** [`DellProWebcamWB5023/`](../DellProWebcamWB5023/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPro7Webcam` counts the light that lands on each pixel. This one counts the pixels, and what is left of them after framing.

## The idea

Nothing in this camera moves. When it follows a face, it cuts a smaller rectangle out of the same picture and stretches it to full size. The camera sees 2,560 by 1,440 points. A call is usually sent at 1,920 by 1,080, so there is room to spare: the camera can zoom to 1.33 times and every pixel sent is still a real one. Beyond that, some are made up from their neighbours. At the full 4x zoom, one pixel in nine came from the lens.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 2,560 x 1,440 at up to 30 frames a second, 1,920 x 1,080 at up to 60 | read from Dell's [user guide](https://gzhls.at/blob/ldb/8/4/2/2/85a0b056564f99d1df279c86eb8bbd4c188a.pdf), summarised (a copy on a price-comparison site); [Notebookcheck](https://www.notebookcheck.net/Dell-Pro-2K-Webcam-WB5023-review-Zoom-and-Teams-certified-webcam-with-HDR-and-AI-Auto-Framing.654152.0.html) lists the same |
| Digital zoom of 4x; field of view 78 degrees, or 65 by choice | read from Dell's user guide, summarised |
| Auto-framing works "within 2 meters of the webcam" | read from Dell's user guide, summarised |
| It follows with "few seconds of delay" | read in the Notebookcheck review, summarised |
| On sale in the US at $119.99 | read from Dell, summarised ([shop page](https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-webcam-wb5023-2k-qhd/phk58/-), stored copy of 2026-12-03) |
| Framing is a crop of the 2,560 x 1,440 picture | inferred: the zoom is digital and the views show no moving part. Dell's guide does not say it in those words. To check before building |
| The sensor has no spare points beyond 2,560 x 1,440 | not known. Dell gives no count; it names only a Sony STARVIS sensor |

**The arithmetic.** At zoom z the crop holds 3,686,400 / z² points. A 1,080-line frame needs 2,073,600. They are equal at z = 1,440 / 1,080, which is 1.33.

## The picture

User guide, "Views": five labelled parts (lens and sensor, microphone, light, clip, tripod thread). The copy read is a PDF, so there is no picture address to give. Look for the same figure in Dell's online manual; if there is only the PDF, the twin ships without the comparison. The front of the drawing is the lens side.

## The map

Front to rear: **lens**, **sensor, drawn as a grid**, microphone, light, image processor, **the crop rectangle**, **the scaler**, USB cable, laptop. The parts in bold carry the idea. The crop rectangle moves over the grid while the camera's outline stays still.

## The trace

After its own start-up, a phase named `follow`. **Ledger:** pixels in each frame sent: from the lens, made up. The total is 2,073,600, one 1,080-line frame.

| Step | What happens | From the lens / made up |
|---|---|---|
| 1 | The whole view, shrunk to fit the call | 2,073,600 / 0 |
| 2 | You lean to one side. The crop closes in to 1.25x and follows | 2,073,600 / 0 |
| 3 | 1.33x: the crop is exactly the size of the frame | 2,073,600 / 0 |
| 4 | 2x: the crop is 1,280 x 720 | 921,600 / 1,152,000 |
| 5 | 4x: the crop is 640 x 360 | 230,400 / 1,843,200 |

Step 3 is the signature, because it is the last frame with nothing made up. Step 5 is the price. A side panel runs the same five steps for a call sent at 2,560 x 1,440: there is no room to spare, and pixels are made up from step 2 on (2,359,296 real and 1,327,104 made up at 1.25x).

## Components, builds and tour

- **Categories:** resolution and frame rate, field of view, zoom and framing, sensor and light, focus, microphone, mounting, software, the 4K model above it.
- **Builds:** Someone who stands and moves while teaching from a desk, on 1,080-line calls, where framing is free most of the time. A person who records at full 2,560 x 1,440 for video, who should turn framing off and move the camera.
- **Signature step:** `the-first-zoom-is-free`
- **Question:** The call is sent at 1,920 x 1,080. How far can this camera zoom in before it starts making pixels up? A: not at all. B: 1.33 times. C: 4 times. Answer: B.

## Tests that only this twin has

- From the lens and made up add to the frame size on every step, for both call sizes.
- Made up is zero up to 1.33x on a 1,080-line call and above zero for any zoom on a 1,440-line one.
- Pixels from the lens follow 3,686,400 / z², computed, and never exceed the frame.
- The crop stays inside the sensor grid wherever the face goes. At 1x it cannot follow at all.

## Open questions

- Whether framing still runs when the call is sent at 2,560 x 1,440, and what size the camera sends while framing.
- Whether the sensor has more points than it reports. If it does, more of the zoom is free and 1.33 must change.
- How Dell's software stretches the picture. "Made up" means only that there are fewer real points than pixels sent, and the page should say so.
- The 4K webcam (WB726) also frames by cropping and starts with more to spare: 2x on a 1,080-line call, by the same arithmetic. Say so in the catalog.
