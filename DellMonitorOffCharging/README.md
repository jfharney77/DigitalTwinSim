# DellMonitorOffCharging

A twin of USB-C hub monitor. Its one idea: **A monitor that goes dark when you press its button and goes on charging the laptop: handy overnight, and the one button doesn't turn off everything behind it.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellMonitorOffCharging.md`](../product_specs/DellMonitorOffCharging.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellMonitorOffCharging        # backend :8405, frontend :5578
```

Trace endpoint: `GET /api/lights-out` (7 steps, the last 5 of them the act, `lights-out`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `dark-is-not-off` (`#tour/dark-is-not-off`); the beat before it, `the-meter-runs`, carries the question.

## The act

The 24 hours of a day, in hours. The rows add to the last column on every step.

| Step | Label | With a picture | Dark, with power on the cable | Dark, with nothing on the cable | One day |
|---|---|---|---|---|---|
| 2 | The monitor from the label | 8 | 0 | 16 | 24 |
| 3 | A laptop by day, taken home at six | 8 | 0 | 16 | 24 |
| 4 | The laptop stays on the cable, awake | 8 | 16 | 0 | 24 |
| 5 | The line in the menu turned off | 8 | 0 | 16 | 24 |
| 6 | Charging on, and the laptop shut down | 8 | 16 | 0 | 24 |

Under the map the reader sets "At night the laptop" (4 choices) and "USB-C charging in the menu" (2 choices) and "Hours with a picture" (3 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A line in the menu, USB-C charging, has two settings for the time when the monitor is off. On in Off Mode "allows charge to the personal computer over Type C cable while the monitor power button is turned off." Off in Off Mode doesn't. Dell's article doesn't say which one a new monitor has. [Dell 000192322, Troubleshooting Dell Monitors with USB Charging Feature](https://www.dell.com/support/kbdoc/en-in/000192322/dell-u3821dw-monitor-usb-charging-issues), read 2027-01-01.
- With Power Button Sync a short press on the monitor's button also sends the laptop on the cable to rest, and a press of ten seconds shuts it down. [Dell 000218558, How to Use Dell Power Button Sync for Dell Monitors](https://www.dell.com/support/kbdoc/en-us/000218558), read 2027-01-01.
- Owners of a U2723QE report that the line works only while the monitor is off or on standby. Charging can't be stopped while there is a picture. [Dell community, How to disable USB-C charging on Dell U2723QE](https://www.dell.com/community/en/conversations/latitude/how-to-disable-usb-c-charging-on-dell-u2723qe/647f9fc9f4ccf8a8de4b183d), read 2027-01-01.

**Read elsewhere**

- The P2724DEB uses 0.3 W when it is off and when it is on standby, 0.9 W on standby with a network, 26 W with a picture and 210 W at most. The 210 W are with full brightness and with "maximum power loading on all USB ports". [Dell P2724DEB User's Guide, page 21, at a manuals site](https://www.manualslib.com/manual/3362214/Dell-P2724deb.html?page=21), read 2027-01-01.
- The guide of the U2724DE has the same line in its menu, for up to 90 W. [Dell U2724DE User's Guide, page 70, at a manuals site](https://manualowl.com/m/Dell/U2724DE/Manual/712782?page=70), read 2027-01-01.
- With Dell laptops that have Power Button Sync, the line in the P2425HE's menu can't be chosen, and it is fixed at On in Off Mode. [Dell P2425HE User's Guide, page 80, at a manuals site](https://manualowl.com/m/Dell/P2425HE/Manual/731129?page=80), read 2027-01-01.

**Worked out from those**

- Eight hours at 26 W and 16 hours at 0.3 W are 213 Wh. A laptop that takes 30 W for eight hours adds 240 Wh. If it stays awake, 16 hours at 15 W are 240 more, and the day comes to 693 Wh. A battery of 60 Wh lasts four hours at 15 W.

**Chosen for this example**

- The laptop: 30 W by day, 15 W when it stays awake at night, 2 W when it sleeps, nothing when it is shut down, and a battery of 60 Wh. Losses in the monitor's power supply aren't counted, so real figures are higher. A kilowatt-hour at 17 cents. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- For Dell laptops that share their power button with the monitor, the spec says that charging doesn't work. The guide of the P2425HE is clearer: the line in the menu can't be changed, and it stays at On in Off Mode. So one press puts both to rest, and the cable stays live.
- How the line is set on a new monitor was looked for in Dell's article, in two guides and in a forum thread, and isn't there. The twin says that it has to be looked up.
- A laptop that sleeps at 2 W was added to the panel, as an example. It is the case in which the menu line does no harm.
- The row for the dark hours says "power on the cable" and not "charging", because in the last step the cable is live and the laptop, which is shut down, takes nothing.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every hour of the day is counted once
- the days energy
- with nothing on the cable the menu line changes nothing
- the button never changes what the laptop draws while charging is on
- without the cable an awake laptop is never fuller in the morning
- for a laptop that stays awake neither setting is good

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
