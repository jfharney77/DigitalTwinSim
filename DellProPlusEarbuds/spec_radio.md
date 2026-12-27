# Why the audio cuts out (DCI-233)

A dropout is a fade that lasts longer than the audio in the buffer. This note derives the model in `backend/app/radio.py`, says where each number comes from, and lists where the result differs from the catalog item. The trace and `GET /api/day` carry none of it.

## The link budget

Mean margin above the weakest usable signal, in dB, at `d` metres:

    M(d) = Pt - PL(1 m) - 10 n log10(d) - L_body - P_th

`PL(1 m)` is free space at 2.44 GHz: `20 log10(4 pi / 0.12287)` = 40.2 dB. With the four estimates below, `M(d) = 41.8 - 25 log10(d)`.

| Input | Value | Source | Compared with |
|---|---|---|---|
| Transmit power | +4 dBm | estimate | nothing published by Dell |
| Weakest usable signal | -88 dBm | estimate | nothing published by Dell |
| Path-loss exponent | 2.5 | estimate | 1.8 to 2.0 in clear view and 3.3 obstructed, measured in an office at 2.4 GHz (Janssen, Stigter, Prasad, 1996), who also measured 43.1 dB at 1 m |
| Body loss | 10 dB, on a slider | estimate | 3 to 6 dB mean and 12 dB at most for five other earbuds (Zhekov, Mikkelsen, Pedersen) |
| Call buffer | 40 ms | estimate | no readable source |
| Music buffer | 200 ms | estimate | "a latency of 100 - 200 ms" for music streaming (Hunn, *Introducing Bluetooth LE Audio*), which is delay, not buffer depth |
| Speeds | 1.2, 0.3, 0.05 m/s | estimate | walking, a head turn, a seated person's small movements |

The Nick Hunn book also says a phone in a back pocket can lose "up to 80dB" outdoors. The slider stops at 25 dB, because indoors reflections go round the body.

## Fades

Many reflections from all sides add to a signal whose strength is Rayleigh distributed, and which changes at up to `f = v / lambda`: 9.77 Hz walking, 2.44 Hz turning, 0.41 Hz sitting. With `rho^2 = 10^(-M/10)`, Rice gives

    crossings per second  LCR = sqrt(2 pi) f rho exp(-rho^2)
    mean fade length      AFD = (exp(rho^2) - 1) / (rho f sqrt(2 pi))

Time enters only as `f t`, so a buffer of `B` seconds is `u = f B` cycles, and one table serves every speed and buffer.

**Retries.** The signal stays much the same for about `0.423 / f`: 43 ms walking, 173 ms turning. Retries on the same channel inside a 40 ms buffer therefore fail together and count as one attempt.

**The tail.** How many fades outlast `u` has no simple closed form.

- `exp(-B/AFD)` is wrong both ways. Turning at 15 dB it gives 16.3 a minute against 11.5 simulated; walking at 20 dB, 0.0085 against 0.047. The response carries it only as `approxPerMin`, beside the simulated value.
- For strong signals there is an exact limit. A deep fade is a parabola in power, which gives `P(T > t) = (2/w) I1(2/(pi w^2)) exp(-2/(pi w^2))`, `w = t/AFD`. Its rate falls as `rho^4`, which is two decades per 10 dB. The table agrees with it at 18 dB and above for short `u`. At 10 dB and long `u` it is out by a factor of two.

So the page uses simulated counts, joined by straight lines on a log scale.

## The table

`tools/earbud_fade_tables.py` writes `backend/app/radio_tables.py`: seed 7, 24 waves, 8,000 blocks of 256 Doppler cycles with four channels each. That is 8.2 million cycles on one channel, or 233 hours at walking speed, against the 6 hours per cell the catalog asked for. Directions are drawn afresh in each block, so the average runs over many rooms.

A cell with fewer than 50 fades is carried on along the line through the two cells before it. The limit above says the true line is never shallower than about 0.2 decades per dB in the end, and may be shallower than the carried one, so carried rates in very strong signals can be too small. No quoted range uses a carried cell except a 20 ms buffer while turning and a 20 or 40 ms buffer while sitting, which need more than 30 dB.

`tools/earbud_fade_check.py` is the second implementation and shares no code: Gaussian noise shaped to `1/(pi sqrt(1 - f^2))`, an inverse transform, and crossings read from sampled power. Over 209 cells with 50 or more fades in both, the largest differences are at the very shortest fades, which the sampled check misses (6% at 30 dB). At the page's own buffers the two agree within sampling error.

Two faults were found and fixed on the way. Waves of equal strength made four-channel fades 6% too rare. Free random directions gave each block a small net drift, which made every fade 2.4% too rare; one wave per twenty-fourth of the circle removes it.

## Hopping

The catalog item named frequency hopping as the first thing to add. With `m` channels that fade separately, the audio is lost only while all `m` are down:

    share faded p^m,   crossings m LCR p^(m-1),   mean length AFD / m

How many channels are separate depends on the room. The office measurements give a median rms delay spread of 10 to 20 ns, which puts the coherence bandwidth near `1/(2 pi 15 ns)` = 11 MHz, so an 80 MHz band holds several. The same paper found positions above 250 MHz, where hopping would not help. The page shows both ends: one channel, and four (estimate).

## Result

Most distant point with at most one dropout in ten minutes, and the margin it needs:

| | Call, 1 channel | Music, 1 channel | Call, 4 channels | Music, 4 channels |
|---|---|---|---|---|
| Walking | 8.3 m (18.9 dB) | 26 m (6.5 dB) | 31 m (4.6 dB) | 47 m (0 dB) |
| Turning the head | 4.2 m (26.2 dB) | 12 m (15.0 dB) | 22 m (8.2 dB) | 36 m (2.9 dB) |
| Sitting still | 2.1 m (33.9 dB) | 5.5 m (23.2 dB) | 21 m (8.9 dB) | 25 m (7.0 dB) |

Slower is worse: fades are rarer but longer. A call reaches less far than music in every row, and neither order depends on the budget. The distances do: 2.5 dB is a factor of 1.26.

Multipoint: one 1.25 ms slot pair out of 40 ms raises the rate 8% (turning, 15 dB). The slot length is the Bluetooth core specification's figure, quoted and not re-read, because bluetooth.com refused the specification pages. It is labelled an estimate.

Dell's 30 m: with a clear view (n = 2, no body loss) the margin there is 22.3 dB. That covers a walking call on one channel. It does not cover a turning call, which ends at 19 m.

## Where this differs from the catalog item

- **Music while turning is 12 m, not 13.7 m** (15.0 dB, not 13.4). The item's 90 minutes held too few long fades. Call figures moved less: 18.9 dB and 8.3 m (18.3 and 8.7), 26.2 dB and 4.2 m (25.6 and 4.4).
- **With hopping the headline distances are lower bounds.** Four separate channels bring a call from 8 to 31 m and shrink the gap between walking and turning. The item treated one channel as the answer and hopping as later work.
- Dell's 30 m is not covered in every case, even in clear view. The item called it consistent on the music figure alone.
- The table is a Python module, not JSON, because a pure module may not read a file. The tool uses the standard library, not numpy, which no component installs.
- The range has a closed form, so there is no bisection.
- The body-loss slider changes nothing in the table of inputs, which keeps showing the estimate.
- Sitting still, the buffers of 20, 100 and 300 ms, and the closed-form checks at every margin are additions.

## Left out

Walls, interference from Wi-Fi, packet error rates, the second earbud, concealment of short gaps, a direct path (which would make fades shallower than Rayleigh), and adaptive choice of channels.
