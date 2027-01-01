# DellDataDomainRetentionLock

A twin of Data Domain Retention Lock. Its one idea: **A lock on backups that knows no password: until its date nobody deletes them, not a thief, not the administrator, so a store that was locked full by mistake can only wait.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataDomainRetentionLock.md`](../product_specs/DellDataDomainRetentionLock.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataDomainRetentionLock        # backend :8329, frontend :5502
```

Trace endpoint: `GET /api/lock` (8 steps, the last 6 of them the act, `lock`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nobody-means-nobody` (`#tour/nobody-means-nobody`); the beat before it, `the-thief`, carries the question.

## The act

What the store holds, in TB. The rows add to the last column on every step.

| Step | Label | Locked as was meant | Locked for the wrong time | Not locked | Free | The whole store |
|---|---|---|---|---|---|---|
| 2 | 40 TB of backups, and no lock | 0 | 0 | 40 | 60 | 100 |
| 3 | Locked for a year | 40 | 0 | 0 | 60 | 100 |
| 4 | A thief has the password | 40 | 0 | 0 | 60 | 100 |
| 5 | Seven years, and seven weeks were meant | 40 | 50 | 0 | 10 | 100 |
| 6 | The store is full | 48 | 50 | 2 | 0 | 100 |
| 7 | The next slip is refused | 48 | 50 | 2 | 0 | 100 |

Under the map the reader sets "What is typed" (4 choices) and "Longest period allowed" (4 choices) and "Kind of lock" (2 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- There are two kinds of lock, chosen for each folder tree. Governance is the milder: its locks "can be reverted if necessary". Compliance is the strict one: "It is not possible to revert a retention lock against files in MTrees using compliance mode". [Dell, Data Domain: Retention Lock Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en), read 2026-12-30.
- "Once set, the retention period for a specific file cannot be reduced." It can be made longer, up to the longest period of its folder tree. No lock is shorter than 12 hours or longer than 70 years. [Dell, Data Domain: Retention Lock Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en), read 2026-12-30.
- "It is possible to completely fill a DD with files locked using compliance mode." Then Dell's support can't free space either. What is left is waiting, adding storage, or reinstalling from a USB stick, which erases everything. [Dell, Data Domain: Retention Lock Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en), read 2026-12-30.
- Every folder tree has a shortest and a longest period, and both must be set. A lock outside them is refused. [Dell, Data Domain: Retention Lock Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en), read 2026-12-30.
- When a backup program asks for a date beyond the longest period, "setting of the lock will be denied" and its job fails. Dell advises a longest period slightly above the longest backup rule. [Dell, Backup application integrated with Retention Lock may experience backup failures](https://www.dell.com/support/kbdoc/000207411), read 2026-12-30.
- Files can be locked by themselves once a waiting time has passed. When a lock runs out, the store deletes nothing by itself: the backup program has to do it. [Dell, Data Domain: Retention Lock Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en), read 2026-12-30.
- The strict kind keeps a second clock. If the two drift apart by two weeks within a year, the file system switches itself off. [Dell, Data Domain: Retention Lock Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en), read 2026-12-30.
- The strict kind needs a second person, the security officer, before it can be set up. Destroying the file system is not allowed on such a store. [Dell, Data Domain: Retention Lock Frequently Asked Questions](https://www.dell.com/support/kbdoc/en-au/000079803/data-domain-domande-frequenti-su-retention-lock?lang=en), read 2026-12-30.
- Setting up the strict kind restarts the system once. [Dell, Data Domain: How to enable compliance or governance](https://www.dell.com/support/kbdoc/en-ph/000427580/how-to-enable), read 2026-12-30.

**Worked out from those**

- 40 TB of backups and 50 TB of test data are 90 TB under lock. Seven years are 365 weeks, 52 times the seven weeks that were meant.

**Chosen for this example**

- The store of 100 TB and all that lies in it, the dates, the slip of the hand, and the two customers. How often such a slip happens is not known.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added. Dell's articles settle the spec's first open question: a lock longer than the folder tree's longest period is refused, so a sensible limit would have stopped the slip. Whether that limit can be lowered later on a strict tree was not found, so the step uses a new tree.
- In the fifth step the 8 TB of new locked backups and the 2 TB still in their waiting time are named, so that 98 and 2 have a cause.
- What a backup program shows when the store is full was not found, and the twin doesn't say.
- How the lock treats a copy in the cloud was not found, and the twin leaves it out.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the store is the total on every step
- the steps say what the spec says
- the ledger keeps the slip apart
- the thief changes nothing
- only time makes the locked part smaller
- a date moves only later
- no lock is shorter than 12 hours or longer than 70 years
- the mild kind has a way back and the strict kind has none
- a limit of 90 days lets seven weeks through and stops seven years

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
