# PowerProtect Backup Services: keeps a mailbox alive after the company has stopped paying for it

- **Twin:** [`DellPowerProtectBackupServices/`](../DellPowerProtectBackupServices/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` protects a data centre's own machines, with a copy behind a gap. The spec for `DellCloudSnapshotManager` protects machines in a cloud by their labels. Here the data belongs to people, and what ends its life is a cancelled licence and not a fault.

## The idea

A company's mail lies with Microsoft, and Microsoft looks after it very well. No disk failure will ever lose a letter. So why a backup? Because somebody leaves. On the last day IT withdraws the licence, since a licence for nobody costs money, and from then on a clock runs. After 30 days the mail is deleted for good, exactly as the rules say. Half a year later a customer disputes what was agreed. This service has made its own copy in another company's cloud, and the copy doesn't care who still has a licence. It turns one subscription into another, though. When the company stops paying for the copies, they go the same way.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "When you remove a license, that user's data is held for 30 days." After that the content, "except for documents stored in SharePoint", is "permanently deleted" | read from Microsoft, summarised ([help page](https://learn.microsoft.com/en-us/microsoft-365/admin/add-users/remove-former-employee-step-6)) |
| The service copies Microsoft 365 data from Microsoft's cloud to its own platform on Amazon's, with nothing installed at the customer | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-hk/products/data-protection/technical-support/dell-powerprotect-backup-services-for-microsoft-365-data-sheet.pdf)) |
| Data of people who have left can be kept, without paying Microsoft for them | read from the same sheet |
| It also covers Google Workspace, Salesforce, laptops and servers. Older pages call it APEX Backup Services | read from Dell, summarised ([product page](https://www.dell.com/en-uk/dt/apex/cyber-data-protection/backup-services.htm)) |
| Druva runs the platform. When somebody is disabled in the company's directory, it marks the person as "preserved" and keeps the data for as long as the customer's rules say | read from Druva's help for Dell customers, summarised ([article](https://dell-help.druva.com/en/articles/11549916-auto-preserve-behavior-change-when-changing-provisioning-from-google-workspace-to-azure-ad)) |
| Such people "may continue to consume a Druva license" | read from the same article |
| Druva offers them free of charge up to 10% of the active licences | read in Druva's own advertising, summarised ([tip sheet](https://www.druva.com/content/dam/druvaincprogram/collateral/tip-sheet/tipsheet-microsoft-365-offboarded-user-cost.pdf)). Whether it holds for Dell's contracts is to be checked |
| What happens to the copies when the contract ends | from memory: they are deleted after a grace period. To check with Dell before building |
| 1,000 people, of whom 100 leave | illustrative |

**Added up:** 900 stay and 100 leave, 1,000 in all. If 10% of the active licences are free, that is 90 people, so 10 of the 100 would cost something. Without the service all 100 mailboxes are gone on day 31, or a hundred licences are paid for nobody.

## The picture

- **On a laptop:** [Dell's page](https://www.dell.com/en-uk/dt/apex/cyber-data-protection/backup-services.htm), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/page-specific/franchise-page/apex-backup-services/prod-3672406-notebook-dell-pro-pb16250nt-1920x1080.jpg).

The address comes from Dell's page; the picture was not looked at. It should show a Dell laptop with the service on its screen. Pair the list of people if it can be read. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Two clouds with a street between them. In the left one a thousand letterboxes, each with a name and a small coin slot. **Where the coin stops, a sand glass for 30 days appears on the box.** In the right one the same names on plain drawers without a slot. **A drawer stays shut and full when the box on the left has disappeared.** At the gate of the right cloud, one single large coin slot for all drawers together. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `leave`. **Ledger:** 1,000 mailboxes: in use, held by Microsoft for 30 days, kept only as a copy, gone. The total is 1,000 on every step.

| Step | What happens | In use / 30 days / only a copy / gone |
|---|---|---|
| 1 | Everybody works, and every mailbox has its copy | 1,000 / 0 / 0 / 0 |
| 2 | A branch closes. 100 licences are withdrawn, and the sand runs | 900 / 100 / 0 / 0 |
| 3 | Day 31. Microsoft deletes, as announced | 900 / 0 / 100 / 0 |
| 4 | Two years later. Ten people come back, and their mail is put into new mailboxes | 910 / 0 / 90 / 0 |
| 5 | The contract for the copies is not renewed | 910 / 0 / 0 / 90 |

Step 3 makes the claim. Without the service the hundred would stand in the last column on that day. Step 5 is the cost: the copies were rented too.

## Components, builds and tour

- **Categories:** mailboxes, files, chats, licences, sand glass, copies, keeping rule, search for lawyers, second cloud.
- **Builds:** An engineering office that must keep letters for ten years while its people change every three. A family firm of eight in which nobody ever leaves.
- **Signature step:** `day-thirty-one`
- **Question:** An employee left six weeks ago and the licence was withdrawn at once. Where is the mail? A: in the recycle bin. B: with Microsoft, locked. C: gone, unless somebody has a copy. Answer: C.

## Tests that only this twin has

- The four figures add to 1,000 on every step.
- A mailbox spends at most 30 days in the second column.
- Withdrawing a licence never changes a copy.
- Nothing reaches "gone" while the copy is within its keeping rule and the contract runs.

## Open questions

- How long are the copies there after the contract ends, and can they be taken out in one piece?
- What does Dell charge for people who have left? The 10% is Druva's figure.
- How often is a mailbox copied? The sheets read here give no interval, and what arrives after the last copy is lost.
