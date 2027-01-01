# DellPowerProtectBackupServices

A twin of PowerProtect Backup Services. Its one idea: **A copy of a company's mail in another cloud: Microsoft deletes a leaver's mailbox 30 days after the licence goes, and the copy doesn't care who still has a licence, as long as its own subscription is paid.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerProtectBackupServices.md`](../product_specs/DellPowerProtectBackupServices.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerProtectBackupServices        # backend :8288, frontend :5461
```

Trace endpoint: `GET /api/leave` (7 steps, the last 5 of them the act, `leave`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `day-thirty-one` (`#tour/day-thirty-one`); the beat before it, `the-last-day`, carries the question.

## The act

Where the mail of 1,000 people is, in mailboxes. The rows add to the last column on every step.

| Step | Label | In use at Microsoft | Held by Microsoft for 30 days | Only a copy is left | Gone for good | Everybody the company had |
|---|---|---|---|---|---|---|
| 2 | Everybody works | 1,000 | 0 | 0 | 0 | 1,000 |
| 3 | A branch closes, and the sand runs | 900 | 100 | 0 | 0 | 1,000 |
| 4 | Day 31 | 900 | 0 | 100 | 0 | 1,000 |
| 5 | Ten come back | 910 | 0 | 90 | 0 | 1,000 |
| 6 | The contract for the copies ends | 910 | 0 | 0 | 90 | 1,000 |

Under the map the reader sets "People who left" (4 choices) and "Time since the licence was withdrawn" (5 choices) and "The backup" (5 choices). The page looks up one of 100 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The service copies mail, files and chats from Microsoft's cloud to its own platform on Amazon's. Data of people who have left can be kept without more Microsoft licences. [Dell PowerProtect Backup Services for Microsoft 365 data sheet](https://www.delltechnologies.com/asset/en-hk/products/data-protection/technical-support/dell-powerprotect-backup-services-for-microsoft-365-data-sheet.pdf), read 2026-12-28.
- It also covers Google Workspace, Salesforce, laptops, servers and databases, and it is offered today. [Dell, PowerProtect Backup Services](https://www.dell.com/en-uk/dt/apex/cyber-data-protection/backup-services.htm), read 2026-12-30.
- After the contract ends the customer has 30 days to fetch the data at no cost, and can pay for 30 more. Then the provider "will delete such data". [Dell service offering description, PowerProtect Backup Service](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/powerprotect_backup_service_serviceofferingdescription.pdf), read 2026-12-30.

**Read elsewhere**

- "When you remove a license, that user's data is held for 30 days." After that the content, "except for documents stored in SharePoint", is permanently deleted and can't be recovered. [Microsoft 365 admin help, Remove a former employee, step 6](https://learn.microsoft.com/en-us/microsoft-365/admin/add-users/remove-former-employee-step-6), read 2026-12-30.
- Microsoft can also keep a mailbox for lawyers. That needs a larger licence, and a hold put on the mailbox before it is deleted. [Microsoft 365 admin help, Remove a former employee, step 6](https://learn.microsoft.com/en-us/microsoft-365/admin/add-users/remove-former-employee-step-6), read 2026-12-30.
- Druva runs the platform. When someone is disabled in the company's directory, the service marks the person as preserved and keeps the data under the customer's own rules. A preserved person "may continue to consume a Druva license". [Druva help for Dell customers, Auto-preserve behaviour](https://dell-help.druva.com/en/articles/11549916-auto-preserve-behavior-change-when-changing-provisioning-from-google-workspace-to-azure-ad), read 2026-12-30.
- By default a copy is made once a day. Preserved people can be deleted by themselves after a set time, from 30 to 7,305 days. [Druva help for Dell customers, Configure a profile for Microsoft 365](https://dell-help.druva.com/en/articles/8831806-configure-a-profile-to-protect-microsoft-365-app-data), read 2026-12-30.
- Druva's own offer: preserved people cost nothing up to 10% of the active licences. Whether Dell's contracts say the same was not found. [Druva tip sheet, the cost of Microsoft 365 users who have left](https://www.druva.com/content/dam/druvaincprogram/collateral/tip-sheet/tipsheet-microsoft-365-offboarded-user-cost.pdf), read 2026-12-30.

**Worked out from those**

- 900 people stay and 100 leave, 1,000 in all. 10% of 900 active licences is 90 people, so 10 of the 100 leavers would count as paid for. When 10 come back, 90 are left and 91 are free.

**Chosen for this example**

- The company of 1,000, the 100 who leave together, the 10 who come back, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had the end of the contract from memory. Dell's service description settles it: 30 days to fetch the copies for free, 30 more for a price, then they are deleted. The last step now waits those 30 days.
- The spec asked how often a mailbox is copied. The help pages for Dell customers say once a day by default, so the prose says that a day's mail can be missing.
- Microsoft has a way of its own to keep a mailbox, a hold with a larger licence. The spec doesn't mention it; it is in the options, because an honest buyer should compare.
- Druva's offer of free leavers up to 10% was not found in any contract of Dell's. The twin calls it Druva's offer.
- Dell's data sheet and product page, Dell's service description and Druva's pages were served as stored copies, some without a date.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story is the specs and adds to a thousand
- a mailbox is held for at most 30 days
- nothing is gone while the rule and the contract hold
- the end of the contract leaves thirty days
- withdrawing a licence never changes a copy
- without the service all hundred are gone on day 31
- ten of the leavers are beyond the free share

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
