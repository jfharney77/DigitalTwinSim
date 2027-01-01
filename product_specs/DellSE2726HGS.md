# Dell 27 240Hz Monitor (SE2726HGS): shows 240 pictures a second, and in one of its settings none of them is ever finished

- **Twin:** [`DellSE2726HGS/`](../DellSE2726HGS/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `NvidiaGSync` is about when a new picture may begin, and leaves out how long a point needs to change. `DellAlienware25` is limited by its socket. Here socket and timing are fine, and the liquid in the glass is what counts.

## The idea

A new picture every 4.17 milliseconds is the promise on the box. A point on an LCD is a tiny drop of liquid crystal that has to turn, and turning takes time. If it takes longer than 4.17 ms, the next picture arrives while the last one is still on its way, and nothing on the screen is ever quite what it should be. The menu of this monitor offers four speeds, and Dell's own page gives a time for each. The one called Fast needs 5 ms. With it the 240 pictures are there, and not one is ready. The quicker settings push the crystals harder, and they swing past their mark. So the owner chooses between a shadow behind moving things and a bright seam in front of them.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 27 inches, 1,920 x 1,080, IPS, 240 Hz over HDMI, 169.99 dollars, and not available on the day the copy was made | read from Dell, summarised ([shop page](https://www.dell.com/en-us/shop/p/APD/210-BVNC/), stored copy of 2026-12-21) |
| Times from grey to grey: 5 ms, 3 ms, 1 ms and 0.5 ms, with names such as Fast, Super Fast and Extreme | read from the same page |
| Which name goes with which time | uncertain. Dell's page puts Extreme at 1 ms, and the press puts it at 0.5 ([Gizmochina](https://www.gizmochina.com/2026/02/18/dell-se2726hgs-se2726hg-240hz-gaming-monitors/)) |
| Pushing harder makes the crystals overshoot | from memory. Widely known, and not measured for this monitor |
| Makers name the best case. Many changes, above all between dark greys, take longer | from memory |
| Every point changes with every picture | illustrative, and the worst case |

**Added up:** 1,000 / 240 = 4.17 ms for each picture. Turning takes 240 x 3 = 720 ms of each second at the 3 ms setting, 240 at 1 ms and 120 at 0.5 ms. At 5 ms it would take 1,200, and there are only 1,000.

## The picture

- **Front:** [Dell's page](https://www.dell.com/en-us/shop/p/APD/210-BVNC/), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/peripherals/monitors/s-series/se2726hgs/media-gallery/monitor-se2726hgs-black-gallery-1.psd?fmt=png-alpha&pscan=auto&scl=1&hei=804&wid=870&qlt=100,1&resMode=sharp2&size=870,804&chrss=full).

The address comes from Dell's page; the picture was not looked at. Pair the screen, the stand and the three sockets. Show it live from Dell (skill, step 8). Do not copy it.

## The map

One point of the screen, enormous, with **a crystal that turns like the hand of a clock from dark to light**. Under it a strip of one second with **240 marks, and between them the time in which the hand is moving, in grey, and at rest, in white**. Beside it a moving ball as the eye sees it, with its shadow or its seam. A knob with four positions. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `turn`. **Ledger:** the 1,000 ms of one second for one point: turning, settled. The total is 1,000 on every step.

| Step | What happens | Turning / settled |
|---|---|---|
| 1 | An office picture at 60 Hz with the 5 ms setting | 300 / 700 |
| 2 | 240 Hz with the same setting. The next picture always comes too soon | 1,000 / 0 |
| 3 | 240 Hz with 3 ms | 720 / 280 |
| 4 | 240 Hz with 1 ms | 240 / 760 |
| 5 | 240 Hz with 0.5 ms. The crystals swing past their mark, and moving things get a bright seam | 120 / 880 |

Step 2 makes the claim, with Dell's own figures. Step 5 is the cost of the cure. The best setting lies between them, and only the eye can find it.

## Components, builds and tour

- **Categories:** crystal, push, settings, rate, light behind the glass, sockets, matching the rate to the computer, eye, stand.
- **Builds:** A player on a small budget who sees the shadow and turns the knob. A bookkeeper, for whom 60 Hz and any setting will do.
- **Signature step:** `never-quite-there`
- **Question:** A monitor runs at 240 Hz and its points need 5 ms. How many of the 240 pictures are fully drawn? A: all. B: 200. C: none, if every point changes. Answer: C.

## Tests that only this twin has

- The two figures add to 1,000 on every step.
- Settled is zero as soon as the turn takes longer than the picture lasts.
- At a lower rate the same setting always leaves more time settled.
- A still picture is settled all the time at every setting.

## Open questions

- Measured times for this monitor. A test site has reviewed the 24-inch sister, and its figures did not come through.
- The catalog has an item (DCI-313) that works out how crystals turn from physics. It is in progress there. The twin should use it once it is built, and not a straight line.
- Which setting it is delivered with. That decides whether step 2 happens to real people.
