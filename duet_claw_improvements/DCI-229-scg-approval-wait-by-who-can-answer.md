# DCI-229 The approval wait in DellSecureConnectGateway as a question of when someone can answer: with the twin's own 18-minute response and requests arriving at any hour (estimate), approvers on weekday office hours make the mean wait about 14 hours (90th percentile about 46 hours), extended hours about 3 hours, and a 24-hour rota about 19 minutes, so who is on the approval list matters far more than how fast they reply

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

DellSecureConnectGateway's honest cost is "waiting for a person": the
policy step that asks a customer approver before a Dell engineer's
remote session opens is the trace's longest stage, and
`approval_wait_minutes` is 18 (illustrative; the approver "is in a
meeting"). The trace places the request in working hours. This item asks
what that wait looks like across a week, when the engineer's request
can arrive at any hour and the approver can only answer while someone
on the list is working.

Model (inputs are **estimates** except the 18 minutes, which is the
twin's): requests arrive uniformly over the 168-hour week; once someone
on the list is available, the response time is exponential with the
twin's mean; the response clock runs only during coverage. Seeded
simulation, 200,000 requests (seed 229):

| Who can approve | Hours covered a week | Mean wait | Median | 90th percentile | Answered within 30 min |
|---|---|---|---|---|---|
| Weekdays 08:00 to 18:00, mean reply 18 min | 50 | 860 min (14.3 h) | 448 min | 2,746 min (45.8 h) | 24.5 % |
| Same hours, two approvers (mean reply 9 min) | 50 | 844 min | 430 min | 2,728 min | 29.5 % |
| Weekdays 07:00 to 22:00, weekends 09:00 to 17:00 | 91 | 187 min | 43 min | 553 min | 44.5 % |
| 24-hour rota, mean reply 18 min | 168 | 19 min | 13 min | 42 min | 81.0 % |
| 24-hour rota, mean reply 30 min | 168 | 31 min | 21 min | 70 min | 63.0 % |

The finding: halving the reply time (a second approver) moves the mean
by 16 minutes; covering the nights and weekends moves it by hours.
Waiting for coverage, not waiting for a reply, is most of the cost.

## Motivation

- It gives the twin's honest cost a shape the reader can act on: a
  request at 19:00 on a Friday waits for Monday morning under office
  hours.
- It complements DCI-169 (Approved), which times an alert storm through
  the gateway's collections; neither item models the person.
- The twin already says Policy Manager is optional and that without it
  sessions are audited, not asked about. This item shows the price of
  asking, so the reader can weigh it.

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellSecureConnectGateway/backend/app/engine.py`: `run(steps)` sums
  each step's `wait` into `approval_wait_minutes`; the approval step's
  wait is 18 minutes and its copy says the figure is illustrative.
  `sessions_without_policy_approval` counts opened minus approved.
- `usecases.py` and `catalog.py` describe Policy Manager's ask rule.
- No time-of-day or coverage model.

## Proposed design

- `backend/app/coverage.py` (pure): `Coverage(name, windows, source)`
  where `windows` are weekly (day, start, end) spans; three presets
  matching the table, all marked estimates; `next_covered(t)`;
  `wait_minutes(t, coverage, reply_minutes)` deterministic for a given
  reply draw; `wait_distribution(coverage, mean_reply, n, seed)`.
- A new optional query `GET /api/support?requestAt=<weekday HH:MM>&
  coverage=<preset>` that shifts only the approval step's `wait` and the
  following steps' `minute`; the default request time and coverage
  reproduce today's trace exactly (18 minutes).
- `SupportControls` gets a request-time picker and a coverage switch;
  `SupportCounters` shows the wait beside the coverage name.
- Copy in the use case: what to read in Policy Manager's guide for
  approver groups and schedules before naming any of them as product
  features (the presets are the reader's own arrangement, not settings).

## Implementation steps

1. Read the SCG Policy Manager guide for how approvers are named and
   whether requests expire; record what it says, or that it is silent.
2. Write `coverage.py` and `tools/scg_approval_tables.py` (seed 229)
   with the table pinned in tests (means to the minute, percentiles to
   within 2 % of the simulation).
3. Add the query parameters with a test that the default trace is
   byte-identical to today's.
4. Add the controls, the counter label and one use case.

## Acceptance criteria

- Default trace unchanged (golden digest).
- A request on Friday 19:00 under office-hours coverage waits at least
  until Monday 08:00 plus the reply (3,660 minutes or more).
- Under the 24-hour rota the wait equals the reply time exactly.
- `inboundConnectionsFromDell` stays 0 on every step of every variant.

## Effort estimate with reasoning

M (about 5 hours): one pure module with a seeded table, two query
parameters that shift one step, a control and a use case. The guide
reading is short.

## Risks

- Uniform arrivals are an estimate; Dell's support may concentrate
  remote sessions in the customer's business hours, which would shrink
  the office-hours row. Offer a second arrival pattern rather than
  claiming either.
- Request expiry, if the guide documents one, would turn long waits into
  refusals. Add it only from the guide.

## Status history

- 2026-12-11: Proposed (20:00 ET slot). `engine.py`, `README.md` read on
  `add-ai-factory-twins` 5a22ed8. Table from a seeded scratch
  simulation (seed 229); coverage presets and arrival pattern are
  estimates, the 18-minute reply is the twin's illustrative figure.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
