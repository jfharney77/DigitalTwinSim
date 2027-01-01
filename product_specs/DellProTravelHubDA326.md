# Dell Pro 7-in-1 Travel Hub (DA326): takes its own share of the charger first, so a 100 watt charger is an 85 watt one

- **Twin:** [`DellProTravelHubDA326/`](../DellProTravelHubDA326/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThunderboltDock` has a 330 W supply of its own and settles with the laptop how much of it to give. This hub has no supply. It stands between the charger you packed and the laptop, and lives on part of it.

## The idea

A travel hub is a small round box that turns one USB-C socket into seven. Plug the laptop's charger into it and one cable does everything, which is the reason to buy one. The hub cannot know what you will plug in next, so it sets some watts aside for its sockets, its network port and its own chips before it tells the laptop what it may draw. Of a 100 watt charger the laptop is offered 85. With a big charger nobody notices. With the small one that people pack for a trip, the same slice can push the laptop under the figure at which it charges at full speed. Nothing is broken and no message says which part is short.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Up to 100 W to the laptop from a 130 W Dell charger, up to 85 W from a 100 W charger that is not Dell's | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/cables-adapters/apd/dell-pro-7-in-1-usb-c-travel-hub-da326/50c79/-), stored copy of 2026-12-14, $109.99) |
| Seven ports: two USB-A at 5 and 10 Gb/s, two USB-C of which one takes the charger, HDMI 2.1, DisplayPort 1.4, 2.5 Gb/s network | read from the same page |
| One 6K screen, or two 4K screens | read from Dell's data sheet at a dealer, summarised ([data sheet](https://www.oktabit.gr/media/products/pdf/209-50-DESDA326/dell-pro-7-in-1-usb-c-travel-hub-da326-datasheet.pdf)) |
| 2.80 inches across, 1.03 high, 3.30 ounces, the cable winds into it | read from Dell, summarised (product page) |
| A Dell Pro 7 14 2-in-1 wants a 65 W adapter, runs and charges from 27 W upwards, and charges more slowly from one under 60 W | read from Dell's guide at a price site, summarised ([setup and specifications](https://gzhls.at/blob/ldb/2/4/a/b/16437070074cefe47e42a25c89c6d2a9dc71.pdf)) |
| What the hub does with a 65 W charger | inferred: it keeps the same 15 W and offers 50. Dell gives no figure. To check with Dell before building |
| Why 30 W and not 15 are missing with the 130 W charger | inferred: 100 W is as much as the hub passes on, and the rest is not used |

**Added up:** 130 less 100 is 30. 100 less 85 is 15. 65 less 15 is 50, which is under the 60 at which that laptop starts to charge more slowly.

## The picture

Dell's shop page has photographs, and no address of one was seen through the tool used. Open the page, take the first picture that shows the ring of ports, and pair the seven ports and the cable. The chips inside are not visible and are listed so. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The round case from above, opened: the cable to the laptop, the charger's USB-C port, **the power controller between those two**, the hub chip, the screen chip, HDMI, DisplayPort, two USB-A, one USB-C for data, the network port. Beside it **the charger with its rating** and the laptop with **a gauge that has a mark at 60 W**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `charger`. **Ledger:** watts of the charger's rating: offered to the laptop, kept back by the hub or not used. The total is the rating of the charger on that step.

| Step | What happens | Offered / kept back or unused (W) | Charger (W) |
|---|---|---|---|
| 1 | The laptop's own 65 W charger, straight into the laptop | 65 / 0 | 65 |
| 2 | Dell's 130 W charger through the hub | 100 / 30 | 130 |
| 3 | A 100 W charger of another make through the hub | 85 / 15 | 100 |
| 4 | The 65 W charger through the hub. The laptop still charges, and more slowly | 50 / 15 | 65 |
| 5 | The same with nothing plugged into any other port. The offer does not go up | 50 / 15 | 65 |

Step 3 makes the claim and rests on Dell's figures. Step 4 is the cost, and it rests on the 15 W being the same for a smaller charger, which is inferred. Say so on the page, on that step.

## Components, builds and tour

- **Categories:** chargers, what the hub keeps, laptops and what they need, screens, USB speeds, network, cable and size, hubs without a charger, docks with their own supply.
- **Builds:** Somebody who presents in other people's rooms, needs HDMI and a network port and carries the 100 W charger. Somebody with a 65 W charger who works in hotels, for whom charging the laptop directly at night costs nothing and explains the slow days.
- **Signature step:** `the-hub-eats-first`
- **Question:** Your 100 W charger goes into the hub and the hub into the laptop. Nothing else is plugged in. What is the laptop offered? A: 100 W. B: 85 W. C: 50 W. Answer: B.

## Tests that only this twin has

- Offered and kept back add to the charger's rating on every step.
- The offer never goes above 100 W, whatever the charger.
- Unplugging everything else does not change the offer.
- Every figure for a charger other than Dell's 130 W and a 100 W one carries the label "inferred", and a test looks for it.

## Open questions

- The offer with 65 W and 45 W chargers. This is the one figure the spec needs most. A cheap USB-C meter would settle it.
- Whether the hub frees its share when the ports are empty. Step 5 says no, which is how such hubs commonly work, and that is inferred too.
- Dell's data sheet says the pass-through figure applies "for Dell-on-Dell products only". It is not clear whether the 85 W is for another make of charger, of laptop or of either.
- Whether the watts change when two screens are connected.
