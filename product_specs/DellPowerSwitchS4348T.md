# PowerSwitch S4348T-ON: keeps the copper that is already in the walls, and pays for it in watts at every plug

- **Twin:** [`DellPowerSwitchS4348T/`](../DellPowerSwitchS4348T/README.md) · **Family:** network · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS3248T` has 48 copper ports as well and runs out of them before it runs out of speed. `DellPowerSwitchN2248PX` counts watts that go out to the devices. Here the watts stay in the switch, and they are the price of a cable that nobody has to pull.

## The idea

An office wants ten times the speed. The usual way there is glass fibre, which means new cables, new plugs and small optical parts at both ends. In the walls lie 48 copper cables with the ordinary clip-in plug, paid for years ago. This switch uses them. That is harder than it sounds, because at ten gigabits the signal arrives as a whisper among its own echoes, and a chip at each end has to work hard to make it out again. The work takes power, all day, at every plug. Dell sells the same switch for fibre, and the copper one needs nearly twice as much in ordinary use. It also depends on what lies in the wall. A good cable carries the full speed to the end of the corridor, a middling one half as far, and an old one falls back to something slower.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 48 copper ports at 10 Gb/s and 6 ports at 100 Gb/s in one rack unit. Its sister, the S4348F-ON, has 48 fibre ports instead | read from Dell, summarised ([specifications](https://www.dell.com/support/manuals/en-us/networking-s4348ft-on/s4300_on_warnings_pub)) |
| In ordinary use, at half load and 25 °C: 222 W for copper, 119 W for fibre | read from the same page |
| At most: 393 W for copper, 362 W for fibre | read from the same page |
| The page's heat figures, 289 W and 316 W, are the other way round | read from the same page. They don't fit the watts, so the twin leaves them out |
| Copper ports take about 1.5 to 4 W each, depending on length, and fibre-type ports less than 1 W | read at a cable maker, summarised ([Belden, 2013](https://cn.belden.com/blog/sfp-10gbaset-face-off)) |
| A copper link takes about 2.6 microseconds and a fibre-type one about 0.3 | read from the same article, from 2013 |
| 100 m on Cat 6A cable | read from the same article |
| Up to 55 m on Cat 6, and nothing promised on Cat 5e | from memory |
| The ports can also run at lower speeds. "In most implementations" also at 5 and 2.5 Gb/s | read at a shop, summarised ([Enterasource](https://enterasource.com/dell-powerswitch-s4348t-on-switch)). To check with Dell before building |
| 48 cables in a building: 30 of Cat 6A, 12 of Cat 6, 6 of Cat 5e | illustrative |

**Added up:** 222 less 119 is 103 W, or a little over 2 W for each of 48 ports. Over a year that is about 900 kWh. Of the 48 cables 36 are good enough for full speed, namely 30 of Cat 6A and the 6 shorter ones of Cat 6. 36 + 12 = 48.

## The picture

- **Front view, from Dell's product page:** [the switch](https://i.dell.com/is/image/DellContent/content/dam/images/products/networking/s-series/s4348t-on/powerswitch-s4348t-on-lf.psd?fmt=jpg&wid=3380&hei=560).

The address comes from Dell's page; the picture was not looked at. Pair the rows of plugs with the cables in the map. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The switch lies at the bottom, and above it stands a cut through an office on three floors. **Copper cables run up inside the walls, in three shades for three qualities, and each ends at a socket under a desk.** At the bottom of each cable sits a small chip with a glow. **The longer the cable, the brighter the glow.** On the right lies the sister switch, dark and cool, with fibre in rolls beside it that nobody has pulled yet. A meter in the corner shows the watts of both. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `cabling`. **Ledger:** the 48 desks and machines: full speed on the old cable, slower on the old cable, on a new cable. The total is 48 on every step.

| Step | What happens | Full speed / slower / new cable | Watts |
|---|---|---|---|
| 1 | The fibre switch. Every place needs a new cable | 0 / 0 / 48 | 119 |
| 2 | The copper switch on what is in the walls | 36 / 12 / 0 | 222 |
| 3 | Half of the 36 computers have no ten-gigabit socket themselves | 18 / 30 / 0 | 222 |
| 4 | Those computers are replaced, and the 6 worst cables too | 36 / 6 / 6 | 222 |
| 5 | Four storage machines, for which microseconds count, leave for a fibre switch | 32 / 6 / 10 | 222 |

Step 2 makes the claim: 36 places at full speed and not one hole drilled. The cost is in the last column, 103 W more in every hour of the year. In steps 3 and 5 the same figure is used because no other was read. It would really be a little lower. The fibre switch of step 5 takes watts of its own, which aren't in the column.

## Components, builds and tour

- **Categories:** copper ports, chips behind them, uplinks, cables by quality, length, sockets, fans, power supplies, the sister switch.
- **Builds:** A listed building in which nobody may drill. A new data hall, where the cables have to be bought anyway and fibre is the better choice.
- **Signature step:** `no-hole-drilled`
- **Question:** Your walls are full of good copper. What does the copper switch cost you that the fibre one doesn't? A: speed at every desk. B: about 100 W day and night. C: new cables. Answer: B.

## Tests that only this twin has

- The three figures add to 48 on every step.
- A cable never carries more than its quality and length allow.
- With both switches at the same load, copper never takes less power.
- A new cable is counted once and never turns back into an old one.

## Open questions

- Which lower speeds does Dell support on this model? The page read for it named none.
- What does the switch take when half of its ports run slower? No figure was read.
- The two sheets don't agree on heat. Dell should say which figure belongs to which model.
