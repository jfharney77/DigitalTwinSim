# DellProRugged12Tablet

A twin of the Dell Pro Rugged 12 Tablet, model RA02260: a 12-inch IP66 tablet with a 1,200-nit touch screen and an Intel Core Ultra 200V processor.

The one idea: **a device sealed against dust and water jets sheds every watt through its outer surface, so in the sun the processor, the backlight and the sunlight on its face share one heat budget.** The trace follows a field afternoon in five stretches: in the truck, in the shade, in direct sun at 35 °C, through a rain shower, and back to the truck. In the shade nothing binds. In the sun the shell reaches the skin limit and a policy decides what gives: under **screen-first** the panel keeps the 1,149 nits readability needs and the processor drops from 12 W to about 8.2 W; under **clock-first** the processor keeps 12 W and the screen dims to about 520 nits, an ambient contrast ratio of 1.9.

Family: client. Trace endpoint: `GET /api/shift` (`?scenario=screen-first` is the default, `?scenario=clock-first` the other policy; `GET /api/scenarios` lists both). Tour signature step: `the-sun-takes-a-share`. The physics is worked by hand in [`MODEL.md`](MODEL.md).

## Turn it out of the sun

On the trace page's sun stretch a side view lets the reader tilt the tablet (drag, slider with 5-degree arrow keys, or buttons). `GET /api/sun?angle=0..80&policy=&direct=` re-settles that stretch with `direct x cos(angle)` W/m² on the face; `GET /api/shift` is unchanged.

- In clear sun (1,000 W/m², the default) the trace's 500 W/m² is the face **60 degrees** off square-on. Both floors hold the shell from about 52 degrees; the skin limit releases at about **65 degrees**, 5 more than the trace holds it. Square-on the shell is 53.6 °C, reported as over the limit.
- With a 500 W/m² sun met square-on (the trace's figure read the other way) the release is at about **32 degrees**. The trace fixes only the watts on the face, so which of the two readings applies depends on the sun, and the UI offers both.

Only direct sun is modelled. Sky light and ground reflection do not fall with the cosine, so the real release angle is larger. Lux and face absorptance are held fixed against tilt; real glass reflects more at grazing incidence (so it would absorb less there) and tilting changes the glare. The slider stops at 80 degrees. The absorptance, sun strength, convection and 48 °C limit are estimates, so the angles are too.

## Start it

```bash
scripts/dev.sh DellProRugged12Tablet        # backend :8132, frontend :5305
```

## Invariants

Each is a test in `backend/tests/`, recomputed from the trace's own numbers.

- **The heat balance closes on every stretch:** heat in is the sum of sun, processor, backlight and platform, and convection plus radiation at the reported shell temperature equals it to 1 µW.
- **Brightness given ≤ brightness wanted ≤ 1,200 nits**, and the reported contrast ratio is the formula's.
- **The shell never passes the skin limit.**
- **The battery falls monotonically** with no charger, and the energy total is the sum of each stretch's watts times its time.
- **Every stretch lasts at least three shell time constants**, so reporting steady states is honest.
- **Shade, cab and rain bind nothing** at the default workload.
- **In direct sun the skin binds under both policies**, the sun puts tens of watts on the face (more than the processor asks for), and the two policies give up different things: screen-first keeps a readable screen and cuts watts (never below Intel's 8 W minimum assured power), clock-first keeps the watts and the screen is no longer readable. Both spend the same shell budget.
- **The hero number is recomputed**: processor watts in the sun equal what the shell sheds at the skin limit less the sun, the platform and the backlight.
- **The junction never binds** on the default workload; the die is the shell plus 2 K/W times the processor's watts.
- **The tilt:** the release angle is found by bisection (31.8 degrees at 500 W/m², 64.8 at 1,000); there nothing is given up under either policy; cos 60 at 1,000 equals 0 degrees at 500; tilting away never heats the shell.
- **`MODEL.md`'s hand-computed steady state** (shade: 16.19 W gives 30.07 °C) matches the engine to 0.1 °C.
- **Every constant names a source**, and the ones not marked estimated name dell.com, intel.com, CODATA or a computation.
- The shared trace, tour, leveling and viz invariants, and a pinned digest of every route.

## What is sourced, what is estimated, and what is not published

Read on 2026-12-10; `sources.json` records how each page was read.

**From dell.com** (UK product page, configured RA02260): Intel Core Ultra 5 236V vPro, 8 cores, up to 4.7 GHz, 40 TOPS NPU; the Core Ultra 7 266V option listed at 17 W; 12-inch FHD+ touch, WVA, 60 Hz, 1,200 nits, anti-glare, stylus; 2-cell 35.6 Wh battery with a second 2-cell 35.6 Wh battery as an option (the default fills the second position with a cover); 29.60 x 301.00 x 208.00 mm; from 1.31 kg; two Thunderbolt 4, one USB 3.2 Gen 1 with PowerShare, a headset jack, and optional top and side bays. **Dell's page does not list** the IP rating, MIL-STD testing, drop height, operating temperature or the cooling.

**From reviews:** IP66 and MIL-STD-810H, 4-foot drops, -29 to 63 °C operating, two hot-swappable 35.6 Wh packs, a blower fan "sealed off from the rest of the system" (ServeTheHome); 1920 x 1200 and 13 h 14 min in PCMark 10 Modern Office (StorageReview).

**From Intel** (Core Ultra 5 236V page): 17 W processor base power, 37 W maximum turbo power, 8 W minimum assured power, 2.1 GHz performance-core base frequency, 100 °C maximum operating temperature (used as the junction limit).

**Estimates, labelled `estimated=True` in `backend/app/constants.py`:** emissivity 0.9; face absorptance 0.8; face irradiance 500 W/m² as held (square-on clear sun is closer to 1,000); convection 10 W/m²K in still cab air (raised for the sealed blower), 15 in a breeze, 30 in rain; skin limit 48 °C (the TS1-class figure commonly quoted for plastic touched over a minute; the IEC 62368-1 table was not read); die-to-shell 2 K/W; shell heat capacity 900 J/(kg·K); panel efficacy 22 lm/W; front reflectance 1.8%; native contrast 1,000:1; readability threshold ACR 3; comfort floor 200 nits. **Illustrative:** the workload (12 W processor, 3 W platform), the stretches' temperatures, light and minutes, and the clock (Intel's 2.1 GHz base scaled by the cube root of power).

**Not published, and not claimed:** which way Dell's firmware trades brightness against clock (the twin shows both), Dell's thermal limits for the shell, and how the blower's channel is laid out.

## Deviations from the spec (DCI-072)

- The spec assumed the cooling might be fanless. ServeTheHome reports a sealed blower, so the twin keeps the surface-budget model and folds the blower into the effective convection coefficient; it does not model an external air channel, because no source describes one.
- The spec named the directory `DellProRugged12Tablet`; kept.
- The sun is 500 W/m² on the face as held, not the ~1,000 W/m² of square-on clear sun: at 1,000 W/m² and 35 °C the twin's shell is past the 48 °C limit from sunlight alone, before anything is switched on. That is a real finding about sealed devices in full sun, kept out of the default trace because no policy can answer it (the tilt control shows it).
- No labs or Explain entries yet; scenarios are the two policies.
- The secondary battery is in the default shift (71.2 Wh): its capacity is on Dell's page and its hot-swap in both reviews.

## What the model does not capture

One lumped shell, so no hot spot under the processor; no transient within a stretch; light leaving the panel is counted as heat; the radiant surround is the air temperature (a clear sky is colder); no battery heat or charging; no 5G modem load.
