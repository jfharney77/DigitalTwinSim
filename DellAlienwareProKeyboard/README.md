# DellAlienwareProKeyboard

A twin of Alienware Pro Wireless Gaming Keyboard. Its one idea: **A wireless keyboard that runs 798 hours with its lights off and 72 with them on, by Dell's figures: about nine tenths of the battery goes into being looked at.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAlienwareProKeyboard.md`](../product_specs/DellAlienwareProKeyboard.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAlienwareProKeyboard        # backend :8311, frontend :5484
```

Trace endpoint: `GET /api/play` (7 steps, the last 5 of them the act, `play`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-wide-pipe-is-the-light` (`#tour/the-wide-pipe-is-the-light`); the beat before it, `two-pipes`, carries the question.

## The act

Where a full battery goes, in % of a charge. The rows add to the last column on every step.

| Step | Label | Radio and keys | Light | Still in the battery | One charge |
|---|---|---|---|---|---|
| 2 | A week with the lights on | 5 | 50.6 | 44.4 | 100 |
| 3 | The same week in the dark | 5 | 0 | 95 | 100 |
| 4 | In the dark, over Bluetooth | 2.2 | 0 | 97.8 | 100 |
| 5 | As bright as it goes | 3.8 | 96.2 | 0 | 100 |
| 6 | Lights only while you type | 5 | 25.3 | 69.7 | 100 |

Under the map the reader sets "Lights" (3 choices) and "Hours before you charge" (8 choices) and "Lights out while your hands are away" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Up to 72 hours of battery life with the default lighting and up to 798 hours with RGB off over a 2.4GHz connection." RGB is the name for the coloured lights. [Alienware Pro Wireless Gaming Keyboard, Dell's British shop](https://www.dell.com/en-uk/shop/aw-pro-wl-gaming-kbd/apd/545-BBFQ/pc-accessories), read 2026-12-30.
- Up to 1,800 hours over Bluetooth with the lights off. A table on the same page says 2 months, which is a little less. [Alienware Pro Wireless Gaming Keyboard, Dell's British shop](https://www.dell.com/en-uk/shop/aw-pro-wl-gaming-kbd/apd/545-BBFQ/pc-accessories), read 2026-12-30.
- The lights have 10 steps of brightness, and the keyboard is delivered at step 5. Over Bluetooth it can switch between three devices. [Alienware Pro Wireless Gaming Keyboard, Usage and Troubleshooting Guide](https://www.dell.com/support/kbdoc/en-ca/000221444/alienware-pro-wireless-gaming-keyboard-usage-and-troubleing-guide?lang=en), read 2026-12-30.
- It can be used by radio at 2.4 GHz, over Bluetooth or on a USB cable. The battery charges at 2.5 to 7.5 W. It cost £188.41 with tax in Britain in late December. [Alienware Pro Wireless Gaming Keyboard, Dell's British shop](https://www.dell.com/en-uk/shop/aw-pro-wl-gaming-kbd/apd/545-BBFQ/pc-accessories), read 2026-12-30.
- By radio and on the cable it reports to the computer 1,000 times a second. [Alienware Pro Wireless Gaming Keyboard, Dell's British shop](https://www.dell.com/en-uk/shop/aw-pro-wl-gaming-kbd/apd/545-BBFQ/pc-accessories), read 2026-12-30.
- An office keyboard of Dell's, in the set KM5221W, runs for up to 36 months on two AAA cells. [Dell Pro Wireless Keyboard and Mouse KM5221W data sheet](https://www.delltechnologies.com/asset/en-in/products/electronics-and-accessories/technical-support/dell-pro-wireless-keyboard-and-mouse-km5221w-data-sheet.pdf), read 2026-12-31.

**Read elsewhere**

- About 30 hours at full brightness and about 65 to 70 at half, over 2.4 GHz. Charging takes 2 to 3 hours. The lights go out after a while without typing, as delivered. [TechPowerUp, review of the Alienware Pro Wireless keyboard](https://techpowerup.com/review/alienware-pro-wireless-gaming-keyboard/6.html), read 2026-12-30.
- The 72 hours are at half brightness. [Reviewed, Alienware Pro Wireless Gaming Keyboard](https://reviewed.com/gaming/content/alienware-pro-wireless-gaming-keyboard-review), read 2026-12-30.
- Over Bluetooth with lights the reviewer expects about 40 hours at full brightness and nearly 100 at half. That is more than this twin's sum would give, so the twin gives no figure for lights over Bluetooth. [TechPowerUp, review of the Alienware Pro Wireless keyboard](https://techpowerup.com/review/alienware-pro-wireless-gaming-keyboard/6.html), read 2026-12-30.
- Bluetooth reports to the computer at most 125 times a second. A 2.4 GHz radio can do up to 8,000. [KeebsForAll, 2.4 GHz wireless protocols](https://keebsforall.com/en-ca/blog/2-4ghz-wireless-protocols-what-you-need-to-know), read 2026-12-31.

**Worked out from those**

- An hour with the lights takes 1/72 of the battery and an hour without takes 1/798. The difference is the light. In 40 hours that is 55.6% against 5.0%, so 50.6% went into light: 91% of all that was used. This assumes that radio and keys take the same with the lights on. How large the battery is was not found, and the sum doesn't need it.

**Chosen for this example**

- 40 hours of play in a week, and lights that are out for half of the time.
- The two people on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature step is the week with the lights on, where the wide pipe can be seen, and not the week without them. So the spec's question can be asked before the picture answers it. Switching the lights off is the next step.
- That the lights go out by themselves is settled: a review says that the keyboard is delivered that way. After how many minutes was not found.
- The panel for your own numbers leaves out Bluetooth, because the review's figures for lights over Bluetooth don't agree with the sum.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for one charge
- the counts of the act
- dells run times come back out
- nine tenths go into light
- the light never changes what radio and keys take
- more light never lasts longer

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
