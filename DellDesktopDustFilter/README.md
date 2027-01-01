# DellDesktopDustFilter

A twin of Dell desktop dust filter. Its one idea: **A PC that reminds you to clean its dust filter by counting days: it doesn't measure dust, so a clean office and a workshop get the same note, and so does a PC with no filter in it.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDesktopDustFilter.md`](../product_specs/DellDesktopDustFilter.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDesktopDustFilter        # backend :8420, frontend :5593
```

Trace endpoint: `GET /api/tear-off-calendar` (7 steps, the last 5 of them the act, `tear-off-calendar`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-same-day-for-everyone` (`#tour/the-same-day-for-everyone`); the beat before it, `nobody-told`, carries the question.

## The act

100 computers in the first 89 days, in computers. The rows add to the last column on every step.

| Step | Label | Filter stayed clear | Filter got full | No filter | All computers |
|---|---|---|---|---|---|
| 2 | Nobody has set anything | 60 | 20 | 20 | 100 |
| 3 | The same day for everyone | 60 | 20 | 20 | 100 |
| 4 | More often, for everyone | 80 | 0 | 20 | 100 |
| 5 | Somebody looked at the rooms | 80 | 0 | 20 | 100 |
| 6 | The same, and nobody restarts | 60 | 20 | 20 | 100 |

Under the map the reader sets "Reminder in the workshop" (8 choices) and "Everybody else gets" (2 choices) and "In the workshop a filter is full after" (4 choices). The page looks up one of 64 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The reminder can be set to one of seven intervals, "15, 30, 60, 90, 120, 150, or 180 days". "Default setting: Disabled." It is set in the BIOS, the small program that starts a computer before Windows. [Dell OptiPlex 7080 Tower, setup and specifications guide](https://dl.dell.com/topicspdf/optiplex-7080-desktop_Setup-Guide9_en-us.pdf), read 2027-01-01.
- "Alerts are generated only during a system reboot and not during normal operating system operation." [Dell OptiPlex 7080 Tower, setup and specifications guide](https://dl.dell.com/topicspdf/optiplex-7080-desktop_Setup-Guide9_en-us.pdf), read 2027-01-01.
- The filter is cleaned with a brush or a gentle vacuum cleaner and wiped with a moist cloth. [Dell OptiPlex 7080 Tower, setup and specifications guide](https://dl.dell.com/topicspdf/optiplex-7080-desktop_Setup-Guide9_en-us.pdf), read 2027-01-01.
- The reminder is off as delivered on the Precision 3650 too, where the BIOS calls it Dust Filter Maintenance. [Dell Precision 3650 Tower, service manual](https://dl.dell.com/topicspdf/precision-3650-workstation_Owners-Manual_en-us.pdf), read 2027-01-01.
- In January 2025 the owner of an OptiPlex 5050 saw "alert! dust filter is due to be replaced or cleaned" at the start. "My PC doesn't come with a dust filter", they wrote. [Dell Community, OptiPlex desktops, dust filter alert](https://www.dell.com/community/en/conversations/optiplex-desktops/dust-filter-alert/678c59130f992710fc05758d), read 2027-01-01.
- Another customer answered there: "There is no way the BIOS can detect a filter is installed or not." It is a reminder by the calendar. This is a user's word and not Dell's. [Dell Community, OptiPlex desktops, dust filter alert](https://www.dell.com/community/en/conversations/optiplex-desktops/dust-filter-alert/678c59130f992710fc05758d), read 2027-01-01.

**Read elsewhere**

- Dell's sheet for the OptiPlex 7090 Tower says the same about the days, the restart and the cleaning. [Dell OptiPlex 7090 Tower dust filter sheet, page 6 (copy at manualowl.com)](https://www.manualowl.com/m/Dell/OptiPlex-7090-Tower/Manual/705324?page=6), read 2026-12-30.
- The filter is clipped onto the front from outside and pried off at its lower edge. [Dell Precision 3630 dust filter sheet (copy at etilize.com)](https://content.etilize.com/Additional-pdf4/1077245192.pdf), read 2026-12-30.
- The manual of a desktop of today, the Dell Pro Tower QCT1255, still shows how to take the dust filter off and put it back, "if applicable". [Dell Pro Tower QCT1255, owner's manual (copy at a dealer, edsystem.cz)](https://edshop.edsystem.cz/fileshare/products/datasheet/del/dell-pro-tower-qct1255-owners-manual-en-us%28937225%29.pdf), read 2027-01-01.

**Worked out from those**

- In 90 days a reminder every 90 days comes once, one every 30 days three times, and one every 180 days not yet. For 100 computers that is 100, 300 and 0. With 30 days in the workshop alone it is 60, so 240 of the 300 go elsewhere. On day 90 the workshop's filters have been full for 45 days, and the offices' have 275 to go, which is nine months.

**Chosen for this example**

- 100 computers: 20 in a workshop where a filter is full after 45 days, 60 in offices where it takes a year, and 20 that never had one. Dell gives no figure for how long a filter takes to fill or how much warmer the computer then gets. That everybody cleans the filter when told to is assumed as well, and that a full filter lets less air through. The two customers are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The ledger counts the filters that got full at some time before day 90, and not only those that are full on day 89. Otherwise a reminder every 60 days would look fine in the panel, although the workshop's filters are full for two weeks before each cleaning. The figures of the five steps are the spec's.
- The days, the default and the restart are now read in Dell's own guide for the OptiPlex 7080, and the copies of two other Dell sheets stand beside it.
- Whether the filter is still sold by itself wasn't settled. Dell's shop page for one shows other goods. The manual of a current Dell Pro Tower still describes it, so the twin treats it as a part of today.
- Whether the count starts again when the message has been seen, or only when somebody confirms it, is still open. In the story whoever sees it cleans the filter and the count starts again.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all computers are the total on every step
- the figures of the story
- the reminder for everyone changes nothing
- more dust never changes the number of reminders
- a computer without a filter gets as many as one with
- without a restart there is no message
- the interval has to be shorter than the time to fill

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
