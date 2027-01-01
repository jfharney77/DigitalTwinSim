# DellSE2726HGS

A twin of Dell 27 240Hz Monitor SE2726HGS. Its one idea: **A monitor that shows a new picture every 4.17 ms while its Fast setting needs 5 ms to turn a point: all 240 pictures are there, and not one of them is ever finished.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSE2726HGS.md`](../product_specs/DellSE2726HGS.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSE2726HGS        # backend :8281, frontend :5454
```

Trace endpoint: `GET /api/turn` (7 steps, the last 5 of them the act, `turn`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `never-quite-there` (`#tour/never-quite-there`); the beat before it, `plenty-of-time`, carries the question.

## The act

One second of one point, in ms. The rows add to the last column on every step.

| Step | Label | Still turning | Settled | One second |
|---|---|---|---|---|
| 2 | An office picture, 60 a second | 300 | 700 | 1,000 |
| 3 | 240 a second, and never finished | 1,000 | 0 | 1,000 |
| 4 | Super Fast | 720 | 280 | 1,000 |
| 5 | Extreme | 240 | 760 | 1,000 |
| 6 | The smallest number on Dell's page | 120 | 880 | 1,000 |

Under the map the reader sets "Pictures a second" (6 choices) and "Setting in the menu" (4 choices) and "The point changes" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- 27 inches, 1,920 × 1,080 at 240 Hz, 300 cd/m², FreeSync Premium, two HDMI ports and one DisplayPort 1.4. $169.99, and marked as currently unavailable in the copy of the page from 21 December 2026. [Dell shop page, SE2726HGS](https://www.dell.com/en-us/shop/p/APD/210-BVNC/), read 2026-12-30.
- Times from grey to grey: "5 ms GTG (Fast)", "3 ms GTG (Super Fast)", "1 ms GTG (Extreme Mode)", and 0.5 ms with no name beside it. [Dell shop page, SE2726HGS](https://www.dell.com/en-us/shop/p/APD/210-BVNC/), read 2026-12-30.

**Read elsewhere**

- The menu has three settings: "Fast, Super Fast or Extreme". Extreme has two figures. 1 ms is what the setting can achieve, and 0.5 ms "is the minimum response time". It "may cause minor visual artifacts". [Dell SE2426HGS/SE2726HGS User's Guide, January 2026, a copy on a monitor shop's site](https://4k-monitors.ru/upload/iblock/de2/mznmcwirxqxdinuv20kdo61y80fwo9at.pdf), read 2026-12-30.
- The sister model SE2726HG, the same screen on a simpler stand, has an IPS panel lit from the edge, accepts 48 to 240 pictures a second, carries the same four times, and names 60 a second as the default over every socket. [Dell user's guide pages for the SE2726HG, a copy in a distributor's catalog](https://katalog.atcomp.cz/katalog/D-M-SE2726HG/se2726hg-monitor.pdf), read 2026-12-30.
- 5 ms in the standard setting and 0.5 ms in Extreme. The two models differ in the stand. [Gizmochina, Dell SE2726HGS and SE2726HG](https://www.gizmochina.com/2026/02/18/dell-se2726hgs-se2726hg-240hz-gaming-monitors/), read 2026-12-30.
- Hard-pushing settings often leave marks of their own in the picture, so they should be tried for each game. [Guru3D, two 27-inch 240 Hz IPS monitors](https://www.guru3d.com/story/dell-targets-esports-budgets-with-two-27inch-240-hz-ips-monitors/), read 2026-12-30.
- Pushed too hard, a point overshoots its final colour and comes back, which shows as a seam beside moving things, also called inverse ghosting. [Blur Busters, LCD overdrive artifacts](https://www.blurbusters.com/faq/lcd-overdrive-artifact), read 2026-12-31.
- The time a maker names is "only the best case". Other changes take longer. This was written about monitors in general. [TFTCentral, Response time](https://tftcentral.co.uk/articles/response_time), read 2026-12-31.

**Worked out from those**

- 1,000 ms divided by 240 is 4.17 ms for each picture. In a second a point turns for 240 × 3 = 720 ms with Super Fast, 240 with Extreme and 120 at Extreme's best. With Fast it would need 1,200, and there are only 1,000. In 4.17 of 5 ms it gets 83% of the way.

**Chosen for this example**

- Every point changes with every picture, which is the worst case, and it turns at an even speed. A real one starts fast and creeps to its end.
- The words for the shadow and the seam, which nobody measured for this twin, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec has a knob with four positions. The user's guide names three settings, Fast, Super Fast and Extreme, and gives Extreme two figures: 1 ms, and 0.5 ms as the least it reaches. The map has three, and 0.5 ms is Extreme on its best change. That also settles which name goes with which time.
- The guide was read in a copy on a shop's site, because Dell's own manual page for this model was not found. Only the shop vouches for the copy. Its names and times agree with Dell's own shop page.
- The setting that the monitor is delivered with is still open: the guide names no default.
- No measured times for this monitor were found, and the repo's own physics of turning crystals isn't ready to use, so the point turns at an even speed and the page says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a second has a thousand milliseconds on every step
- nothing is settled as soon as the turn takes longer than the picture
- fast is the only setting that fails at 240
- a lower rate always leaves more rest
- a still picture is settled at every setting

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
