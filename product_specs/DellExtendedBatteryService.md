# Dell Extended Battery Service: replaces a worn battery once, and with that the cover is over, however long you paid for

- **Twin:** [`DellExtendedBatteryService/`](../DellExtendedBatteryService/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellLongLifeBattery` compares two batteries in the same laptop. The one for `DellAccidentalDamage` gives a voucher for each year, and here there is one for all the years together. `PhysicsClient` can say when the battery is worn.

## The idea

A battery is the one part of a laptop that is sure to wear out, and for just that reason the warranty stops after a year. Every maker knows when it will happen, and it is after that. So there is a cover to be bought for up to three more years, and it does what no warranty does: it pays for ordinary wear. The surprise is in how it ends. It doesn't end on the date in the contract. It ends on the day the new battery arrives. If that is in month 40, one hardly notices. If it is in month 18, two and a half years were paid for and gone, and only the first 90 days with the new battery are still looked after. That isn't unfair, since the new battery is worth as much in either month. But it is not three years of peace of mind. It is one battery, paid for early, with a last day on which it can be fetched. And the owner doesn't decide when. The laptop does, by its own measurement.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| One battery is replaced during the whole term. If the new one fails within 90 days, it is replaced once more | read from Dell, summarised ([terms, 1 September 2024](https://i.dell.com/sites/csdocuments/legal_docs/en/us/extended-battery-service-comm-en.pdf)) |
| Ordinary wear counts. A test, or a sign from the BIOS or from the data that the laptop sends, has to show it | read in the same terms |
| One to three years after a warranty of one year, or up to one year after a warranty of three. Never beyond the fourth year | read in the same terms |
| It can be bought until the first year of the warranty has passed | read in the same terms. [Another Dell page](https://www.dell.com/support/kbdoc/en-ie/000123808/dell-notebook-battery-warranty-support) says that the longest kind has to be bought together with the laptop |
| It ends when the new battery has come, or when the time is up | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-us/services/support/technical-support/extended-battery-service-commercial-customer-datasheet.pdf)) |
| The old battery goes back to Dell, in a package that is already paid | read in the terms |
| Most laptop batteries have a warranty of one year, also when the laptop's own is longer | read on the other Dell page |
| A battery that is found worn in month 18, or in month 40. The 90 days are counted as three months | illustrative |

**Added up:** 12 months of warranty and 36 of service are 48. If the battery is replaced in month 18, there are 18 and 3 covered months, and 27 that were paid for and don't count any more. In month 40 it is 43 and 5.

## The picture

No address of a picture was seen. Use a drawing of a strip of 48 squares and a single ticket. Do not copy anything.

## The map

A long strip of 48 squares runs across the page, one for each month. The first 12 have the colour of the warranty and the other 36 that of the service. **Above the strip hangs one ticket, and only one.** Below runs a small laptop with a battery that slowly empties for good, and beside it a gauge that belongs to the laptop and not to the owner. **When the gauge falls under a line, the ticket is torn off, a new battery comes, and after three more squares all the rest turn grey.** The visitor can move the moment. **The earlier it is, the more squares turn grey.** At square 12 a small shop closes its shutter: until here the service can be bought. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-ticket`. **Ledger:** 48 months: covered, paid for and over, not paid for. The total is 48 on every step.

| Step | What happens | Covered / paid for and over / not paid for | Age of the battery at the end |
|---|---|---|---|
| 1 | No service is bought | 12 / 0 / 36 | 48 months |
| 2 | The service is bought in the first year | 48 / 0 / 0 | 48 months |
| 3 | The battery is found worn in month 18 and replaced | 21 / 27 / 0 | 30 months |
| 4 | Instead, that happens in month 40 | 43 / 5 / 0 | 8 months |
| 5 | Instead, it never does | 48 / 0 / 0 | 48 months |

Step 3 makes the claim: with the new battery, 27 months of cover are over that nobody has given back. Step 5 is the cost. Whoever has a good battery has paid for four years and got nothing but the certainty.

## Components, builds and tour

- **Categories:** battery, warranty, service, one ticket, laptop's own measurement, 90 days, last day to buy, return package.
- **Builds:** An ordinary battery with one, two or three years of service. A long-life battery with its three years of warranty and one of service. No service, and a battery bought when it is needed.
- **Signature step:** `cover-ends-with-the-battery`
- **Question:** You bought cover until the end of the fourth year, and in month 18 Dell replaced the battery. In month 30 the new one is weak. Who pays? A: Dell, the cover runs until month 48. B: you, because the cover ended with the replacement. C: each pays half. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- There is never more than one replacement, apart from one within the first 90 days of it.
- The later the battery is found worn, the more months were covered.
- A service asked for after month 12 is never sold.

## Open questions

- What does it cost? No price was read. Without one the twin can't say whether waiting and buying a battery is cheaper, and that is what every visitor will ask.
- Under which measured value does the laptop say that its battery is worn? The terms speak of a sign and give no figure.
- Two of Dell's pages disagree on whether the longest kind can still be bought later. The terms are the contract itself, so the twin follows them.
