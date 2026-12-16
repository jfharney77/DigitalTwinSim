# PhysicsFabric — flow & congestion simulator

Fourth app of the physics suite (`physics_specs/03-networking.md`, plan
in `physics_specs/BUILD_PLAN.md`). One flow-level fluid engine (no
packets), three product personalities, and the two core lessons as
first-class mechanics: **oversubscription** (congestion appears exactly
where the downlink÷uplink ratio predicts) and **congestion →
latency/loss** (the storage app's 1/(1−ρ) knee, per link).

- **E3200 campus** — the same physics at human scale, plus PoE: the
  power budget binds before the ports do; PSU loss halves it and sheds
  devices by priority (Dell rates the E3248P-ON at 1440 W of PoE on two
  PSUs and 713–813 W on one; the sim's 740 W default is illustrative);
  an uplink failure is a ~2 s rapid-STP-class outage (estimate) and
  then a survivor at doubled ρ.
- **SN6000 AI Ethernet** — static-ECMP hash collisions, the exact
  expected most-loaded link for the fabric's flow and spine counts (DCI-048:
  about 2x fair share for one elephant per endpoint on four spines, about
  1.1x for an all-to-all; more spines make a few elephants worse), vs
  Spectrum-X adaptive routing (at most S/(8F) left); lossless RoCE swaps drops for DCQCN throttling, and PFC
  pauses only when a synchronized burst outruns DCQCN's once-per-50 µs
  reaction (DCI-038: on the preset, from 9 senders a receiver, with an
  illustrative 64 MB buffer; `MODEL.md`); the optics
  ledger (18 W pluggable vs 6 W CPO per port — estimates; Dell's
  datasheet claims 5x better power efficiency for CPO) rivals the ASIC at scale.
- **Buffer sharing** (DCI-139). That 9 is under static slices, where each
  lossless port owns a fixed 3.06 MB whether it is busy or idle. Set the
  build's buffer policy to the dynamic threshold and a port may fill α times
  the buffer that is free at that moment: with four uplinks hot each settles
  at α·B_s/(1 + 4α), 12.25 MB at α = 1, and the first pause moves to 24
  senders. Raising α to 8 buys four more senders and leaves 1.86 MB free
  where 12.25 MB was, so a port that was quiet can queue 1.65 MB when its own
  burst starts, about half a static slice. Static slices give a port more
  only when more than P − 1/α ports are hot at once. The Buffer sharing
  panel shows both policies for the build on screen (`POST /api/buffer`);
  the guided scenario is "Sharing the buffer" (`#scenario=dt-incast`). Static
  is the default and its answers did not change. The 64 MB buffer and α are
  estimates, and the 1998 paper the rule comes from is cited by name, not
  re-read (`MODEL.md` section 2.5).
- **Quantum-X800 InfiniBand** — lossless *by construction*: drops are
  structurally zero on every step (tested under stress, not at idle);
  congestion is sender stall-µs; SHARP makes the link-bytes and
  all-reduce-rate counters cross.
- **Job placement** (TI-068). An all-to-all job can be given a size and a
  placement. Packed on one leaf a 16-endpoint job puts nothing on the
  uplinks; spread over four leaves it fills them to 80%; a 64-endpoint job
  fills the fabric and asks for about 305% either way. The guided scenario is
  "Where the job lands" (`#scenario=placement`), the control is in the Build
  panel and the map shows each leaf's share. All-to-all only; rail-optimised
  wiring is not modelled; rate and job sizes are illustrative (`MODEL.md`
  section 5).
- **Gray failure** — the adversarial scenario, and since DCI-033 a margin
  dial: the sick link gets an SNR margin against the FEC threshold, and the
  PAM4 error rate, the RS(544,514) codeword failure probability, the frame
  loss and the goodput after go-back-N or selective repeat all follow
  (`MODEL.md`). At the default −1.11 dB the link loses 0.1% of frames and
  its flows 11% of goodput; 0.14 dB lower they lose 41%. Every status light
  stays green; the FEC counters in the Link health panel do not.
- **The map and the drain decision** (DCI-106, DCI-109). The map draws the
  gray link where it runs (`l0-s2`, an amber hatch that thickens with frame
  loss, labelled with its goodput factor), a bead on every uplink sized by
  the engine's queue rule on that link's load, and on the worst link one
  tick per flow the hash put there beside a bracket at the fair share. The
  Link health panel then prices keeping the gray link against draining it
  onto the leaf's other uplinks, which each carry S/(S − 1) of what they
  did: drain under steady traffic, drain later under an all-reduce that
  would push the survivors past the 0.9 queue onset. `drain-gray` and
  `undrain-gray` events do it; the guided scenario is "Drain now or later?"
  (`#scenario=drain-or-keep`). The link's position, the even spread and the
  cost comparison are illustrative (`MODEL.md` section 4).

## Run

```
./scripts/start_all.sh     # backend :8034 background, frontend :5207 foreground
./scripts/stop_all.sh
```

Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd frontend && npm run build`
Frontend unit tests (the map's glyph arithmetic): `cd frontend && npm test`
(runs the repo root's Vitest; nothing is installed here)

A guided scenario opens paused at a tick with `#scenario=<id>&t=<seconds>`,
for example `#scenario=drain-or-keep&t=300`.

## Companions

Narrated twins: `DellPowerSwitchSN6000/` (:5185), `DellQuantumX800/`
(:5202), `DellPowerSwitchE3200/` (:5178). The endpoints band is
`PhysicsCompute/`'s XE9680s; the incast pattern is `PhysicsStorage/`'s
fan-out reads; the gray-failure payoff is `PhysicsData/`'s anomaly feed.

## Graded labs

Three labs (`#labs`, `#lab=<id>`) follow `docs/LAB_PATTERN.md`: a goal, the
ordinary controls, and a pure grader (`backend/app/labs.py`, routes
`GET /api/labs` and `POST /api/labs/{id}/grade`). Work is a whole-run mean rate
(goodput, effective all-reduce, non-collective goodput), and every constraint
is a criterion measured from the trace. Scores and rates are illustrative.

| Lab | Difficulty | Lesson |
|---|---|---|
| `elephants-on-a-budget` | 1 | A hash collision is a placement problem: adaptive routing and co-packaged optics fix it inside 8,000 W, and buying spines does not. |
| `non-blocking-minus-one` | 2 | Size oversubscription on the surviving spines: 1:1 as built is not 1:1 after a loss, so spread the endpoints over more leaves. |
| `collectives-past-a-liar` | 3 | SHARP makes the all-reduce target reachable on twelve switches, and a gray failure taxes about 11% ÷ leaves with every light green, so offer headroom. |

The labs cite two Explain entries added for them, `sharp` and `gray-failure`
(appended at the end of `presets.py`). In a static build the grade route runs
in the browser through the bundled engine, like `POST /api/simulate`.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
