# DellSafeShutter

A twin of Dell SafeShutter. Its one idea: **A laptop shutter that closes by itself when the call is over: the lens is really covered all day with nobody thinking of it, and it opens for any program that is allowed to ask.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSafeShutter.md`](../product_specs/DellSafeShutter.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSafeShutter        # backend :8379, frontend :5552
```

Trace endpoint: `GET /api/shutter` (7 steps, the last 5 of them the act, `shutter`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-had-to-remember` (`#tour/nobody-had-to-remember`); the beat before it, `opened-once`, carries the question.

## The act

What the lens does all day, in minutes. The rows add to the last column on every step.

| Step | Label | Covered | Bare in a call | Bare for nothing | The working day |
|---|---|---|---|---|---|
| 2 | A laptop with nothing over the lens | 0 | 90 | 390 | 480 |
| 3 | A slider, opened at ten and forgotten | 120 | 90 | 270 | 480 |
| 4 | SafeShutter, and the call is over | 390 | 90 | 0 | 480 |
| 5 | Another program wants the camera | 385 | 90 | 5 | 480 |
| 6 | F9 is pressed in the morning and forgotten | 480 | 0 | 0 | 480 |

Under the map the reader sets "What covers the lens" (5 choices) and "Minutes of calls" (5 choices) and "Another permitted program uses the camera" (3 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The shutter "knows when to automatically open or close by syncing to your video conferencing applications", and only "if you give it permission". [Dell blog, how the SafeShutter webcam balances convenience and privacy](https://www.dell.com/en-au/blog/how-the-dell-safeshutter-webcam-balances-convenience-and-privacy/), read 2026-12-30.
- F9 turns the camera off and F4 the microphone, through "a security-hardened, hardware-controlled circuit", and both "override software settings". [Dell blog, how the SafeShutter webcam balances convenience and privacy](https://www.dell.com/en-au/blog/how-the-dell-safeshutter-webcam-balances-convenience-and-privacy/), read 2026-12-30.
- A light turns on when the camera is in use, and an audible click says that it has closed. [Dell blog, how the SafeShutter webcam balances convenience and privacy](https://www.dell.com/en-au/blog/how-the-dell-safeshutter-webcam-balances-convenience-and-privacy/), read 2026-12-30.
- The shutter came with the Latitude 9420 and 9520. [Dell blog, how the SafeShutter webcam balances convenience and privacy](https://www.dell.com/en-au/blog/how-the-dell-safeshutter-webcam-balances-convenience-and-privacy/), read 2026-12-30.
- Dell's guide to laptop cameras still lists SafeShutter: "Block camera with automated privacy shutter when not in use". It says that such features are on select models and names none. [Dell, guide to laptop cameras](https://www.dell.com/en-us/lp/hmc-laptop-cameras), read 2026-12-30.
- The same guide lists the simple slider beside it, as a camera shutter that is moved by hand. [Dell, guide to laptop cameras](https://www.dell.com/en-us/lp/hmc-laptop-cameras), read 2026-12-30.
- On the Latitude 9440 the shutter could lock shut after some time. A newer camera driver and a press of F9 bring it back. [Dell article 000219930, camera shutter fails to open on the Latitude 9440, changed 19 May 2026](https://www.dell.com/support/kbdoc/en-in/000219930/det-g&), read 2026-12-30.
- The Dell Pro 13 Premium and the Latitude 9330 and 9430 also have a camera shutter that the laptop has to open by itself: with older basic software it stayed shut at the Windows login. The article doesn't use the name SafeShutter. [Dell article 000213185, shutter can't be opened for Windows login, changed 8 December 2026](https://www.dell.com/support/kbdoc/en-us/000213185/latitude-9330-and-latitude-9430-camera-shutter-cannot-be-opened-for-windows-login-facial-recognition), read 2026-12-30.
- The sheet for the Dell Pro 14 Premium of 2026 lists a camera shutter and doesn't say what moves it. [Dell Pro 14 Premium fact sheet, March 2026](https://www.delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/selling-competitive/dell-pro-14-premium-laptop-fact-sheet.pdf), read 2026-12-30.

**Read elsewhere**

- Of 200 people asked in a study, 61.5% could remember forgetting to cover their laptop's camera again after using it. [Study of a smart webcam cover, Proceedings of the ACM IMWUT, 2021](https://yuxiwu.com/pubs/imwut21_smartwebcamcover.pdf), read 2026-12-31.

**Worked out from those**

- 480 minutes less 90 of calls are 390 in which nobody needs the lens. A slider opened at ten and forgotten leaves it bare for 360 minutes, and 270 of those are for nothing.

**Chosen for this example**

- The day from 08:00 to 16:00, its three calls of half an hour, the program that takes the camera for five minutes, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The question on the tour asks what happens when the call ends, and not how to keep the shutter shut. The answer to a question must be the signature step, and that one is the shutter closing by itself. F9 has its own step and stop.
- In the last step the three calls are drawn in blue, because the lens is covered and the callers see black. The spec didn't show that this is what a forgotten F9 costs.
- Which laptops on sale today have the shutter is only partly settled. Dell's camera guide still offers it without naming a model, so the options tell the buyer to ask.
- What the shutter does when a program without permission turns the camera on was not found. The map says so, and no step shows it.
- Whether the light is in the same circuit as the camera was not found either. Dell's text says only that it is on while the camera is in use.
- That a permitted program can open the shutter without a call follows from Dell's text, which speaks of programs for video calls. No page describes the case.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the day is 480 minutes whatever covers the lens
- the five days of the story
- with f9 pressed no program opens the shutter
- without a permitted program the shutter only opens for calls
- the light is on whenever the camera is in use
- the story marks the calls that f9 makes black

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
