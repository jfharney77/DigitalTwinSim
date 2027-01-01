# Logistics Online Inventory Solution: puts the spare part on your own shelf, so you do the waiting after the repair and not before

- **Twin:** [`DellLogisticsOnlineInventory/`](../DellLogisticsOnlineInventory/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellProSupportInfrastructure` asks when the four hours of a repair contract begin. The one for `DellTechDirect` shortens the call. Here there is no call and no van. The part is already in the building, or it isn't.

## The idea

When a power supply dies, the repair takes ten minutes and the part takes hours. A firm with many servers can turn that round. It keeps a cupboard with the parts that fail most, and when one fails somebody goes to it, scans the new part out and puts it in. Only then does the old one go back, and Dell sends another for the shelf. Somebody still waits for a van, but it is the shelf that waits and not the server. This works as long as the list and the cupboard say the same. The new part is only sent because somebody held a scanner to the old one. If they were in a hurry and didn't, the shelf has a gap that nobody knows of. And in three years the cupboard is full of parts for servers that have gone.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Parts lie at the customer's, in a cupboard, on a shelf or on a trolley, and a program on the web shows what is there | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-ca/services/support/technical-support/logistics-online-inventory-solution-ds.pdf), May 2020) |
| Dell recommends what to keep and helps to set it up | read from the same sheet |
| The order of things: scan the part out, put it in, send the broken one back. Dell then sends another by itself, and that is scanned in | read from the same sheet |
| It is listed among Dell's special services today | read from Dell, summarised ([page on services](https://www.dell.com/en-us/lp/specialty-support-services-for-infrastructure), November 2026) |
| Who owns the parts, what it costs and how large a customer has to be | not in the sheet |
| 20 faults in a year. An hour with the part on the shelf, five without | illustrative |

**Added up:** without a shelf 20 faults x 5 hours are 100 hours. If the shelf has the part for 15 of them, it is 15 x 1 + 5 x 5 = 40. If 4 of the 15 meet a gap that nobody knew of, it is 11 x 1 + 9 x 5 = 56.

## The picture

This is a service with a web page behind a sign-in. The data sheet has pictures, and none came with an address. Use a drawing of the cupboard and the scanner, and say that it is drawn. Do not copy anything.

## The map

A server room, and in the corridor in front of it a steel cupboard with twenty compartments. **Beside the cupboard hangs a screen with the same twenty compartments. Between the two hangs a scanner on a cord, and it is the only link between them.** In one compartment there is nothing, and the screen shows it full. On the left a server with an open flap and a small light that blinks. On the right a van that brings something every few days, **and it drives to the cupboard and not to the server.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `shelf`. **Ledger:** the 20 faults of a year: part on the shelf, never meant to be there, should have been there and wasn't. The total is 20 on every step.

| Step | What happens | On the shelf / never kept / missing | Hours of waiting and fitting |
|---|---|---|---|
| 1 | No shelf. Every part comes by van | 0 / 20 / 0 | 100 |
| 2 | A cupboard with the ten kinds that fail most | 15 / 5 / 0 | 40 |
| 3 | A year in which four parts were taken without scanning | 11 / 5 / 4 | 56 |
| 4 | Most servers have been replaced, and nobody thought of the cupboard | 4 / 16 / 0 | 84 |
| 5 | The list is made anew with Dell, for the servers that are there | 16 / 4 / 0 | 36 |

Step 2 makes the claim: 60 hours less, and no part travels any faster. Steps 3 and 4 are the cost. A shelf grows old in two ways, through hurry and through new servers, and the server room looks the same in both.

## Components, builds and tour

- **Categories:** cupboard, compartments, scanner, list, part, broken part, van, recommendation, servers in use, person.
- **Builds:** A computing centre with 3,000 servers of four kinds. An office with eight servers, all different, where the cupboard would be larger than the need.
- **Signature step:** `the-van-drives-to-the-cupboard`
- **Question:** Somebody takes the last power supply off the shelf in the night and forgets the scanner. When does the new one come? A: the next day. B: when the old one is back at Dell. C: not until somebody notices. Answer: C.

## Tests that only this twin has

- The three figures add to 20 on every step.
- Hours follow from one hour and five, and from nothing else.
- The screen changes only when something is scanned.
- A part for a server that has gone never repairs anything.

## Open questions

- Does the broken part that comes back tell Dell as well that one is missing? Then step 3 would be milder. The sheet doesn't say.
- Who owns the parts on the shelf, and who pays when servers change?
- Does the customer do the work, or does a technician of Dell's use the cupboard? The sheet describes the customer.
