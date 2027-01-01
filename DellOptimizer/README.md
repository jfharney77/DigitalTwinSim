# DellOptimizer

A twin of Dell Optimizer. Its one idea: **A laptop that locks a minute after its camera sees no face: far better than a timer when you leave, and wrong when you have only turned your head.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOptimizer.md`](../product_specs/DellOptimizer.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOptimizer        # backend :8260, frontend :5433
```

Trace endpoint: `GET /api/presence` (8 steps, the last 5 of them the act, `presence`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-face-is-not-gone` (`#tour/no-face-is-not-gone`); the beat before it, `the-camera`, carries the question.

## The act

The minutes of the day, in minutes. The rows add to the last column on every step.

| Step | Label | As it should be | Open with nobody there | Locked with somebody there | At the desk or on a break |
|---|---|---|---|---|---|
| 3 | Only the clock of Windows | 420 | 60 | 0 | 480 |
| 4 | One minute after the face has gone | 474 | 6 | 0 | 480 |
| 5 | Turned to the big screen | 415 | 6 | 59 | 480 |
| 6 | The laptop is moved | 474 | 6 | 0 | 480 |
| 7 | Somebody has switched it off | 420 | 60 | 0 | 480 |

Under the map the reader sets "Lock after" (5 choices) and "Each of the six breaks" (3 choices) and "You look away for" (6 choices). The page looks up one of 90 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Walk Away Lock locks the computer when the user is not in the sensor's view. It waits 60 seconds unless somebody changes that. [Dell Optimizer 6.0, overview and common questions](https://www.dell.com/support/kbdoc/en-in/000273253/dell-optimizer-6-0-overview-and-common-questions?lang=en), read 2026-12-30.
- It also locks with somebody there: when the face is turned "more than about 90 degrees" away, when a mask, sunglasses, a beard or a hand hides it, in poor light, or when the face is off to one side. [Dell KB 000209973, Walk Away Lock](https://www.dell.com/support/kbdoc/el-gr/000209973/dell-optimizer-walk-away-lock-is-a-feature-of-users-presence-detection-module?lang=en), read 2026-12-30.
- With an outside monitor connected the sensor stays at work unless that is switched off. The setting can be seen only while a monitor is connected. The sensor of the laptop and one in a monitor or webcam do not work at the same time. [Dell KB 000299986, presence detection and external monitors](https://www.dell.com/support/kbdoc/en-gb/000299986/dell-optimizer-presence-detection-setting-cannot-be-modified-without-external-monitor-connected), read 2026-12-30.
- The camera must have the right sensor, and not every model has one. It can also warn when somebody has stood behind you for more than three seconds. [Dell Optimizer, overview and common questions](https://www.dell.com/support/kbdoc/en-us/000128673), read 2026-12-30.
- In My Dell, the sister program for home laptops, the lock waits while a program plays sound or video, as in a call. For Optimizer no page was found that says so. [My Dell 2.0, user presence detection](https://www.dell.com/support/kbdoc/en-uk/000198738/my-dell-2-0-user-presence-detect), read 2026-12-30.

**Worked out from those**

- Six breaks of 15 minutes are 90 minutes away. With a wait of ten minutes 60 of them are open, and with one minute 6. An hour with the face turned away is locked for 59 minutes in the worst case.

**Chosen for this example**

- The day of 480 minutes, its breaks, the hour in front of the big screen, the ten minutes of Windows' own clock, and the two buyers. Whoever is at the desk is taken to touch a key or the mouse at least every ten minutes. How often people are locked out in real life was not found.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec did not know whether an outside monitor changes anything. Dell's article says that detection stays on with a monitor connected unless somebody switches that off, so the twin's third step holds, and the switch is offered as a way out beside moving the laptop.
- The strip of the day is drawn as two halves with one cell for each minute, and time away with the laptop locked is dark, so that it can be told from time at work.
- What the camera keeps is still open: none of Dell's five pages read for this says it, and the twin says that it does not know.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the minutes add to 480 on every step
- the lock is told only what the camera sees
- a shorter wait never leaves more open and never locks out less
- without the sensor it is the clock again
- the cells are the ledger
- the panel uses the same rule as the day

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
