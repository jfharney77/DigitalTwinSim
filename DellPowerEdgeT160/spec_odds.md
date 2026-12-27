# The odds behind the scripted year (DCI-368)

The model behind `backend/app/odds.py` and `GET /api/odds`: the inputs, the
derivation, the results, how they were checked, and where they differ from the
catalog spec. Every number is pinned in `backend/tests/test_odds.py` and
recomputed by `tools/t160_odds_tables.py`, which shares no code with the
backend.

The year's trace is one script: the supply fails at 2 pm on a weekday and a
part arrives 23 hours later. This model keeps that script as the story and
puts a distribution beside it. Nothing in `/api/office` changed.

## Inputs

Every input but one is an estimate. `ODDS_CONSTANTS` carries each with its flag.

| Input | Value | From |
|---|---|---|
| Fault time | uniform over the 168 hours of a week | assumption |
| Request cut-off | 17:00 on a working day; later, or a weekend, is the next working day's request | estimate |
| Part arrives | 13:00 on the working day after the request day | estimate |
| Office staffed | 08:00 to 17:00, Monday to Friday; no public holidays | estimate |
| Four-hour service | 4 h at any hour of the week | estimate (the engine's figure) |
| Supply failures | 1.0% a year at 22 °C | estimate |
| Processor failures | 0.1% a year | estimate |
| System board failures | 0.5% a year | estimate |
| Drive failures | 1.5% a year each | estimate; Backblaze's fleet is 1.41% lifetime (read 2026-12-18), shown beside it |
| Closet | 300 h a year at 38 °C against 22 °C | estimate; the two temperatures are the engine's |
| Rate per 10 °C | x2, supply only | rule of thumb |
| Work once the part is there | supply 1 h, processor 1 h, board 2 h, cabled drive 0.5 h, restore 6 h, rebuild 6 h, move to a second server 2 h | estimates; all but the board and processor are the engine's |
| Unreadable sector | 1 per 10^14 bits (desktop class), 1 per 10^15 (enterprise class) | usual datasheet lines; no datasheet read |

Read on 2026-12-18:

- Dell's T160 Technical Guide (mirror): "Onsite response service levels 4 hour
  or Next Business Day options". It gives no cut-off and no arrival time, so
  the whole calendar is the twin's.
- Backblaze Drive Stats
  (<https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data>):
  annualized failure rate 1.30% for Q3 2026, 1.36% for 2025, 1.41% lifetime.
  That is a data-centre fleet, so it is shown for comparison and the 1.5%
  estimate is what the arithmetic uses.

Not read: any Dell failure rate or MTBF for the supply, the board or the
processor; a ProSupport service description with a cut-off; a drive datasheet.

## The wait, exactly

Let `t` be the hour of the week the fault lands in, from Monday 00:00. Under
next business day the part's arrival hour `A` is constant between one cut-off
and the next, so the wait is `A − t`: a straight line falling one hour per
hour, with a jump up at each cut-off. Seven days give twelve such pieces (two
on each working day, one on each weekend day).

| Fault lands | Part arrives | Wait |
|---|---|---|
| Mon to Thu, 00:00 to 17:00 | next day 13:00 | 37 falling to 20 h |
| Mon to Wed, 17:00 to 24:00 | two days on, 13:00 | 44 falling to 37 h |
| Thu 17:00 to 24:00 | Monday 13:00 | 92 falling to 85 h |
| Fri 00:00 to 17:00 | Monday 13:00 | 85 falling to 68 h |
| Fri 17:00 to 24:00 | Tuesday 13:00 | 92 falling to 85 h |
| Saturday | Tuesday 13:00 | 85 falling to 61 h |
| Sunday | Tuesday 13:00 | 61 falling to 37 h |

The mean is the integral over the pieces divided by 168. Each piece
contributes its length times the wait at its middle:

    4·17·28.5 + 3·7·40.5 + 7·88.5 + 17·76.5 + 7·88.5 + 24·73 + 24·49 = 8,256
    8,256 / 168 = 344/7 = 49.142857 h

The share of faults waiting longer than `x` is the total length of
`{t : A − t > x}`, again piece by piece. Only faults between 14:00 and 17:00,
Monday to Thursday, wait 23 hours or less: 12 hours of 168, so
P(wait > 23 h) = 13/14. The median is found on the piecewise-linear
distribution function and is exactly 41 h.

Waiting for somebody in the office is zero during the 45 staffed hours. A
weekday night is 15 hours with a mean wait of 7.5; Friday 17:00 to Monday 08:00
is 63 hours with a mean of 31.5:

    (4·15·7.5 + 63·31.5) / 168 = 2,434.5 / 168 = 1623/112 = 14.4911 h

The backend holds these as `fractions.Fraction`, so the figures are exact
before they are rounded for the wire.

| Clock | Mean | Median | Range | > 23 h | > 24 h | > 48 h |
|---|---|---|---|---|---|---|
| Next business day | 49.14 h | 41.0 h | 20 to 92 h | 92.86% | 90.48% | 40.48% |
| Somebody in the office | 14.49 h | 7.8 h | 0 to 63 h | 23.81% | 23.21% | 8.93% |
| Four-hour | 4 h | 4 h | 4 h | 0 | 0 | 0 |

## Rates

A part fails as a Poisson process at its yearly rate. The supply's rate is
raised for the closet's hot hours: 2^((38 − 22)/10) = 3.03 for 300 hours,

    (8,460 + 300 · 3.03) / 8,760 = 1.0696

so 1.07% a year. The class a box was ordered for changes its rating, not the
air, so the A4 build has the same factor.

## Which clock each part waits on

| Policy | Supply | Processor, board | Lone drive |
|---|---|---|---|
| Next business day | courier | courier | courier, then swap and restore |
| Four-hour | 4 h | 4 h | 4 h, then swap and restore |
| Spare supply on the shelf | somebody in the office | courier | courier |
| Second T160 standing by | somebody in the office, then a 2 h move | the same | the same |

The single points are the engine's `exposed_points(build)` with the system
board added. A mirrored drive is not one: its failure costs a planned half
hour, counted apart.

## Expected hours and the tail

    E[unplanned hours a year] = Σ_parts rate × (mean wait + hours after it)
    rate of long outages      = Σ_parts rate × P(wait + hours after it > 24)
    P(a long outage in Y years) = 1 − exp(−Y × rate of long outages)

The second line is Poisson thinning: each fault is long or not independently
of the others, by where in the week it lands.

| Build | Faults a year | Expected unplanned h/yr | Planned h/yr | Outage > 24 h, 1 yr | 5 yr |
|---|---|---|---|---|---|
| Mirror, four-hour on-site | 0.0167 | 0.088 | 0.015 | 0 | 0 |
| Two T160s, one standing by | 0.0167 | 0.275 | 0.015 | 0.407% | 2.017% |
| Mirror, spare supply on the shelf | 0.0167 | 0.472 | 0.015 | 0.820% | 4.035% |
| Everything that can be doubled | 0.0167 | 0.472 | 0.015 | 0.820% | 4.035% |
| Mirror, next business day (traced) | 0.0167 | 0.842 | 0.015 | 1.550% | 7.514% |
| Ordered for the closet (A4) | 0.0167 | 0.842 | 0.015 | 1.550% | 7.514% |
| One drive, next business day | 0.0317 | 1.677 | 0 | 3.016% | 14.197% |

The page ranks the builds by the five-year column. Expected hours are under
two for every build, which is why they are not the headline. The order of the
policies comes from which hours of the week each covers, and
`test_the_ranking_does_not_depend_on_the_rates` halves and triples each rate
to show it holds.

Left out, with its size: two or more faults in one year (0.014% for the traced
build, 0.049% for one drive) is the ceiling on what overlapping outages could
add in a year. Over five years the seeded histories below show two or more
faults in 0.35% of them for the traced build, and the tail still agrees,
because one long outage is already counted whether or not another follows.

## The mirror

After a drive fails the mirror has one copy until the rebuild ends:
49.14 + 0.5 + 6 = 55.64 h on average.

- The survivor fails in that window: 1 − exp(−0.015 × 55.64 / 8,760) =
  95.3 in a million for each first failure, 2.86 in a million a year.
- An unreadable sector while the rebuild reads the whole survivor:
  1 − exp(−bits × rate), with 8 × 10^12 bits to a terabyte.

| Drive | 1 in 10^14 | 1 in 10^15 |
|---|---|---|
| 2 TB | 14.79% | 1.59% |
| 4 TB | 27.39% | 3.15% |
| 8 TB | 47.27% | 6.20% |

A specification rate is a ceiling, and the page says "at most". The ordering
is what the twin claims: an unreadable sector outweighs a second failure by a
factor of about 170 (2 TB, enterprise class) to 5,000 (8 TB, desktop class). What S160 does when it meets one during a rebuild was
not read from any Dell document.

## How it was checked

`tools/t160_odds_tables.py` shares no code with the backend and reaches the
same figures three ways.

1. **Enumeration.** A fault in the middle of each of the week's 10,080
   minutes, the calendar walked day by day, the on-site wait found by
   stepping forward a minute at a time. Means and every share at a whole-hour
   threshold equal the closed form exactly (`344/7`, `1623/112`, `13/14`);
   the shortest and longest waits are within half a minute and the median
   within a minute.
2. **Seeded Monte Carlo over fault times** (`random.Random(368)`, 10^6
   draws). A sample: mean 49.180 h against 49.143 (0.08%), on-site 14.521
   against 14.491 (0.21%), all statistics within the spec's 0.5%.
3. **Seeded Monte Carlo over five-year histories** (`random.Random(3685)`,
   400,000 histories in the tool, 100,000 in the test): 7.530% ± 0.042
   against 7.514% for the traced build, 14.122% ± 0.055 against 14.197% for
   one drive, and exactly zero for four-hour service.

The tool also takes the second-failure chance as an expectation over every
minute of the week, not at the mean window: 95.27 in a million both ways.

## Where this differs from the catalog spec

| Spec | Built | Why |
|---|---|---|
| Mean next-business-day wait 49.2 h | 49.14 h (344/7) | The exact integral. A million-draw sample gives 49.18, which is probably where 49.2 came from. |
| On-site mean 14.5 h, 24% over a day | 14.49 h; 23.8% of faults give an outage over 24 h with the 1 h fit, 23.2% wait over 24 h | Arithmetic. |
| Mirror, next business day: 0.85 h/yr | 0.842 | Follows the 49.14; the processor's hour of work is taken as the supply's, which the spec did not give. |
| Spare on the shelf 0.48 h/yr | 0.472 | The same. |
| Two T160s 0.29 h/yr | 0.275 | (0.0107 + 0.001 + 0.005) × (14.49 + 2). The spec's figure could not be reproduced. |
| One drive: 3.0% and 14.3% | 3.02% and 14.20% | Arithmetic. |
| Exposure window 55.7 h | 55.64 h | Follows the 49.14. |
| Compound events "below 10^-4 a year" | Two or more faults: 1.4 × 10^-4 a year (traced), 4.9 × 10^-4 (one drive), given as the ceiling | The spec's bound was a little low. |
| System board added to `exposed_points()` by default, with a ring on the map | The board is a single point in the odds only; the engine's list and the map are unchanged | The house rule keeps the trace byte-identical, the counter's floor of two is test-pinned and taught, and the map has no system-board region to ring. An owner decision. |
| The trace's 23 h relabelled "a Monday-to-Thursday afternoon fault" | Said in the odds panel (`SCRIPT_NOTE`), with the hour: 14:00 | Trace labels did not change. |
| `/api/odds` with drive capacity a build field | Capacity is a table of 2, 4 and 8 TB | `Build` is served by `/api/office`; a new field would change that answer. |
| Five builds | Seven: the engine's six plus four-hour service | The engine has the policy and no build that uses it. |
| Monte Carlo over 10^6 fault times as the check | Enumeration as the exact check, the Monte Carlo as a second, labelled sample, and a history simulation for the tail | Brief: exact where a closed form exists. |
| Rates sourced | Only Backblaze's drive rate was read, and it is not used in the arithmetic | No Dell or industry MTBF for the supply was found readable today. |
