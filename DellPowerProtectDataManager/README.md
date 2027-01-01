# DellPowerProtectDataManager

A twin of PowerProtect Data Manager. Its one idea: **Backup software that copies a running virtual machine without making it stand still, through a small piece in the host: after an upgrade underneath it falls back to the old way by itself, and nothing turns red.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerProtectDataManager.md`](../product_specs/DellPowerProtectDataManager.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerProtectDataManager        # backend :8243, frontend :5416
```

Trace endpoint: `GET /api/still` (7 steps, the last 5 of them the act, `still`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `copied-without-a-pause` (`#tour/copied-without-a-pause`); the beat before it, `a-long-stop`, carries the question.

## The act

One hour of the machine, in s. The rows add to the last column on every step.

| Step | Label | At full speed | Slowed | Standing still | Seconds in an hour |
|---|---|---|---|---|---|
| 2 | A night with no backup | 3,600 | 0 | 0 | 3,600 |
| 3 | The usual way, on a quiet machine | 2,999 | 600 | 1 | 3,600 |
| 4 | The usual way, on a busy one | 2,641 | 900 | 59 | 3,600 |
| 5 | Copied without a pause | 3,420 | 180 | 0 | 3,600 |
| 6 | An upgrade underneath | 2,641 | 900 | 59 | 3,600 |

Under the map the reader sets "The policy says" (2 choices) and "The host runs" (3 choices) and "The machine is" (2 choices). The page looks up one of 12 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- VMware's way "pauses the execution of the VM" to finish what is on its way to the disk. Transparent Snapshots track changes in the host and send only those to the store. [Dell, virtual machine protection using Transparent Snapshots](https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-vmware-virtual-machine-protection-using-transparent-snapshots), read 2026-12-30.
- "Reduce VM latency by up to five times." Dell's own test of August 2021, with version 19.9. [Dell, virtual machine protection using Transparent Snapshots](https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-vmware-virtual-machine-protection-using-transparent-snapshots), read 2026-12-30.
- One support case: the log says "vm was stunned for 59022933 us", about 59 seconds, and the machine lost its connection. Dell calls the stop "by design" and advises Transparent Snapshots "to prevent the stun during the backup". [Dell support article 000215441, a machine loses its connection during backup](https://www.dell.com/support/kbdoc/en-au/000215441/ppdm-snapshot-seem-to-disrupt-connection-to-the-machine), read 2026-12-30.
- Transparent Snapshots are the default for simple backups of machines, and can also be chosen for backups that prepare a SQL Server database. For backups that prepare a program the default is VMware's way. Machines with fault tolerance or with raw disks also go VMware's way. [Dell PowerProtect Data Manager 20.1 Virtual Machine User Guide, protection mechanisms](https://www.dell.com/support/manuals/en-al/powerprotect-software/pp-dm_20.1_vmware_vm_ug/data-mover-protection-mechanisms?guid=guid-62ac3cf7-9945-41e8-b712-faaf0dd6f2b5&lang=en-us), read 2026-12-30.
- "Whenever the data mover used changes from one type to the other, a full backup is automatically performed." [Dell PowerProtect Data Manager 20.1 Virtual Machine User Guide, protection mechanisms](https://www.dell.com/support/manuals/en-al/powerprotect-software/pp-dm_20.1_vmware_vm_ug/data-mover-protection-mechanisms?guid=guid-62ac3cf7-9945-41e8-b712-faaf0dd6f2b5&lang=en-us), read 2026-12-30.
- On vSphere 9.0 Transparent Snapshots are "not available". The software uses VMware's way "even if the policy specifies" the other, and starts with a full backup. For vSphere 9.1 support came back with version 20.1. [Dell support article 000357327, support for vSphere 9.0](https://www.dell.com/support/kbdoc/en-us/000357327/ppdm-support-for), read 2026-12-30.
- The helper that copies, called VM Direct Engine, is built into the software and is enough for most uses of Transparent Snapshots. Preparing a SQL Server database works since version 19.14. [Dell white paper H18884, VMware VM protection using Transparent Snapshots](https://www.delltechnologies.com/asset/en-bg/products/data-protection/industry-market/h18884-vmware-vm-protection-using-powerprotect-data-manager-transparent-snapshots.pdf), read 2026-12-30.

**Worked out from those**

- An hour has 3,600 seconds. In the busy case 59 are the stop from Dell's article and 900 are slow, which leaves 2,641. A fifth of 900 is 180, which takes Dell's "up to five times" at its word.

**Chosen for this example**

- The machine and its database, 600 or 900 slow seconds round a backup, 1 second of stop on a quiet machine, a disk of 40 pieces of which 6 change in a day, and the two customers on the use-case page. That the 59-second case was a busy database is this twin's story; Dell's article doesn't say what the machine did.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec feared that a database may not get Transparent Snapshots at all. Dell's guide says that they can be chosen for policies that prepare SQL Server, while VMware's way is the default there. The story's policy has them chosen, and the text says that somebody has to do it.
- The spec's question is about the upgrade, which comes after the signature step. The tour has to ask just before it, so the question is how something can be copied that never stops changing. The upgrade is the beat after.
- "Practically eliminate", which the spec quotes from an engineer, was on no page read today. Dell's article says "prevent the stun", and the white paper says "reduce the adverse effects". The twin counts no second as still, and says that this is Dell's account.
- The ledger of the last step equals that of the third, as the spec asks. The first backup after the change copies everything and runs longer; how much longer is on no page, so it is in the text only.
- Dell's two drawings are not shown: they were not looked at, so nothing could be outlined on them.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- an hour is an hour
- the transparent way never stops the machine
- the host decides and not the policy
- a change of way starts with a full backup
- the long stop is the one in dells article

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
