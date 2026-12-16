# Dell14S: Dell 14S and 16S, a battery-life figure is a wattage

A twin of the **Dell 14S (DS14260)** and **Dell 16S (DS16260)**, launched on
Dell's blog on 14 May 2026. Both carry a 3-cell 70 Wh battery. Dell quotes three
battery times for each, and since the energy is fixed every one is an average
draw: 70 Wh divided by the hours. Built from
`duet_claw_improvements/DCI-207`.

Backend 8143, frontend 5316 (`scripts/dev.sh Dell14S`). Pages: the day
(`#config=ds16260-322-oled-300`, `#phase=streaming`), `#compare`, `#compare/mix`, `#anatomy`,
`#components`, `#usecases`, `#tour` (signature step `one-pack-six-wattages`).

## The six claims

All six footnotes name FHD, Intel Graphics, 150 nits, wireless on, April 2026.

| Machine | Claim | Hours | Watts | Tested on |
|---|---|---|---|---|
| 14S | productivity (MobileMark 30) | 24 | 2.92 | Core Ultra 9 386H, 32 GB, 1 TB |
| 14S | Netflix streaming | 18 | 3.89 | Core Ultra 7 355, 16 GB, 512 GB |
| 14S | local video | 39 | 1.79 | Core Ultra 7 355, 16 GB, 1 TB |
| 16S | productivity (MobileMark 30) | 14 | 5.00 | Core Ultra 5 322, 16 GB, 512 GB |
| 16S | Netflix streaming | 26 | 2.69 | Core Ultra 7 355, 16 GB, 1 TB |
| 16S | local video | 29 | 2.41 | Core Ultra 7 355, 16 GB, 1 TB |

## A mix of work (TI-004)

`#compare/mix`, `GET /api/mix`. Shares are shares of time and the pack is spent
in watts, so a mix lasts `70 / sum(share_i * watts_i)` hours, which is never
more than the average of the hours. Equal thirds is 24.4 h on the 14S (plain
average 27) and 20.8 h on the 16S (plain average 23). "Dell's figures only"
uses the claim hours and no estimate; "My screen" adds the estimated panel to
each claim's remainder. The second question, "I need H hours", gives the
productivity shares that reach H with the streaming to video split held. On the
14S productivity is lighter than streaming, so that answer can be a minimum
rather than a maximum. A mix draws on tests with different processors, memory
and drives, so it describes no unit that shipped, and the panel's first line
says so. The sliders compute in `frontend/src/mix.ts`, which mirrors
`power.py`; `npm test` and `tests/test_mix.py` pin the same figures.

The blog footnotes were read again on 2026-12-12: 150 nits, wireless on, FHD.
None says whether a test ran from full to shutdown or kept a reserve.

## What the model can and cannot say

`P = P_platform(workload, processor) + P_panel(panel, nits, picture level)`.
No Dell page gives a panel power, so the panel coefficients are estimates (LCD
0.117 W per square metre per nit; OLED 0.234 at full white times a picture
level). The platform figure of a tested configuration is its claim minus the
estimated panel, so **the day reproduces the six claims by construction**, which
is not evidence for the estimate.

One platform figure per workload and processor, shared by the two sizes, does
**not** reproduce them: streaming is off by -19% (14S) and +28% (16S), local
video by +9% and -7%. Streaming over productivity is 0.75 on the 14S and 1.86 on
the 16S. The two ratios are 2.48 times apart: 1.44 from streaming, where the
processor, resolution and brightness named are the same and the larger screen
lasts longer, and 1.71 from productivity, where the processor differs (386H
against 322). The twin names those differences and says it cannot derive the
direction from them. Screen area alone cannot carry the 0.62 W video gap: it
would need the 14S panel to draw 2.02 W of a 1.79 W total.

## Sourced, estimated, unpublished

- Dell (read 2026-12-11 through a page reader): the pack, the six claims and
  their footnote configurations, prices, weights, sizes, ports, panel options,
  processor names.
- Estimates: panel coefficients, picture levels, boot, call and sleep watts, the
  day's durations, which part of the schematic sits where, and any stretch
  marked "borrowed" (another processor's claim figure on the same laptop).
- Not published on the pages read: adapter wattage, processor power limits,
  panel power, and whether each test's FHD panel was LCD or OLED.

## Invariants (tests)

Claim watts times hours is 70; drawn plus remaining is 70 Wh on every step of
all 16 configurations; every claim is reproduced within 2% at its own
configuration; the shared model misses both film workloads by more than 2%; an
LCD ignores the picture and an OLED does not; engine and power model are pure.

## Sources

- https://www.dell.com/en-us/blog/slim-stylish-superpowered-meet-the-new-dell-14s-and-dell-16s/ (read 2026-12-11)
- https://www.dell.com/en-us/shop/dell-laptops/spd/dell14sds14260 (read 2026-12-11)
- https://www.dell.com/en-us/shop/cty/pdp/spd/dell-ds16260-laptop (read 2026-12-11)

## Photos

None. No openly licensed photograph was searched for in this build.
