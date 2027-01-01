# DellPowerScaleSmartLockCompliance

A twin of PowerScale SmartLock compliance mode. Its one idea: **File storage that gives up its all-powerful administrator for good while it is being set up, so that nobody can delete a locked file early; an owner who changes their mind needs a second cluster.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerScaleSmartLockCompliance.md`](../product_specs/DellPowerScaleSmartLockCompliance.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerScaleSmartLockCompliance        # backend :8357, frontend :5530
```

Trace endpoint: `GET /api/keyless` (8 steps, the last 6 of them the act, `keyless`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-key-is-in-the-ditch` (`#tour/the-key-is-in-the-ditch`); the beat before it, `records-locked`, carries the question.

## The act

The cluster's 300 TB, in TB. The rows add to the last column on every step.

| Step | Label | Locked | Can be deleted | Free | The whole cluster |
|---|---|---|---|---|---|
| 2 | The strict mode is chosen | 0 | 0 | 300 | 300 |
| 3 | Records in, and locked for six years | 120 | 60 | 120 | 300 |
| 4 | A thief has the administrator's password | 120 | 0 | 180 | 300 |
| 5 | A helpful tool is turned away | 120 | 60 | 120 | 300 |
| 6 | The owner wants the key back | 120 | 60 | 120 | 300 |
| 7 | A second cluster, and the first one stays | 120 | 0 | 180 | 300 |

Under the map the reader sets "Mode" (2 choices) and "Records locked for" (3 choices) and "The thief comes in" (4 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The mode "must be set during the initial cluster configuration process", and a SmartLock license has to be there at that moment. The article is for OneFS 7.0 and later and was last changed in January 2026. [Dell support article 000016960, OneFS 7.0 and later: SmartLock compliance mode](https://www.dell.com/support/kbdoc/en-us/000016960/emc14003804-new-feature-in-7-0-smartlock-compliance-mode), read 2026-12-30.
- "Once a cluster is set to SmartLock compliance mode, the root user account cannot be used to log in to the cluster." If the license is removed later, "root access to the cluster is not restored". [Dell support article 000016960, OneFS 7.0 and later: SmartLock compliance mode](https://www.dell.com/support/kbdoc/en-us/000016960/emc14003804-new-feature-in-7-0-smartlock-compliance-mode), read 2026-12-30.
- "Once a cluster is set to compliance mode, it cannot be changed to enterprise mode." Enterprise is Dell's name for the ordinary mode. [Dell support article 000016960, OneFS 7.0 and later: SmartLock compliance mode](https://www.dell.com/support/kbdoc/en-us/000016960/emc14003804-new-feature-in-7-0-smartlock-compliance-mode), read 2026-12-30.
- "Committed files cannot be deleted, even by the compliance administrator account." That account is called compadmin. Committed means locked. [Dell support article 000016960, OneFS 7.0 and later: SmartLock compliance mode](https://www.dell.com/support/kbdoc/en-us/000016960/emc14003804-new-feature-in-7-0-smartlock-compliance-mode), read 2026-12-30.
- The lock has a clock of its own, which "cannot be manually modified by the root or compadmin user". compadmin may run some commands with root's rights, from a fixed list. [Dell Info Hub, PowerScale: SmartLock Best Practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-smartlock-best-practices), read 2026-12-30.
- In the ordinary mode the cluster keeps "superuser root access and full administrative control". It has a way to delete locked files early, which is off at first. [Dell Info Hub, PowerScale: SmartLock Best Practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-smartlock-best-practices), read 2026-12-30.
- Dell's advice: "Implement Compliance mode only if your organization is legally obligated to do so under SEC rule 17a-4(f)." And try everything on a test cluster first. [Dell Info Hub, PowerScale: SmartLock Best Practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-smartlock-best-practices), read 2026-12-30.
- The same paper, of November 2026, also speaks of a "Compliance mode installation or upgrade", to be done with Dell's support. It gives no steps for turning an ordinary cluster into a strict one. [Dell Info Hub, PowerScale: SmartLock Best Practices](https://www.dell.com/en-us/infohub/articles/dell-powerscale-smartlock-best-practices), read 2026-12-30.

**Read elsewhere**

- A forum member's answer on Dell's site: whoever wants the other mode must "reformat the cluster (erasing all data)" or buy a new one. It is old, and it is about going from ordinary to strict. [Dell Community, Isilon question regarding compliance mode](https://www.dell.com/community/Isilon/Isilon-question-regarding-compliance-mode/td-p/7152679), read 2026-12-30.

**Worked out from those**

- 120 TB of locked records, 60 TB of ordinary files and 120 TB free are 300. A thief with the administrator's password can delete the 60 and not the 120.

**Chosen for this example**

- The cluster of 300 TB and all that lies in it, the six years, the thief, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added: the ordinary files move to a second cluster and the strict one stays until the records run out. It shows what the owner's change of mind costs.
- The question of the tour is about the thief, so that the next beat answers it. The spec's question, how to get rid of the mode, is answered in the last two beats.
- The spec asked whether an ordinary cluster can be made strict later. Dell's article says only at the first setup, and Dell's paper mentions an upgrade with the help of its support. The twin tells the first and lists the second among its facts.
- The spec asked whether the whole cluster can be wiped. A forum answer on Dell's site says that reformatting is possible and erases everything. Who may do it on a strict cluster, and with which account, was not found, so the twin doesn't claim that nobody can destroy the records with the machine.
- What Dell's support can still do on such a cluster was not found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the cluster is 300 tb on every step
- the trace is the spec s table and the way out
- no step lowers what is locked
- nothing brings root back on a strict cluster
- the same theft takes everything where root is left
- a lock that has run out protects nothing

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
