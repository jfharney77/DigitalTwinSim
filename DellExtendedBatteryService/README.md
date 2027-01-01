# DellExtendedBatteryService

A twin of Dell Extended Battery Service. Its one idea: **A cover that pays for a worn-out laptop battery once and ends on the day the new one arrives: a battery that fails early uses up years that were already paid for.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellExtendedBatteryService.md`](../product_specs/DellExtendedBatteryService.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellExtendedBatteryService        # backend :8388, frontend :5561
```

Trace endpoint: `GET /api/one-ticket` (7 steps, the last 5 of them the act, `one-ticket`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `cover-ends-with-the-battery` (`#tour/cover-ends-with-the-battery`); the beat before it, `one-ticket`, carries the question.

## The act

Whose risk the battery is, month by month, in months. The rows add to the last column on every step.

| Step | Label | Covered | Paid for and over | Never paid for | Four years with the laptop |
|---|---|---|---|---|---|
| 2 | Nobody buys the service | 12 | 0 | 36 | 48 |
| 3 | Three years are bought | 48 | 0 | 0 | 48 |
| 4 | Worn in month 18, and replaced | 21 | 27 | 0 | 48 |
| 5 | The same, but in month 40 | 43 | 5 | 0 | 48 |
| 6 | It is never found worn | 48 | 0 | 0 | 48 |

Under the map the reader sets "Service bought" (4 choices) and "Found worn in" (9 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "This Service is limited to one battery replacement during the extended term only." It ends when that battery has been received or when the time is up, "whichever event occurs earlier". [Dell, Extended Battery Service, service description of 1 September 2024](https://i.dell.com/sites/csdocuments/legal_docs/en/us/extended-battery-service-comm-en.pdf), read 2026-12-30.
- If the new battery fails within 90 days after it is received, Dell replaces it once more. [Dell, Extended Battery Service, service description of 1 September 2024](https://i.dell.com/sites/csdocuments/legal_docs/en/us/extended-battery-service-comm-en.pdf), read 2026-12-30.
- Ordinary wear counts: "battery failure due to normal wear and tear as diagnosed and determined by Dell". A test, or a sign from the BIOS or from the data the laptop sends, has to show it. The terms give no figure for how worn a battery must be. [Dell, Extended Battery Service, service description of 1 September 2024](https://i.dell.com/sites/csdocuments/legal_docs/en/us/extended-battery-service-comm-en.pdf), read 2026-12-30.
- One, two or three more years after a battery warranty of one year, or one more year after a warranty of three. Never beyond the fourth year. [Dell, Extended Battery Service, service description of 1 September 2024](https://i.dell.com/sites/csdocuments/legal_docs/en/us/extended-battery-service-comm-en.pdf), read 2026-12-30.
- It can be bought with the laptop or "within the first year of use (from ship date)". [Dell, Extended Battery Service, data sheet](https://www.delltechnologies.com/asset/en-us/services/support/technical-support/extended-battery-service-commercial-customer-datasheet.pdf), read 2026-12-30.
- Most laptop batteries have a warranty of one year, even where the laptop's own is longer. The same page says in one place that the service can be bought within the first year, and in another that its three-year kind can't be bought after the laptop. The twin follows the terms, which are the contract. [Dell support, Laptop battery warranty](https://www.dell.com/support/kbdoc/en-ie/000123808/dell-notebook-battery-warranty-support), read 2026-12-30.
- Dell advises thinking about a new battery when the laptop calls its health "Fair" or "Poor", or when it runs for less than half as long as it once did. That is general advice and not a term of the service. [Dell support, How to check battery health status](https://www.dell.com/support/kbdoc/en-us/000124397), read 2026-12-30.

**Read elsewhere**

- A dealer lists three years of the service, years 2 to 4, at $179.00 and sold it for $141.99. [CDW, Dell Extended Battery Service, years 2 to 4](https://www.cdw.com/product/dell-extended-battery-service-battery-replacement-3-years-years-2nd/8239695), read 2026-12-30.
- The same dealer lists a 51 Wh Dell battery alone at $112.49 and sold it for $86.99. It is one battery for one family of laptops; others cost more or less. [CDW, Dell primary battery, 51 Wh](https://www.cdw.com/product/dell-primary-battery-notebook-battery-li-ion-51-wh/4846398), read 2026-12-30.

**Worked out from those**

- 12 months of warranty and 36 of service are 48. Replaced in month 18, the cover ends three months later, in month 21, and 27 paid months are left over. Replaced in month 40, it ends in month 43 and 5 are left over.

**Chosen for this example**

- The months 18 and 40, in which the battery is found worn. How empty the battery is drawn is also made up, and no wear figure is behind it. 90 days are drawn as three months.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec found no price. A dealer's page has one for the service and one for a battery alone, so both are in the facts, on the last step and in the second buyer's sums.
- Still open: under which measured value the laptop calls its battery worn. The terms name a sign and give no figure, so the map shows a verdict and no percentage.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- four years are the total on every step
- the squares on the map say what the ledger says
- the later the battery is worn the more months were covered
- nothing is replaced outside the paid time
- the service is never sold after the first year
- never more than one ticket

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
