# DellTechDirect

A twin of Dell TechDirect. Its one idea: **A form that orders a spare part in up to three minutes where a call takes 27 on average: nobody checks your guess, so it suits the faults you have seen before, and a wrong part costs at least another day.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellTechDirect.md`](../product_specs/DellTechDirect.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellTechDirect        # backend :8262, frontend :5435
```

Trace endpoint: `GET /api/dispatch` (8 steps, the last 5 of them the act, `dispatch`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `three-minutes-if-you-know` (`#tour/three-minutes-if-you-know`); the beat before it, `all-by-form`, carries the question.

## The act

What becomes of the faults, in faults. The rows add to the last column on every step.

| Step | Label | Cured by the first part | Back for a second part | Not allowed by form | In a month |
|---|---|---|---|---|---|
| 3 | Everything by telephone | 97 | 3 | 0 | 100 |
| 4 | Everything by form | 90 | 10 | 0 | 100 |
| 5 | What you know by form, the rest by telephone | 97 | 3 | 0 | 100 |
| 6 | Five that the form refuses | 92 | 3 | 5 | 100 |
| 7 | A program orders the parts | 60 | 40 | 0 | 100 |

Under the map the reader sets "Faults you have seen before" (6 choices) and "What goes by form" (3 choices) and "How long a call takes" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "It can take up to 3 minutes to create a self-dispatch request in TechDirect versus an average 27 minutes when you call Technical Support." The page does not say whether waiting in the queue is part of the 27. [Dell TechDirect, self-dispatch and APIs](https://www.dell.com/support/contents/article/product-support/self-support-knowledgebase/technologies-and-tools/techdirect/self-dispatch-and-apis), read 2026-12-30.
- Free training has to be passed before the first order. A program can order as well, through one of three interfaces: warranty, support and parts. [Dell TechDirect, self-dispatch and APIs](https://www.dell.com/support/contents/article/product-support/self-support-knowledgebase/technologies-and-tools/techdirect/self-dispatch-and-apis), read 2026-12-30.
- Most laptops, desktops and servers in warranty are covered. Most storage and all data protection products are not. [Dell TechDirect, self-dispatch and APIs](https://www.dell.com/support/contents/article/product-support/self-support-knowledgebase/technologies-and-tools/techdirect/self-dispatch-and-apis), read 2026-12-30.
- Firms that do the repair themselves can be paid for the work, for a fee of $1,500 a year. [Dell TechDirect, self-dispatch and APIs](https://www.dell.com/support/contents/article/product-support/self-support-knowledgebase/technologies-and-tools/techdirect/self-dispatch-and-apis), read 2026-12-30.
- On a call Dell goes "through a series of troubleshooting steps to help diagnose the issue" before it sends a part. [Dell Basic Hardware Service description](https://i.dell.com/sites/csdocuments/legal_docs/en/us/basic-hardware-service-commercial-sd-en.pdf), read 2026-12-30.
- The terms of Fast-Track Dispatch, a Dell programme of the same kind, measure firms by repeat orders and by parts that turn out to have been fine. Dell may ask for a new test or end the contract. Parts ordered online come on the next business day at the earliest. That these terms hold for TechDirect as well was not found. [Dell Fast-Track Dispatch terms](https://i.dell.com/sites/doccontent/shared-content/services/en/Documents/fast-track-dispatch.pdf), read 2026-12-30.
- One customer says that TechDirect "cut the time in half" for repairs. It is one voice and not a measurement. [Dell TechDirect](https://www.dell.com/en-gb/lp/dt/tech-direct), read 2026-12-30.

**Worked out from those**

- 100 calls of 27 minutes are 45 hours. 100 forms of 3 minutes are 5. With 80 forms and 20 calls it is 13.

**Chosen for this example**

- 100 faults a month, 80 of them seen before. Of the other 20 the help desk guesses half right, and a call's questions catch seven of ten wrong guesses. Dell gives no figure for how often either way sends the wrong part. The step in which a program orders by itself is made up as well, and so are the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature beat is the step in which the help desk sorts its faults, and not the one in which everything goes by form, because the question before it asks which faults to order by form.
- The spec gives 90 and 97 right parts as two loose numbers. The twin gets both from one rule: 80 faults are familiar and always right, and of the 20 odd ones half are guessed right and a call catches seven of ten wrong guesses.
- The spec asked what happens to a firm that orders wrongly too often. The terms of Fast-Track Dispatch answer that for a programme of the same kind. They do not name TechDirect, and the page says so.
- No picture is shown, as this batch has none.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the faults add to 100 on every step
- the hours come from the two times and the two roads
- fewer questions never make more parts right
- sorting is never slower than the telephone
- what dell leaves out goes by telephone
- the panel rewards sorting

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
