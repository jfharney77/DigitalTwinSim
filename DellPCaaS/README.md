# DellPCaaS

A twin of APEX PC as a Service. Its one idea: **Laptops that are rented for three years and go back while somebody else still wants them: the same machine works longer in all, and one forgotten in a drawer goes on costing rent.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPCaaS.md`](../product_specs/DellPCaaS.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPCaaS        # backend :8272, frontend :5445
```

Trace endpoint: `GET /api/second-desk` (7 steps, the last 5 of them the act, `second-desk`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `back-while-it-is-wanted` (`#tour/back-while-it-is-wanted`); the beat before it, `the-cupboard`, carries the question.

## The act

The months a hundred laptops can work, in months. The rows add to the last column on every step.

| Step | Label | With you | With the next owner | Unused, forgotten in a drawer | Unused, wanted by nobody | 100 laptops for six years |
|---|---|---|---|---|---|---|
| 2 | Bought, and kept to the end | 5,400 | 0 | 0 | 1,800 | 7,200 |
| 3 | Rented, and given back after three years | 3,600 | 3,456 | 0 | 144 | 7,200 |
| 4 | Bought, and twenty people leave | 4,800 | 0 | 0 | 2,400 | 7,200 |
| 5 | Rented, and twenty people leave | 3,360 | 3,686 | 0 | 154 | 7,200 |
| 6 | Ten are forgotten in drawers | 3,600 | 3,341 | 120 | 139 | 7,200 |

Under the map the reader sets "The contract runs for" (5 choices) and "Laptops used again" (3 choices) and "Forgotten for a year" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- One price for each month covers the PC, accessories, setting up, help and taking back. "At the end of the contract, the customer may renew the contract or return the equipment to DFS", Dell's finance arm. [Dell APEX PC as a Service](https://www.dell.com/en-us/lp/pcaas), read 2026-12-30.
- "96% of all systems returned to Dell Financial Services gained a second life by being refurbished and reused", February 2024 to January 2025. Systems here means PCs, workstations, servers and storage together. Contracts run for 1 to 5 years. [Dell APEX PC as a Service brochure](https://www.delltechnologies.com/asset/no-no/solutions/business-solutions/briefs-summaries/PC_as_a_Service_Brochure.pdf), read 2026-12-30.
- Giving back some machines early is called Flex-Down. It is possible after the middle of the contract, for a share that is fixed when it is signed, and not in every country. [Dell, service description for APEX PC as a Service (Indonesia)](https://i.dell.com/sites/csdocuments/Legal_Docs/en/id/dell-apex-pc-as-a-service-pcaas-sd-id.pdf), read 2026-12-30.
- In Dell's lease terms a contract whose machines are not sent back goes on "on a continuing month-to-month basis", at the same rent, until they are delivered. The return has to be announced 90 days ahead. [Dell Financial Services, lease terms](https://i.dell.com/images/us/segments/bsd/ena/lease%20terms.pdf), read 2026-12-30.

**Read elsewhere**

- A study paid for by Dell and Verizon models a company that rents 4,000 devices with 8,000 accessories for 36 months at about 2.42 million dollars a year. Its rented devices are 18 months newer on average than owned ones. [Forrester, The Total Economic Impact of Dell APEX PC as a Service, May 2025](https://tei.forrester.com/go/dell/ApexPCaaS), read 2026-12-30.

**Worked out from those**

- 100 laptops x 72 months is 7,200. Bought and kept for 54 months they work 5,400. Rented they work 36 months each here and then 96% of the other 36 at a second desk: 3,600 + 3,456. 2,420,000 / 4,000 / 12 is about 50 dollars a month for each laptop with two accessories.

**Chosen for this example**

- 100 laptops, six years in which a laptop can work, 54 months for a bought one, the 20 people who leave, and the ten forgotten laptops.
- That a second owner keeps the laptop until it is six years old. Nobody publishes how long they do, and the result hangs on it.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec did not find on what terms machines can go back early. Dell's service description says: after the middle of the contract, for a share agreed at signing, and not in every country. Month 24 of 36 is allowed, and the step says that the 20 had to be agreed beforehand.
- That the rent goes on until the machine has arrived is no longer a guess. It stands in Dell's lease terms, read for the United States and not in a contract for this very service.
- Dell's 96% covers all returned systems, servers and storage among them, and not only laptops. The facts say so.
- The study says that rented devices are 18 months newer on average, and not that new ones come 18 months sooner. The 50 dollars include two accessories for each laptop.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the rows are the story
- every calendar has seventy two squares
- the share used again is dells and has its page
- rent runs until the laptop has arrived
- without a second owner renting wastes more than buying
- the early return comes after half of the contract

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
