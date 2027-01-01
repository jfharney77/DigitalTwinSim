# DellAccidentalDamage

A twin of Accidental Damage Service. Its one idea: **Cover for coffee and stairs that forgives one mishap a year: five years are five vouchers, and an unused one doesn't help in a clumsy year.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAccidentalDamage.md`](../product_specs/DellAccidentalDamage.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAccidentalDamage        # backend :8321, frontend :5494
```

Trace endpoint: `GET /api/mishap` (8 steps, the last 6 of them the act, `mishap`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `four-left-and-none-for-today` (`#tour/four-left-and-none-for-today`); the beat before it, `coffee-in-march`, carries the question.

## The act

The vouchers of one laptop, in vouchers. The rows add to the last column on every step.

| Step | Label | Good now or later | Used for a repair | Lapsed unused | Vouchers bought, one a year |
|---|---|---|---|---|---|
| 2 | The cover is bought for five years | 5 | 0 | 0 | 5 |
| 3 | Coffee on the keyboard | 4 | 1 | 0 | 5 |
| 4 | Down the stairs in the same year | 4 | 1 | 0 | 5 |
| 5 | Two careful years | 2 | 1 | 2 | 5 |
| 6 | The car door | 1 | 2 | 2 | 5 |
| 7 | Five years are over | 0 | 2 | 3 | 5 |

Under the map the reader sets "Years bought" (3 choices) and "Mishaps, from the first year on" (7 choices) and "How close together" (3 choices). The page looks up one of 63 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Pays for damage from handling, "including drops and spills", and from a surge in the mains. [Dell Accidental Damage Service, contract for business customers](https://i.dell.com/sites/csdocuments/Legal_Docs/en/ed/clp-accidental-damage-service-commercial-EN.pdf), read 2026-12-30.
- "One Qualified Incident per Supported Product per 12 month period", counted from the start. A mishap belongs to the period in which it is reported. [Dell Accidental Damage Service, contract for business customers](https://i.dell.com/sites/csdocuments/Legal_Docs/en/ed/clp-accidental-damage-service-commercial-EN.pdf), read 2026-12-30.
- An unused case "does not accumulate or carry over to any subsequent 12 month period". After the first case in a period, a repair costs extra. [Dell Accidental Damage Service, contract for business customers](https://i.dell.com/sites/csdocuments/Legal_Docs/en/ed/clp-accidental-damage-service-commercial-EN.pdf), read 2026-12-30.
- Never covered: loss, theft, intent, looks only, fire from outside and flood. [Dell Accidental Damage Service, contract for business customers](https://i.dell.com/sites/csdocuments/Legal_Docs/en/ed/clp-accidental-damage-service-commercial-EN.pdf), read 2026-12-30.
- Can't run longer than the laptop's own warranty. If Dell replaces a laptop, it gives one that is at least as good. [Dell Accidental Damage Service, contract for business customers](https://i.dell.com/sites/csdocuments/Legal_Docs/en/ed/clp-accidental-damage-service-commercial-EN.pdf), read 2026-12-30.
- In Europe the data sheet leaves out replacing the whole machine. [Dell Accidental Damage data sheet, Europe](https://i.dell.com/sites/csdocuments/Shared-Content_services_Documents/en/dk/AD_Datasheet_EN_EMEA.pdf), read 2026-12-30.
- Of the support plans for business PCs, only ProSupport Plus has it built in. [Dell, support plans for business PCs](https://www.dell.com/en-us/lp/sb-support-for-pcs), read 2026-12-30.

**Read elsewhere**

- Sold for five years, by the title of the offer. Offers for three and four years were seen as titles too. No price was read. [CDW, Dell 5Y Accidental Damage Service](https://www.cdw.com/product/dell-5y-accidental-damage-service-accidental-damage-coverage-5-years/9300510), read 2026-12-29.
- Of more than 30,000 laptops, 10.6% had an accident within three years. The third year is a projection, and the study is from 2009. [SquareTrade, laptop reliability study, November 2009](https://squaretrade.com/htm/pdf/SquareTrade_laptop_reliability_1109.pdf), read 2026-12-30.

**Worked out from those**

- Five years are five vouchers. 10.6% in three years is about 35 accidents a year among 1,000 laptops, so about 177 of 5,000 vouchers are used in five years.

**Chosen for this example**

- The voucher is this twin's picture for one covered case a year. The three mishaps, their dates and the two buyers are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's guess of one laptop in ten each year was replaced. A study of 30,000 laptops from 2009 found 10.6% in three years, so a fleet of 1,000 uses about 35 vouchers a year and not 100.
- The end of the fifth year has a step of its own, so that the last voucher is seen to lapse.
- The school is left out as a third buyer. Its case, the same laptops falling again and again, is the first buyer's case many times over.
- The contract doesn't say whether the cover goes on after Dell replaces a laptop. The twin says so and doesn't guess.
- No price was found, so the twin can't say whether the cover is worth it. It says what to ask.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story in vouchers
- the owner pays while four vouchers hang there
- never more than one voucher a year
- a voucher lapses only when its year is over and never comes back
- two quiet years don t help in the third
- theft and scratches are never covered
- three mishaps in three years cost nothing and in one year two bills
- the fleet sum

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
