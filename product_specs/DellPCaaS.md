# APEX PC as a Service: takes the laptop back while somebody else still wants it

- **Twin:** [`DellPCaaS/`](../DellPCaaS/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellCircularDesign` follows the material of a laptop until it becomes a new one. The spec for `DellChromebook11` counts the months in which it still gets updates. This one counts who sits in front of it, month by month.

## The idea

A company that buys laptops keeps them as long as it can. After four and a half years they are slow and worth nothing, and they go into a cupboard, because throwing them away properly is work. A company that rents them gives them back after three. That sounds like waste and is the opposite. A laptop of three years still finds a user, and Dell says that 96 of 100 that come back are made ready and used again. So the same machine works longer in all, for two owners, and neither has it when it is old. The rent never stops by itself, though. A laptop that nobody sends back costs as much in the drawer as on the desk.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A price for each month, for one to five years, with the machine, setting up, help and taking back | read from Dell, summarised ([brochure](https://www.delltechnologies.com/asset/no-no/solutions/business-solutions/briefs-summaries/PC_as_a_Service_Brochure.pdf)) |
| At the end you renew or return it to Dell Financial Services | read in the same brochure |
| 96% of the systems that came back were made ready and used again, February 2024 to January 2025 | read in the same brochure. A claim by Dell |
| New machines 18 months sooner than before, in a model company with 4,000 devices for 36 months | read in a study paid for by Dell and Verizon, summarised ([Forrester](https://tei.forrester.com/go/dell/ApexPCaaS), May 2025) |
| About 2.42 million dollars a year for the devices in that company | read in the same study |
| How many you may return early, and on what terms | not found |
| A laptop can work for six years in all, and 100 laptops | illustrative |

**Added up:** 100 x 72 months = 7,200. Bought: 36 + 18 = 54 months on the desk. Rented: 36, and then 0.96 x 36 for the next owner. The rent is 2,420,000 / 4,000 / 12, about 50 dollars a month for each device.

## The picture

There is no machine of its own here, since any of Dell's laptops for companies can be the one. Dell's page has a drawing of the money side: [Dell's page](https://www.dell.com/en-us/lp/pcaas), [the drawing](https://i.dell.com/is/image/DellContent/content/dam/ss2/page-specific/franchise-page/apex-pcaas/prod-3041850-dds2-chart-insights-544x362.png).

The address comes from Dell's page; the drawing was not looked at. Show it live from Dell (skill, step 8). Do not copy it.

## The map

**A strip of 72 months for one laptop, with three colours: with you, with the next one, in the cupboard.** Above it a desk, a workshop and a second desk, and the laptop moves from one to the next. Below it a meter with the rent, which **runs for as long as the laptop has not arrived in the workshop**. A second strip shows the laptop that was bought. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `second-desk`. **Ledger:** the 7,200 months that 100 laptops can work: with you, with the next owner, unused. The total is 7,200 on every step.

| Step | What happens | With you / next / unused |
|---|---|---|
| 1 | Bought and kept for 54 months. Then they lie in the cupboard | 5,400 / 0 / 1,800 |
| 2 | Rented for 36 months, given back, and 96 of 100 find a second desk | 3,600 / 3,456 / 144 |
| 3 | The company that bought lets 20 people go after two years. Their laptops stay behind | 4,800 / 0 / 2,400 |
| 4 | The company that rents does the same, and its contract allows the 20 to go back | 3,360 / 3,686 / 154 |
| 5 | Back in step 2, but ten laptops are forgotten in drawers for a year after the end | 3,600 / 3,341 / 259 |

Step 2 makes the claim. Step 5 is the cost. It also costs about 6,000 dollars of rent for machines that nobody touches.

## Components, builds and tour

- **Categories:** machine, accessories, setting up, help and repair, accidents, wiping, taking back, making ready again, number of devices up and down, end of the contract, the money.
- **Builds:** A firm that doubles every year and has nobody to look after laptops. A workshop whose computers stand on a bench for eight years, for which buying is cheaper.
- **Signature step:** `back-while-it-is-wanted`
- **Question:** Two companies need 100 laptops. In which case do the machines work longer in all? A: when they are bought and kept. B: when they are given back after three years. C: it makes no difference. Answer: B, if the second owner is found.

## Tests that only this twin has

- Months add to 7,200 on every step.
- The share that is used again is 96% and comes from one place in the code, with its source.
- Rent runs until a laptop has arrived, and not until the contract ends.
- With a share of zero, renting leaves more months unused than buying.

## Open questions

- Dell's page read today and older ones name the product differently. Check the name before the build.
- What an early return costs. Step 4 rests on a contract that allows it.
- How long the second owner really keeps the machine. The six years decide everything here, and they are invented.
