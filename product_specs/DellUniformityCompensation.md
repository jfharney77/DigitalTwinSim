# Dell uniformity compensation: makes the screen even by darkening the good places, and does it by a chart from the factory that never grows older

- **Twin:** `DellUniformityCompensation` · **Family:** client · **Status:** proposed
- **Nearest twin:** `PhysicsDisplay` works out the lamps behind a screen. The spec for `DellUltraSharp32QDOLED` measures its own colours. The spec for `DellPremiumPanelExchange` is about one spot that is always lit. This one is about a screen on which nothing is broken and no place is quite like the next.

## The idea

A white page on a good monitor isn't white all over. In the middle it is a little brighter than at the edge, and one corner is perhaps a tenth darker. For writing nobody notices. Whoever cuts photographs notices, because they move a picture from the middle to the corner and it changes. So each of these monitors is measured in the factory, place by place, and gets a chart. With it the electronics can make up for the differences. But they can't make a dark corner brighter than its lamp allows. They can only make everything else darker, until it all matches the darkest place. So an even screen is a dimmer screen. And while it is switched on, the brightness knob is locked in some modes, since the chart is only right for the brightness at which it was made. So far that is an honest trade. The chart has one more property. It was made on one day. The lamps go on ageing, and they don't age alike. After some years the chart corrects differences that are gone and doesn't know those that have come.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The function adjusts the areas of the screen with respect to the centre, so that brightness and colour are even. The factory's setting is the default | read in Dell's U3219Q guide, summarised ([page 43](https://www.manualowl.com/m/Dell/U3219Q/Manual/590617?page=43)) |
| While it is on, brightness and contrast are locked in the modes Standard and Color Temp. | read in the same guide, and in the one for the U4021QW ([page 52](https://www.manualowl.com/m/Dell/U4021QW/Manual/639610?page=52)) |
| Dell advises leaving the brightness as it came. At another one the evenness can differ from the factory's report | read in both guides |
| It works by turning down the brighter places until they match the darkest one | written by a user in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/monitors/up2516d-weird-behaviour-at-75-contrast/647f66abf4ccf8a8de39aa1d)). Dell's guides don't say how |
| A screen needs about 20 minutes to settle after it has been switched on | read from Dell, summarised ([article 000129876](https://dell.com/support/kbdoc/en-us/000129876/troubleshooting-color-or-luminance-uniformity-on-flat-panel-monitors)) |
| That the factory's chart isn't made afresh as the lamps age | inferred, since no such step was read |
| Nine places with 100, 98, 97, 96, 95, 94, 93, 92 and 90 parts of light, and a middle that loses ten in some years | illustrative |

**Added up:** The nine places give 855 parts, and 45 are missing from 900. If all are turned down to 90, it is 810, and another 45 are gone. That is one part in nineteen of the light. If the middle later gives 90 and the chart still takes a tenth from it, it shows 81 beside eight places with 90.

## The picture

No address of a picture was seen. Use a drawing of a screen divided into nine fields. Do not copy anything.

## The map

The screen is divided into nine fields, and behind each stands a small lamp. **The lamps aren't equally strong, and on each stands its number: 100 in the middle, 90 at the lower right.** **In front of every lamp hangs a grey pane, and its thickness is written on a chart on the wall.** Before the weakest lamp hangs none. In front of the middle hangs the thickest. **With the panes all fields are alike, and all are as dark as the darkest.** On the chart stands a date. **Beside it is a knob for the brightness, and a small lock hangs on it.** Then the years pass. **The lamp in the middle gets weaker, and nobody changes the pane.** Now there is a dark spot in the middle, in the very place that was once the best. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `down-to-the-darkest`. **Ledger:** 900 parts of light, 100 for each of nine fields: shown, taken away by the panes, missing from the lamps. The total is 900 on every step.

| Step | What happens | Shown / taken away / missing | From the brightest to the darkest field |
|---|---|---|---|
| 1 | New, and the function is off | 855 / 0 / 45 | 10 |
| 2 | It is switched on | 810 / 45 / 45 | 0 |
| 3 | Somebody wants it brighter. The knob is locked | 810 / 45 / 45 | 0 |
| 4 | Some years later the middle has lost ten parts | 801 / 44 / 55 | 9 |
| 5 | The function is switched off again | 845 / 0 / 55 | 8 |

Step 2 makes the claim: the difference is gone, and as much light has been taken away as was missing. Step 3 is the cost that one feels at once. Step 5 is the odd one. On the old screen the uncorrected picture is brighter and also a little more even than the corrected one, because the correction was made for a screen that no longer exists.

## Components, builds and tour

- **Categories:** field, lamp, grey pane, chart, date, knob, lock, dark spot.
- **Builds:** Off. On, new. On, after some years.
- **Signature step:** `everything-as-dark-as-the-darkest`
- **Question:** A monitor's darkest corner reaches 90% of the middle. How does the function make the screen even? A: it makes the corner brighter. B: it makes the rest darker. C: it swaps the lamps. Answer: B.

## Tests that only this twin has

- The three figures add to 900 on every step.
- No field ever shows more with the function on than with it off.
- The panes are the same in the first year and in the last.
- With the function on and a new screen the difference is 0.

## Open questions

- Does Dell's function really only darken? A forum user says so, and it is how such things usually work. The guides speak of adjusting to the centre, which could mean something else.
- Which monitors sold today still have it? It was read for models from 2018 to 2021, and the guide page seen for the U2723QE doesn't mention it. The build must name a model.
- Can the owner make a new chart? Dell's colour software for the PremierColor models might do it. If so, step 4 has a remedy, and it belongs in the trace.
