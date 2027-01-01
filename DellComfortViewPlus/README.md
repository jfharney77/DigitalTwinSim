# DellComfortViewPlus

A twin of Dell ComfortView Plus. Its one idea: **A monitor that moves its blue light out of one narrow band and doesn't turn it down: the page stays white, so nobody switches it off, and the certificate measures a share and not an amount.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellComfortViewPlus.md`](../product_specs/DellComfortViewPlus.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellComfortViewPlus        # backend :8391, frontend :5564
```

Trace endpoint: `GET /api/move-the-blue` (7 steps, the last 5 of them the act, `move-the-blue`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-blue-steps-aside` (`#tour/the-blue-steps-aside`); the beat before it, `turn-it-yellow`, carries the question.

## The act

Where the blue light is, in parts. The rows add to the last column on every step.

| Step | Label | Inside the band | Beside the band | Not there any more | Blue of an ordinary panel at full brightness |
|---|---|---|---|---|---|
| 2 | An ordinary panel | 50 | 50 | 0 | 100 |
| 3 | The yellow setting | 25 | 25 | 50 | 100 |
| 4 | The blue steps aside | 35 | 65 | 0 | 100 |
| 5 | A panel of the best category | 20 | 80 | 0 | 100 |
| 6 | The second monitor at half brightness | 17.5 | 32.5 | 50 | 100 |

Under the map the reader sets "Panel" (3 choices) and "Brightness" (6 choices). The page looks up one of 18 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The star ratings: three stars for less than 50%, four for less than 35%, five for "less than 20% / 35%" together with more than 120 pictures a second, more colours and a sensor for the light in the room. [Dell, Eye comfort monitors](https://www.dell.com/en-us/lp/dell-eye-comfort-monitors), read 2026-12-30.
- Dell also writes "60% more" is reduced than by other brands. The note that should explain it wasn't in the text that could be read, so the twin doesn't use the number. [Dell, Eye comfort monitors](https://www.dell.com/en-us/lp/dell-eye-comfort-monitors), read 2026-12-30.

**Read elsewhere**

- The ratio in Dell's guide: "The ratio of light in the range from 415nm-455nm compared to 400nm-500nm". Category 1 lies below 20%, category 2 from 20 to 35%, category 3 from 35 to 50%. The P2225H is in category 2. [Dell P2225H User's Guide at ManualsLib, page 10](https://www.manualslib.com/manual/3427866/Dell-P2225h.html?page=10), read 2026-12-30.
- ComfortView Plus brings the ratio "from <50% to <35%", is on from the start and works "without compromising color", says Dell. [Dell P2225H User's Guide at ManualsLib, page 10](https://www.manualslib.com/manual/3427866/Dell-P2225h.html?page=10), read 2026-12-30.
- The certificate holds when the monitor is at its factory or default settings. Dell calls the light in question "potentially harmful"; that is Dell's wording, and this twin takes no side on it. [Dell P2225H User's Guide at ManualsLib, page 10](https://www.manualslib.com/manual/3427866/Dell-P2225h.html?page=10), read 2026-12-30.
- TÜV Rheinland describes two ways. Software turns the blue pixels down and "will cause a significant yellow cast". Hardware uses other luminous materials or a coating, "without affecting the display effect". This page gives the band as 415 to 460 nm, 5 more than Dell's guide. [TÜV Rheinland, Low blue light certification](https://www.tuv.com/world/en/low-blue-light-certification-for-electrical-products.html), read 2026-12-30.
- The older ComfortView is a setting in the menu that lowers the blue light. Monitors with ComfortView Plus don't have it. [Dell S2421H User's Guide at ManualsLib, page 39](https://www.manualslib.com/manual/2537992/Dell-S2421h.html?page=39), read 2026-12-30.
- A reviewer found that Dell had moved the peak of the blue, measured at 455 nm on a U2722DE, "without impacting the colour temperature". [TFTCentral, review of the Dell U2722DE](https://tftcentral.co.uk/reviews/dell-u2722de), read 2026-12-30.

**Worked out from those**

- Of 100 parts of blue 50 lie in the band with an ordinary panel and 35 with this one: 15 parts, or 30%, fewer. At half the brightness 35 become 17.5, which is another half.

**Chosen for this example**

- The twin assumes that turning the brightness down weakens all the blue alike, so that the ratio stays as it is. No measurement of that was found.
- Each panel is drawn at the upper limit of its category; a real one may lie well below. The shape of the hills is drawn by hand and isn't a measured curve. The yellow setting is assumed to take half of all the blue.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The tour's question asks where the 15 parts went, because the signature stop answers it. The spec's question, about the ratio and the brightness, is answered on the last stop.
- TÜV Rheinland's page and a review now carry the claim that the blue is moved and that a menu setting turns the page yellow. The spec had neither from a page.
- The spec has two sliders in one menu. Dell's guide says that monitors with ComfortView Plus don't have the older setting, so the map shows it as not there on those steps.
- No effect on eyes or sleep is claimed or denied anywhere, and no advice is given.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a hundred parts are the total on every step
- brightness never changes the ratio
- a better category never has more in the band at the same brightness
- the yellow setting never leaves the page white
- the dimmed panel beats the best one in amount
- every drawn hill holds the parts of the ledger
- no statement about health slips in

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
