# Which Multigig speed a Wi-Fi 7 access point needs (DCI-338)

The E3248PXE-ON has 48 Multigig ports (1, 2.5, 5 or 10 GbE) and four 25 GbE
uplinks, and the catalog says it is built for Wi-Fi 6E/7 access points. This
file states the model that answers which port speed one such access point
fills and how many share the uplinks, what was read for its constants, how it
is checked, and where it differs from the catalog spec.

The physics is `twinkit/wifi.py`. The twin's use of it is
`backend/app/wifi_edge.py`, served at `GET /api/wifi-edge` and
`POST /api/wifi-edge/plan`, drawn at `#wifi`, and summarised on the boot
trace by `?scenario=wifi-edge`. `tools/wifi_tables.py` works the tables a
second time without importing either, and `backend/tests/test_wifi_edge.py`
compares the two.

**Every result is an estimate.** The access point is a generic dual-radio
Wi-Fi 7 one. No maker is named and no figure here is Dell's.

## What was read (December 19, 2026)

| Constant | Value | Where | Status |
|---|---|---|---|
| Rate per stream, 160 MHz, 0.8 us guard interval, MCS 0 to 11 | 72 to 1,201 Mb/s | Wikipedia, "Wi-Fi 6", modulation and coding table | read; the model's arithmetic reproduces every row |
| The same for MCS 12 and 13, and at 320 MHz | 1,297 and 1,441; 2,594 and 2,882 Mb/s | Wikipedia, "Wi-Fi 7" | read; reproduced |
| Symbol 12.8 us, guard interval 0.8 us | 13.6 us | Wikipedia, "Wi-Fi 6" | read |
| Slot | 9 us | Wikipedia, "DCF Interframe Space" (802.11a, n, ac at 5 GHz; no ax or be row) | read for the older PHYs, assumed unchanged |
| SIFS | 16 us | Wikipedia, "Short Interframe Space" (lists 802.11ax and be) | read |
| Best-effort CWmin, CWmax, AIFSN | 15, 1023, 3 | Wikipedia, "IEEE 802.11e-2005" (the page marks the table as disputed) | read |
| E3248PXE-ON exists, 2,167 Mpps | | Dell, E3200 series product page | read; the page does not give the port mix |
| 48 Multigig, 4 x 25 GbE, 2 x 100 GbE | | this twin's catalog entry | not re-read |
| Minimum SNR per MCS | 2, 5, 9, 11, 15, 18, 20, 25, 29, 31, 34, 37, 40, 43 dB | the catalog spec | estimate; three pages that might print such a table could not be read |
| Path-loss exponent | 3.5 | the catalog spec | estimate; ITU-R P.1238-13 was fetched and could not be read as text |
| Transmit power, noise figure | 20 dBm, 7 dB | the catalog spec | estimate |
| Preamble, Block Ack | 52 us, 32 us | the catalog spec | estimate |
| Longest transmission | 5.484 ms | the catalog spec | estimate (not found on a page read) |
| Block Ack window | 64, 256, 1,024 frames | the catalog spec | estimate (not found on a page read) |
| Bianchi's equations | | G. Bianchi, IEEE JSAC 18(3), 2000, as the catalog spec writes them | paper not read; the equations are checked against a simulator instead |

## Model

**PHY.** `PL(d) = 20 log10(4 pi f / c) + 10 n log10(max(d, 1 m))`,
`SNR = P_tx - PL - (-174 + 10 log10(B) + NF)`, with f = 5.5 GHz and B = 160 MHz
on one radio and 6.5 GHz and 320 MHz on the other. The link uses the highest
MCS whose minimum SNR is met; below MCS 0 the client has no link and takes no
air. Rate = data subcarriers (1,960 or 3,920) x bits x coding rate x 2 streams
/ 13.6 us.

**MAC.** One transmission carries `k = min(W_ba, floor(T_max R / 12,352))`
frames of 1,544 bytes on air (1,500 of IP) and lasts
`T = T_pre + k x 12,352 / R + SIFS + T_BA + AIFS`, AIFS = SIFS + 3 slots =
43 us. A lone transmitter still draws a backoff before each one: 7.5 slots,
67.5 us, on average.

**Contention.** n saturated stations, minimum window W = 16, m = 6 doublings:

```
tau = 2(1 - 2p) / ((1 - 2p)(W + 1) + p W (1 - (2p)^m))
p   = 1 - (1 - tau)^(n - 1)
P_tr = 1 - (1 - tau)^n        P_s = n tau (1 - tau)^(n - 1) / P_tr
S   = P_s P_tr k 12,000 / ((1 - P_tr) slot + P_tr P_s T_s + P_tr (1 - P_s) T_c)
```

`P_s` is the chance that a slot with at least one transmitter has exactly one.
`T_c = T_s`: with no RTS/CTS a collided aggregate occupies its full length.
At n = 1 this is `k 12,000 / (T_s + 7.5 slots)`, the lone-transmitter figure.

