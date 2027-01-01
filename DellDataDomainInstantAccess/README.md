# DellDataDomainInstantAccess

A twin of Data Domain Instant Access. Its one idea: **Virtual machines that start straight from their backup while the storage is being repaired: nothing is copied back first, but there are only 64 places, and they are lent for seven days.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataDomainInstantAccess.md`](../product_specs/DellDataDomainInstantAccess.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataDomainInstantAccess        # backend :8353, frontend :5526
```

Trace endpoint: `GET /api/guest` (7 steps, the last 5 of them the act, `guest`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `running-from-the-vault` (`#tour/running-from-the-vault`); the beat before it, `all-dark`, carries the question.

## The act

The company's virtual machines, in machines. The rows add to the last column on every step.

| Step | Label | On normal storage | Running out of the backup | Down | All 80 |
|---|---|---|---|---|---|
| 2 | The storage dies | 0 | 0 | 80 | 80 |
| 3 | 64 start straight from the backup | 0 | 64 | 16 | 80 |
| 4 | The first 20 move out | 20 | 60 | 0 | 80 |
| 5 | Five are left, and nobody owns them | 75 | 5 | 0 | 80 |
| 6 | The seven days are over | 75 | 0 | 5 | 80 |

Under the map the reader sets "Machines" (7 choices) and "New storage is ready on" (6 choices) and "How long they may stay" (2 choices). The page looks up one of 84 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A machine is started from its backup, and nothing is copied to the normal storage for that: "This process does not copy or move any data from storage to the production datastore." [Dell Info Hub, PowerProtect Data Manager: Virtual Machine Backup and Recovery](https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-virtual-machine-backup-and-recovery-1), read 2026-12-30.
- "The live virtual machine is initially available for 7 days." [Dell Info Hub, PowerProtect Data Manager: Virtual Machine Backup and Recovery](https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-virtual-machine-backup-and-recovery-1), read 2026-12-30.
- Up to 64 machines at the same time, with up to 118,000 requests a second for all of them together. Dell measured this on its DD9910 in February 2024. [Dell PowerProtect Data Domain family data sheet](https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf), read 2026-12-30.
- The sheet before it named 64 machines and 100,000 requests for the DD9900, and says that the machines work from SSDs inside the store. [Dell EMC PowerProtect DD series data sheet H17926](https://www.delltechnologies.com/asset/en-sg/products/data-protection/technical-support/h17926-dellemc-powerprotect-dd-ds.pdf), read 2026-12-30.
- The 7 days are the "default retention period". It can be extended, and a machine that is no longer needed can be deleted. [PowerProtect Data Manager 19.16, Manage and monitor Instant Access sessions](https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.16_virtual_machines_ug/manage-and-monitor-instant-access-sessions?guid=guid-141e1140-e1b6-4ad2-a31a-cd24f158bc9f&lang=en-us), read 2026-12-30.
- A running machine is moved to normal storage with VMware's Storage vMotion. Once the move is done, its place in the store is given up. [PowerProtect Data Manager 19.16, Migrate an Instant Access session](https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.16_virtual_machines_ug/migrate-an-instant-access-session?guid=guid-4d648c60-e671-4851-9e65-dee6c3dc825f&lang=en-us), read 2026-12-30.
- Leftovers of earlier starts count toward the limit until someone removes them. The article is about Avamar, another of Dell's backup programs, on the same kind of store. [Dell support article 000063034, maximum number of instant access sessions](https://www.dell.com/support/kbdoc/en-mz/000063034/vm-instant-access-restore-failed-with-error-reached-the-maximum-number-of-instant-access-sessions-allowed-on-data-domain-system?lang=de), read 2026-12-30.

**Worked out from those**

- 118,000 requests a second for 64 machines are about 1,840 for each. That is good for most and too little for a large, busy database. Of 80 machines, 16 have to wait at first.

**Chosen for this example**

- What happens when the days run out. Dell's pages name the period and don't describe its end. The twin assumes that the machine stops and that what it wrote since is gone.
- The 80 machines, the new storage on the second day, the 20 and the 5, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's newer data sheet gives 118,000 requests a second on the DD9910, so the twin uses that figure and 1,840 for each machine. The spec had 100,000 and 1,560 from the older sheet. The limit of 64 is the same in both. No figure for the DD9410 was found.
- The question of the tour asks what must be copied back before the first 64 machines can run, so that the next beat answers it. The spec's own question is about what is still to be done, and the beats after it answer that.
- What happens when the seven days run out is still not described on any page that was found. The last step rests on an assumption, and the step, the facts and the tour say so.
- Where the changes are kept that a machine writes in the meantime was not found either. The twin doesn't claim to know.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- there are 80 machines on every step
- the trace is the spec s table
- the store never holds more than 64
- a machine that moves out never stops
- the stay ends after seven days unless extended
- the speed for each guest is worked out
- the assumed end is called an assumption

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
