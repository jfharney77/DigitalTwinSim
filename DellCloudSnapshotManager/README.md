# DellCloudSnapshotManager

A twin of PowerProtect Cloud Snapshot Manager. Its one idea: **Cloud backup by label: a machine made on Tuesday with the right word is saved that night, and one with a spelling mistake is passed over while the nightly report shows no errors.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellCloudSnapshotManager.md`](../product_specs/DellCloudSnapshotManager.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellCloudSnapshotManager        # backend :8267, frontend :5440
```

Trace endpoint: `GET /api/label` (7 steps, the last 5 of them the act, `label`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `born-with-the-right-word` (`#tour/born-with-the-right-word`); the beat before it, `out-of-date`, carries the question.

## The act

Last night, in machines. The rows add to the last column on every step.

| Step | Label | Saved | Running and not saved | Not there yet | Machines after three months |
|---|---|---|---|---|---|
| 2 | A list of 300 names | 300 | 0 | 100 | 400 |
| 3 | Three months later | 300 | 100 | 0 | 400 |
| 4 | The plan goes by a word | 380 | 20 | 0 | 400 |
| 5 | Ask for those left out | 400 | 0 | 0 | 400 |
| 6 | A team tidies up its labels | 250 | 150 | 0 | 400 |

Under the map the reader sets "The plan goes by" (3 choices) and "Machines with a wrong label" (5 choices) and "What is wrong with it" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- An online service for the clouds of Amazon, Microsoft and Google. It is part of PowerProtect Data Manager, and there is a free trial of 90 days. [Dell PowerProtect Cloud Snapshot Manager](https://www.dell.com/en-us/lp/dt/cyber-resilience-powerprotect-cloud-snapshop-manager), read 2026-12-30.
- Backup and recovery of workloads in several clouds from one screen. [Dell, Cloud Snapshot Manager online help, overview](https://www.dell.com/support/manuals/en-ca/cloud-snapshot-manager/ted/powerprotect-cloud-snapshot-manager-overview), read 2026-12-30.
- In 2023 the count of protected and unprotected machines on the start page could be wrong because of capital letters. Only the display was affected, and Dell promised a correction. [Dell, Cloud Snapshot Manager dashboard reports incorrect totals](https://www.dell.com/support/kbdoc/ar-iq/000197059/cloud-snapshot-manager-dashboard-reports-incorrect-protected-resource-totals), read 2026-12-30.

**Read elsewhere**

- A plan can name its machines one by one, or by a tag. "When a new resource is created with that tag or label, it is automatically assigned to the protection plan." It's then saved at the next scheduled time. This is Dell's own help, on another address. [Cloud Snapshot Manager help, Create a protection plan](https://storage.googleapis.com/csm-html-docs/OnlineHelp/GUID-704C2303-DCD3-431C-A443-A77BC6DBD702.html), read 2026-12-30.
- On Amazon's cloud the words are "treated as case sensitive", and machines without the exact word are left out. On Microsoft's cloud capital letters make no difference. [Cloud Snapshot Manager help, Using tags for tag based protection plans](https://storage.googleapis.com/csm-html-docs/OnlineHelp/GUID-0052FDD1-9074-4AA3-B703-AE8DF3C38FD7.html), read 2026-12-30.
- Among the reports that can be ordered is one named Unprotected Resources. It "lists unprotected resources at that point in time when the report is generated". [Cloud Snapshot Manager help, Report management](https://storage.googleapis.com/csm-html-docs/OnlineHelp/GUID-7CAE7D96-2BA2-4737-8CAE-E04D3A878F47.html), read 2026-12-30.
- "Tag keys and values are case-sensitive." [Amazon EC2 user guide, Tag your resources](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Using_Tags), read 2026-12-30.
- Snapshots can also be copied to a Data Domain in the cloud, which stores equal parts only once. Single files can be brought back in all three clouds. [Cloud Snapshot Manager data sheet](https://cdn.blueally.com/sanstorageworks/datasheets/data-protection/dellemc_csm_ds_multicloud.pdf), read 2026-12-30.
- A snapshot holds the state of a disk "at a point in time". On Amazon's cloud the first one contains everything written to the disk, and the next ones only what has changed since the last. [Amazon, How EBS snapshots work](https://docs.aws.amazon.com/ebs/latest/userguide/how_snapshots_work.html), read 2026-12-31.

**Worked out from those**

- 300 machines and 100 new ones are 400. Without the 20 mistyped ones 380 are saved, and without the 150 renamed ones 250.

**Chosen for this example**

- The 400 machines, the 20 with a wrong word, the 150 of one team, the word "backup", the hour of 02:00, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Settled: the service has a report named Unprotected Resources, so the fourth step orders that report and doesn't leave the search to somebody's patience.
- Settled: on Amazon's cloud "Backup" and "backup" are two words, and on Microsoft's they are one. The panel lets the reader compare the two.
- The tour asks when a new machine is saved that nobody has told the backup team about. That leads to the signature step. The spec's question about a report without errors is answered in the last step.
- Open: what happens to old snapshots of a machine that has fallen out of its plan. The help says only that snapshots are deleted by the plan's rules.
- Open: the price. Dell's page names none.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the machines add to 400 on every step
- the counts of each step
- a machine without the exact word is never saved by a plan that goes by a word
- the list never learns of a new machine
- the night after the tidying shows no error
- a new machine is first saved at the next run
- the wrong labels are spread and counted
- the capital letter costs nothing on the other cloud

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