**Scheduling.** Downlink to clients i with bits `b_i` and time `t_i` a turn
(backoff included): per-frame fairness gives `sum(b) / sum(t)`; airtime
fairness gives `mean(b_i / t_i)`.

**A cell.** Clients are uniform over a disc, so a client lands in the ring
where MCS j is best with probability (ring area / disc area). The airtime-fair
mean is the ring-weighted mean of `b / t`. The per-frame mean is a ratio of
sums; with `1/x = integral of exp(-s x) ds` it is
`n integral E[b exp(-s t)] E[exp(-s t)]^(n-1) ds`, one integral, done by the
trapezoid rule in `log s`. Both are exact means over layouts, not samples.
400 seeded layouts are drawn as well, for the picture and for the share of
layouts above a port.

**Port.** A 1,500-byte packet takes 1,538 bytes of Ethernet, so 2.5, 5 and
10 GbE carry 2.44, 4.88 and 9.75 Gb/s of IP. The port caps the access point
when the radios' goodput is higher.

**Uplinks.** Each of 48 access points is at its peak (its radios' goodput, or
its port's if lower) with probability q. More than
`K = floor(uplink IP goodput / peak)` together overflow. Independent peaks are
binomial; peaks that share a cause are beta-binomial with pairwise
correlation rho (`a = q(1 - rho)/rho`, `b = (1 - q)(1 - rho)/rho`), which has
the same mean and a variance `1 + 47 rho` times larger.

**Left out.** MU-MIMO, OFDMA, multi-link operation, hidden nodes,
rate-adaptation error, frame loss from noise, and any queue that is not full.
The figures are peaks, not a normal hour.

## Results

One link at 160 MHz, 256-frame window, one backoff:

| MCS | Rate | Frames | Efficiency |
|---|---|---|---|
| 0 | 144 Mb/s | 63 (time-limited) | 0.935 |
| 7 | 1,441 Mb/s | 256 | 0.886 |
| 13 | 2,882 Mb/s | 256 | 0.815 |

Uplink, every station at MCS 13 on 160 MHz:

| Stations | p | Goodput | Share of the rate |
|---|---|---|---|
| 1 | 0 | 2,349 Mb/s | 0.815 |
| 5 | 0.272 | 2,070 Mb/s | 0.718 |
| 10 | 0.384 | 1,901 Mb/s | 0.660 |
| 20 | 0.481 | 1,737 Mb/s | 0.603 |
| 40 | 0.568 | 1,570 Mb/s | 0.545 |

Nine clients at MCS 13 and one at MCS 0: 1,634 Mb/s per-frame and 2,128 Mb/s
airtime-fair, a 23.2% penalty. The slow client holds 32.3% of the air for
2.7% of the bits.

One access point, both radios, 15 clients a radio (Mb/s):

| Cell radius | 256 window, per-frame | 256 window, airtime | 1,024 window, airtime |
|---|---|---|---|
| 8 m | 4,120 | 4,284 | 4,873 |
| 12 m | 3,341 | 3,533 | 3,922 |
| 15 m | 2,684 | 2,986 | 3,261 |

## The three port verdicts, and where each stops

1. **2.5 GbE (2.44 Gb/s) caps the access point** at 8, 12 and 15 m with a 256
   or 1,024-frame window. It does not in a 15 m cell on a 64-frame window
   (2,221 Mb/s) or with a path-loss exponent of 4.0 (2,212 Mb/s). The 6 GHz
   radio alone passes 2.44 Gb/s only in cells under about 10 m.
2. **5 GbE (4.88 Gb/s) fits cells of 12 m and more** at every corner of the
   sweep, and an 8 m cell on a 256-frame window with 12.1% to spare.
3. **10 GbE is needed for cells under 8 m with a 1,024-frame window.** At
   exactly 8 m the access point's 4,873 Mb/s is within 0.06% of what 5 GbE
   carries, which the model cannot separate: about half of the drawn layouts
   are above the port. At 7.5 m it is 5,026 Mb/s, and at 8 m with an exponent
   of 3.0 it is 5,511 Mb/s. 10 GbE always carries it: both radios at the top
   rate reach about 7.8 Gb/s.

Sensitivity, airtime-fair, Mb/s (64 / 256 / 1,024-frame window), and a
256-frame window with the preamble 20% shorter and longer:

| Cell | n = 3.0 | n = 3.5 | n = 4.0 | Preamble -20% / +20% at n = 3.5 |
|---|---|---|---|---|
| 8 m | 3,154 / 4,779 / 5,511 | 2,915 / 4,284 / 4,873 | 2,702 / 3,869 / 4,350 | 4,319 / 4,250 |
| 12 m | 2,817 / 4,074 / 4,596 | 2,535 / 3,533 / 3,922 | 2,111 / 2,824 / 3,080 | 3,557 / 3,510 |
| 15 m | 2,650 / 3,744 / 4,180 | 2,221 / 2,986 / 3,261 | 1,713 / 2,212 / 2,377 | 3,004 / 2,969 |

The window and the exponent each move the answer by a port step; the preamble
moves it by under 1%.

Uplinks, 100 Gb/s (97.5 Gb/s of IP), 12 m cells at 3.53 Gb/s: 27 at peak
together, and the chance of more at q = 0.3 is about 1 in 23,000. At q = 0.4
it is 0.8%, and 29% if the peaks have a pairwise correlation of 0.3.

## What would show the model wrong

- A published minimum-SNR table several dB from the estimate: every ring edge
  moves by `10^(dB / 35)`, and verdict 3 with it.
- Measured downlink above the airtime-fair figure in a dense cell: MU-MIMO or
  OFDMA is doing work the model leaves out.
- A real access point whose transmissions are shorter than 5.484 ms (a TXOP
  limit): the slow client's penalty and the low-rate efficiency both fall.

## How it is checked

- `twinkit/tests/test_wifi.py`: the rate table against the published rows;
  the fixed point is a fixed point; **Bianchi's goodput against an event-driven
  simulation of the backoff process for every n from 1 to 40, within 3%**; the
  exact per-frame mean against enumeration of every placement for small n; the
  seeded layouts' mean within four standard errors of the exact mean; the
  uplink tail against its definition and its moments.
- The simulator counts a busy period as one slot for the listeners, which is
  the chain Bianchi analyses. With 802.11's real rule (a listener's counter is
  frozen through the busy period) the simulated goodput is higher by 0.9% at
  10 stations, 1.7% at 20 and 2.5% at 40. A test records that it stays under
  8%; the model is the lower figure.
