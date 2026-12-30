# DellS3225QC

A twin of Dell 32 Plus 4K QD-OLED S3225QC. Its one idea: **A monitor that finds your head and aims five loudspeakers at it, so that a sound can seem to come from beside you: the best seat moves with you, and there is only one.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellS3225QC.md`](../product_specs/DellS3225QC.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellS3225QC        # backend :8232, frontend :5405
```

Trace endpoint: `GET /api/follow` (8 steps, the last 6 of them the act, `follow`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-spot-follows-you` (`#tour/the-spot-follows-you`); the beat before it, `a-hand-on-the-sensor`, carries the question.

## The act

Where a sound meant for the left ear lands, in %. The rows add to the last column on every step.

| Step | Label | In the left ear | In the right ear | All of it that reaches this head |
|---|---|---|---|---|
| 2 | Spatial Audio is off | 58 | 42 | 100 |
| 3 | Switched on, and you sit still | 91 | 9 | 100 |
| 4 | Lean over with a hand on the sensor | 58 | 42 | 100 |
| 5 | The hand is gone, and the spot comes to you | 91 | 9 | 100 |
| 6 | Push the chair back | 73 | 27 | 100 |
| 7 | A friend pulls up a chair | 58 | 42 | 100 |

Under the map the reader sets "Head to the side" (6 choices) and "From the screen" (7 choices) and "The sensor" (2 choices). The page looks up one of 84 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Five loudspeakers of 5 W, "AI-driven head-tracking" and "beamforming". A 31.6-inch 4K screen at up to 120 Hz, and a USB-C cable that gives a laptop up to 90 W. No webcam. $599.99 on the copy of the page stored on 2026-12-28. [Dell 32 Plus 4K QD-OLED Monitor S3225QC, shop page](https://www.dell.com/en-us/shop/monitors/apd/dell-s-32-4k-usb-c-monitor-s3225qc/s3225qc_monitor/-), read 2026-12-30.
- Dell's own test: move 20 cm to the left, cover the sensor with a hand, move 20 cm to the right, take the hand away. "The computer should react within one second." With Spatial Audio off, a left sound comes from the left two loudspeakers. [Dell S3225QC 3D Spatial Audio User Self-Test Instructions](https://www.dell.com/support/kbdoc/en-ca/000294124/dell-s3225qc-3d-spatial-audio-user-self-test-instructions), read 2026-12-30.

**Read elsewhere**

- Sit 0.70 to 1.50 m from the screen, best between 0.70 and 1.20. From 1.20 to 1.50 m "the audio effect can diminish". The position sensor "senses head position", wants a well-lit room, and is off when Spatial Audio is off. [Dell S3225QC User's Guide, copy on a price site](https://gzhls.at/blob/ldb/2/9/8/c/4dfd3355295d99ff518e44158aba4035d276.pdf), read 2026-12-30.
- In a laboratory, a row of eight loudspeakers 1 m away sent one ear a sound 10 to 20 decibels louder than the other. Without tracking it holds for about 5 cm either side. The twin takes 10 decibels. [Ma, Hohnerlein and Ahrens, Listener-Position Adaptive Superdirective Crosstalk Cancelation, JAES 2019](https://research.chalmers.se/publication/514868/file/514868_Fulltext.pdf), read 2026-12-30.
- The company whose method this is, Audioscenic, had it working for one person at a time and was working on more. [TechRadar on Audioscenic's head-tracked sound](https://www.techradar.com/audio/i-tried-the-tech-that-gives-you-personal-dolby-atmos-sound-without-headphones-and-its-game-changing), read 2026-12-30.
- The method aims narrow beams and cancels what the wrong ear would hear. It is used in "Dell's latest monitors", which the article doesn't name. [SoundGuys, I tested Amphi Hi-D](https://soundguys.com/i-tested-amphi-hi-d-the-ai-audio-tech-that-rivals-dolby-atmos-131133), read 2026-12-30.
- In a review it worked well for games, where people sit close, and less well for films. [Expert Reviews, Dell 32 Plus review](https://www.expertreviews.co.uk/technology/monitors/dell-32-plus-review), read 2026-12-30.

**Worked out from those**

- 10 decibels is ten times the energy, so 91% lands in the wanted ear and 9% in the other.

**From memory, not checked**

- How far apart two chairs stand, and that a laptop, a console or a game has to send sound that was mixed for more than two loudspeakers to gain the most.

**Chosen for this example**

- 58% and 42% for a plain loudspeaker, that the effect is gone 15 cm off its spot and at 1.50 m, and that it fades evenly between. Nobody has published measurements of this monitor at the ears.
- The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec guessed at one listener. A review of the same maker's method says it worked for one person at a time, so the twin says so, and still says that Dell's pages name no number.
- The spec's head moves 15 cm. Dell's own test moves it 20 cm with a hand over the sensor, so the twin does the same.
- The spec's percentages were invented one by one. They now come from decibels: 10, the low end of a published laboratory measurement, and 1.4 for a plain loudspeaker, which is still the twin's own.
- A step was added for a chair pushed back to 1.40 m, because Dell's own guide says the effect fades there.
- Whether the sensor is a camera is not settled: Dell's shop page says no webcam and its guide speaks of a lens. The page says both.
- No picture of the monitor is compared, because no steady address of one was found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- two ears share one sound
- the spot is lost with the sensor covered and comes back
- covered the place decides and uncovered only the distance
- the effect holds to 1 20 and is gone at 1 50
- the friend hears a plain monitor while you do not
- there is never more than one spot on the map
- a head is drawn where it sits

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
