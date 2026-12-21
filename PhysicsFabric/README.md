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
- **ECMP over LAGs** (DCI-393). Set "Wires per spine link" above 1 and each
  spine link becomes a port-channel. If the LAG picks its wire from the same
  hash value ECMP picked the spine with, a leaf reaches only S·m ÷ gcd(S, m)
  of its S·m wires: 4 of 8 for four spines and two wires, where the worst wire
  holds 8.34 of 16 elephants against a fair 2.00, exactly what four single
  links would give. A seed that only XORs the hash moves the dark wires and
  keeps their number; a second hash function, other bits of the hash or
  adaptive routing uses all 8 (6.00 flows). Losing a spine makes gcd(3, 2) = 1
  and cools the worst wire to 6.84. The guided scenario is "Half the wires
  dark" (`#scenario=lag-polarized`); the map draws each link as its wires,
  gray and dashed where no flow can land. The exact figures are checked
  against `tools/fabric_polarization_tables.py`, and the proofs and the
  differences from the catalog spec are in `spec_polarization.md`. The four
  hashes are configurations, not any vendor's defaults, and the flow hash is
  taken as uniform.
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

- **Which optic, read from its laser** (DCI-348). The margin is the
  receiver's view. The Link health panel now also reads the transmitter:
  seven synthetic lanes, each with 180 days of laser bias, transmit power,
  far-end receive power and margin (`GET /api/lanehealth`). A module holds its
  light steady by raising the laser's current, so wear shows as rising bias
  with flat light, and the margin does not move until the current is at its
  ceiling. Past a ceiling reached at five years the margin falls about
  0.0008 dB a day, 63 times slower than the worked forecast's 0.05, and 1 dB
  of light takes 2.16 times as long again (0.78 on a linear wear law). The
  lasers that do fail bend upward first: a 28-day curvature test catches 265
  of 400 on the twin's assumed defect with a median 27 days' warning when the
  corrected reading is steady to 0.5%, and 50 of 400 at 2%. Four trends
  looked up in one table tell a wearing laser from a dirty connector or a
  tired receiver, and only two causes can lead to a swap. Sudden failures
  with no trend are not predicted (assumed 0.5% of lanes a year). The 0.4 eV
  activation energy is a Telcordia default quoted by a paper read for this
  item; the headroom, the wear exponent, the defect, the fleet's 20-year
  median life and every threshold are estimates, and the lanes are exhibits,
  not links of the run. Second implementation:
  `tools/fabric_laser_tables.py`; derivation, sources and differences from
  the catalog spec: `spec_laserlife.md`.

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
(:5202), `DellPowerSwitchE3200/` (:5332). The endpoints band is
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
