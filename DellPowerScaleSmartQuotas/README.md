# DellPowerScaleSmartQuotas

A twin of PowerScale SmartQuotas. Its one idea: **Folder limits that promise 500 TB out of 200: nobody ever goes over a limit, and the cluster can still be full for everyone, so the number that matters is the alarm at 75% and the time left after it.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleSmartQuotas.md`](../product_specs/DellPowerScaleSmartQuotas.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleSmartQuotas        # backend :8198, frontend :5371
```

Trace endpoint: `GET /api/promise` (8 steps, the last 5 of them the act, `promise`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `full-with-nobody-over` (`#tour/full-with-nobody-over`); the beat before it, `the-alarm`, carries the question.

## The act

The 200 TB that were bought, in TB. The rows add to the last column on every step.

| Step | Label | Files | Protection for them | Free | On the disks |
|---|---|---|---|---|---|
| 3 | Five hundred terabytes are promised | 0 | 0 | 200 | 200 |
| 4 | After a year it is half full | 80 | 20 | 100 | 200 |
| 5 | The alarm rings at three quarters | 120 | 30 | 50 | 200 |
| 6 | Full, and nobody over the limit | 160 | 40 | 0 | 200 |
| 7 | Cleared out in a hurry | 112 | 28 | 60 | 200 |

Under the map the reader sets "Limit for each person" (4 choices) and "People who fill their folder" (7 choices) and "What the others keep" (4 choices). The page looks up one of 112 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell's own example buys 200 TB and "allocates 500 GB to each of 1,000 users", which it calls "effectively thin provisioning 500 TB". An alarm tells the administrator to add nodes when the 200 TB is 75 percent full. [Dell PowerScale OneFS SmartQuotas, white paper H10575](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10575-wp-powerscale-onefs-smartquotas.pdf), read 2026-12-29.
- A hard limit can't be passed, a soft one can be passed until a grace period ends, and an advisory one only reports. Besides these there are quotas that only count. [Dell PowerScale OneFS SmartQuotas, white paper H10575](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10575-wp-powerscale-onefs-smartquotas.pdf), read 2026-12-29.
- Users can be shown the room their own limit leaves, in place of the free space of the whole cluster. [Dell PowerScale OneFS SmartQuotas, white paper H10575](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10575-wp-powerscale-onefs-smartquotas.pdf), read 2026-12-29.
- A quota can count what lies on the disks, protection included, or only the files. [Dell PowerScale OneFS SmartQuotas, white paper H10575](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10575-wp-powerscale-onefs-smartquotas.pdf), read 2026-12-29.
- Up to 500,000 quotas in a cluster from OneFS 8.2 on. The root user and system work can pass a limit. A folder that holds files can't be moved to a place with other limits. [Dell PowerScale OneFS SmartQuotas, white paper H10575](https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h10575-wp-powerscale-onefs-smartquotas.pdf), read 2026-12-29.
- Showing the limit as the size of a shared folder is an option of hard limits, according to an answer on Dell's forum. [Dell Community, SmartQuotas disk size reported to users](https://www.dell.com/community/en/conversations/isilon/smartquotas-disk-size-reported-to-users/647f540af4ccf8a8ded73240), read 2026-12-29.
- Dell says a cluster can get slower once it is more than 95% full, and advises keeping 10% free. The twin leaves that out and lets it fill to the last terabyte. [Dell PowerScale OneFS best practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices), read 2026-12-30.

**Worked out from those**

- 1,000 people times 500 GB is 500 TB, two and a half times the 200. With a quarter on top for protection, 200 TB on the disks holds 160 TB of files, or 160 GB a person.

**Chosen for this example**

- Protection takes a quarter on top of the files. The real share depends on the number of nodes and on the setting, and compression can win some back.
- Who uses how much and when, the team of 100, the eight weeks for new nodes, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked what a person sees in their folder. Dell's paper says it can be the room left under their own limit, so the map has a block for it: it still reads 378 GB on the day the cluster is full.
- The thousand glasses are drawn as two, one for the team of 100 and one for the other 900, as wide as their share, because a map can't show a thousand levels.
- The empty place and the ordered nodes are kept; the time to delivery, eight weeks, is invented, since no Dell page read gives one.
- In step 5 the 48 TB are cleared by the team that filled its folders, so that the figures of step 5 follow from who holds what.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the promise is two and a half times what was bought
- the five steps split the same 200
- protection is always a quarter of the files
- nobody is over the limit on the day it is full
- covered promises can never overflow
- a colleague still sees room when there is none

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
