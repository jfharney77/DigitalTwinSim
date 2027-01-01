# DellOpenManageServiceNow

A twin of OpenManage Integration with ServiceNow. Its one idea: **A link that turns server faults and Dell's support cases into help-desk tickets every 15 minutes: without it three lists about one broken disk soon disagree, and when its password runs out an empty list looks like a good week.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOpenManageServiceNow.md`](../product_specs/DellOpenManageServiceNow.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOpenManageServiceNow        # backend :8309, frontend :5482
```

Trace endpoint: `GET /api/agree` (7 steps, the last 5 of them the act, `agree`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `three-boards-one-word` (`#tour/three-boards-one-word`); the beat before it, `console-linked`, carries the question.

## The act

The 40 faults of a month, in faults. The rows add to the last column on every step.

| Step | Label | All lists say the same | The ticket says something else | No ticket at all | Faults in the month |
|---|---|---|---|---|---|
| 2 | Tickets typed in by hand | 10 | 12 | 18 | 40 |
| 3 | The console is linked to the help desk | 28 | 12 | 0 | 40 |
| 4 | Dell's cases come along | 40 | 0 | 0 | 40 |
| 5 | Four tickets closed too early | 36 | 4 | 0 | 40 |
| 6 | The password runs out | 31 | 0 | 9 | 40 |

Under the map the reader sets "What is linked" (3 choices) and "Tickets closed too early" (4 choices) and "Faults after the password ran out" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- It is an app inside ServiceNow, a help desk that many firms use. It connects that help desk to OpenManage Enterprise, Dell's console for servers. [OpenManage Integration with ServiceNow 2.3.0 User's Guide, Overview](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/Overview-of-Dell-OpenManage-Integration-with-ServiceNow?guid=guid-b69943a0-ba9c-4ef1-903b-4c8e0c823c97&lang=en-us), read 2026-12-30.
- "For the alerts in critical and warning states, ServiceNow creates corresponding incidents." An incident is a ticket. [2.3.0 User's Guide, View and manage incidents created for OpenManage Enterprise events](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-managementview-and-manage-incidents-created-for-the-openmanage-enterprise-events?guid=guid-32f8d22d-a69b-4564-a918-5278c31cdf07&lang=en-us), read 2026-12-30.
- The app can mark an alert as seen in the console once its ticket exists, if its account there has administrator rights. [2.3.0 User's Guide, Acknowledgment of events for OME alerts](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/acknowledgment-of-events-for-ome-alerts?guid=guid-c43c7cef-4963-4e8f-ae7d-9d0da594aad6&lang=en-us), read 2026-12-30.
- Open cases at Dell are fetched too and become tickets. By default that happens every 15 minutes, and a changed case changes its ticket. [2.3.0 User's Guide, View and monitor incidents of Services Connection](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-managementview-and-monitor-incidents-of-services-connection-and-services-connection-plugi~?guid=guid-af9aaefb-d1cf-4453-892d-f51363ca2e07&lang=en-us), read 2026-12-30.
- Alerts are fetched from the console every 15 minutes by default. This is from an older guide; the pages read of the new one don't give the figure. [Version 1.1 User's Guide, November 2020](https://dl.dell.com/topicspdf/openmanage-integration-servicenow_Users-Guide2_en-us.pdf), read 2026-12-30.
- Tickets are resolved and closed by people with the right role. Closing one also closes "the corresponding alert", which the guide describes as the help desk's own copy. It doesn't say that anything changes in the console. [2.3.0 User's Guide, View and manage incidents created for OpenManage Enterprise events](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-managementview-and-manage-incidents-created-for-the-openmanage-enterprise-events?guid=guid-32f8d22d-a69b-4564-a918-5278c31cdf07&lang=en-us), read 2026-12-30.
- A ticket for a critical alert starts with the urgency "1-High", one for a warning with "2-Medium". [2.3.0 User's Guide, Incident creation](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-creation?guid=guid-2d312b27-5ed5-439c-a784-ede00f29955e&lang=en-us), read 2026-12-30.
- Alerts and the health of the servers can be fetched on a schedule or on demand. Open cases can be followed "as incidents" to their resolution. [Support for Dell OpenManage Integration with ServiceNow, list of versions](https://www.dell.com/support/kbdoc/000177827), read 2026-12-30.

**Worked out from those**

- 22 typed less 10 still true leaves 12 that say something old, and 40 less 22 leaves 18 with no ticket. With the console linked, 40 less the 12 at Dell leaves 28 that agree.

**Chosen for this example**

- 40 faults in a month. By hand, 22 get a ticket and 10 of those stay true. Dell has a case for 12. Four tickets are closed too early, and 9 faults come up after the password has run out.
- That the link stops when its password runs out and that nobody is told. No page read says whether anything warns of it, so ask before relying on it.
- The two firms on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec left open whether a ticket closes by itself. The guide says that people with the right role close it, so in this twin the link opens tickets and never closes one.
- The spec asked for the interval of fetching. It is 15 minutes, and the map shows it on a clock.
- The tour's question is about the 12 tickets that are still wrong once the console is linked, because the question has to stand right before the signature step. The spec's question, about an empty list, belongs to the last step and is answered there.
- Each month is counted for itself, so the four tickets closed early don't carry over into the month in which the password runs out.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every month accounts for its 40 faults
- the counts of the act
- a working link leaves no fault without a ticket
- only dells cases keep the first connection from being enough
- a fault after the password ran out never counts as agreed
- the two boards show the same 40 places

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
