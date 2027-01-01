# DellIncidentRecoveryRetainer

A twin of Incident Recovery Retainer. Its one idea: **Hours of an incident team bought before anything happens: on the bad morning nobody has to be found and no contract signed, and after a quiet year what wasn't used is gone.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIncidentRecoveryRetainer.md`](../product_specs/DellIncidentRecoveryRetainer.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIncidentRecoveryRetainer        # backend :8320, frontend :5493
```

Trace endpoint: `GET /api/retain` (7 steps, the last 5 of them the act, `retain`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-had-to-be-found` (`#tour/nobody-had-to-be-found`); the beat before it, `a-week-of-questions`, carries the question.

## The act

The hours that were bought, in hours. The rows add to the last column on every step.

| Step | Label | Spent on the attack | Spent on advice | Still in the glass | Lapsed | Hours in the contract |
|---|---|---|---|---|---|---|
| 2 | The first week goes into a plan | 0 | 0 | 120 | 0 | 120 |
| 3 | The files are locked, and help comes the same day | 48 | 0 | 72 | 0 | 120 |
| 4 | The same attack flares up again | 56 | 0 | 64 | 0 | 120 |
| 5 | Somebody remembers the calendar | 56 | 40 | 24 | 0 | 120 |
| 6 | The year is over | 56 | 40 | 0 | 24 | 120 |

Under the map the reader sets "Hours bought" (3 choices) and "Work that the attack makes" (6 choices) and "Advice before the year ends" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 60, 120 or 240 hours a year. The page names no price. [Dell, Incident Recovery Retainer Service](https://www.dell.com/en-us/lp/incident-recovery-retainer-service), read 2026-12-30.
- Three targets, each an average: 2 hours from the call to a first meeting, then 6 hours until someone works from afar, or 24 until someone is on the spot. [Dell Incident Recovery Retainer Service, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf), read 2026-12-30.
- There are no penalties if a target is missed, and no guarantee that attacks will not happen. [Dell Incident Recovery Retainer Service, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf), read 2026-12-30.
- It begins with a one-week look at plans, backups and the network. That takes at most 40 hours, which are counted apart from the others and can't be used for anything else. [Dell Incident Recovery Retainer Service, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf), read 2026-12-30.
- Work from afar is counted in blocks of at least four business hours, work on the spot in blocks of forty. On the spot costs extra. [Dell Incident Recovery Retainer Service, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf), read 2026-12-30.
- Hours that no attack has used may go into planning, readiness and closing gaps that the first week found. [Dell Incident Recovery Retainer Service, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf), read 2026-12-30.
- The hours can be used for 12 months from the purchase. "Any unused quantities cannot be credited/refunded". [Dell Incident Recovery Retainer Service, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf), read 2026-12-30.
- The service "is intended to be used in one continuous service engagement". Left-over hours are not for a separate one later, unless Dell agrees. [Dell Incident Recovery Retainer Service, service description](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/incident-recovery-retainer-service-sd-en.pdf), read 2026-12-30.

**Read elsewhere**

- Without a contract, help comes after "hours to days". The company that says so sells such contracts itself. [TrustedSec, incident response retainer vs. on-demand](https://trustedsec.com/resources/business-resources/incident-response-retainer-vs-on-demand), read 2026-12-30.

**Worked out from those**

- 2 and 6 hours are 8 from the call to the first helper. 46 hours of work are 12 blocks of four, so 48 are counted, and 5 hours are counted as 8.

**Chosen for this example**

- The attack, the hours it takes, the months, and the 40 hours of advice.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- In the spec a second, separate alarm uses eight hours in month 8. Dell's terms want one continuous engagement, so here the same attack shows up again in month 6 and the same team goes on.
- The spec left the company without a contract without a figure. A page of another incident team says hours to days, so the twin says that, and says that this team sells such contracts too.
- The question on the tour is about the first eight hours, because the answer has to follow it directly. The spec's question about the 24 hours that are left is told in the last beat.
- A case that takes more hours than are left is answered with a charge of its own. Dell's terms say that further work costs extra, and no price was found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the year in hours
- work from afar is counted in whole blocks and never too low
- nothing lapses before the year ends and nothing is left after it
- the first week never touches the glass
- the first helper comes after two and six hours
- a quiet year that nobody watches loses everything

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
