# DellIntegratedRackController

A twin of Integrated Rack Controller. Its one idea: **A controller that lets a leak in a water-cooled rack drip for up to five minutes: the servers can be shut down before their water is cut, and the price is counted in litres on the floor.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIntegratedRackController.md`](../product_specs/DellIntegratedRackController.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIntegratedRackController        # backend :8242, frontend :5415
```

Trace endpoint: `GET /api/drip` (7 steps, the last 5 of them the act, `drip`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `dry-floor-or-clean-stop` (`#tour/dry-floor-or-clean-stop`); the beat before it, `it-drips`, carries the question.

## The act

What the servers are doing, in servers. The rows add to the last column on every step.

| Step | Label | Working | Shut down in good order | Stopped in the middle of work | Servers in the rack |
|---|---|---|---|---|---|
| 2 | A dry floor | 36 | 0 | 0 | 36 |
| 3 | Clock at zero: the water stops at once | 0 | 0 | 36 | 36 |
| 4 | Clock at 120: it drips, and nothing closes | 24 | 12 | 0 | 36 |
| 5 | All off after 90 seconds, and then it closes | 0 | 36 | 0 | 36 |
| 6 | Nobody answers, and it closes anyway | 0 | 0 | 36 | 36 |

Under the map the reader sets "The clock is set to" (7 choices) and "The last server needs" (5 choices) and "The console" (3 choices). The page looks up one of 105 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **The controller in its tray:** 3 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/pe_irc_ism_pub/integrated-rack-controller-overview?guid=guid-e7cce43e-3ec7-4db8-9256-ba276cfda1a1&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/pe_irc_ism_pub/images/GUID-DAE570AD-1EA3-4E00-8143-650F4E196B19-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- A device of its own, made "to detect and manage leaks at the rack level". [Dell Integrated Rack Controller User's Guide 1.0.0, About Integrated Rack Controller](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/irc_1.0.0_ug/About-Integrated-Rack-Controller?guid=guid-e3a06dc3-62c1-4945-9c71-e98dd5a4a149&lang=en-us), read 2026-12-27.
- "By default, the active CloseValves policy on IRC turns off the Rack Isolation Valves when it detects a leak." [Dell Integrated Rack Controller User's Guide 1.1.0, Policy Settings](https://www.dell.com/support/manuals/en-nz/integrated-rack-controller/irc_1.1.0_ug/policy-settings?guid=guid-54d83a21-3bb4-4934-b765-968ff228684f&lang=en-us), read 2026-12-30.
- "You can set the watchdog timeout between 0 and 300 s." Until it ends, the controller holds its answer back. The page names no default time. [Dell Integrated Rack Controller User's Guide 1.1.0, Policy Settings](https://www.dell.com/support/manuals/en-nz/integrated-rack-controller/irc_1.1.0_ug/policy-settings?guid=guid-54d83a21-3bb4-4934-b765-968ff228684f&lang=en-us), read 2026-12-30.
- "If the console sends a pet watchdog signal during this time, the countdown resets." The page names no limit to how often. [Dell Integrated Rack Controller User's Guide 1.1.0, Policy Settings](https://www.dell.com/support/manuals/en-nz/integrated-rack-controller/irc_1.1.0_ug/policy-settings?guid=guid-54d83a21-3bb4-4934-b765-968ff228684f&lang=en-us), read 2026-12-30.
- "If the console confirms shutdown is complete, the system resumes its actions immediately." Both signals go through a programming interface called Redfish and not through the controller's own web page. [Dell Integrated Rack Controller User's Guide 1.0.0, Policy settings](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/irc_1.0.0_ug/policy-settings?guid=guid-54d83a21-3bb4-4934-b765-968ff228684f&lang=en-us), read 2026-12-30.
- From version 1.1 on, the controller can also send shutdown orders to the servers itself. By default these are ForceOff, which stops a server at once. A gentler order can be chosen instead. [Dell Integrated Rack Controller User's Guide 1.1.0, Automated System Shutdown](https://www.dell.com/support/manuals/en-nz/integrated-rack-controller/irc_1.1.0_ug/automated-system-shutdown?guid=guid-fb5066c6-c812-489d-9018-52e8f2835833&lang=en-us), read 2026-12-30.
- The rope sensors know two states, fluid or none. With a cooling unit in the row the controller closes the valve and sends the orders, and with one inside the rack it only sends the orders. [Rack-scale management, protection and automation for AI infrastructure, Dell InfoHub](https://www.dell.com/en-us/infohub/articles/rack-scale-management-protection-and-automation-for-ai-infrastructure-with-dell-integrated-rack-controller), read 2026-12-30.
- It is fitted at height 24 of an IR7000 rack or height 40 of an IR9000, with a drip tray, leak sensors, a valve cable and a power part. [Dell Integrated Rack Controller Installation and Service Manual, Overview](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/pe_irc_ism_pub/integrated-rack-controller-overview?guid=guid-e7cce43e-3ec7-4db8-9256-ba276cfda1a1&lang=en-us), read 2026-12-30.

**Worked out from those**

- 90 seconds at half a liter a minute are 0.75 liters. 120 seconds are 1 liter, and 300 are 2.5.

**Chosen for this example**

- 36 servers, 90 seconds until the last of them has saved its work and switched off, one after another at an even pace, and a clock set to 120 seconds.
- A leak of half a liter a minute, the same as in this course's IR7000 twin. The valves are counted as closing in no time.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The user's guide 1.1.0 was read as well as 1.0.0. The clock, its 0 to 300 seconds and both signals are the same in it. Release notes for 1.2.0 exist, and their page was empty when it was opened.
- The third row of the ledger is called 'stopped in the middle of work' and not 'cut off from water'. It then holds however a server stops: by its own protection, or by the ForceOff that version 1.1 can send.
- Two pages of the 1.1.0 guide name different defaults: closing the valves, and closing them and forcing the servers off. The twin shows the first, and the options name both.
- The guide names no limit to how often the console may start the count again. So the rule that the valves always close within the time that was set holds only without such signals. The panel has a console that asks for more time, to show it.
- Servers switch off one after another at an even pace, so the third step already shows some of them off, and too short a clock catches the rest.
- The 36 servers are drawn as one block above the controller. In the rack there are servers above it and below it.
- Dell's page doesn't name the dark rope that lies in loops in the tray on its photo, so it isn't outlined as the leak sensor.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every server is in one row on every step
- liters are the time multiplied by the leak
- the report closes the valves before the clock ends
- the valves close within the time that was set unless the console asks for more
- with the clock at zero no server stops in good order
- the clock has to be as long as the slowest server needs
- a silent console gets water and no clean stop

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
