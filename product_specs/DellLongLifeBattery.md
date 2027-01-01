# Dell Long Life Cycle battery: doesn't give a minute more on the first day, and two or three hours more in the third year

- **Twin:** [`DellLongLifeBattery/`](../DellLongLifeBattery/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPro5WirelessHeadset` follows a pack that one can change oneself. `DellXPS14` follows a single day. `DellChromebook14` lists this battery as an option and says that what it changes isn't published, and `PhysicsClient` has a model of how a pack ages. This one compares two packs of the same size over three years, in a laptop that nobody opens.

## The idea

On the order form for a business laptop there is a second battery. It costs 20 dollars more, has exactly as many watt hours, and the laptop runs exactly as long with it. In the shop there is no way to tell what one is paying for. The difference isn't in how much goes in but in how often. Each charge takes a little away from a battery for good, and from this one it takes less. After a year the two are close together. After two, the ordinary one no longer lasts through the working day, and people begin to carry the charger from room to room. After three years Dell still stands by one of them, and the warranty of the other has been over for two. Whoever gives the laptop back after a year has paid for nothing.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A "Long Lifecycle" battery is an option at $20 more, with a limited warranty of three years | read from Dell, summarised ([page of the Pro 7 13 2-in-1](https://www.dell.com/en-us/shop/p/-/SPD/DELL-PRO-P703260-2-IN-1-LAPTOP/)), in a copy from 2026-12-13 |
| It has 55.8 Wh there. No other size is given for the option | read on the same page |
| Most of Dell's laptop batteries have a warranty of one year. Those with "Long Life" in the name have three | read from Dell, summarised ([battery warranty](https://www.dell.com/support/kbdoc/en-us/000123808/battery-faqs)) |
| Dell says that ordinary users may notice a shorter running time after 18 to 24 months | read from Dell, summarised ([battery questions](https://www.dell.com/support/kbdoc/en-uk/000175212)) |
| 1,000 charges against 300 | a customer's words in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/precision-mobile-workstations/precision-long-cycle-life-battery/647f8ee8f4ccf8a8defe018c)). Dell's pages that were read name no number |
| In that thread the long-life pack of an older laptop didn't take fast charging | read in the same thread. On a [newer tablet](https://www.promisegulf.com/wp-content/uploads/2026/04/dell-pro-ruggedtab-10-ra00260-ss-a00-en-us.pdf) both kinds are listed with it |
| After these numbers of charges 80% is left, and it falls evenly | assumed. Neither is said anywhere that was read |
| 220 charges a year, a working day of 40 Wh, 5 W on average | illustrative |

**Added up:** 20% of 55.8 Wh are 11.2. At 300 charges the ordinary pack loses 8.2 Wh a year, and the other, at 1,000, 2.5. After three years 31.2 are left in the one and 48.4 in the other. The day needs 40.

## The picture

No address of a picture of the battery was seen. Use a drawing of two equal packs. Do not copy anything.

## The map

Two laptops stand side by side, cut open from the front. **In each is a pack, and both have the same outline, the same size and the same number on it.** Under each hangs a calendar with three leaves. **On the left pack a dark edge grows inwards with every leaf, and on the right pack it stays thin.** Across both runs a line at the height of a working day. **On the left the light part falls below the line in the second year.** Beside the packs hang two stamps, one with one year and one with three. In front lies the order form with the small sum. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `wear`. **Ledger:** the 55.8 Wh of the new pack: used in a day, left over in the evening, gone for good. The total is 55.8 on every step.

| Step | What happens | Used / left over / gone | Hours without a socket |
|---|---|---|---|
| 1 | The first day, with either pack | 40 / 15.8 / 0 | 11.2 |
| 2 | After a year, ordinary pack | 40 / 7.6 / 8.2 | 9.5 |
| 3 | After two years, ordinary pack | 39.4 / 0 / 16.4 | 7.9 |
| 4 | After three years, ordinary pack | 31.2 / 0 / 24.6 | 6.2 |
| 5 | After three years, long-life pack | 40 / 8.4 / 7.4 | 9.7 |

Step 5 makes the claim. The pack is no fuller than any other was on its first day, and it still lasts through the day. Step 1 is why hardly anybody ticks the box. On that day there is nothing to see.

## Components, builds and tour

- **Categories:** pack, charges, fast charging, warranty, heat, working day, exchange by a technician, order form.
- **Builds:** A salesman with one full charge a day. An office laptop that is nearly always at the socket. A laptop that is rented for a year.
- **Signature step:** `same-size-other-years`
- **Question:** Two new laptops, one with the ordinary pack and one with the long-life pack of the same size. Which runs longer today? A: the long-life one. B: the ordinary one. C: both the same. Answer: C.

## Tests that only this twin has

- The three figures add to 55.8 on every step.
- At zero charges the two packs are equal in every figure.
- The first figure is never above the day's need.
- For a laptop that is given back after a year, neither pack ever falls short.

## Open questions

- How many charges does Dell itself name, and how much is left after them? The numbers in the twin come from a customer, and it must not be built on them.
- Does the pack also age more slowly when it lies still? For a laptop that is always at the socket, that is the question that counts.
- Should the twin use the ageing model that `PhysicsClient` already has, in place of a straight line? It counts time as well as charges, and then the two packs would lie closer together.
- What does it cost to have the ordinary pack changed in the third year? That would make the 20 dollars something one can compare.
