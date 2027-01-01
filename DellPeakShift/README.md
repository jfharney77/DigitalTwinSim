# DellPeakShift

A twin of Peak Shift. Its one idea: **A laptop setting that runs the machine from its battery through the dearest three hours while the cable stays in: a third of the day's energy leaves the afternoon, and whoever unplugs at five leaves with half a battery.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPeakShift.md`](../product_specs/DellPeakShift.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPeakShift        # backend :8211, frontend :5384
```

Trace endpoint: `GET /api/shift` (7 steps, the last 5 of them the act, `shift`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `plugged-in-and-not-drawing` (`#tour/plugged-in-and-not-drawing`); the beat before it, `a-quiet-morning`, carries the question.

## The act

One laptop's working day, in Wh. The rows add to the last column on every step.

| Step | Label | From the wall | From the battery | Still to come | What the day's work needs |
|---|---|---|---|---|---|
| 2 | Eight o'clock, plugged in and full | 0 | 0 | 90 | 90 |
| 3 | One o'clock, and nothing has happened yet | 50 | 0 | 40 | 90 |
| 4 | Three hours without the wall | 50 | 30 | 10 | 90 |
| 5 | Five o'clock, and someone wants to leave | 60 | 30 | 0 | 90 |
| 6 | Five in the morning, full again, and the bill | 60 | 30 | 0 | 90 |

Under the map the reader sets "Each laptop draws" (4 choices) and "Dear hours, from 13:00" (4 choices) and "Lowest battery level" (4 choices). The page looks up one of 64 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- From the start to the end time the laptop runs on its battery although it is plugged in, until the battery is down to a set level. Then it takes mains current again and does not charge. From the end time to "charge start" it uses the mains and still does not charge. After that it charges as usual. [Dell Command PowerShell Provider: Peak Shift feature](https://www.dell.com/support/kbdoc/en-is/000146348/dell-command-powershell-provider-peak-shift-feature), read 2026-12-29.
- The level can be set from 15 to 100 percent. Every day of the week has its own three times, and they have to come in the right order. [Dell Command PowerShell Provider: Peak Shift feature](https://www.dell.com/support/kbdoc/en-is/000146348/dell-command-powershell-provider-peak-shift-feature), read 2026-12-29.
- On the Dell Pro 14 of 2025 the setting is in the BIOS under Power, and it is switched off when the laptop is new. [Dell Pro 14 PC14250 owner's manual, BIOS Setup options](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/bios-setup-options?guid=guid-de7dade5-0241-47e8-a5ce-eba92a224996&lang=en-us), read 2026-12-29.
- The Dell Pro 5 14 has it too: "Enables the computer to switch to battery power automatically during peak energy usage hours." Off when new. [Dell Pro 5 14 P514260 service manual, BIOS Setup options](https://www.dell.com/support/manuals/en-us/dell-pro-p514260-laptop/dell-pro-5-14-p514260-sm/bios-setup-options?guid=guid-e628b28f-7156-4549-b6f3-47a547dbb5ba&lang=en-us), read 2026-12-29.
- Dell Command PowerShell Provider sets it on many laptops from afar. Version 2.10.2 is from July 2026. [Dell Command PowerShell Provider](https://www.dell.com/support/kbdoc/en-us/000177240/dell-command-powershell-provider), read 2026-12-29.
- In March 2026 the owner of a Precision 5560 wrote that the battery ran down to 4 percent although the level was set to 35. A Dell community manager answered that the schedule is no longer offered in Dell's Windows programs and is unlikely to return there. It can still be set in the BIOS. [Dell Community, Peak Shift not respecting minimum battery threshold](https://www.dell.com/community/en/conversations/precision-mobile-workstations/peak-shift-not-respecting-minimum-battery-threshold/69b2c45a3cd05c59b01c79cd), read 2026-12-29.

**Read elsewhere**

- HP says most laptop batteries last 300 to 1,000 full charges before they hold noticeably less. [HP, laptop battery guide](https://www.hp.com/us-en/tech-takes/laptops/glossary/battery.html), read 2026-12-30.

**Worked out from those**

- Nine hours at 10 W are 90 Wh. Three of those hours are 30 Wh, half of a 60 Wh battery. To put 30 Wh back, about 34 leave the wall socket. For 1,000 laptops that is 10 kW less for three hours, or 30 kWh. At 15 cents less by night this saves $4.50 a day before the loss in charging. 250 days of half a battery are 125 full charges a year.

**Chosen for this example**

- The 60 Wh battery, the 10 W, the hours, the 20 percent, the 1,000 laptops, the 15 cents, the $15 a kilowatt, the 88 percent that arrives in the battery, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked which laptops have the setting. The manuals of a 2025 and a 2026 Dell Pro laptop list it under the same name, off when new, so the twin names those two.
- Added from Dell's own forum: the schedule has gone from Dell's Windows programs, and one owner reports a battery that was drained far below the level set. One report proves nothing, so the twin only advises a test.
- The clock face, the price curve and the three marks are one chart of 24 columns, because the shared map has no dials or curves.
- Each dot of the other laptops stands for ten, because a block holds at most 400 cells.
- Whether a user without the BIOS password can skip the setting for one day is not answered on the pages read, and the twin says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- ninety watt hours on every step
- the wall gives nothing in the window while the battery is above its level
- at the lowest level the wall takes over
- the battery never rises between end and charge start
- charging always takes more than the battery gains
- both sums
- a high level protects the traveller and moves little

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
