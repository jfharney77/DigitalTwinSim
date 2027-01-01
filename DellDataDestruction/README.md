# DellDataDestruction

A twin of Dell Data Destruction service. Its one idea: **A service that shreds a room full of old drives and lists each one: the list proves what was destroyed, and only a list the company wrote itself beforehand can show the drive nobody brought.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataDestruction.md`](../product_specs/DellDataDestruction.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataDestruction        # backend :8337, frontend :5510
```

Trace endpoint: `GET /api/shred` (7 steps, the last 5 of them the act, `shred`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-three-nobody-brought` (`#tour/the-three-nobody-brought`); the beat before it, `empty-table`, carries the question.

## The act

The drives on the company's own list, in drives. The rows add to the last column on every step.

| Step | Label | Shredded, with a number | Shredded, number unreadable | Not shredded | All that the company owned |
|---|---|---|---|---|---|
| 2 | The company writes its own list | 0 | 0 | 400 | 400 |
| 3 | First day at the shredder | 197 | 3 | 200 | 400 |
| 4 | The table is empty | 390 | 7 | 3 | 400 |
| 5 | The two lists side by side | 390 | 7 | 3 | 400 |
| 6 | Two turn up in a drawer | 392 | 7 | 1 | 400 |

Under the map the reader sets "A list of its own" (2 choices) and "Drives nobody brought" (5 choices) and "Numbers that can't be read" (3 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Drives are shredded at the customer's place, and equipment of other makers is taken as well. A certificate is given at the end. [Dell, Data Sanitization and Data Destruction Services](https://www.dell.com/en-us/lp/dt/data-sanitzation-and-data-destruction), read 2026-12-30.
- The devices don't have to work any more. For wiping they do. [Dell, Data Sanitization and Data Destruction data sheet, September 2023](https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/data-sanitization-datasheet.pdf), read 2026-12-30.
- Shredding at the customer's place is sold for at least 200 pieces. Below that there are additional fees. Taking drives out of machines costs extra. [Dell Asset Recovery Services, service description v5.0, April 2026](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/asset-recovery-services-sd-en.pdf), read 2026-12-30.
- Somebody from the customer has to be there on every day of shredding. The customer gathers all devices in one marked place beforehand. [Dell Asset Recovery Services, service description v5.0, April 2026](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/asset-recovery-services-sd-en.pdf), read 2026-12-30.
- Dell notes for each device the "Serial Number or unique identifier where visible", and somebody from the customer checks and signs the count. [Dell EMC Data Destruction for Enterprise, service brief, November 2020](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-emc-data-destruction-for-enterprise-sb-en.pdf), read 2026-12-30.
- The report comes by e-mail within 35 business days. [Dell EMC Data Destruction for Enterprise, service brief, November 2020](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-emc-data-destruction-for-enterprise-sb-en.pdf), read 2026-12-30.
- Dell is not liable if the customer had the wrong equipment destroyed. [Dell EMC Data Destruction for Enterprise, service brief, November 2020](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-emc-data-destruction-for-enterprise-sb-en.pdf), read 2026-12-30.

**Worked out from those**

- The company's list has 400 drives. 397 are brought, and 390 of them have a number that can be read. So 10 lines of the list get no tick: 7 were shredded without a number and 3 never came.

**Chosen for this example**

- 400 drives, 7 without a readable number, 3 not brought, 200 a day, and where the three were.
- The two customers on the use-case page. What a visit costs is not published.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's terms are from a brief of November 2020. A service description of April 2026 was found and read. It keeps the smallest quantity of 200 and the person on site. It doesn't mention serial numbers or the 35 days, so those two are still marked with the older brief.
- The spec says that a visit for two pieces is charged like one for 200. The newer paper says "additional fees" below 200, and the twin says that.
- On the company's list the ten lines without a tick are all orange. From the two papers alone one can work out that three are missing, and not which three of the ten.
- It isn't known how Dell lists a drive without a readable number. The twin counts it as a piece without a number.
- Whether iDRAC or OpenManage can write the company's own list was not looked into. The option page says only that a management program may help.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the 400 comes from the companys list on every step
- the story in numbers
- dells figure is what went through the shredder
- nothing changes between the last day and the comparison but what is known
- ten lines stay open and three of them are missing
- without a list the company only ever reads dells figure

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
