# DCI-338 Which Multigig speed a Wi-Fi 7 access point needs on DellPowerSwitchE3200, from airtime: an 802.11 contention model (Bianchi) with frame aggregation and the slow-client penalty puts one dual-radio AP at about 3.1 to 5.0 Gb/s of downlink, so 2.5 GbE always caps it, 5 GbE fits cells of 12 m or more, and small cells with 1,024-frame aggregation need 10 GbE; 48 such APs overflow the four 25 GbE uplinks only if more than 21 to 32 peak at once (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 600k tokens: deriving and checking the contention fixed point, an event-driven 802.11 simulator to validate it, a PHY-rate table and a sensitivity sweep)
- **Added:** 2026-12-15

## Summary

DellPowerSwitchE3200's top model, the E3248PXE-ON, has 48 Multigig ports
(1, 2.5, 5 or 10 GbE) with 90 W PoE and four 25 GbE uplinks, and the
twin's catalog says it is "built for Wi-Fi 6E/7 access points". DCI-163
covers the PoE watts. Nothing in the suite answers the other question an
installer has: **which port speed does one Wi-Fi 7 access point actually
fill, and how many can share the uplinks?** That depends on airtime, not
on the radio's headline rate. This item builds a physically grounded
Wi-Fi capacity model in `twinkit/wifi.py`:

1. a PHY layer: SNR from distance (log-distance path loss), MCS from SNR,
   rate from MCS, streams and channel width;
2. a MAC layer: A-MPDU aggregation, preamble and Block Ack overhead, and
   Bianchi's fixed point for contention among saturated stations;
3. a scheduler layer: per-frame fairness (the legacy behaviour that lets
   a slow client drag a cell down) against airtime fairness;
4. a switch layer: the AP's goodput against the Ethernet port's IP
   goodput, and the probability that simultaneous peaks overflow the
   uplinks.

All radio and protocol constants below are estimates until step 1 of the
implementation sources them.

## Motivation

