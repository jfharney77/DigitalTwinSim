# DellLiveOptics

A twin of Live Optics. Its one idea: **A free collector that adds up the same minute on every server: 344 virtual machines whose worst minutes add up to 4,454 operations a second need 1,219 together, and the answer is only as good as the week it watched.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellLiveOptics.md`](../product_specs/DellLiveOptics.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellLiveOptics        # backend :8213, frontend :5386
```

Trace endpoint: `GET /api/add-up` (7 steps, the last 5 of them the act, `add-up`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-same-minute-everywhere` (`#tour/the-same-minute-everywhere`); the beat before it, `a-short-look`, carries the question.

## The act

The quick way's 4,454, looked at closely, in operations a second. The rows add to the last column on every step.

| Step | Label | Counted as needed | Busiest moments, left out | Never seen together | All worst hours added up |
|---|---|---|---|---|---|
| 2 | The quick way | 4,454 | 0 | 0 | 4,454 |
| 3 | Four hours on a Tuesday | 700 | 0 | 3,754 | 4,454 |
| 4 | A whole day, the same moment on all of them | 1,219 | 421 | 2,814 | 4,454 |
| 5 | The last day of the month | 2,000 | 0 | 2,454 | 4,454 |
| 6 | Seven days with the month's end in them | 2,000 | 0 | 2,454 | 4,454 |

Under the map the reader sets "What was watched" (4 choices) and "How it is added" (3 choices) and "The groups' worst hours" (2 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell's example has 344 virtual machines. Their peaks add up to 4,454 operations a second. Adding the curves first and taking the 95th percentile gives 1,219, "73% lower". [Live Optics, Optical Prime: VMware guest VM performance, KB 000299135](https://www.dell.com/support/kbdoc/en-ae/000299135/live-optics-optical-prime-vmware-guest-vm-performance), read 2026-12-29.
- "The more servers that are participating, the more inaccurate" the adding of peaks becomes. In a smaller example, where nothing is left out, it asks for nearly 40% more than the 605 that were ever wanted at once. [Live Optics, Optical Prime: VMware guest VM performance, KB 000299135](https://www.dell.com/support/kbdoc/en-ae/000299135/live-optics-optical-prime-vmware-guest-vm-performance), read 2026-12-29.
- Four hours are "the bare minimum". A run of 24 hours shows the backups. [Live Optics, Optical Prime: VMware guest VM performance, KB 000299135](https://www.dell.com/support/kbdoc/en-ae/000299135/live-optics-optical-prime-vmware-guest-vm-performance), read 2026-12-29.
- The collector looks every 2 minutes, for 7 days at most. It sends what it found to Dell's Live Optics servers every 5 minutes, and a copy of it expires after 90 days. Server and disk names can be replaced with random ones. [Live Optics, Optical Prime FAQ, KB 000296715](https://www.dell.com/support/kbdoc/en-ie/000296715/live-optics-optical-prime-faq), read 2026-12-29.
- It "runs only in system memory", "does not install", and changes nothing on the servers. The result can also be kept as a file on the spot. [Live Optics, Basics of Optical Prime, KB 000297861](https://www.dell.com/support/kbdoc/en-us/000297861/live-optics-basics-optical-prime), read 2026-12-29.
- It is free, with no subscription and no license. Dell says that it takes system measurements and no personal data. [Live Optics, product page](https://www.dell.com/en-us/tools/infrastructure-planning/live-optics), read 2026-12-29.

**Worked out from those**

- 4,454 less 1,219 is 3,235, which is 73%. One look in twenty is 72 minutes of a day and 8.4 hours of a week.

**Chosen for this example**

- In this twin the report also shows the share of reads and writes, how long an operation takes, and how full the disks are. A report from 2019 has all three.
- The six groups, their hours and the last day of the month. The groups' curves are made so that they give Dell's 4,454 and 1,219. The 1,640 at two in the morning and the 2,000 at the end of the month are the twin's own.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's ledger has two rows. This one has three, because Dell's example does two things at once: it adds the same minute, and it leaves out the busiest 5%. Dell doesn't say how much each does. The twin's own curves split it as 2,814 and 421, and the page calls that split illustrative.
- The curves are drawn by the hour. The percentile is still worked out from a look every two minutes.
- The spec left "free" to memory and asked what the program sends to Dell. Both are now read on Dell's pages. The security paper behind them would not open.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the quick sum is the total on every step
- the curves give dells two figures and dells 73 percent
- the added curve lies between the largest group and the sum of all
- more groups never bring the two sums closer
- a shorter run never sees more than the longer one around it
- one look in twenty is 72 minutes of a day
- no group is busier at the months end than its own worst hour

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
