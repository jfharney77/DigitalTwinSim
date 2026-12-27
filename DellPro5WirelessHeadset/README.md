# DellPro5WirelessHeadset

A twin of the Dell Pro 5 Wireless ANC Headset, model WL527, built for catalog spec DCI-372.

The one idea: **the battery pack is a part you change, and the headset outlasts it.** Dell's product page gives a 750 mAh lithium polymer pack, four run times, "Battery Replaceable: Yes" and a replacement battery, HB727, among the compatible parts. The twin divides the capacity by each run time to get four currents, puts an assumed working week on the pack, fades it by an assumed rule until it holds 80 %, and changes the pack. The count of headsets replaced for a battery is 0 on every step.

Family: client. Trace endpoint: `GET /api/pack`. Tour signature step: `pack-out-headset-stays`.

## Start it

```bash
scripts/dev.sh DellPro5WirelessHeadset        # backend :8152, frontend :5325
```

## How it differs from DellProPlusEarbuds

`DellProPlusEarbuds` is about hosts: eight paired, two connected, one heard, and who wins when a call arrives. Its battery panel plans one day on one charge and has no ageing in it. This twin has no hosts model and no arbitration. It follows one pack over years: currents from Dell's hours, cycles from a week, fade from a stated rule, and the swap that the earbuds cannot have. It also sets the WL527 beside the WL327, the announced WL727 and the earlier WL5024 as one table of currents.

## Invariants

Each is a test in `backend/tests/`.

- **The capacity ledger closes on every step:** capacity left + lost to cycling + lost to age = 750 mAh.
- **Headsets replaced for a battery is 0 on every step**, and packs fitted goes from 1 to 2 only at the swap.
- **Every current is Dell's capacity divided by Dell's hours**, recomputed in the test: 7.89, 12.5, 13.64 and 21.43 mA for the WL527.
- **Run times on a faded pack are Dell's hours scaled by capacity left**, and the new pack returns all four to Dell's figures.
- **The pack reaches 80 % after the warranty ends** on the default week (4.564 years against 3), and the trace's "faded" step is the planner's answer for the same week.
- **More calls never lengthen the pack's life**, and ANC on never lengthens it.
- **Every step that states a fade says it is the twin's estimate**, and the swap step quotes Dell's "Battery Replaceable: Yes".
- **The planner refuses the WL727** (404): Dell publishes one run time for it, so it has no week.
- **The second estimate equals `twinkit.battery_aging.age`** run on the same week, to a tolerance.
- The page's planner (`frontend/src/packPlan.ts`) repeats `backend/app/pack.py` so the sliders work on the static site; `backend/tests/test_pack.py` writes a fixture and `npm test` holds the two together.
- The shared trace, tour, leveling and viz invariants (`twinkit.testing`, `twinkit.viz`), a pinned digest of the default trace, and the tour question on the beat before the signature step.

## The ledger

| Headset | Pack | Listening, ANC off | Listening, ANC on | Talk, ANC off | Talk, ANC on |
|---|---|---|---|---|---|
| WL327 | 500 mAh | 75 h, 6.67 mA | 45 h, 11.11 mA | 35 h, 14.29 mA | 20 h, 25 mA |
| WL527 | 750 mAh | 95 h, 7.89 mA | 60 h, 12.5 mA | 55 h, 13.64 mA | 35 h, 21.43 mA |
| WL727 (announced, February 2027) | 750 mAh | 115 h, 6.52 mA | not published | not published | not published |
| WL5024 (earlier model) | 750 mAh | 78 h, 9.62 mA | 50 h, 15 mA | 34 h, 22.06 mA | 20 h, 37.5 mA |

Default week, 20 h of calls and 20 h of listening with ANC on: 678.57 mAh, 0.905 of a charge, 47.05 full cycles a year. Fade a year: 1.882 % from cycling and 2.5 % from age, 4.382 % together, so **4.564 years to 80 %**, with 57.1 % of the loss owed to age. At the end of the three-year warranty the pack holds 86.854 %. At 80 % it has delivered 214.7 cycles and a full charge gives 76 h of listening with ANC off. Forty hours of calls and no listening: 857.1 mAh a week, 59.43 cycles a year, 4.101 years. A pool of 200 headsets on the default week changes 43.8 packs a year in steady state.

## What is sourced, what is the twin's, and what is not published

Every Dell figure was read on 2026-12-18 from the page named beside it; `sources.json` marks each as opened. **None of the twin's central figures is "quoted, not re-read":** pack capacity, the four run times, the charge times, "Battery Replaceable: Yes" and the price were all read today on Dell's own product page.

**Sourced from Dell:**

