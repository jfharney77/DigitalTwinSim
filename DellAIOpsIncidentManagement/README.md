# DellAIOpsIncidentManagement

A twin of Dell AIOps Incident Management. Its one idea: **A service that folds one night's 1,700 messages into three tickets: rules decide what counts as alike, and a rule that is too loose folds two troubles into one, which is worse than a ticket too many.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAIOpsIncidentManagement.md`](../product_specs/DellAIOpsIncidentManagement.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAIOpsIncidentManagement        # backend :8250, frontend :5423
```

Trace endpoint: `GET /api/fold` (8 steps, the last 6 of them the act, `fold`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `fewer-is-not-better` (`#tour/fewer-is-not-better`); the beat before it, `too-strict`, carries the question.

## The act

The night's messages, in messages. The rows add to the last column on every step.

| Step | Label | Things to open | Folded away inside them | Messages that night |
|---|---|---|---|---|
| 2 | Nothing is folded | 1,700 | 0 | 1,700 |
| 3 | The same message counts once | 29 | 1,671 | 1,700 |
| 4 | Alike and close in time | 3 | 1,697 | 1,700 |
| 5 | A stricter rule | 4 | 1,696 | 1,700 |
| 6 | A looser rule | 2 | 1,698 | 1,700 |
| 7 | The ticket is closed | 2 | 1,698 | 1,700 |

Under the map the reader sets "How alike the regions must be" (4 choices) and "The service" (2 choices) and "Alerts can join for" (3 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The service is sold for a year at a time, paid in advance, and can't be cancelled within the year. It correlates events from many sources and filters noise. [Dell APEX AIOps Incident Management, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-apex-aiops-incident-management-sd-en.pdf), read 2026-12-30.
- Dell's page of terms for it was refreshed on 2026-10-27 and names no end of sale. [Dell APEX AIOps Incident Management, page of terms](https://www.dell.com/en-us/lp/legal/apex-ai-ops-incident-management), read 2026-12-30.
- It comes from Dell's purchase of Moogsoft. Dell speaks of more than 99% less noise at customers and gives no method. [Dell blog, IT Operations Needs a New Wardrobe](https://www.dell.com/en-us/blog/it-operations-needs-a-new-wardrobe/), read 2026-12-30.

**Read elsewhere**

- About 1,700 events from three monitoring tools became 29 alerts and then 3 incidents. It is the makers' demonstration and not a customer. [Moogsoft Cloud documentation, Deduplicate events to reduce noise](https://docs.moogsoft.com/moogsoft-cloud/en/deduplicate-events-to-reduce-noise--.html), read 2026-12-30.
- One of the three incidents holds 10 alerts and 169 events. The other two are not described. [Moogsoft Cloud documentation, Deduplicate events to reduce noise](https://docs.moogsoft.com/moogsoft-cloud/en/deduplicate-events-to-reduce-noise--.html), read 2026-12-30.
- Two events are the same when source, class and check match completely, and the service too if the event names one. [Moogsoft Cloud documentation, Deduplicate events to reduce noise](https://docs.moogsoft.com/moogsoft-cloud/en/deduplicate-events-to-reduce-noise--.html), read 2026-12-30.
- In the makers' example alerts join when their region is at least 75% alike, so "us-east2" goes with "us-east-2", and when they name the same service. [Moogsoft Cloud documentation, Alert correlation example](https://docs.moogsoft.com/moogsoft-cloud/en/alert-correlation-example.html), read 2026-12-30.
- The time in which alerts can join is 65 minutes unless somebody changes it. A later one opens a new incident. [Moogsoft Cloud documentation, Alert correlation example](https://docs.moogsoft.com/moogsoft-cloud/en/alert-correlation-example.html), read 2026-12-30.
- An alert in the second half of that time prolongs it by half its length, up to 24 hours in all. [Moogsoft documentation, Correlation time window](https://docs.moogsoft.com/en/correlation-time-window.html), read 2026-12-30.
- "Dell Technologies has acquired Moogsoft on September 17, 2023." The makers' pages cited here still stand under the old name. [Moogsoft, letter to its customers](https://www.moogsoft.com/dell-technologies-acquires-moogsoft), read 2026-12-31.

**Worked out from those**

- 1,700 to 29 is 98% less, 29 to 3 is another 90%.
- How alike two names are is counted here as the share of letters that need no change: 8 of 9 for "us-east2", 6 of 9 for "us-west-1". The makers do not say on these pages how they count.

**Chosen for this example**

- The night itself: a sign-in that fails, a slow web shop and a stuck mail service. Which alert came when, how the other 1,531 messages are shared out, and the steps in which the rule is changed.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec wanted to wait until it is known whether Dell still sells this service. No page read names an end of sale, and Dell's page of terms was refreshed in October 2026, but no page of Dell's shop offers it either. The twin says what was found and gives no price.
- The spec's last step is two steps here. First the looser rule makes two tickets of three troubles. Then the shared ticket is closed too early. The tour needs a step after the one with the claim.
- The makers describe one of their three incidents, with 10 alerts and 169 events, and the twin's first trouble has these figures. The other two troubles are invented.
- The tour asks what two tickets instead of three mean before the reader sees which troubles were joined.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- no message disappears
- things to open on every step
- the first trouble is the one the makers show
- a missing hyphen passes at 75 percent and another coast does not
- the makers rule gives one ticket for each trouble
- every alert is in one ticket
- a looser rule never makes more tickets
- fewer tickets than troubles always hide one
- the hospitals rule is in the panel

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
