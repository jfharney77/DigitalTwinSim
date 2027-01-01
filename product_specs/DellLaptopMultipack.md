# Dell multipack: brings six laptops in one box, and is thrifty only as long as all six go to the same place

- **Twin:** `DellLaptopMultipack` · **Family:** lifecycle · **Status:** proposed
- **Nearest twin:** `DellCircularDesign` names the multipack in one line and says that it has no trade-off. This twin is about that trade-off. The spec for `DellConnectedProvisioning` loads the programs in the factory, so that a laptop can go straight to its owner.

## The idea

A company orders 120 laptops. Each could come in a box of its own, with padding of its own, and in the evening there would be a mountain of cardboard taller than the people who made it. Or six share one box. That is less cardboard, fewer trips with the trolley and less to unwrap. By Dell's figures a laptop then needs about half the packaging. One would think there is nothing to be said against it. But a box for six is only good for six. If one of them is to go to somebody who works from home, it lies on the table without a box. A new one must be found, with new padding, and somebody has to pack it. In an office where everyone collects their laptop, the multipack is a gain. In a company where everybody works from home, it is one box more than if each laptop had been packed singly from the start. What decides is not the laptop. It is where the people sit.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Laptops come six to a box, desktops 4, 5, 6 or 10 depending on their size, servers 4, 10 or 20 | read in Dell's description of its logistics services, summarised ([document](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-logistics-services-sd-us.pdf)). It has no date in what was read |
| One has to order quantities that fit, and be able to receive such boxes | read in the same document |
| Up to 51% less packaging by weight for laptops than singly, and 61% less in emissions on average | read in a Dell leaflet in German, summarised and translated ([leaflet](https://www.delltechnologies.com/asset/de-de/solutions/business-solutions/briefs-summaries/responsible-packaging-infographic.pdf)). Which figure belongs to which product wasn't quite clear on the page |
| A newer design saved 38% of material per laptop and 60% of the time for unpacking | read in a design prize's notice, summarised ([dmi 2024](https://www.dmi.org/page/2024DVADellLaptopMultipackInitiative)). Against what it was measured isn't said |
| Dell began with servers in 2007, up to four in one box | read in a press release, summarised ([May 2007](https://csrwire.com/press-release/dell-multipack-initiative-to-simplify-deployments-with-delivery-of-multiple-servers-in-a-single-package/)) |
| Dell names the simpler receiving, less waste and less storage room as gains | read from Dell, summarised ([logistics page](https://www.dell.com/nl-nl/dt/services/deployment-services/logistics.htm)) |
| That a laptop taken out of a multipack needs a new box to be sent on | inferred |
| 120 laptops, 90 for the office and 30 for people at home | illustrative |

**Added up:** 120 laptops are 20 boxes of six. Packed singly they are 120 boxes. If 30 have to be sent on, 30 new boxes are added, and that makes 50. If all 120 have to be sent on, it is 140.

## The picture

No address of a picture was seen. Use a drawing of an egg carton. Do not copy anything.

## The map

A lorry stands at a ramp with 20 large boxes. **One is open, and in it stand six laptops like eggs in a carton.** Beside it a table is set up, and from there two ways lead off. **One goes through a door into the office, and there people with empty hands wait.** **The other goes to a counter with a parcel scale, and on it lie laptops without a box.** Under the counter is a pile of new cartons that gets smaller. **On the wall hangs a counter for boxes used, and beside it, in grey, the number that single packing would have needed: 120.** A slider moves people from the office to their homes. **Where the two numbers are equal, a notch is cut into the slider.** In the corner lies the cardboard of the day. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `six-to-a-box`. **Ledger:** 120 laptops: still in a shared box, lying without a box, with their owners. The total is 120 on every step.

| Step | What happens | In the box / without one / with owners | Boxes used, against 120 packed singly |
|---|---|---|---|
| 1 | 20 boxes are delivered | 120 / 0 / 0 | 20 |
| 2 | The 90 for the office are unpacked and collected | 30 / 0 / 90 | 20 |
| 3 | The other 30 are taken out, because their owners are at home | 0 / 30 / 90 | 20 |
| 4 | They get new boxes and are sent on | 0 / 0 / 120 | 50 |
| 5 | The same order for a company in which everybody is at home | 0 / 0 / 120 | 140 |

Step 2 makes the claim: 90 people have their laptops, and 15 boxes were enough for them. Step 5 is the limit. The same product, chosen for the same good reason, uses 20 boxes more than the ordinary way. The notch is at 100. If more than 100 of the 120 have to be sent on, single packing would have been the better choice, by the number of boxes. By weight it may lie elsewhere, for a large box weighs more than a small one.

## Components, builds and tour

- **Categories:** lorry, box, egg carton, table, counter, new carton, slider, notch.
- **Builds:** An office with everyone there. A mixed company. A company without an office.
- **Signature step:** `one-egg-without-a-carton`
- **Question:** Your company orders 120 laptops, and all staff work from home. Which packing saves cardboard? A: six to a box. B: single. C: it makes no difference. Answer: B.

## Tests that only this twin has

- The three figures add to 120 on every step.
- No laptop goes to a private address without a box of its own.
- With nobody at home, the number of boxes is a sixth of the number of laptops.
- The slider never changes how many laptops there are.

## Open questions

- Are laptops still packed in sixes? The figure comes from a document without a date. The design from 2024 may hold another number.
- Does Dell offer a box in which the six inner parts can be sent on by themselves? It would do away with the trade-off, and it should be looked for before building.
- The twin counts boxes and not grams or emissions. Dell's figures are in weight and emissions, and with a weight for each box one could count properly.