- `backend/tests/test_wifi_edge.py`: every table against
  `tools/wifi_tables.py`, which finds the fixed point by bisection, the cell
  mean by Monte Carlo with its own generator and the uplink tail from
  log-gamma terms.

## Where this differs from the catalog spec

| Catalog spec | Here | Why |
|---|---|---|
| MCS 0 at 160 MHz carries 64 frames | 63 | 5.484 ms at 144.1 Mb/s holds 63.98 frames |
| Slow client: 1,693 Mb/s per-frame, 2,243 airtime, 25% penalty | 1,634, 2,128, 23.2% | The spec leaves the access point's own backoff out here and counts it in its one-station row; with it out and 63 frames the figures are 1,700 and 2,243 |
| Access-point table: 4,347 / 4,542 / 4,979 at 8 m, 3,491 / 3,714 / 4,000 at 12 m, 2,784 / 3,124 / 3,326 at 15 m | 4,120 / 4,284 / 4,873, 3,341 / 3,533 / 3,922, 2,684 / 2,986 / 3,261 | The same backoff, 2% to 6%; without it the spec's figures come back to within its 400-draw noise |
| 8 m with a 1,024-frame window needs 10 GbE (4.98 against 4.88 Gb/s) | A tie at 8 m (4,873 against 4,876 Mb/s); 10 GbE below 8 m | Follows from the row above |
| 8 m with a 256-frame window has 7% headroom on 5 GbE | 12.1% | Same |
| 2.5 GbE caps a dual-radio access point in every case | In every case at a 256 or 1,024 window and n = 3.5; not at 15 m with a 64 window or n = 4.0 | The sweep the spec asks for |
| Airtime-fair is at least per-frame (a property test) | True when no faster client's turn is longer than a slower one's; otherwise per-frame can lead by up to 0.64% | Two time-limited clients do not fill 5.484 ms with whole frames equally (MCS 0 and MCS 9 at 160 MHz, 1,024 window) |
| Mean of 400 seeded draws | The exact mean; 400 seeded draws kept for the picture and the share of layouts over a port | No sampling noise in a served answer |
| K = floor(100 / peak): 32 access points at 3.1 Gb/s | K = floor(97.5 / peak): 31 | The peak is IP goodput, so the uplink is counted in IP bytes too. The spec's table is pinned as written in `twinkit/tests/test_wifi.py` |
| The rear 100 GbE ports make 200 Gb/s | 300 Gb/s (4 x 25 + 2 x 100) | Arithmetic; the conclusion (no overflow at 3.1 or 3.7 Gb/s) holds at either |
| `GET /api/wifi-edge?radius=..&window=..&q=..` | `GET /api/wifi-edge` for the opening answer and `POST /api/wifi-edge/plan` for any other | The pattern the PoE planner and static hosting already use |
| `twinkit/spec_wifi.md` | This file | One derivation, beside the twin that serves it |
| Drawn per port on the chassis map | Its own page, `#wifi` | The map is the boot trace's; the planner has a cell, a port bar and an uplink bar to draw |
