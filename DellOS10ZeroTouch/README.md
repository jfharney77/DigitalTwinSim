# DellOS10ZeroTouch

A twin of SmartFabric OS10 Zero-Touch Deployment. Its one idea: **New switches that ask the network for their settings and follow the answer: forty are ready with nobody there, a wrong digit in the file reaches all forty, and a stranger's laptop can answer too.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOS10ZeroTouch.md`](../product_specs/DellOS10ZeroTouch.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOS10ZeroTouch        # backend :8342, frontend :5515
```

Trace endpoint: `GET /api/ask` (7 steps, the last 5 of them the act, `ask`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-was-there` (`#tour/nobody-was-there`); the beat before it, `no-line-no-luck`, carries the question.

## The act

How the switches stand, in switches. The rows add to the last column on every step.

| Step | Label | Set up as planned | Still asking | Not as planned | All the new switches |
|---|---|---|---|---|---|
| 2 | All plugged in, all asking | 0 | 40 | 0 | 40 |
| 3 | If the extra line is missing | 0 | 0 | 40 | 40 |
| 4 | With the line there, nobody was needed | 40 | 0 | 0 | 40 |
| 5 | One wrong digit, forty times | 0 | 0 | 40 | 40 |
| 6 | A stranger answers one of them | 39 | 0 | 1 | 40 |

Under the map the reader sets "How they are set up" (3 choices) and "What goes wrong" (3 choices) and "Switches" (6 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The later guide for version 10.5.6 still has the chapter and lists the orders reload ztd, show ztd-status, ztd cancel, ztd start and ztd stop. Only its list of contents could be read. [Dell SmartFabric OS10 User Guide 10.5.6, zero-touch deployment](https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/smartfabric-os-user-guide-10-5-6/dell-smartfabric-os10-zero-touch-deployment?guid=guid-95ca07a2-2bcb-4ea2-84ef-ef9d11a4fa0e&lang=en-us), read 2026-12-30.

**Read elsewhere**

- It is on by itself when a switch with OS10 from the factory starts for the first time. The switch asks on all its ports, and the address server must answer with option 240, the place of a script. Without that answer it gives up after five minutes. [Dell SmartFabric OS10 User Guide 10.5.0, page 107 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=107), read 2026-12-30.
- The script names up to three files: an operating system, a list of settings and a program to run at the end. At least one is needed. The switch restarts once at most, nobody can type settings while it runs, and it works only with IPv4. [Dell SmartFabric OS10 User Guide 10.5.0, page 107 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=107), read 2026-12-30.
- The order "reload ztd" starts it again and deletes the settings the switch starts with, after a yes. After a finished run the status shown is "disabled". [Dell SmartFabric OS10 User Guide 10.5.0, page 108 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/MX9116n/Manual/591713?page=108), read 2026-12-30.
- A rule for American government networks says that a router in an operational network must not have zero-touch deployment on, because files on their way over the network can be caught and changed. [Security rule V-269885 for Dell OS10 routers, STIG Viewer](https://www.stigviewer.com/stigs/dell_os10_switch_router/2024-12-11/finding/V-269885), read 2026-12-30.
- A device may get answers from several address servers. The rule book for them lets the maker decide which one it takes, and names the first to arrive as an example. [RFC 2131, Dynamic Host Configuration Protocol, section 4.4.1](https://freesoft.org/CIE/RFC/2131/30.htm), read 2026-12-31.

**Worked out from those**

- 40 switches at 15 minutes each are 10 hours with a cable. Preparing the servers takes 2 hours once, so the two ways cost the same at 8 switches.

**Chosen for this example**

- That the switch takes the answer that arrives first. The pages read don't say how OS10 chooses, or whether it can check who wrote the script.
- The hall with 40 switches, the 15 minutes for each by hand, the 2 hours of preparation, the wrong digit, and the laptop.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec has the switches give up and then start once more. The guide doesn't say that a switch asks again by itself after giving up, so the missing line is shown as what would happen without it, and not as the first act of the same morning.
- The spec's column of minutes at a switch is 0 on every step. The twin shows the hours that typing would have taken beside it, 10 for 40 switches.
- Which of two answers wins is not in the guide pages read. The twin draws the laptop as the first to answer and says that this is assumed.
- Months later the feature is started again with the order reload ztd, because the guide shows it as disabled after a finished run.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every switch is counted on every step
- without option 240 no switch is set up
- with it all are and nothing was typed
- switches that read the same file are all right or all wrong
- a stranger gets one
- a switch that does not ask cannot be changed by an answer
- ten hours by hand and even at eight

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
