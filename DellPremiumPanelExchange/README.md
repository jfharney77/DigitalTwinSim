# DellPremiumPanelExchange

A twin of Dell Premium Panel Exchange. Its one idea: **A promise that changes a monitor for a single dot that is always lit and keeps one with several that are always dark: it counts what a fault does to the eye.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPremiumPanelExchange.md`](../product_specs/DellPremiumPanelExchange.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPremiumPanelExchange        # backend :8384, frontend :5557
```

Trace endpoint: `GET /api/one-dot` (7 steps, the last 5 of them the act, `one-dot`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-lit-dot-goes-back` (`#tour/one-lit-dot-goes-back`); the beat before it, `cheaper-list`, carries the question.

## The act

What became of the 100 monitors, in monitors. The rows add to the last column on every step.

| Step | Label | Without a fault | Kept, with a fault | Exchanged | All monitors |
|---|---|---|---|---|---|
| 2 | 100 monitors are unpacked | 94 | 6 | 0 | 100 |
| 3 | The list for the cheaper series | 94 | 5 | 1 | 100 |
| 4 | The better list: one lit lamp is enough | 94 | 4 | 2 | 100 |
| 5 | A lit speck in the third year | 93 | 4 | 3 | 100 |
| 6 | A dark speck in the same year | 92 | 5 | 3 | 100 |

Under the map the reader sets "Dell's list for" (4 choices) and "Always lit" (5 choices) and "Always dark" (7 choices). The page looks up one of 140 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Premium Panel Exchange allows no lamp that is always lit, for the whole warranty, a longer one that was bought included. [Dell, Display Pixel Guidelines](https://www.dell.com/support/kbdoc/en-us/000126004), read 2026-12-30.
- Most of these monitors may have up to 5 lamps that are always dark. Two large Alienware models, AW5520QF and AW3926QW, may have up to 12. [Dell, Display Pixel Guidelines](https://www.dell.com/support/kbdoc/en-us/000126004), read 2026-12-30.
- Covered: UltraSharp, Dell Pro P except P1424H and P1425, the Dell S series from 2020 on, the G series and most Alienware monitors. [Dell, Display Pixel Guidelines](https://www.dell.com/support/kbdoc/en-us/000126004), read 2026-12-30.
- Not covered: the SE, IN and Dell Pro E series, where up to 5 lamps may be always lit and up to 5 always dark, 5 in all. In the D series and on the largest screens 5 may be lit and more may be dark. [Dell, Display Pixel Guidelines](https://www.dell.com/support/kbdoc/en-us/000126004), read 2026-12-30.
- Alienware AW2526HL and AW2726DL may have 2 lit lamps, 5 faults in all. The article also lists these two as covered, and AW5520QF as not covered, so ask Dell before relying on it for one of the three. [Dell, Display Pixel Guidelines](https://www.dell.com/support/kbdoc/en-us/000126004), read 2026-12-30.
- Laptop screens of 1,600 by 900 and up may have no lit lamp and up to 5 dark ones. Screens of 1,366 by 768 or less may have 2 lit ones. [Dell, Display Pixel Guidelines](https://www.dell.com/support/kbdoc/en-us/000126004), read 2026-12-30.
- Partial faults, smaller than half a lamp, aren't counted. [Dell, Display Pixel Guidelines](https://www.dell.com/support/kbdoc/en-us/000126004), read 2026-12-30.
- The exchange is free during the limited hardware warranty and isn't a service sold separately. Under Advanced Exchange a replacement is often sent within one to two business days. The page doesn't say whether it is new or repaired. [Dell Monitor Support Services](https://www.dell.com/support/contents/article/warranty/dell-monitor-support-services), read 2026-12-30.
- In 2008 a moderator in Dell's forum wrote that the promise didn't hold for monitors whose name begins with S, V or E. [Dell Community, Premium Panel Guarantee](https://www.dell.com/community/Monitors/Premium-Panel-Guarantee/td-p/2860511), read 2026-12-30.

**Worked out from those**

- 3,840 by 2,160 is 8,294,400 pixels. With three lamps in each that is 24,883,200, and five of them are one in about five million.

**Chosen for this example**

- Of 100 new monitors one has a lit lamp, four have 2 dark ones and one has 6. How many really have a fault isn't published. The replacements are taken to be without a fault. The two customers on the use-case page are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec doubted which list the AW5520QF follows. Read again, Dell's article still says both: it names the model among those not covered and gives it a line of 0 lit and 12 dark in the covered table. The twin shows the line and tells the reader to ask.
- The same article is also unclear about AW2526HL and AW2726DL, which it lists as covered and allows 2 lit lamps. The spec didn't have this; the twin offers it as a list of its own.
- Whether the replacement is new or repaired stays open. Two of Dell's pages were read and neither says.
- The panel asks about one monitor with the reader's own faults, because that is the question a buyer has. That monitor takes a place among the 100 of the story, so both count the same things.
- The map has no white, so the white page is drawn in light blue, and the text says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the story has the numbers of the spec
- the figures add to 100 on every step
- on the better list no monitor with a lit lamp is kept
- never for five dark ones and always for six
- the cheaper list never exchanges more
- a 4k screen has almost 25 million lamps
- the two drawings show as many faults as they say

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
