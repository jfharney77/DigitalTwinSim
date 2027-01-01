# DellKeepYourHardDrive

A twin of Keep Your Hard Drive. Its one idea: **A paid right to keep a broken drive: it can no longer be wiped, it mustn't be smashed if it has to go back, and once it stays with you, looking after it is yours too.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellKeepYourHardDrive.md`](../product_specs/DellKeepYourHardDrive.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellKeepYourHardDrive        # backend :8303, frontend :5476
```

Trace endpoint: `GET /api/replace` (7 steps, the last 5 of them the act, `replace`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `cannot-wipe-must-not-smash` (`#tour/cannot-wipe-must-not-smash`); the beat before it, `who-still-listens`, carries the question.

## The act

Where the broken drives are, in drives. The rows add to the last column on every step.

| Step | Label | Sent back, and nobody can read them | Kept in the building | Gone, and still readable | Drives that failed in five years |
|---|---|---|---|---|---|
| 2 | No service: wipe what you can, send the rest | 14 | 0 | 26 | 40 |
| 3 | With the service, bought with the servers | 0 | 40 | 0 | 40 |
| 4 | No service, but every drive encrypts itself | 40 | 0 | 0 | 40 |
| 5 | Half and half, and one server too late | 20 | 17 | 3 | 40 |
| 6 | A year later, somebody counts the cupboard | 0 | 38 | 2 | 40 |

Under the map the reader sets "Drives that encrypt" (3 choices) and "Service bought for the others" (3 choices) and "Broken drives that still answer" (4 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- With the service a failed drive stays with the customer, the replacement costs nothing extra, and this holds for "multiple failures throughout the life of your product". [Dell data sheet, Keep Your Hard Drive and Keep Your Component for Enterprise](https://www.delltechnologies.com/resources/en-us/asset/data-sheets/services/kyhd-kyc-for-enterprise-datasheet.pdf), read 2026-12-30.
- It is sold "at time of system purchase or before a failure occurs". A larger version, Keep Your Component, also covers memory, main boards, boot cards and power supplies. Both are for Dell products only and need at least Basic Support. [Dell data sheet, Keep Your Hard Drive and Keep Your Component for Enterprise](https://www.delltechnologies.com/resources/en-us/asset/data-sheets/services/kyhd-kyc-for-enterprise-datasheet.pdf), read 2026-12-30.
- ProSupport Plus, Dell's fullest support contract, "includes hard drive retention after replacement". [Dell Ireland, Keep Your Hard Drive for Enterprise](https://www.dell.com/en-ie/lp/hmc-keep-your-hard-drive-enterprise), read 2026-12-30.
- Without the service, customers should see that data is "removed, encrypted or properly sanitized" before a drive goes back, and "should not attempt to disable or physically destroy" it. Drives that are damaged or not returned are charged. [Dell's statement on wiping returned drives](https://www.delltechnologies.com/asset/de-de/solutions/business-solutions/legal-pricing/customer-facing-media-sanitization-statement.pdf), read 2026-12-30.
- Dell wipes the drives it uses again, by known standards, and crushes or shreds the others. It has no contractual duty to wipe a returned drive and takes no liability for data left on it. [Dell's statement on wiping returned drives](https://www.delltechnologies.com/asset/de-de/solutions/business-solutions/legal-pricing/customer-facing-media-sanitization-statement.pdf), read 2026-12-30.
- With the service, "disposal or destruction of the failed/retained hard drive" is the customer's job. [Dell service description, Keep Your Hard Drive](https://i.dell.com/sites/content/shared-content/services/en/Documents/hard-drive-service-contract.pdf), read 2026-12-30.

**Worked out from those**

- 14 of the 40 broken drives still take an order and can be wiped, and 26 don't.

**Chosen for this example**

- The 40 failures in five years, the 14 drives that still answer, the server that had already lost a drive, and the two drives missing from the cupboard. No page that was read says how many broken drives can still be wiped.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature step is the first one of the act, without the service, because that is where a drive can neither be wiped nor smashed. The spec said the second step makes the claim.
- A block for destroying the kept drives was added. Dell's service description says in so many words that this is the customer's job.
- No price was found, and no number of days within which a drive has to be back. The twin names neither.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for all forty
- a silent drive is never counted as wiped
- the service cannot be added after the first failure
- a kept drive is not a destroyed one
- the colours of the drives are the ledger
- only full encryption or full cover empties the last row whatever the drives do

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
