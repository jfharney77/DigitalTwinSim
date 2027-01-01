# DellProSupportInfrastructure

A twin of ProSupport for Infrastructure. Its one idea: **A repair contract whose four hours start when the fault has been found on the telephone and not when the server stops: a machine that reports itself shortens the part that nobody promised.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProSupportInfrastructure.md`](../product_specs/DellProSupportInfrastructure.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProSupportInfrastructure        # backend :8300, frontend :5473
```

Trace endpoint: `GET /api/night` (7 steps, the last 5 of them the act, `night`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-clock-waits-for-the-talk` (`#tour/the-clock-waits-for-the-talk`); the beat before it, `what-was-bought`, carries the question.

## The act

The 720 minutes from ten to ten, in minutes. The rows add to the last column on every step.

| Step | Label | Finding out | Waiting and fitting | Working again | The whole night |
|---|---|---|---|---|---|
| 2 | Four hours that begin at half past one | 210 | 300 | 210 | 720 |
| 3 | The server rings by itself | 60 | 300 | 360 | 720 |
| 4 | The van leaves during the call | 30 | 300 | 390 | 720 |
| 5 | The cheaper contract | 60 | 660 | 0 | 720 |
| 6 | The person is there and the part isn't | 60 | 540 | 120 | 720 |

Under the map the reader sets "Until somebody notices" (5 choices) and "On the telephone" (4 choices) and "Contract" (3 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "A technician typically arrives on-site within 4 hours after completion of troubleshooting and isolating the issue." Day and night, holidays included. [Dell, ProSupport for Infrastructure, contract text, version 17, July 2026](https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf), read 2026-12-30.
- Next business day is the other choice: "Following troubleshooting and diagnosis, a technician will typically be dispatched to arrive on-site the next business day." [Dell, ProSupport for Infrastructure, contract text, version 17, July 2026](https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf), read 2026-12-30.
- Four hours are sold only within 160 km by road of a Dell service location in the same country. For Europe, the Middle East and Africa the text says 150 km. [Dell, ProSupport for Infrastructure, contract text, version 17, July 2026](https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf), read 2026-12-30.
- Depots for the four hours stock the parts that Dell counts as essential. Others may be shipped overnight, and whole machines may not be in stock for the same day. [Dell, ProSupport for Infrastructure, contract text, version 17, July 2026](https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf), read 2026-12-30.
- A machine can open its own case if Dell's secure connect gateway is set up. [Dell, ProSupport for Infrastructure, contract text, version 17, July 2026](https://i.dell.com/sites/csdocuments/legal_docs/en/us/dell-prosupport-for-infrastructure-sd-en.pdf), read 2026-12-30.
- ProSupport Plus, for the most serious failures: "dispatch of senior field engineer in parallel with phone-based troubleshooting". Dell decides when it is needed, and the gateway has to be running. [Dell, ProSupport Plus for Infrastructure, contract text, version 16.5, July 2026](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-plus-for-infrastructure-sd-en.pdf), read 2026-12-30.
- ProSupport Plus also names a repair within 6 hours of sending, within 80 km of certain Dell locations. [Dell, ProSupport Plus for Infrastructure, contract text, version 16.5, July 2026](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-prosupport-plus-for-infrastructure-sd-en.pdf), read 2026-12-30.
- An extra called Onsite Diagnosis Service lets a customer "skip phone-based troubleshooting". Its small print adds that this depends on the contract and the place. [Dell, Specialty Support Services](https://www.dell.com/en-sg/lp/dt/specialty-support-services-for-infrastructure), read 2026-12-30.
- The gateway is "free software", and with a support contract it can be set up at no cost. What it has collected about a machine can "reduce time to resolution when Dell Support gets involved". Dell gives no figure for that. [Dell, secure connect gateway, questions and answers](https://www.delltechnologies.com/asset/en-au/services/support/briefs-summaries/secure-connect-gateway-customer-faq.pdf), read 2026-12-31.

**Worked out from those**

- 60 minutes to notice, 150 to talk, 240 for the van and 60 to fit the part make 510 minutes: eight and a half hours on a contract for four. With no wait before the call and a talk of 60 minutes it is 360.

**Chosen for this example**

- That next business day costs least and Plus most is assumed from what each of them promises. Dell's contract texts name no prices.
- How long people take to notice, to talk and to fit the part, when Dell sends the early van, and how late the part is in the last step.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says that the four hours need Dell's gateway. In the contract that condition belongs to replacing solid-state drives before they fail. For ProSupport Plus the gateway is a condition, and the twin says it only there.
- The limit of 160 km isn't only for places outside the US. The text gives it for everyone and 150 km for Europe, the Middle East and Africa.
- The signature beat is on the first step of the act, where the four hours are seen to start late, and not on the second. The second shows what to do about it.
- No average length for a support call was found, so all times except the four hours are examples. Prices were not found either.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the night has 720 minutes on every step
- the four hours never run while the fault is unknown
- only sending in parallel starts before the end of the call
- a shorter call never changes the vans way
- the server that reports itself saves two and a half hours
- no build beyond the limit gets four hours
- a quick start beats the dearest contract with a slow one

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
