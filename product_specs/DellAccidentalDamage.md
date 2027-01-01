# Dell Accidental Damage Service: forgives one mishap a year, and doesn't let you save them up

- **Twin:** [`DellAccidentalDamage/`](../DellAccidentalDamage/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellSupportAssistBusiness` is about faults that announce themselves, and the one for `DellKeepYourHardDrive` about what happens to the broken part. Here the fault is a cup of coffee.

## The idea

A guarantee covers what the maker did wrong. It doesn't cover the coffee, the stairs or the car door. For that there is a cover to be bought with a laptop, for as many years as the laptop is to last. Most people think of it as five years of peace. In truth it is five vouchers, and each is good for one year. If the first year is a clumsy one, with coffee in March and the stairs in October, then the coffee is free and the stairs are not. If nothing happens in the second and third, their vouchers are gone, and they don't help in the fourth. So the cover fits people who have a little bad luck regularly. For a firm with a thousand laptops it fits well, because there bad luck is spread out. For one unlucky person it doesn't.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Repairs damage from handling, such as drops and spilled drinks, and from surges in the mains | read from Dell, summarised ([contract for business customers](https://i.dell.com/sites/csdocuments/Legal_Docs/en/ed/clp-accidental-damage-service-commercial-EN.pdf)), in a copy from 2026-12-24 |
| One case for each device in twelve months, counted from the start. It belongs to the period in which it was reported | read in the same contract |
| Cases that were not used are not carried over | read in the same contract |
| After that, repair costs extra | read in the same contract |
| Not covered: loss, theft, intent, wear, scratches and dents that don't disturb, data | read in the same contract |
| Fire, flood and other forces of nature aren't covered either | read from Dell, summarised ([data sheet for Europe](https://i.dell.com/sites/csdocuments/Shared-Content_services_Documents/en/dk/AD_Datasheet_EN_EMEA.pdf)) |
| Of the support plans for business PCs, only ProSupport Plus has it built in | read from Dell, summarised ([page](https://www.dell.com/en-us/lp/sb-support-for-pcs)), in a copy from 2026-12-21 |
| It is sold for three, four and five years | from the titles of offers at [CDW](https://www.cdw.com/product/dell-5y-accidental-damage-service-accidental-damage-coverage-5-years/9300510). No price was read |
| The mishaps in the example | illustrative |

**Added up:** Five years are five vouchers. In the example two are used, three lapse, and one repair is paid by the owner. If the three mishaps had come in three different years, nothing would have had to be paid. In a fleet of 1,000 laptops with five years, there are 5,000 vouchers. If one laptop in ten has a mishap each year, about 500 of them are used.

## The picture

Dell's page has no picture for this service. Draw a laptop with five vouchers on its lid, each with a year. Do not copy anything.

## The map

**A desk calendar with five leaves, and on each hangs one voucher by a thread.** In front of it a laptop, and over it, on a shelf, a cup, a staircase and a car door, each as a small figure that can fall. **On the left is a workshop with an open door, and the door has a slot just wide enough for a voucher.** **On the right stands a till for the owner's own money.** **Under the calendar is a basket, and when a leaf is turned over, a voucher that wasn't used falls into it.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `mishap`. **Ledger:** the five vouchers of one laptop: still good, used, lapsed. The total is 5 on every step.

| Step | What happens | Good / used / lapsed | Repairs paid by the owner |
|---|---|---|---|
| 1 | The laptop is new, and the cover is bought for five years | 5 / 0 / 0 | 0 |
| 2 | Year one, March: coffee on the keyboard. Dell repairs it | 4 / 1 / 0 | 0 |
| 3 | Year one, October: down the stairs. Four vouchers hang there, and none of them is for today | 4 / 1 / 0 | 1 |
| 4 | Years two and three pass without a scratch | 2 / 1 / 2 | 1 |
| 5 | Year four: the car door. Repaired. Year five: nothing | 0 / 2 / 3 | 1 |

Step 3 makes the claim, and it is also the cost: the owner holds four vouchers and pays. At the end three have fallen into the basket, more than were ever used.

## Components, builds and tour

- **Categories:** laptop, screen, keyboard, mainboard, contract, period, report, repair on the spot, workshop, exclusions.
- **Builds:** One laptop with one clumsy owner. A fleet of 1,000, where a mishap is a rate and not a fate. A school, where the same few laptops fall again and again.
- **Signature step:** `four-left-and-none-for-today`
- **Question:** Nothing happened in the first two years. In the third, the laptop falls twice. How many repairs are covered? A: one. B: two. C: three. Answer: A.

## Tests that only this twin has

- The three figures add to 5 on every step.
- Never is more than one voucher used in one year.
- A voucher lapses only when its year ends, and it never comes back.
- Theft and scratches never touch a voucher.

## Open questions

- What does it cost? Without a price nobody can say whether it is worth it, and the twin should ask for one and not make one up.
- Does the cover end if Dell replaces the laptop and doesn't repair it? The contract that was read doesn't say so, in the part that was summarised.
- How often do laptops really fall? The one in ten is invented. A figure from a study would make the fleet build worth more.
