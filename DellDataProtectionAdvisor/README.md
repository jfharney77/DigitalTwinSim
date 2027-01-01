# DellDataProtectionAdvisor

A twin of Data Protection Advisor. Its one idea: **A program that lays the list of machines beside the list of backups: a machine nobody ever told the backup about has no failures in any report, because no backup was ever tried.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataProtectionAdvisor.md`](../product_specs/DellDataProtectionAdvisor.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataProtectionAdvisor        # backend :8284, frontend :5457
```

Trace endpoint: `GET /api/compare` (7 steps, the last 5 of them the act, `compare`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-failure-because-no-attempt` (`#tour/no-failure-because-no-attempt`); the beat before it, `a-perfect-report`, carries the question.

## The act

The firm's machines, in machines. The rows add to the last column on every step.

| Step | Label | Backed up | Tried and failed | Known to have no backup | Unnoticed | All machines of the firm |
|---|---|---|---|---|---|---|
| 2 | Four backups fail | 356 | 4 | 0 | 40 | 400 |
| 3 | The report says 100% | 360 | 0 | 0 | 40 | 400 |
| 4 | No failure, because no attempt | 360 | 0 | 30 | 10 | 400 |
| 5 | People decide about the thirty | 384 | 0 | 6 | 10 | 400 |
| 6 | Ten more, from a list nobody had given | 384 | 0 | 16 | 0 | 400 |

Under the map the reader sets "In VMware, never given to the backup" (6 choices) and "In a branch that VMware here doesn't show" (4 choices) and "Lists that are compared" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- It collects from PowerProtect Data Manager, Avamar, NetWorker, Data Domain and RecoverPoint, from other makers' programs such as Commvault, NetBackup and IBM TSM, and from VMware. Its list of ready reports includes "Virtual Machines Not Protected". [Dell Data Protection Advisor data sheet](https://www.delltechnologies.com/asset/en-au/products/data-protection/briefs-summaries/h1767-data-protection-advisor-data-sheet.pdf), read 2026-12-30.
- The report Virtual Hosts Not Backed Up "will list only VMs without any form of backup". [Eliminate Risk through Data Protection Monitoring, a 2021 paper on Dell's training site](https://learning.dell.com/content/dam/dell-emc/documents/en-us/2021KS_Steen-Eliminate_Risk_through_Data_Protection_Monitoring.pdf), read 2026-12-30.
- The paper's author also loads the company's own list of equipment, to "determine assets listed in the CMDB which are not protected". That report is built by hand. It doesn't come in the box. [Eliminate Risk through Data Protection Monitoring, a 2021 paper on Dell's training site](https://learning.dell.com/content/dam/dell-emc/documents/en-us/2021KS_Steen-Eliminate_Risk_through_Data_Protection_Monitoring.pdf), read 2026-12-30.
- Success is shown as a share for each machine. In the paper's example a share under 98% turns orange and under 95% red, and both limits can be changed. [Eliminate Risk through Data Protection Monitoring, a 2021 paper on Dell's training site](https://learning.dell.com/content/dam/dell-emc/documents/en-us/2021KS_Steen-Eliminate_Risk_through_Data_Protection_Monitoring.pdf), read 2026-12-30.
- One report on machines not backed up reads a field that only NetWorker fills in. Pointed at Avamar it finds nothing. Dell: "The report is functioning as designed." [Dell support, the report on machines not backed up returns no results](https://www.dell.com/support/kbdoc/en-uk/000019633/backup-vms-not-backed-up-returns-incorrect-data), read 2026-12-30.
- The newest version in the support list is 19.12 SP3. None of the articles shown there speaks of an end of sale or of support. [Dell support, articles on Data Protection Advisor](https://www.dell.com/support/product-details/en-mq/product/data-protection-advisor/resources/articles), read 2026-12-30.
- The data sheet speaks of "monitoring, alerting and reporting", and of collecting. Nowhere does it say that the program makes a backup or changes one, and it doesn't say in so many words that it can't. [Dell Data Protection Advisor data sheet](https://www.delltechnologies.com/asset/en-au/products/data-protection/briefs-summaries/h1767-data-protection-advisor-data-sheet.pdf), read 2026-12-31.

**Read elsewhere**

- It collects the backup programs' settings twice a day unless told otherwise. [StorageReview on Dell Data Protection Advisor](https://www.storagereview.com/news/dell-data-protection-advisor-delivers-visibility-predictability-and-reporting-proactively), read 2026-12-28.

**Worked out from those**

- 356 of 360 jobs is 98.9%. 356 of all 400 machines is 89%. When every job succeeds, the report says 100%, and 360 of 400 machines is 90%.

**Chosen for this example**

- The firm: 400 machines, of which 360 are known to the backup program, 30 only to VMware and 10 to neither. Also the four failures of the first night, the 24 machines that get a backup, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The two lists hang side by side with every machine at the same place in both, so a missing backup is seen as a dark square. The map can't draw 360 threads.
- The spec calls the inventory report "Clients not protected". That name was not found in the paper, so the twin describes the report and does not name it.
- The spec asked which reports of this kind come in the box. The data sheet names one, Virtual Machines Not Protected, and says no more about it. For which backup programs it works is still open, and the twin says that an empty report has to be tested.
- No page was found that says the product is withdrawn, and none that promises it to new customers.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the four figures add to 400 on every step
- the report counts its own jobs and never falls for a machine it does not know
- a machine is noticed only when a list that holds it is connected
- comparing never saves a machine

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