Access-point datasheets quote "up to 11.5 Gb/s" or similar sums of
radio rates; switch buyers then over- or under-buy Multigig. The honest
number is airtime-limited goodput, which is half to two-thirds of the
PHY rate for a mixed cell, and it depends on cell size and on the
aggregation window in ways a learner can see. The model also explains the
"rate anomaly": a far client at a low rate takes a disproportionate share
of the air. And it connects to the switch the twin already draws.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerSwitchE3200/backend/app/catalog.py`: the E3248PXE-ON entry
  (48 × Multigig RJ45 with 802.3bt 90 W, 4 × 25 GbE SFP28, 2 × 100 GbE
  QSFP28 rear, 1,560 Gb/s fabric); `usecases.py` has a Wi-Fi edge use
  case that is narrative only.
- `engine.py` is a boot trace (AC to line-rate forwarding); no traffic
  model.
- DCI-163 (Approved) models PoE heat in the cable; DCI-310 (Proposed)
  moves the twin's ports. Neither touches throughput.
- Other radio items: DCI-233 is a Bluetooth link budget for the earbuds.
  Nothing in the repo or catalog mentions airtime, Bianchi or the rate
  anomaly.

## Proposed design

### 1. PHY: from distance to rate

Path loss at distance `d` (m), frequency `f`:

```
PL(d) = 20·log10(4π f / c) + 10·n·log10(max(d, 1 m))     n = 3.5 (office, estimate)
SNR   = P_tx − PL(d) − (−174 + 10·log10(B) + NF)         P_tx = 20 dBm, NF = 7 dB
```

`B` is the channel width (160 MHz at 5 GHz, 320 MHz at 6 GHz). The MCS is
the highest whose minimum SNR is met, from an estimated table (MCS 0 to
13: 2, 5, 9, 11, 15, 18, 20, 25, 29, 31, 34, 37, 40, 43 dB). The rate per
stream at 160 MHz and 0.8 µs guard interval is the 802.11ax/be table
(72.1 Mb/s at MCS 0 to 1,441.2 Mb/s at MCS 13); 320 MHz carries exactly
twice the data subcarriers (3,920 against 1,960), so twice the rate.
Clients are 2 × 2.

| Distance | 5 GHz, 160 MHz | 6 GHz, 320 MHz |
|---|---|---|
| 2 m | MCS 13 (47.2 dB) | MCS 12 (42.7 dB) |
| 5 m | MCS 9 | MCS 7 |
| 8 m | MCS 7 | MCS 6 |
| 12 m | MCS 5 | MCS 4 |
| 15 m | MCS 4 | MCS 3 |
| 25 m | MCS 1 | MCS 0 |

### 2. MAC: what one transmission costs

One transmission opportunity carries `k` MPDUs of 1,544 bytes on air
(1,500-byte IP packet plus MAC header, FCS and delimiter):

```
k   = min(W_ba, floor(T_max · R / (1544·8)))       W_ba = 256 (or 64, 1024), T_max = 5.484 ms
T_s = T_pre + k·1544·8/R + SIFS + T_BA + AIFS
```

with `T_pre = 52 µs` (an HE/EHT single-user preamble, estimate),
`SIFS = 16 µs`, `T_BA = 32 µs` (a Block Ack at 24 Mb/s), slot
`σ = 9 µs`, `AIFS = SIFS + 3σ = 43 µs`. Single-link efficiency
`k·1500·8 / (T_s·R)`:

| MCS, width | PHY rate | `k` at W_ba 256 | Efficiency (incl. one backoff) |
|---|---|---|---|
| 0, 160 MHz | 144 Mb/s | 64 (time-limited) | 0.94 |
| 7, 160 MHz | 1,441 Mb/s | 256 | 0.89 |
| 13, 160 MHz | 2,882 Mb/s | 256 | 0.82 |

The aggregation window is the main sensitivity: at MCS 13 and 320 MHz,
efficiency is 0.48 with a 64-frame window, 0.77 at 256 and 0.91 at 1,024
(before backoff).

### 3. Contention: Bianchi's fixed point

For `n` saturated stations with minimum window `W = 16` and `m = 6`
doublings (to 1,023), the per-slot transmit probability `τ` and the
conditional collision probability `p` satisfy

```
τ = 2(1 − 2p) / ((1 − 2p)(W + 1) + p·W·(1 − (2p)^m))
p = 1 − (1 − τ)^(n−1)
```

solved by damped iteration (converges for all `n` here in under 200
steps). Then

```
P_tr = 1 − (1 − τ)^n,   P_s = n·τ·(1 − τ)^(n−1) / P_tr
S    = P_s·P_tr·k·1500·8 / ((1 − P_tr)·σ + P_tr·P_s·T_s + P_tr·(1 − P_s)·T_c)
```

with `T_c ≈ T_s` (no RTS/CTS; a collided A-MPDU occupies its full
length). For all clients at MCS 13, 160 MHz, uplink saturated:

| Stations | `p` | Goodput | Share of PHY rate |
|---|---|---|---|
| 1 | 0 | 2,349 Mb/s | 0.82 |
| 5 | 0.27 | 2,070 Mb/s | 0.72 |
| 10 | 0.38 | 1,901 Mb/s | 0.66 |
| 20 | 0.48 | 1,737 Mb/s | 0.60 |
| 40 | 0.57 | 1,570 Mb/s | 0.54 |

Downlink from the AP alone does not contend (one transmitter), so it
runs at the `n = 1` efficiency; uplink-heavy periods (backups, video
uploads) lose up to a third to collisions.

### 4. Scheduling: the slow client

Per-frame fairness (each client one transmission per round) gives an
aggregate of `Σ bits / Σ T_s`; airtime fairness (equal air time) gives the
mean of each client's own rate. Nine clients at MCS 13 and one at MCS 0
(160 MHz): per-frame fairness 1,693 Mb/s aggregate, 169 Mb/s each;
airtime fairness 2,243 Mb/s. The penalty is 25 %, far less than the
20-fold rate gap, because `T_max` caps the slow client's frame at
5.6 ms against the fast clients' 1.24 ms. Without aggregation the classic
anomaly returns (every client near the slow one's rate); the model shows
both.

### 5. One AP against its port

Clients uniformly placed in a disc of radius `R_c` (area-uniform:
`d = R_c·√u`), both radios saturated with downlink, 400 seeded draws,
mean aggregate (5 GHz 160 MHz + 6 GHz 320 MHz):

| Cell radius | Clients per radio | W_ba 256, per-frame / airtime fair | W_ba 1,024, airtime fair |
|---|---|---|---|
| 8 m | 15 | 4,347 / 4,542 Mb/s | 4,979 Mb/s |
| 12 m | 15 | 3,491 / 3,714 Mb/s | 4,000 Mb/s |
| 15 m | 15 | 2,784 / 3,124 Mb/s | 3,326 Mb/s |

Ethernet IP goodput at 1,500-byte packets is `rate × 1500/1538`: 2.44,
4.88 and 9.75 Gb/s for 2.5, 5 and 10 GbE. So:

- **2.5 GbE caps a dual-radio Wi-Fi 7 AP in every case** above; the 6 GHz
  radio alone exceeds it only in cells under about 10 m.
- **5 GbE fits** cells of 12 m and more, and 8 m cells with a 256-frame
  window (4.54 of 4.88 Gb/s, 7 % headroom).
- **10 GbE is needed** only for small cells with 1,024-frame aggregation
  (4.98 Gb/s), which is where dense Wi-Fi 7 offices are heading.

### 6. 48 APs against four 25 GbE uplinks

If each AP independently is at its peak `S` with probability `q` in the
busy hour (otherwise near idle), the uplink overflows when more than
`K = floor(100 / S)` APs peak together:

```
P_over = Σ_{j>K} C(48, j)·q^j·(1 − q)^(48−j)
```

| Peak per AP | K | q = 0.2 | q = 0.3 | q = 0.4 | q = 0.5 |
|---|---|---|---|---|---|
| 3.1 Gb/s | 32 | 3.7 × 10⁻¹³ | 3.5 × 10⁻⁸ | 5.3 × 10⁻⁵ | 6.6 × 10⁻³ |
| 3.7 Gb/s | 27 | 6.2 × 10⁻⁹ | 4.3 × 10⁻⁵ | 7.8 × 10⁻³ | 0.16 |
| 4.6 Gb/s | 21 | 4.8 × 10⁻⁵ | 1.5 × 10⁻² | 0.25 | 0.77 |

Using the two rear 100 GbE ports as uplinks as well (200 Gb/s) removes
overflow for any `q` at 3.1 and 3.7 Gb/s peaks. Independence is the
weak assumption (a lecture hall peaks together); the model exposes `q`
and a correlation knob (a common-mode factor that raises every AP's
`q` together) so a learner can see how quickly correlation breaks the
4.8 : 1 oversubscription.

### Data model

```
Radio(band_ghz, width_mhz, streams, ptx_dbm, nf_db, path_exp)
MacParams(slot_us, sifs_us, aifs_us, t_pre_us, t_ba_us, cw_min, doublings, ba_window, t_max_ms)
Cell(radius_m, clients, fairness: "frame" | "airtime", seed)
ApResult(per_radio_mbps, aggregate_mbps, collision_p, airtime_share_slowest)
PortVerdict(port_gbe, ip_goodput_gbps, fits: bool, headroom_pct)
UplinkResult(k_max, p_overflow, correlation)
```

### Algorithm, in order

1. `mcs_for(d, radio)` → rate → `tx_time(rate, mac)`.
2. `bianchi(n, mac)` → `(τ, p)`, `saturation_goodput(n, rate, mac)`.
3. `cell_goodput(cell, radio, mac)`: seeded draws, per-frame and airtime
   aggregates.
4. `port_verdict(ap_goodput)` for 2.5, 5 and 10 GbE.
5. `uplink_overflow(48, S, q, capacity, rho)` with a beta-binomial for
   correlated peaks (`rho = 0` reduces to the binomial above).

### Twin integration

- `DellPowerSwitchE3200/backend/app/wifi_edge.py` uses `twinkit/wifi.py`
  for a `GET /api/wifi-edge?radius=12&window=256&q=0.3` response and a
  `wifi-edge` scenario, absent by default, so the boot trace and its
  golden are unchanged.
- `ChassisView` (or the use-case page, if the chassis map is too busy)
  shows, per port, the AP's goodput as a bar against its negotiated
  speed, and the uplink bar with the overflow probability.

## Implementation steps

1. Source the constants: the 802.11ax/be MCS rate tables and preamble
   formats, EDCA defaults (CWmin, AIFSN, TXOP), the PPDU time limit and
   Block Ack window sizes, a published receiver-sensitivity or minimum
   SNR table per MCS, and an indoor path-loss exponent study at 5 and
   6 GHz. Record each in `twinkit/spec_wifi.md` with its source.
2. Write `twinkit/spec_wifi.md` with every equation above, the
   derivations of `P_s` and the fairness aggregates, and the stated
   simplifications (no hidden nodes, no MU-MIMO or OFDMA, `T_c = T_s`,
   saturated queues).
3. Write `tools/wifi_tables.py`, independent of `twinkit`, reproducing
   every table here within 1 %.
4. Write an event-driven DCF simulator in `twinkit/tests/` (slots,
   backoff counters, freezes, collisions) and require Bianchi's
   goodput to match it within 3 % for `n` from 1 to 40.
5. Write `twinkit/wifi.py` with property tests: goodput falls with `n`;
   airtime-fair aggregate ≥ per-frame aggregate; efficiency rises with
   the window; overflow probability rises with `q` and with correlation.
6. Add `wifi_edge.py`, the endpoint, the scenario and the drawing in
   the E3200 twin; leave the boot trace's golden untouched.
7. Add the sensitivity sweep (path-loss exponent 3 to 4, window 64 /
   256 / 1,024, preamble ±20 %) to the README with the port verdict for
   each corner.

## Acceptance criteria

- `tools/wifi_tables.py` and `twinkit/wifi.py` agree on every table.
- Bianchi matches the event simulator within 3 % across `n = 1..40`.
- The three port verdicts above (2.5 GbE always caps; 5 GbE fits 12 m
  cells; 10 GbE for 8 m cells at window 1,024) appear in the README with
  the assumptions they rest on, each marked as an estimate.
- The E3200 boot trace and golden are unchanged.

## Effort estimate

XL, deep reasoning (~400k to 600k tokens, about 3 to 4 days): the fixed
point and its validation simulator are the hard part; the sensitivity
sweep decides whether the port verdicts are robust, and sourcing the
SNR thresholds and preamble lengths takes careful reading.

## Risks

- MU-MIMO and OFDMA can raise downlink efficiency in dense cells; the
  model leaves them out and says so. If sources show large real gains,
  add OFDMA as a later scheduler mode.
- Real APs are often 4 × 4 with 2 × 2 clients; the client's streams
  limit each link, which the model already uses.
- The access point is not a Dell product; the twin presents it as a
  generic Wi-Fi 7 AP on a Dell switch, with no vendor named.
- Busy-hour `q` is a guess; the twin makes it a slider and never reports
  a single overflow figure without it.

## Status history

- 2026-12-15: Proposed (catalog run, 12:00 ET slot). All tables computed
  in a scratch script from the equations above; every radio and
  protocol constant is an estimate pending step 1.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
