# DCI-184 What a link drop really costs in DellThinClient: the broker's three timers as bands on one ruler, the engine's 40 s drop inside the first band, and why the timers change the average by under a second but decide the 1-in-140 drop that sends a user back to sign in

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

DellThinClient's `drop` step (step 8) pauses work for 40 s and the
`resume` step reattaches the same session, with the 900 unsaved keystrokes
held in the datacentre. That is one outcome of a drop. What happens
depends on how long the link stays down against three timers kept by the
display protocol and the broker:

1. a **session-reliability hold** t₁: the client keeps the session window
   and reconnects without a new sign-in;
2. an **automatic reconnect** window t₂ after that: the client signs back
   in by itself with cached credentials, with a short visible reconnect;
3. a **disconnected-session logoff** t₃ on the broker: after it, the
   desktop is logged off and unsaved work is gone.

Beyond t₁ + t₂ the user signs in again by hand (a fixed cost c, an
estimate), and beyond t₃ the 900 keystrokes are lost. This item adds the
timers as data, classifies the trace's drop, and adds an outage-length
distribution so the twin can show both the average and the tail.

## Worked check (scratch script, seed 184, 200,000 drops)

Outage length D lognormal, median 6 s, σ_ln 1.6 (estimates: most drops are
Wi-Fi roams of seconds, a few are minutes); t₁ = 180 s, t₂ = 120 s,
t₃ = 3,600 s (Citrix's commonly documented defaults for session reliability
and auto client reconnect, and a typical logoff policy; all to be re-read
from the vendors' policy references); hand sign-in c = 35 s, reconnect
overhead 8 s (estimates).

| Band | Share of drops |
|---|---|
| D ≤ t₁: seamless hold | 98.33 % |
| t₁ < D ≤ t₁ + t₂: auto reconnect | 0.95 % |
| t₁ + t₂ < D ≤ t₃: sign in again by hand | **0.72 % (about 1 in 140)** |
| D > t₃: session logged off, unsaved work lost | 0.003 % |

E[D] = 21.6 s (closed form: median · e^{σ²/2} = 21.58 s); E[paused] =
21.9 s, only 1.5 % above the outage itself. Moving t₁ from 180 s to 60 s
raises the hand sign-in share from 0.72 % to 1.68 % but adds only 0.34 s
per drop on average (0.25 → 0.59 s). The twin's 40 s drop sits well inside
the first band.

So the timers are not about the average user minute. They decide the rare
drop that turns a pause into a sign-in, and the very rare one that loses
work; that is where the twin's "what the drop does not cost is the work"
line needs its condition: *as long as the drop ends before t₃*.

## Motivation

- The README's claim that a drop costs time but not work is true for the
  drop it plays. The reader should see where it stops being true, and
  that the boundary is a policy setting someone chose.
- `workPausedSeconds` is the one counter allowed to be non-zero; a
  distribution turns it from one number into a curve the reader can move.
- DellThinClient's only catalog mention is a list in DCI-017.

## Current state

On `add-ai-factory-twins` (head `5a22ed8`):

- `DellThinClient/backend/app/engine.py`: phases `off → boot → checkin →
  signin → connect → work → drop → resume → powerloss → empty`; step 8
  `drop` with 40 s paused and 900 unsaved keystrokes held; step 9 `resume`
  reattaches. All MB, rates, latencies and seconds are labelled
  illustrative. Brokers named: Citrix, Omnissa Horizon, Microsoft AVD and
  Windows 365.
- No timers, no outage distribution, no randomness.

## Proposed design

- `DellThinClient/backend/app/drops.py` (pure, seeded):

```python
@dataclass(frozen=True)
class BrokerTimers:
    broker: str; hold_s: float; auto_reconnect_s: float; logoff_s: float
    source: str                     # each value cited or marked to-confirm
def classify(outage_s: float, t: BrokerTimers) -> Literal["hold","auto","signin","lost"]
def band_shares(median_s, sigma_ln, t) -> dict[str, float]   # closed form via lognorm.cdf
def expected_pause(median_s, sigma_ln, t, reconnect_s, signin_s) -> float
def simulate(n, seed, median_s, sigma_ln, t, ...) -> DropStats
```

- One `BrokerTimers` row per broker the twin names, each value either read
  from that vendor's documentation (with the page and date) or marked
  "to confirm" and drawn hatched.
- The trace's step 8 gains `dropBand` (computed, "hold" for 40 s); the
  default trace values are unchanged.
- A `drops` panel: one horizontal log-time ruler with the three bands, the
  lognormal density over it, the trace's 40 s marked, and two sliders
  (hold timer, median outage) moving the shares; a line "keystrokes lost
  only past t₃".

## Implementation steps

1. Read Citrix's session reliability and auto client reconnect policy
   pages, Omnissa Horizon's disconnected-session timeout and AVD's
   reconnect behaviour; fill `BrokerTimers` with sources.
2. Write `drops.py` with tests: closed-form shares equal the seeded
   simulation within 0.1 percentage points; E[D] = median · e^{σ²/2};
   `classify(40, citrix)` is "hold"; shares sum to 1.
3. Add `dropBand` to step 8 with a test that every other field and the
   golden digest are unchanged.
4. The panel and a README paragraph naming the condition on "no work lost".

## Acceptance criteria

- Default trace, golden digest and hero counters unchanged.
- The table above reproduced to two decimals with seed 184 and the stated
  estimates.
- Every timer on screen shows its source or a "to confirm" mark.

## Effort estimate with reasoning

M (about 4 to 6 hours). The math is a lognormal CDF at three points and a
short simulation; the work is reading three vendors' timer pages and the
panel.

## Risks

- Outage lengths are site-specific; the panel must say the distribution is
  an illustration and let the reader change it.
- Brokers differ in what survives a drop (some keep the session, some keep
  only the desktop); the classification copy must follow each vendor's
  wording, not one model for all.

## Status history

- 2026-12-10: Proposed (08:00 ET slot). Shares from a seeded scratch
  simulation checked against the lognormal closed form; timers and outage
  figures are estimates to be confirmed.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
