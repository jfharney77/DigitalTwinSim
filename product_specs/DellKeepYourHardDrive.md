# Keep Your Hard Drive: leaves the broken drive with you, because it can't be wiped any more and mustn't be smashed

- **Twin:** [`DellKeepYourHardDrive/`](../DellKeepYourHardDrive/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellCircularDesign` follows the material of a product until it is used again. The spec for `DellSecureEnterpriseKeyManager` makes a stolen drive unreadable. This one is about a drive that leaves the building in an honest parcel, with everything still on it.

## The idea

A drive fails, Dell sends a new one, and the old one goes back. That is how a guarantee works. But what is on the old one? A healthy drive could be wiped first. This one has failed, and often it no longer listens. The surface with the customers' names on it may be in good order, and only the motor is dead. A hammer would settle it, but the drive has to go back undamaged, or Dell may send a bill. So the drive that can't be cleaned is also the drive that has to be handed over. For a fee that is paid beforehand, Dell gives up its claim to the old part. The drive stays, and with it the job of guarding it and destroying it one day.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Failed drives stay with the customer, and the replacement costs nothing extra. It holds for several failures over the life of the product | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/resources/en-us/asset/data-sheets/services/kyhd-kyc-for-enterprise-datasheet.pdf), June 2024) |
| A larger version, Keep Your Component, also covers memory, main boards, boot cards and power supplies | read from the same sheet |
| It has to be bought with the system or before anything has failed | read from the same sheet, and [Dell's Irish page](https://www.dell.com/en-ie/lp/hmc-keep-your-hard-drive-enterprise) says the same of drives |
| ProSupport Plus includes keeping the drive | read from the Irish page, summarised |
| Without it, customers should remove or encrypt their data before they send a drive back, and shouldn't disable or destroy it. Damaged or missing parts can be charged | read from Dell, summarised ([statement on wiping](https://www.delltechnologies.com/asset/de-de/solutions/business-solutions/legal-pricing/customer-facing-media-sanitization-statement.pdf), November 2024) |
| Dell wipes drives that it uses again, by known standards, and crushes or shreds the others. Under the guarantee it has no duty to wipe and takes no liability for what is on them | read from the same statement |
| 40 failures in five years, and how many of the drives still listen | illustrative |

**Added up:** 14 of the 40 broken drives still take an order and can be wiped. 26 don't. 14 + 26 = 40. With encryption and the key somewhere else, all 40 are unreadable, whether they listen or not.

## The picture

This is a service, and Dell's pages were read as text. No picture address was seen. Use a drawing of a parcel and a drawer, and say that it is drawn. Do not copy anything.

## The map

A server with a row of drives at the left, and one of them dark. In front of it a table with three roads. **The first leads to a machine that wipes, and it has a small door: only drives that still answer fit through. The second leads to a parcel for Dell. The third leads to a steel cupboard in the same room.** Over the hammer on the wall hangs a sign that says no. **On each drive lies a sheet of names, and it stays on the drive wherever the drive goes.** Beside the cupboard sits somebody with a list. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `replace`. **Ledger:** the 40 broken drives of five years: sent back unreadable, kept, sent back or lost with readable data. The total is 40 on every step.

| Step | What happens | Unreadable / kept / readable and gone |
|---|---|---|
| 1 | No service. What still answers is wiped, and everything goes back | 14 / 0 / 26 |
| 2 | With the service, bought with the servers | 0 / 40 / 0 |
| 3 | No service, but every drive encrypts itself and the keys are elsewhere | 40 / 0 / 0 |
| 4 | Half of the drives encrypt. For the rest the service was bought, except on one server that had already lost a drive | 20 / 17 / 3 |
| 5 | As in step 2. A year later somebody counts the cupboard, and two are missing | 0 / 38 / 2 |

Step 2 makes the claim. Step 3 is the honest rival, since a drive without its key can travel. Step 5 is the cost: Dell no longer has the drives, so nobody destroys them unless you do.

## Components, builds and tour

- **Categories:** broken drive, wiping, parcel, cupboard, list, encryption, keys, day of buying, destroying, larger version for memory and boards.
- **Builds:** A clinic with old servers that don't encrypt. A cloud firm where everything is encrypted, which may not need the service at all.
- **Signature step:** `cannot-wipe-must-not-smash`
- **Question:** A drive with customers' names has died, and you have no such service. What may you do before it goes back? A: smash it. B: wipe it, if it still answers. C: keep it. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- A drive that no longer answers is never counted as wiped.
- The service can't be added to a server after its first dead drive.
- A kept drive never changes to destroyed unless somebody has done it.

## Open questions

- What does it cost? No price was read.
- How many failed drives can still be wiped? No figure was found, and the 14 are invented.
- Within how many days must a drive be back, and what is the charge? The contract that says so was not readable here.
