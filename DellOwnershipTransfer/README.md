# DellOwnershipTransfer

A twin of Dell Ownership Transfer. Its one idea: **A repair contract that stays with the laptop while its paper names the old owner: five minutes on the day of the sale, or two paid years that wait for a form.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOwnershipTransfer.md`](../product_specs/DellOwnershipTransfer.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOwnershipTransfer        # backend :8383, frontend :5556
```

Trace endpoint: `GET /api/name` (7 steps, the last 5 of them the act, `name`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-line-on-a-form` (`#tour/one-line-on-a-form`); the beat before it, `sold`, carries the question.

## The act

The 36 months of repairs, in months. The rows add to the last column on every step.

| Step | Label | Gone by | Open to the person who has the laptop | Paid for, and open to nobody | What was bought with the laptop |
|---|---|---|---|---|---|
| 2 | Bought new | 0 | 36 | 0 | 36 |
| 3 | Sold after a year | 12 | 0 | 24 | 36 |
| 4 | One form, and the name changes | 12.5 | 23.5 | 0 | 36 |
| 5 | The second owner moves abroad | 12.5 | 0 | 23.5 | 36 |
| 6 | A second form, for the new country | 13.2 | 22.8 | 0 | 36 |

Under the map the reader sets "Sold after" (5 choices) and "Form sent" (5 choices) and "What kind of sale" (3 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A Dell product bought from a third-party reseller, on a marketplace or at an auction needs a transfer of ownership before the new owner can use what is left of its warranty. [Dell, Ownership Transfer and Dell Product Registration Guides](https://www.dell.com/support/kbdoc/en-us/000125103), read 2026-12-30.
- The form asks for the service tag and for the previous owner's name and address, which Dell calls essential. Either the new or the previous owner can send it. Dell's own staff can't fill it in for them, and Dell may ask for proof of purchase. [Dell, Ownership Transfer and Dell Product Registration Guides](https://www.dell.com/support/kbdoc/en-us/000125103), read 2026-12-30.
- Dell says to allow 7 to 10 business days for a transfer within a country and 15 to another country. [Dell, Ownership Transfer and Dell Product Registration Guides](https://www.dell.com/support/kbdoc/en-us/000125103), read 2026-12-30.
- A service contract holds in the country of purchase. Dell moves it when the service exists in the new country. Return to Depot, Complete Care, Same Day and Parts Only contracts can't always be moved to another region. [Dell, Ownership Transfer and Dell Product Registration Guides](https://www.dell.com/support/kbdoc/en-us/000125103), read 2026-12-30.
- Companies can hand over up to 5,000 devices in one file. It asks for the previous owner's name and country, and needs no street address of theirs. [Dell, Bulk Ownership Transfer](https://www.dell.com/support/kbdoc/en-in/000212140/bulk-ownership-transfer?lang=en), read 2026-12-30.
- In Dell's forum a buyer of used laptops asked in 2019 whether repairs come without a transfer, and nobody from Dell said yes or no. One who had lost the previous owner's details was told that proof of having the machine may be asked for. In 2022 another user wrote that a week of messages had led to nothing. [Dell Community, Getting onsite service without ownership transfer](https://www.dell.com/community/Latitude/Getting-onsite-service-without-ownership-transfer/td-p/7300672), read 2026-12-30.
- The guide gives the steps and the times of a transfer and says nothing of money: neither a price nor that it is free. [Dell, Ownership Transfer and Dell Product Registration Guides](https://www.dell.com/support/kbdoc/en-us/000125103), read 2026-12-31.

**Worked out from those**

- 10 business days are two weeks, about 0.5 of a month. 15 are three weeks, about 0.7. After a sale at 12 months and a transfer of 0.5, 23.5 of the 36 months are left.

**Chosen for this example**

- Three years of repairs, a sale after one year, a later move abroad, the two people and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec inferred that repairs need a transfer. Dell's guide says it: the form must be completed to use the remaining warranty, so the twin states it as Dell's rule.
- The spec asked whether a friendly voice on the telephone is enough. A question in Dell's forum got no clear answer, so the twin calls the idle months unreachable by Dell's rule and says that some buyers may still be helped.
- The price is shown as not named by Dell, since no page read says that the transfer is free.
- Accident cover moving with a laptop inside one country is left open: Dell's guide speaks of it only for moves to another region.
- The strip of 36 squares counts a month that has begun as gone, because a square can't be halved. The ledger has the exact figures.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story has the numbers of the spec
- the figures add to 36 on every step
- a transfer never adds a month
- time runs whether the months can be used or not
- with an unknown first owner the months stay idle to the end
- the two transfers take half a month and three weeks
- the strip has one square for every month
- the panel has a case where the form comes too late

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
