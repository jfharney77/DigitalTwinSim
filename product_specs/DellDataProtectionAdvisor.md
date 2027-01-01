# Dell Data Protection Advisor: finds the machines that no backup ever failed on, because no backup was ever asked

- **Twin:** [`DellDataProtectionAdvisor/`](../DellDataProtectionAdvisor/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` makes copies and keeps them safe. The spec for `DellCloudSnapshotManager` puts machines under a rule by their label. This product makes no copy and writes no rule. It holds two lists side by side and reads out what is on only one of them.

## The idea

Every morning the backup program reports how it went, and the best report is one hundred percent. It is a share of the jobs it was given. A server that somebody set up in spring and never told the backup about does not appear as a failure. It doesn't appear at all. The program can't warn of it, because it has never heard of it. This product collects from the backup programs and from the systems where the machines live, and lays one list on the other. What is left over is the news. It can only compare the lists it has been given, though, and a corner of the company that is on none of them stays as quiet as before.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Collects from Dell's own products (PowerProtect Data Manager, Avamar, NetWorker, Data Domain, RecoverPoint) and from others such as Commvault, NetBackup and IBM's TSM, and from VMware | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-au/products/data-protection/briefs-summaries/h1767-data-protection-advisor-data-sheet.pdf), dated 2025) |
| A report "Virtual Hosts Not Backed Up" lists virtual machines with no form of backup | read in a paper on Dell's training site, summarised ([paper of 2021](https://learning.dell.com/content/dam/dell-emc/documents/en-us/2021KS_Steen-Eliminate_Risk_through_Data_Protection_Monitoring.pdf)) |
| Its author built a further report that compares the company's own inventory with the backups: "Clients not protected" | read from the same paper. It is a custom report, not one from the box |
| Success is shown as a share for each client, with colours below limits the user sets | read from the same paper |
| By default it collects the backup settings twice a day | read in the press, summarised ([StorageReview](https://www.storagereview.com/news/dell-data-protection-advisor-delivers-visibility-predictability-and-reporting-proactively)) |
| One report on machines not backed up works with NetWorker, and finds nothing when pointed at Avamar. Dell says it works as designed | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-uk/000019633/backup-vms-not-backed-up-returns-incorrect-data)) |
| Newest version listed: 19.12 SP3, with a security update on 2026-12-24 | read from Dell, summarised ([support page](https://www.dell.com/support/product-details/en-mq/product/data-protection-advisor/resources/articles)) |
| 400 machines, 360 known to the backup, 30 only in VMware's list, 10 on neither | illustrative |

**Added up:** 360 + 30 + 10 = 400. On the first night 356 of 360 succeed, which the backup program calls 98.9%. Of all 400 it is 89%. When every job succeeds it says 100%, and the true share is 90%.

## The picture

Software has no front to photograph. The data sheet above is the place to look for a screenshot; none was seen. Use a drawn list, and say that it is drawn. Pair the two lists and the leftover column if a real screen is found. Do not copy it.

## The map

Two long paper lists hanging side by side, one headed "machines we have" and one headed "backups we made". **Threads run from name to name, and some names on the left have no thread.** Between them the product, with a pair of eyes and no hands. At the top of the right list a proud round figure, 100%. Down in the corner **a small room with its light off, and ten machines in it that are on no list**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `compare`. **Ledger:** 400 machines: saved, tried and failed, known to be without, unnoticed. The total is 400 on every step.

| Step | What happens | Saved / failed / known gap / unnoticed |
|---|---|---|
| 1 | The first night. The backup program reports 98.9% and names four failures | 356 / 4 / 0 / 40 |
| 2 | The four are repaired. The report says 100% | 360 / 0 / 0 / 40 |
| 3 | VMware's list is laid beside the backups. Thirty names have no thread | 360 / 0 / 30 / 10 |
| 4 | 24 of them get a backup. Six are test machines and go without, by decision | 384 / 0 / 6 / 10 |
| 5 | The company's inventory is added as a third list. Ten more turn up, from a branch that has its own VMware | 384 / 0 / 16 / 0 |

Step 3 makes the claim: nothing got worse, and thirty machines appeared behind a report of 100%. Step 5 shows the price. Until somebody handed over that list, the ten were as invisible here as anywhere.

## Components, builds and tour

- **Categories:** collectors, backup programs, list of machines, inventory, rules, reports, alarms, the people who decide.
- **Builds:** A bank with three backup programs from three makers and an auditor every spring. A firm with 20 servers and one program, which can compare by eye.
- **Signature step:** `no-failure-because-no-attempt`
- **Question:** Last night's backup report says 100%. What does that tell you about a server set up last week? A: it was saved. B: it failed and was repeated. C: nothing, unless somebody told the backup about it. Answer: C.

## Tests that only this twin has

- The four figures add to 400 on every step.
- The share the backup program reports is counted from its own jobs only, and never falls because of a machine it does not know.
- A machine leaves "unnoticed" only when a list that holds its name is connected.
- The product never moves a machine to "saved" by itself.

## Open questions

- Which reports on machines without backup come in the box with version 19.12, and for which backup programs? The support article shows that it differs.
- How does it match a machine that has one name in VMware and another in the backup?
- Dell also sells newer watching tools for its backup products. Is this one still offered to new customers? No end date was found.
