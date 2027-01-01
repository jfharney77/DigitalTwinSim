# DellAutoOnTime

A twin of Dell Auto On Time. Its one idea: **A BIOS setting that starts a room full of computers before anybody comes: it knows the time and the day of the week, not the holidays, and nothing about turning them off again.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAutoOnTime.md`](../product_specs/DellAutoOnTime.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAutoOnTime        # backend :8399, frontend :5572
```

Trace endpoint: `GET /api/seven-oclock` (8 steps, the last 6 of them the act, `seven-oclock`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `it-only-knows-how-to-wake` (`#tour/it-only-knows-how-to-wake`); the beat before it, `the-clock`, carries the question.

## The act

The 168 hours of one computer's week, in hours. The rows add to the last column on every step.

| Step | Label | Used in lessons | On for nobody | Off | One week |
|---|---|---|---|---|---|
| 2 | It is never turned off | 40 | 128 | 0 | 168 |
| 3 | Somebody turns it on by hand | 40 | 0 | 128 | 168 |
| 4 | The clock presses at seven | 40 | 5 | 123 | 168 |
| 5 | A holiday on Monday | 32 | 28 | 108 | 168 |
| 6 | A faulty BIOS starts it on Saturday too | 40 | 53 | 75 | 168 |
| 7 | Something else has to turn it off | 32 | 5 | 131 | 168 |

Under the map the reader sets "How it comes on" (4 choices) and "The school is closed" (4 choices) and "Windows shuts an idle computer down" (3 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The setting "sets the time of day when the user would like the computer to turn on automatically". "There are four options namely Disabled, Every Day, Weekdays, and Select Days." [Dell article 000146342, Dell Command PowerShell Provider: Auto-On, changed 22 August 2024](https://www.dell.com/support/kbdoc/en-ca/000146342/dell-command-powershell-provider-autoon-feature), read 2027-01-01.
- There is "only one option to set auto-on hour and minute which is common across all days of the week". [Dell article 000146342, Dell Command PowerShell Provider: Auto-On, changed 22 August 2024](https://www.dell.com/support/kbdoc/en-ca/000146342/dell-command-powershell-provider-autoon-feature), read 2027-01-01.
- It can be set from Windows with Dell's PowerShell tool, with the BIOS password if there is one. [Dell article 000146342, Dell Command PowerShell Provider: Auto-On, changed 22 August 2024](https://www.dell.com/support/kbdoc/en-ca/000146342/dell-command-powershell-provider-autoon-feature), read 2027-01-01.
- A Dell Pro Slim desktop of 2025 has it too: "Enable to set the computer to turn on automatically every day or on a preselected date and time." It is off when the computer is new. [Dell Pro Slim QCS1250 Owner's Manual, BIOS Setup options](https://www.dell.com/support/manuals/en-us/dell-pro-qcs1250-slim-desktop/dell-pro-slim-qcs1250_om/bios-setup-options?guid=guid-2004e67e-025f-46c9-a314-5b5daee02b09&lang=en-us), read 2027-01-01.
- On some desktops "the computer auto turns on every day when the Select Days are enabled". Dell calls it a mistake in the BIOS. Version 1.9.0 corrects it. [Dell article 000206660, Auto On Time BIOS setting issue on Dell desktops](https://www.dell.com/support/kbdoc/en-ca/000206660/auto-on-time-bios-setting-issue-on-dell-desktops), read 2027-01-01.

**Read elsewhere**

- "This feature does not work if you turn off your computer using the switch on a power strip or surge protector". [Dell OptiPlex 9020M Owner's Manual, page 44 (copy at manualslib.com)](https://Manualslib.com/manual/894595/Dell-Optiplex-9020m.html?page=44), read 2027-01-01.
- Windows 11 sends an idle computer to sleep by itself. By its new defaults this takes 5 or 15 minutes on mains power, depending on the kind of computer. A school can set something else. [Microsoft, power settings in Windows 11](https://support.microsoft.com/en-us/windows/how-to-adjust-power-and-sleep-settings-26f623b5-4fcc-4194-863d-b824e5ea7679), read 2027-01-01.

**Worked out from those**

- A week has 168 hours, and 40 of them are lessons. A computer that is never turned off runs 128 hours for nobody. With the clock it is one hour before each of five school days. If Monday is a holiday, it runs from Monday at 7 to Tuesday at 8 for nobody, 25 hours, and with three more mornings that makes 28.
- That it only turns on is a conclusion. None of the pages read says anything about turning off.

**Chosen for this example**

- Lessons from 8 to 16 on five days, 30 computers, a start that takes 6 minutes, a school that has switched sleep off, the rule that shuts down an idle computer after an hour, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's article says that the faulty BIOS starts the computer every day, and not only on Saturday. The hours stay the same as in the spec, since a computer that starts on Saturday is still running on Sunday.
- The spec asked whether new computers have the setting. The manual of a Dell Pro desktop of 2025 lists it, off as delivered.
- That it needs mains power was from memory. An owner's manual now says that it doesn't work behind a power strip that is switched off.
- Windows sends idle computers to sleep after minutes by its own defaults, as Microsoft writes. Then the costly holiday hardly happens. The story has a school that switched sleep off, and says so.
- A last step was added in which a rule in Windows shuts the idle computer down after an hour. It is the answer to what the clock can't do.
- Whether the clock also wakes a computer that is asleep and not off wasn't found. The twin's rule therefore shuts the computer down.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story is the one told
- every week has 168 hours
- the clock starts it at the same hour on every weekday holiday or not
- once started it runs until it is used
- a free friday costs more than a free monday
- nobody waits when the clock is set

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
