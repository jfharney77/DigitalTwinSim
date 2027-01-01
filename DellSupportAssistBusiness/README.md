# DellSupportAssistBusiness

A twin of SupportAssist for Business PCs. Its one idea: **A program that sends for the spare disk while the laptop still works, because the signs look bad: a strict rule misses some disks and a lenient one replaces healthy ones, and no line gets rid of both.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSupportAssistBusiness.md`](../product_specs/DellSupportAssistBusiness.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSupportAssistBusiness        # backend :8277, frontend :5450
```

Trace endpoint: `GET /api/before-it-breaks` (7 steps, the last 5 of them the act, `before-it-breaks`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-sign-is-not-a-certainty` (`#tour/a-sign-is-not-a-certainty`); the beat before it, `the-line`, carries the question.

## The act

A thousand laptops in one year, in laptops. The rows add to the last column on every step.

| Step | Label | Left alone, and well | Exchanged in time | Died first | Exchanged for nothing | Laptops of the company |
|---|---|---|---|---|---|---|
| 2 | A year without the program | 960 | 0 | 40 | 0 | 1,000 |
| 3 | On 800 of the thousand | 955 | 22 | 18 | 5 | 1,000 |
| 4 | On all of them | 954 | 28 | 12 | 6 | 1,000 |
| 5 | Only the strongest signs | 957 | 20 | 20 | 3 | 1,000 |
| 6 | The mailbox is opened once a month | 954 | 14 | 26 | 6 | 1,000 |

Under the map the reader sets "Send a part from" (6 choices) and "Laptops with the program" (3 choices) and "Warnings are read" (2 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell on its own warnings: "it is an indication of risk, not a guarantee that a failure will occur." The program costs nothing extra with a ProSupport plan and is run from TechDirect, Dell's web page for a company's PCs. [SupportAssist for Business PCs](https://www.dell.com/en-ie/lp/dt/supportassist-business-PC), read 2026-12-30.
- "Predictive analysis failure detection includes hard drives, solid state drives, and batteries." After a warning "a Dell Technical Support agent contacts you to ship the replacement part". It comes with the ProSupport plans and not with the Basic one. [SupportAssist for Business PCs, User's Guide](https://dl.dell.com/topicspdf/supportassist-business-pcs_Users-Guide3_en-us.pdf), read 2026-12-30.
- Parts that have already failed are reported for more kinds: memory, cables, fans, heat sinks and video cards as well. Warnings can be held back until an administrator has looked at them. [SupportAssist for Business PCs, Administrator Guide](https://dl.dell.com/topicspdf/supportassist-business-pcs_Administrator-Guide2_en-us.pdf), read 2026-12-30.
- Once every 24 hours the program sends Dell the model and service tag, the use of processor and memory, free disk space and any alerts. [SupportAssist for Business PCs, security white paper](https://www.delltechnologies.com/asset/en-hk/services/support/industry-market/supportassist-for-business-pcs-security-white-paper.pdf), read 2026-12-30.
- In a test that Dell paid for, a scan runs once a week unless you change it. It works out 641 hours saved in a year for 1,000 devices, from ten laptops and without the repairs. [Principled Technologies for Dell, ProSupport Plus against a manual approach](https://delltechnologies.com/asset/ja-jp/services/support/industry-market/principled-technologies-comparison-report-of-prosupport-plus-vs-manual-approach.pdf), read 2026-12-30.

**Read elsewhere**

- Google looked at its own hard drives in 2007: of those that failed, more than a third had shown no sign in any of the drive's own counters except heat. [Pinheiro, Weber and Barroso, Failure Trends in a Large Disk Drive Population](https://www.usenix.org/legacy/events/fast07/tech/full_papers/pinheiro/pinheiro_html/), read 2026-12-30.

**Worked out from those**

- 954 + 28 + 12 + 6 are 1,000 laptops. Of 34 warnings 28 are right, 82%. Of 40 dying disks 28 are seen, 70%.

**Chosen for this example**

- Every count of laptops and disks here is invented: 1,000 laptops, 40 dying disks in a year, how many signs each of them shows, and the scale from 0 to 5 points. Dell publishes no figures for right and wrong warnings, and no page was found that lets a customer move its rule. What an administrator can do is hold warnings back.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Two of the spec's open questions are settled by Dell's guides: warnings before a failure cover hard drives, solid state drives and batteries, and the security paper says what is sent each day.
- In the last step the mailbox is opened once a month, where the spec had one that nobody reads in August. One month could not cost half of a year's warnings, and unread warnings could not have led to the six needless exchanges.
- The dying disks without any sign are 8 of 40, because a study of real drives found that such disks are common.
- The tour's main beat stands on the step with the stricter line, because that is where its question is answered.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a thousand laptops on every step
- the five years
- moving the line never improves both mistakes
- no line brings both mistakes to zero
- the forty are always forty
- a laptop without the program is never exchanged
- the drawing shows the same laptops as the ledger

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
