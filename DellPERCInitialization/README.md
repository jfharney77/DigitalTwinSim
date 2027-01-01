# DellPERCInitialization

A twin of PERC initialization. Its one idea: **A new disk array that can be used after a minute because only its beginning has been cleared: the rest is done behind your back for days, while you already work on it.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPERCInitialization.md`](../product_specs/DellPERCInitialization.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPERCInitialization        # backend :8411, frontend :5584
```

Trace endpoint: `GET /api/first-week` (7 steps, the last 5 of them the act, `first-week`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `open-before-it-is-done` (`#tour/open-before-it-is-done`); the beat before it, `longer-than-a-week`, carries the question.

## The act

The first week, in hours. The rows add to the last column on every step.

| Step | Label | Shut while it works | Open while it works | Open and finished | Hours in a week |
|---|---|---|---|---|---|
| 2 | Shut until everything is done | 100 | 0 | 68 | 168 |
| 3 | The same, at the slow end | 168 | 0 | 0 | 168 |
| 4 | Open after a minute, finished on day seven | 0 | 150 | 18 | 168 |
| 5 | Give the worker more of the time | 0 | 45 | 123 | 168 |
| 6 | Shut for 40 hours, and then a restart | 40 | 128 | 0 | 168 |

Under the map the reader sets "How it is done" (5 choices) and "Size of the array" (8 choices). The page looks up one of 40 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A fast initialization "overwrites the first and last 8 MB of the virtual disk" and "takes only 2-3 seconds to complete, but it is followed by BGI, which takes a longer time to complete." BGI is the background initialization. [Dell PERC 10 User's Guide, virtual disk initialization](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2027-01-01.
- "During full initialization, the host cannot access the virtual disk." Afterwards no background work is needed. [Dell PERC 10 User's Guide, virtual disk initialization](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2027-01-01.
- "If the system reboots during a full initialization, the operation aborts and a BGI begins on the virtual disk." [Dell PERC 10 User's Guide, virtual disk initialization](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2027-01-01.
- "You cannot disable BGI permanently. If you cancel BGI, it automatically restarts within five minutes." [Dell PERC 10 User's Guide, virtual disk initialization](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2027-01-01.
- Background work "typically causes some loss in performance until the operation completes." Dell gives no figure, and so the map gives none. [Dell PERC 10 User's Guide, virtual disk initialization](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2027-01-01.
- "Any change in the BGI rate does not take effect until the next BGI run." [Dell PERC 10 User's Guide, virtual disk initialization](https://dl.dell.com/topicspdf/poweredge-rc-h740p,poweredge-rc-h840_Users-Guide_en-us.pdf), read 2027-01-01.
- An owner of eight SAS disks on a PERC H710 had 4% after six hours. With the rate at 90% in place of 30%, and after a new start, it was 20% after nine hours. Later the work was reported to slow down again. [Dell community, PERC H710 slow initialization](https://www.dell.com/community/en/conversations/poweredge-hddscsiraid/perc-h710-slow-initialization/647f99aef4ccf8a8ded1bed8), read 2027-01-01.
- "Systems shipped from Dell are initialized with Fast Initialization." [Dell article 000064995, PERC 10 full initialization, changed 12 December 2024](https://www.dell.com/support/kbdoc/en-ie/000064995/poweredge-perc10-full-initialization-silently-partially-initialize-a-virtual-disk), read 2027-01-01.
- Two old firmware versions of the PERC 10, 50.5.0-1750 and 50.5.1-2633, ended a full initialization too early on disks over 2 TB and said nothing. Dell names 50.5.0-2819 as repaired. [Dell article 000064995, PERC 10 full initialization, changed 12 December 2024](https://www.dell.com/support/kbdoc/en-ie/000064995/poweredge-perc10-full-initialization-silently-partially-initialize-a-virtual-disk), read 2027-01-01.

**Read elsewhere**

- An older guide gives the fast kind 30 to 60 seconds, and says the background work starts five minutes after it. The story says "a minute". [Dell iDRAC8 User's Guide, page 201 (copy at manualslib.com)](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=201), read 2027-01-01.
- "Full initialization can take up to 1-2 minutes per GB." The guide is about ten years old. No figure for the newest controllers or for flash was found. [Dell iDRAC8 User's Guide, page 201 (copy at manualslib.com)](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=201), read 2027-01-01.

**Worked out from those**

- 6,000 GB at one minute each are 100 hours, and at two minutes 200, more than the 168 hours of a week. 4% in six hours makes 150 hours for the whole, and 20% in nine hours makes 45. 900 GB at one minute each are 15 hours, a long night.

**Chosen for this example**

- An array of 6,000 GB, RAID 5 on eight hard disks, and its first week. The pace of the owner in the forum is taken over for it, and for other sizes in proportion.
- After a restart the background work begins at the top again. Dell says that it begins and doesn't say where.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The fast kind takes 2 to 3 seconds by the PERC 10 guide and 30 to 60 by the older iDRAC8 guide. The story keeps the spec's minute and shows both in the facts; on a ledger in hours either one is nothing.
- The PERC 10 guide adds something the spec didn't have: a new rate counts only from the next run. So the step with the raised rate also stops the work and starts it again, as the owner in the forum did.
- The sign that says "ready" and the needle with a figure were left out. No page read says what the controller shows in that week or how much speed is missing, so the map only says "slower".
- The seven disks of data and the sum are drawn once as a large row, and the 168 hours as a calendar, so that the ledger can be seen on the map.
- What happens if a disk dies in the first week was not found, and the twin says so and doesn't guess.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the hours add to one week on every step
- the five weeks
- what agrees after two days
- a fast start never shuts the door
- full speed comes only when every row agrees
- a restart costs more hours than either way
- the calendar is the ledger
- 900 gb is the largest offered size that fits a night

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