- WL527 product page, tech specs and footnotes, https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-5-wireless-anc-headset-wl527/5dkng/- : $209.99 with an estimated value of $229.99; 750 mAh lithium polymer; listening up to 95 h with ANC off (Dell's footnote: "Based on Dell analysis (ANC off mode), August 2026") and 60 h with ANC on; talk 55 h with ANC off and 35 h with ANC on; 15 minutes of charging for up to 25 h; 105 minutes at most to a full charge; 2.50 W; Battery Replaceable: Yes; the HB727 replacement battery, HE527 ear cushions, HC527 charging stand and HR024 receiver as compatible parts; 3 years of Advanced Exchange Service; Bluetooth 6.0; 8 paired and 2 connected; 98.4 ft; five microphones; 7.48 oz; 40 mm drivers at 32 ohm.
- WL327 product page, https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-3-wireless-anc-headset-wl327/jgvr2/- : $139.99, 500 mAh, 75, 45, 35 and 20 h, 90 minutes to full.
- Dell's audio headset buying guide, https://www.dell.com/en-us/learn/products/lp/audio-headset-buying-guide : the WL727's 750 mAh, up to 115 h of listening and February 2027.
- WL5024 datasheet, v.4 02/2025, read in full, https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-pro-wireless-anc-headset-wl5024-datasheet.pdf : 750 mAh, 78 and 50 h of listening, 34 and 20 h of talk, 2.5 h to full, and a parts list with no battery in it.
- Dell's shop search for HC527, https://www.dell.com/en-us/shop/search/hc527 : the charging stand at $39.99.
- Dell's shop search for HB727, https://www.dell.com/en-us/shop/search/hb727 : no listing and no price for the replacement battery.
- Dell's support page shell for the WL527, https://www.dell.com/support/product-details/en-us/product/dell-wl527-headset/resources/search : titled "Dell Pro Plus Wireless ANC Headset WL527", the name the WL5024's line used. The manuals and articles behind it returned 403 and were not read.

**Dell's figures divided, nothing assumed:** every current in the table above.

**The twin's estimates, labelled wherever they appear:**

- The week (hours of calls and listening, ANC on) and 52 such weeks a year.
- The fade rule: 0.04 % of rated capacity per equivalent full cycle (20 % at 500 cycles) and 2.5 % a year from age at room temperature. These are generic lithium-ion figures. Dell publishes no cycle life, fade curve or end-of-life capacity for this pack, so every year count is the twin's.
- 80 % of rated capacity as the point where the pack is changed.
- That run time scales with capacity left.
- The second estimate, from `twinkit.battery_aging` (a power-law fit to 18650 NMC cells whose constants the module itself marks as unverified). It gives 4.61 years for a pack resting near 60 % and 3.30 years for one kept on a charger at 100 %. The pack here is lithium polymer, so this is a cross-check with one more input, where the pack rests, and it is shown as such. `twinkit/battery_aging.py` was not changed.
- The WL5024 as "the model before": Dell's pages do not say so. The twin rests it on the support site's name for the WL527 and on the datasheet's date.

**Dell's two fast-charge figures do not agree with each other on the twin's arithmetic, and the twin shows both:** 25 h at 7.89 mA is 197 mAh, while 15 minutes at 2.50 W is 0.625 Wh, about 169 mAh at an assumed 3.7 V, or about 21 h. The WL327's same pair agree (167 mAh).

**Not published on any page read, and not stated by the twin:** the HB727's price, the swap procedure and whether it needs a tool, cycle life, the pack's voltage and watt-hours, and the WL727's other run times.

## Where the build differs from the spec

| Spec DCI-372 | Built | Why |
|---|---|---|
| Call current borrowed, 25 mA | 21.43 mA (ANC on), 13.64 mA (ANC off) | Dell publishes talk time for the WL527; nothing needed borrowing. |
| 0.658 Ah a week, 45.6 cycles a year, about 4.6 years | 0.679 Ah, 47.05 cycles, 4.564 years | Same rule, Dell's own talk and ANC-on currents. |
| Call-heavy week, about 3.8 years | 4.101 years | 21.43 mA instead of 25 mA. A test reproduces the spec's 4.63 and 3.79 years from its 25 mA. |
| "ANC off" for the 95 h figure from a third-party page | Dell's own footnote | The product page states it. |
| Directory `DellProHeadsetLine` | `DellPro5WirelessHeadset` | The twin is of one product; the line is a table inside it. |
| WL727 in the planner | Table only | One published run time gives no week. |

## Shared files this twin added rows to

`ports.json`, `components.json` and the `EDITORIAL` table in `scripts/gen_components.py` (through `scripts/new_twin.py` and `gen_components.py`), `budgets.json`, `price_watch.json` (three prices) and `future_enhancements/assets/visual_adoption.json`.
