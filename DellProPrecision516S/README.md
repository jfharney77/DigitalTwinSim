# DellProPrecision516S

A twin of Pro Precision 5 16S. Its one idea: **A workstation whose 70 Wh battery outlasts its 96 Wh sister's by 13 hours of office work, with a thrifty processor and no graphics card, OLED screen or second drive: until a scene has to be drawn, which takes 2.7 times as long.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProPrecision516S.md`](../product_specs/DellProPrecision516S.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProPrecision516S        # backend :8283, frontend :5456
```

Trace endpoint: `GET /api/day` (8 steps, the last 6 of them the act, `day`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-smaller-battery-lasts` (`#tour/the-smaller-battery-lasts`); the beat before it, `late-afternoon`, carries the question.

## The act

The 16S's battery, in Wh. The rows add to the last column on every step.

| Step | Label | Used | Left | What the battery held |
|---|---|---|---|---|
| 2 | Both chargers are pulled | 0 | 70 | 70 |
| 3 | After four hours | 11.3 | 58.7 | 70 |
| 4 | After eight hours | 22.7 | 47.3 | 70 |
| 5 | The bigger battery is empty first | 33.2 | 36.8 | 70 |
| 6 | The small one stops too | 70 | 0 | 70 |
| 7 | Next day, a scene has to be drawn | 70 | 0 | 70 |

Under the map the reader sets "Laptop" (3 choices) and "Office work without a socket" (9 choices) and "A scene the 7 16 draws in" (3 choices). The page looks up one of 81 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Sold in the United States with 70 Wh and graphics inside the processor only, from 4.2 lb. In the copy of 2026-12-14 that was read, the choices are Intel's smaller graphics and a 1,920 x 1,200 screen, so this shop's laptop is not the one that was tested. [Dell Pro Precision 5 Series 16S, United States shop](https://www.dell.com/en-us/shop/cty/pdp/spd/dell-pro-precision-pw516260-laptop), read 2026-12-30.
- Batteries of 57 or 70 Wh, and four 16-inch screens, none of them called OLED. The copy that was read, of 2026-12-08, says that this shop no longer has the laptop. The United States shop still offered it a week later. [Dell Pro Precision 5 Series 16S, Australian shop](https://www.dell.com/en-au/shop/cty/pdp/spd/dell-pro-precision-pw516260-laptop), read 2026-12-30.

**Read elsewhere**

- 16S: 70 Wh, a Core Ultra X9 388H with its own Arc Pro B390 graphics, 2,560 x 1,600 IPS screen, 100 W adapter, from 4.20 lb. It ran 24 hours 43 minutes in PCMark 10 Modern Office, in Balanced mode with the screen at 50%. [StorageReview, Dell Pro Precision 5 16s Intel review](https://storagereview.com/review/dell-pro-precision-5-16s-intel-review-24-hours-of-battery-in-a-16-inch-workstation), read 2026-12-30.
- 7 16: 96 Wh, an RTX PRO 3000 graphics card, a 3,840 x 2,400 OLED screen at up to 120 pictures a second, two drives, 165 W adapter, from 4.78 lb. It ran 11 hours 43 minutes in the same test. "A discrete GPU, a 4K OLED at 120Hz, and two Gen5 drives all draw power from the same battery." [StorageReview, Dell Pro Precision 7 16 Intel review](https://storagereview.com/review/dell-pro-precision-7-16-intel-review-rtx-pro-3000-blackwell-in-a-tandem-oled-workstation), read 2026-12-30.
- The 16S with an AMD processor, in the same case and also without a graphics card, ran 15 hours 5 minutes. So the missing parts can't explain the whole difference. The same review has Blender's Monster scene: 572.84 samples a minute on the Intel 16S, 123.00 on the AMD one and 1,555.53 on the 7 16. [StorageReview, Dell Pro Precision 5 16s Intel review](https://storagereview.com/review/dell-pro-precision-5-16s-intel-review-24-hours-of-battery-in-a-16-inch-workstation), read 2026-12-30.
- The review of the 7 16 gives "the 5 series 70Wh". The twin takes that to hold for the AMD version too. [StorageReview, Dell Pro Precision 7 16 Intel review](https://storagereview.com/review/dell-pro-precision-7-16-intel-review-rtx-pro-3000-blackwell-in-a-tandem-oled-workstation), read 2026-12-30.
- The data sheet names the graphics by processor: Arc Pro B370 in the Ultra 5 338H, Arc Pro B390 in the Ultra 7 368H and Ultra 9 388H, and plain Intel Graphics in the 336H, 366H and 386H. It lists one drive, and adapters from 65 to 105 W. [Dell Pro Precision 5 16S data sheet, at the reseller Bechtle](https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/51b378366887421e90d4bf033a48ddc2/dell-pro-precision-5-16s-u5-16-512gb-cto-datablad-2), read 2026-12-30.

**Worked out from those**

- 70 Wh over 24.72 hours is 2.83 W on average. 96 Wh over 11.72 hours is 8.19 W, 2.9 times as much. The AMD 16S comes to 4.64 W.
- 1,555.53 / 572.84 = 2.7. A scene that takes the 7 16 ten minutes takes the tested 16S 27.

**Chosen for this example**

- Both laptops draw evenly from start to finish, and the test uses the whole battery. The reviews give only the totals, and the test stops at a cut-off point.
- The scene of ten minutes, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The review also timed the 16S with an AMD processor: same case, no graphics card, 15 hours 5 minutes. The spec doesn't mention it. The twin does, in a step, a tour beat and the panel, because it shows that the missing parts are only a share of the difference.
- The spec's last step is split in two, so that the 16S running empty and the scene of the next day can each be seen.
- The spec asked which graphics the shop's version has. A data sheet settles it by processor: the tested Arc Pro B390 comes with the 368H and 388H, and the United States shop offered neither.
- Nobody has published a run of the 57 Wh battery, or of the 7 16 with its card switched off, so neither is on the page.
- Dell's Australian shop shows the laptop as no longer available. The United States shop sells it as new, so the twin was built.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- used and left add to 70 and the sisters to 96
- the average draw times the hours gives the battery back
- the larger battery is the emptier one by the eighth hour
- the scene takes 27 minutes against 10
- the whole difference is never given to the graphics card
- the panel turns between 11 and 12 hours for the sister

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
