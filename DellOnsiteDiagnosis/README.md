# DellOnsiteDiagnosis

A twin of Dell Onsite Diagnosis. Its one idea: **A service that sends somebody to find the fault, so that nobody in the branch has to open the server: it saves the hours on the telephone and often costs a second visit.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOnsiteDiagnosis.md`](../product_specs/DellOnsiteDiagnosis.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOnsiteDiagnosis        # backend :8372, frontend :5545
```

Trace endpoint: `GET /api/look` (7 steps, the last 5 of them the act, `look`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-has-to-kneel` (`#tour/nobody-has-to-kneel`); the beat before it, `under-the-stairs`, carries the question.

## The act

Ten faults in a year, in faults. The rows add to the last column on every step.

| Step | Label | One visit at most | Two visits | Not put right | Faults |
|---|---|---|---|---|---|
| 2 | Head office, with an expert on the telephone | 9 | 1 | 0 | 10 |
| 3 | Head office buys the service | 3 | 7 | 0 | 10 |
| 4 | A branch, with a shop assistant on the telephone | 5 | 3 | 2 | 10 |
| 5 | The branch buys the service | 3 | 7 | 0 | 10 |
| 6 | The branch calls for every trifle | 3 | 3 | 4 | 10 |

Under the map the reader sets "On the spot is" (2 choices) and "The way" (2 choices) and "Faults that need a part, of 10" (5 choices). The page looks up one of 20 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell still offers it: "Skip phone-based troubleshooting and have a Dell-certified technician dispatched directly to your site." The page names no price. [Dell, Specialty Support Services for Infrastructure, Ireland](https://www.dell.com/en-ie/lp/dt/specialty-support-services-for-infrastructure), read 2026-12-30.
- It is meant for customers who lack the time, the knowledge or the staff to look for a hardware fault themselves, and for places far away or without a network. The technician works with Dell's people at the other end of a line. Read in a copy from 2026-11-12. [Dell OnSite Diagnosis data sheet, January 2025](https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/onsite_diagnosis_data_sheet.pdf), read 2026-12-30.
- If the first visit shows that a part is needed, the technician orders it, and there is a second visit: "An onsite technician will return to the Customer's site to replace the dispatched part". This and the next four facts were read in a copy from 2026-11-20. [Dell, Onsite Diagnosis, service description, version 3.1, November 2021](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-global-onsite-diagnostic-service-EN.pdf), read 2026-12-30.
- It is sold as an addition to a ProSupport contract. Without an active contract for repairs on the spot the parts aren't free. [Dell, Onsite Diagnosis, service description, version 3.1, November 2021](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-global-onsite-diagnostic-service-EN.pdf), read 2026-12-30.
- The first visit comes within four hours on the same business day or on the next business day, depending on what was bought, and during business hours. [Dell, Onsite Diagnosis, service description, version 3.1, November 2021](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-global-onsite-diagnostic-service-EN.pdf), read 2026-12-30.
- "Dell reserves the right to refuse service if Dell reasonably believes that the Customer is overusing" it. [Dell, Onsite Diagnosis, service description, version 3.1, November 2021](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-global-onsite-diagnostic-service-EN.pdf), read 2026-12-30.
- The place has to lie within 100 miles by road of a Dell service location, or 160 km. In Europe, the Middle East and Africa it is 150 km. [Dell, Onsite Diagnosis, service description, version 3.1, November 2021](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-global-onsite-diagnostic-service-EN.pdf), read 2026-12-30.

**Worked out from those**

- Ten faults at 2 hours are 20 hours for somebody who knows the server, and 40 at 4 hours for somebody who doesn't. A quarter of an hour to ring up and open the door is 2.5 hours in the year. All seven faults that need a part then take two visits.

**Chosen for this example**

- Ten faults a year, seven of which need a part. The hours on the telephone. That an expert orders the wrong part once and a shop assistant three times, and that two of the assistant's faults stay open.
- That a branch which calls for every trifle is refused four times, and that those four needed a part. Dell doesn't publish where its patience ends.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The shop assistant on the telephone does a little better than in the spec, 5, 3 and 2 in place of 2, 6 and 2. Otherwise nearly every part ordered by telephone would have been wrong. Both are invented figures.
- The tour's question is about what the branch gains and not about why the technician comes twice, because its answer has to be the signature step, and the second visit has been seen before that.
- The spec asks whether the technician brings common parts along. The service description knows only the order after the first visit and the second visit, so the twin shows that.
- The contract text found is from 2021. Dell's current page still offers the service and gives no newer text.
- The price of the service was not found. How much a server's own fault report shortens all this is left to the twin about ProSupport for Infrastructure.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- ten faults on every step
- with the service every fault that needs a part takes two visits
- the service gives both places the same and the telephone does not
- own hours with the service do not depend on who is there
- the first visit never has a part and the catalog says when parts cost money
- calling for everything leaves faults open

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
