"""Presets and the teaching layer — backend data.

Factory presets (sizing bundles), training-job presets, guided scenarios
(scripted walkthroughs that set the scenario and narrate what to watch),
and Explain entries (the equation behind each headline instrument, with
placeholders the frontend substitutes live). Teaching prose carries
reading levels 1/3/5.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    ComputeBlock,
    CostBlock,
    DataBlock,
    Explain,
    FabricBlock,
    FacilityBlock,
    FactoryConfig,
    FactoryPreset,
    GuidedScenario,
    JobPreset,
    ResilienceBlock,
    Scenario,
    SimEvent,
    SiteEnv,
    SoftErrorBlock,
    TrainingJob,
    VerifyPolicy,
)

# --- Factory presets --------------------------------------------------------

PILOT = FactoryConfig(
    compute=ComputeBlock(racks=1),
    data=DataBlock(storage_gbps=150),
    facility=FacilityBlock(mw_budget=0.15),
)

FACTORY = FactoryConfig(
    compute=ComputeBlock(racks=8),
    data=DataBlock(storage_gbps=1200),
    facility=FacilityBlock(mw_budget=1.2),
)

STARVED = FactoryConfig(
    compute=ComputeBlock(racks=16),
    data=DataBlock(storage_gbps=400),
    facility=FacilityBlock(mw_budget=2.5),
)

MEGA = FactoryConfig(
    compute=ComputeBlock(racks=64),
    data=DataBlock(storage_gbps=8000),
    facility=FacilityBlock(mw_budget=8.0),
)

FACTORY_PRESETS = [
    FactoryPreset(id="pilot", name="Pilot", config=PILOT,
                  blurb="One rack, one lesson: even a pilot is a factory in miniature."),
    FactoryPreset(id="factory", name="AI factory", config=FACTORY,
                  blurb="8 racks, 576 GPUs, a data platform that keeps up — the balanced build."),
    FactoryPreset(id="starved", name="Starved", config=STARVED,
                  blurb="16 racks of world-class compute behind a quarter of the storage it needs."),
    FactoryPreset(id="mega", name="Mega", config=MEGA,
                  blurb="64 racks at the edge of an 8 MW budget — no headroom for weather."),
]

# --- Training-job presets ---------------------------------------------------

FRONTIER_LLM = TrainingJob()
MOE = TrainingJob(tokens_per_gpu_s=350, data_gbps_per_gpu=2.5,
                  state_gb_per_gpu=16, ramp_h=24)
VISION = TrainingJob(tokens_per_gpu_s=60, data_gbps_per_gpu=6.0,
                     state_gb_per_gpu=4, ramp_h=12)

JOB_PRESETS = [
    JobPreset(id="frontier-llm", name="Frontier LLM", job=FRONTIER_LLM),
    JobPreset(id="moe", name="Mixture-of-experts", job=MOE),
    JobPreset(id="vision", name="Vision model", job=VISION),
]

# --- Guided scenarios --------------------------------------------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="stand-up",
        title="Stand up an AI factory",
        narration=[
            L(
                novice=(
                    "This is the whole story, squeezed into twenty days: "
                    "buying the racks, installing them, a day of testing, "
                    "and then, finally, training. A token is a small piece "
                    "of text the model learns from, and tokens per second "
                    "is the factory's output. Watch the top-left tile stay "
                    "at zero for the first four and a half days while the "
                    "cost tile counts up anyway. That wait is the time to "
                    "the first training token. The install pace used here, "
                    "two hours per rack, is the average xAI reached across "
                    "its whole Colossus build with many crews working at "
                    "once. It is not how long one crew needs for one rack. "
                    "Once training starts, each of the other tiles reports "
                    "on one of the blocks on the map."
                ),
                standard=(
                    "The full arc: procurement, rack install, bring-up, "
                    "ramp, steady training. Install runs at 2 h per rack, "
                    "which is the Colossus whole-project average (122 days "
                    "for about 1,500 racks, many crews in parallel), not "
                    "the time one crew needs for one liquid-cooled rack. "
                    "The headline is the time to the first training token: "
                    "the cost meter charges hardware amortization from hour "
                    "zero, and tokens start at hour 112. At steady state, "
                    "read the dashboard as a loop: tokens/s is compute × "
                    "fabric × data × resilience, MW and PUE price it, and "
                    "$/Mtok divides one by the other. Every earlier sim in "
                    "this suite is one line item here."
                ),
                expert=(
                    "Procure → install → bring-up → ramp; first training "
                    "token at t = 112 h (stand-up time, not serving-latency "
                    "TTFT). Install 2 h/rack is a project throughput "
                    "(Colossus, parallel crews), applied serially: a floor, "
                    "not a crew-hours model. Steady tokens/s = N·rate·Πgates; "
                    "$/Mtok = (energy + amortization)/tokens."
                ),
            ),
        ],
        question=(
            "Pause at hour 112, the first training token. How much does the "
            "cost tile say has been charged by then, and which phase of the "
            "wait would you shorten first?"
        ),
        scenario=Scenario(config=FACTORY, job=FRONTIER_LLM, duration_h=480),
    ),
    GuidedScenario(
        id="starved-cluster",
        title="The starved cluster",
        narration=[
            L(
                novice=(
                    "This factory trains on images, which are heavy to "
                    "read, so its storage is sized to match. Ten days in, "
                    "something breaks in the storage and it can deliver "
                    "only a quarter of what it did. The cause doesn't "
                    "matter. Watch the GPUs: nothing overheats and nothing "
                    "crashes. They wait. The storage now serves 1,200 of "
                    "the 3,456 GB/s the GPUs ask for, so the idle tile "
                    "jumps to 65% and tokens per second fall by the same "
                    "65%. Now look at facility power. It falls by only "
                    "about a quarter, because a GPU that is waiting for "
                    "data keeps spinning and still uses most of its "
                    "power. The hardware cost keeps counting too. So each "
                    "token costs more, and the cost tile climbs for the "
                    "rest of the run."
                ),
                standard=(
                    "A vision job (6 GB/s per GPU, 3,456 GB/s demand) on "
                    "a 4,800 GB/s platform. At t = 250 h the platform "
                    "degrades to 25% of nominal, 1,200 GB/s. Utilization "
                    "follows min(1, supply/demand) at once: idle due to "
                    "data jumps to 65% (not 75%, because the platform had "
                    "headroom) and tokens/s falls by the same 65%. Facility "
                    "power falls only about 23%, from 0.90 to 0.69 MW: a "
                    "starved GPU busy-waits and still burns an estimated "
                    "65% of the power of the work it was denied. "
                    "Amortization never pauses, so $/Mtok climbs from "
                    "about $11.4 to $13.9 by the end of the run. This is "
                    "the GPU twin's memory-bound roofline regime, "
                    "factory-sized. The job is a vision model on purpose: "
                    "text-only LLM pretraining reads far less than this, "
                    "and its storage pressure comes from checkpoint bursts."
                ),
                expert=(
                    "Vision job, D = 3,456 GB/s; S 4,800 → 1,200 at t = 250. "
                    "util = S/D = 0.35, idle 65%, tokens −65%. P_gpu follows "
                    "u + 0.65·(u_demanded − u) (stall estimate, shared with "
                    "PhysicsCompute), so facility −23%. $/Mtok ≈ k/util with "
                    "capex dominant. Text-only LLM ingest is kB/s per GPU; "
                    "there the storage term is t_ckpt, not S/D."
                ),
            ),
        ],
        question=(
            "Compare hour 249 with hour 300. By what share did tokens per "
            "second fall, by what share did facility power fall, and what "
            "happened to $ / million tokens between them?"
        ),
        scenario=Scenario(
            config=FACTORY.model_copy(update={"data": DataBlock(storage_gbps=4800)}),
            job=VISION, duration_h=480,
            events=[SimEvent(at_h=250, action="degrade-storage", value=25)],
        ),
    ),
    GuidedScenario(
        id="checkpoint-goldilocks",
        title="Checkpoint Goldilocks",
        narration=[
            L(
                novice=(
                    "This run saves its work only every eight hours. Watch "
                    "the token counter when a GPU fails. It doesn't only "
                    "pause, it goes backwards to the last save point, "
                    "because everything since then must be done again. The "
                    "event log shows how many billion tokens each failure "
                    "threw away. The losses get smaller through the run, "
                    "and that is arithmetic rather than luck: failures "
                    "arrive every 87 hours, saves happen every 8, and 87 "
                    "is not a whole number of 8s, so each failure lands "
                    "one hour closer to its save than the one before. "
                    "Nothing here is random. Now picture the opposite mistake: "
                    "saving every five minutes, so often that the saving "
                    "slows every hour of training. Between the two lies a "
                    "best interval, and you can work it out from how often "
                    "failures come and how long a save takes. Set the "
                    "checkpoint slider to 60 minutes, then to 5, and "
                    "compare 'tokens produced' in the run summary. The "
                    "panel on the left works the best interval out from "
                    "the formula — about 29 minutes here — but this "
                    "simulator counts in whole hours, so anything under "
                    "an hour looks the same to it: 60 minutes scores as "
                    "well as 29, and neither is wrong."
                ),
                standard=(
                    "Checkpoint interval set to 480 min. One checkpoint "
                    "write takes t_ckpt ≈ 4.8 s here (an estimate: 10 GB "
                    "of state per GPU × 576 GPUs ÷ 1,200 GB/s), and the "
                    "cluster fails about every 87 h (50k h per GPU ÷ 576). "
                    "The Young/Daly rule, the classic formula for the "
                    "interval that balances write time against lost work, "
                    "gives √(2·t_ckpt·MTBF) ≈ 29 min. Each failure rewinds "
                    "the token counter to the last checkpoint: the log "
                    "shows 2.39 B tokens lost at the first failure, "
                    "shrinking to 0.80 B by arithmetic rather than luck: "
                    "87 h is not a whole multiple of the 8 h save "
                    "interval, so each failure lands exactly an hour "
                    "closer to its checkpoint than the last, and the loss "
                    "falls by a flat 0.40 B each time. Re-run at 60 min and "
                    "at 5 min and read 'tokens produced': 60 wins. One "
                    "caveat: this engine ticks in whole hours, so rollback "
                    "loss under an hour rounds away and the curve is flat "
                    "below 60 min. 30 min scores slightly under 60 here "
                    "for that reason, and so does the panel's own 29 — "
                    "the validation panel reports the formula's optimum, "
                    "not this trace's, and near the top the curve is "
                    "broad enough that the two are within noise."
                ),
                expert=(
                    "I = 480 min ≫ I* = √(2·t_ckpt·MTBF) ≈ 29 min (t_ckpt ≈ "
                    "4.8 s, M ≈ 87 h). 600 h totals: 182.7 B at 480, 190.5 B "
                    "at 60, 187.7 B at 5. Two caveats: sub-hour rollback is "
                    "below the 1 h tick, so the curve is flat under 60 min "
                    "and 30 does not beat 60; and failures here are "
                    "periodic, not memoryless, so Young/Daly is a guide, "
                    "not this trace's exact optimum. The interior optimum "
                    "is test-pinned at 5/60/480 only."
                ),
            ),
        ],
        question=(
            "Run 5, 60 and 480 minutes and read 'tokens produced' in the run "
            "summary each time. Which finishes with the most, and how many "
            "billion tokens separate it from the other two?"
        ),
        scenario=Scenario(
            config=FACTORY.model_copy(update={
                "resilience": ResilienceBlock(checkpoint_interval_min=480),
            }),
            job=FRONTIER_LLM, duration_h=600,
        ),
    ),
    GuidedScenario(
        id="warm-day",
        title="Warm day at 90% of budget",
        narration=[
            L(
                novice=(
                    "This factory was sized close to its building's power "
                    "limit — 90% on a mild day. Ten days in, the weather "
                    "turns: the cooling plant works harder, so the same "
                    "computing suddenly needs more total power, and the "
                    "building has none to give. (The log calls this PUE: "
                    "total building power divided by computer power, so "
                    "PUE +0.2 means 20% more overhead.) Something must "
                    "yield, and "
                    "the least bad choice is the GPUs slowing down "
                    "gracefully. Watch tokens per second dip while the "
                    "power line hugs the budget ceiling — the weather, "
                    "showing up in the arithmetic. The dip is small: the "
                    "GPUs run at about 97% of their normal clock speed, "
                    "which saves about 6% of their working power and "
                    "costs under 2% of the tokens, because a slower clock "
                    "saves power much faster than it loses speed. To "
                    "price it, read "
                    "'tokens produced' in the run summary, then raise the "
                    "facility budget slider and read it again: the "
                    "difference is what the warm spell cost. Keep raising "
                    "the budget until the number stops improving, and "
                    "that is the headroom the day needed. Then put the "
                    "budget back, switch 'Power cap acts on' from GPU "
                    "clock to Utilization, and run it once more: that is "
                    "the same cap done the crude way, by leaving GPUs "
                    "idle, and it costs more than three times as much."
                ),
                standard=(
                    "Facility sized to ~90% of budget; at t=250 h a warm "
                    "day adds 0.2 to PUE. Facility = IT × PUE now exceeds "
                    "the budget, so the engine sheds load — GPU clocks "
                    "cap until facility sits exactly on the ceiling — and "
                    "tokens/s pays the difference until the weather "
                    "breaks at t=350 h. The clock settles at 97.4%: "
                    "dynamic power goes as clock to the 2.5, so that sheds "
                    "6.3% of it, and with 30% of each step memory-bound "
                    "tokens/s falls 1.8% (110,445 to 108,445). PUE headroom and compute headroom "
                    "are the same budget wearing different clothes. The "
                    "page shows no counterfactual, so measure it: note "
                    "'tokens produced', raise the facility budget, "
                    "re-read, and sweep upward until the total stops "
                    "moving — that budget is the headroom the warm day "
                    "would have needed. Then set 'Power cap acts on' to "
                    "Utilization at the original budget: the same watts "
                    "shed by idling GPUs cost 6.3% of tokens/s, not 1.8%."
                ),
                expert=(
                    "ΔPUE +0.2 at 90% budget → cap: φ solved so IT·PUE = "
                    "budget, φ = 0.974; P_dyn ∝ φ^2.5 (−6.3%), tokens ∝ "
                    "1/((1 − m)/φ + m) (−1.8% at m = 0.3). Cooling "
                    "excursions are compute excursions at tight budgets. "
                    "No counterfactual is displayed: sweep B and re-read "
                    "tokens_total; cap_mode = utilization gives the "
                    "linear cap (−6.3%)."
                ),
            ),
        ],
        question=(
            "Note 'tokens produced' in the run summary, then raise the "
            "facility budget slider and read it again. How many billion "
            "tokens did the warm spell cost, and what budget stops the "
            "total improving? Then, at the original budget, switch 'Power "
            "cap acts on' from GPU clock to Utilization and run again: "
            "which costs more tokens, and why does the clock cost less?"
        ),
        scenario=Scenario(
            config=FACTORY.model_copy(update={
                "facility": FacilityBlock(mw_budget=0.95),
            }),
            job=FRONTIER_LLM, duration_h=480,
            events=[
                SimEvent(at_h=250, action="warm-day", value=0.2),
                SimEvent(at_h=350, action="end-warm-day"),
            ],
        ),
    ),
    GuidedScenario(
        id="soft-errors-denver",
        title="Move the factory to Denver: soft errors",
        narration=[
            L(
                novice=(
                    "Cosmic rays make neutrons in the air, and a neutron "
                    "can flip a bit in a chip. Most flips land in memory "
                    "that fixes itself; some crash the job, like a broken "
                    "GPU; a few change a number and nobody notices. That "
                    "last kind, silent corruption, is the dangerous one, "
                    "because a checkpoint saves the mistake along with "
                    "everything else. This factory sits in Denver, 1,609 "
                    "metres up, where there are about four times as many "
                    "neutrons as at sea level. The crashes barely change: "
                    "the best checkpoint interval moves from 28.7 to 28.4 "
                    "minutes. The silent kind quadruples, so the state "
                    "should be checked about every 6 hours instead of "
                    "every 12. Every chip number here is illustrative."
                ),
                standard=(
                    "Soft errors on, site altitude 1,609 m: F_alt = 4.01 "
                    "(attenuation length 131.3 g/cm², an estimate). "
                    "Detected-uncorrectable errors fold into the crash "
                    "rate: cluster MTBF 86.3 h at sea level becomes 84.7 h, "
                    "the refined interval 28.70 to 28.44 min. Silent "
                    "corruption, after a 50% benign share, quadruples; a "
                    "replica-hash check (q = 0.6, the share landing after "
                    "the all-reduce) should run every V* = 6.17 h, k* = 6 "
                    "checkpoints, against 12.37 h at sea level, with 8 "
                    "verified checkpoints kept. Per-structure FIT, AVF and "
                    "coverage are illustrative."
                ),
                expert=(
                    "1,609 m: F_alt 4.01. M 86.3 → 84.7 h; I* 28.70 → "
                    "28.44 min. SDC ×4: V* 12.37 → 6.17 h (k* 12 → 6) at "
                    "q 0.6; keep 8. Illustrative structures."
                ),
            ),
        ],
        question=(
            "How far did the checkpoint interval move, how far did the "
            "verification window, and what do both read at altitude 0?"
        ),
        scenario=Scenario(
            config=FACTORY.model_copy(update={"soft_errors": SoftErrorBlock(
                enabled=True, site=SiteEnv(altitude_m=1609),
                verify=VerifyPolicy(every_k_checkpoints=6, keep_verified=8),
            )}),
            job=FRONTIER_LLM, duration_h=720,
        ),
    ),
]

# --- DCI-295: the utility asks the factory to shed load -----------------------

def _curtail(fraction: float, method: str = "clock") -> list[SimEvent]:
    """Two hours of curtailment in steady training, 30 minutes' notice."""
    return [
        SimEvent(at_h=300, action="curtail", value=fraction, notice_min=30,
                 method=method),  # type: ignore[arg-type]
        SimEvent(at_h=302, action="end-curtail"),
    ]


GUIDED_SCENARIOS += [
    GuidedScenario(
        id="the-utility-calls",
        title="The utility calls",
        narration=[
            L(
                novice=(
                    "On a hot evening the power company is short of "
                    "electricity and asks this factory to use a fifth "
                    "less for two hours, with half an hour's warning. "
                    "There are three ways to say yes, and the table under "
                    "the run summary shows all three. The first is to "
                    "slow every graphics chip (GPU) a little: each runs at "
                    "about nine tenths of its normal speed, and the "
                    "factory makes about 8% fewer tokens for those two "
                    "hours. The second is to switch part of the job off: "
                    "140 of the 576 chips have to sit idle, because an "
                    "idle chip still uses some power, and the job must be "
                    "restarted twice. That loses about six times as "
                    "much. The third is to stop the job, which loses more "
                    "than two full hours of work. This run plays the "
                    "first. All the chip figures are estimates."
                ),
                plain=(
                    "At hour 300 the utility asks for 20% less load for "
                    "two hours, with 30 minutes' notice. The factory was "
                    "drawing 0.854 MW, so it must hold 0.683 MW. This run "
                    "meets it with the GPU clock: every GPU runs at 0.895 "
                    "of full clock and tokens per second fall 7.6%. The "
                    "table compares the other two ways. Idling GPUs parks "
                    "140 of 576 and restarts the job twice; it loses 0.93 "
                    "hours of output against the clock's 0.15. Stopping "
                    "the job loses 2.25 hours. Estimates throughout."
                ),
                standard=(
                    "A curtailment request at t=300: shed 20% of facility "
                    "power for two hours, 30 minutes' notice. Baseline "
                    "0.854 MW, target 0.683 MW. Met by the clock (the cap "
                    "of the warm-day scenario, with the utility's target "
                    "in place of the budget): clock 0.895, GPU power down "
                    "21.2%, tokens per second down 7.6%, 0.15 factory-hours "
                    "lost over the two hours and no restart. The facility "
                    "cut is 20%; the GPU cut is deeper because the fabric, "
                    "the storage and the other IT load do not shrink. Met "
                    "by shrinking the job: 140 of 576 GPUs parked at idle "
                    "draw (24.3%), a 15-minute restart at the smaller size "
                    "and another at full size, 0.93 factory-hours. Met by "
                    "stopping: 2.25 factory-hours, and the site drops 82% "
                    "where 20% was asked. Idle draw, the clock exponent, "
                    "the memory-bound share and the restart time are "
                    "estimates; the request is this scenario's, not a "
                    "utility programme's terms."
                ),
                technical=(
                    "Curtail 20% of facility MW, t=300 to 302, notice 30 "
                    "min. Clock: φ = 0.895, GPU power −21.2%, tokens/s "
                    "−7.6%, 0.152 factory-hours. Shrink: 140/576 parked "
                    "(24.3%), two 15-min restarts, checkpoint written on "
                    "notice, 0.925 factory-hours. Stop: 2.25. Per GPU at "
                    "full utilization the closed forms give φ = 0.902, "
                    "−7.1% and 22.7% parked for a 20% GPU cut; the run is "
                    "on facility MW at 95.9% utilization."
                ),
                expert=(
                    "20% of facility MW for 2 h: clock φ 0.895, −7.6% "
                    "tokens/s, 0.15 factory-h; shrink 24.3% parked + 2 "
                    "restarts, 0.93; stop 2.25. Estimated constants."
                ),
            ),
        ],
        question=(
            "Which method lost the fewest tokens, and by what factor? Then "
            "set the notice to zero and the checkpoint interval to four "
            "hours: what does shrinking cost now?"
        ),
        scenario=Scenario(
            config=FACTORY, job=FRONTIER_LLM, duration_h=480,
            events=_curtail(0.2),
        ),
    ),
    GuidedScenario(
        id="the-utility-calls-deep",
        title="A cut past the clock's floor",
        narration=[
            L(
                novice=(
                    "This time the power company asks for four fifths "
                    "less. Slowing the chips cannot do that on its own: "
                    "the model will not run a chip below half speed, and "
                    "at half speed the chips still use about 28% of their "
                    "full power. So the factory slows every chip to half "
                    "and then also gives each one less work to do, until "
                    "it fits. The log says so. It still makes about a "
                    "tenth of its usual tokens, which is more than "
                    "switching chips off would leave, and far more than "
                    "stopping. Below about 82% there is nothing left to "
                    "shed: idle chips and the network gear draw the rest."
                ),
                plain=(
                    "The request is 80% for two hours: from 0.854 MW to "
                    "0.171 MW. The clock stops at half speed, where a GPU "
                    "still draws 27.6% of peak, so the engine sheds the "
                    "rest by holding work back: utilization falls to "
                    "16.4%. Tokens per second fall 90%. Shrinking parks "
                    "559 of 576 GPUs and loses more; stopping loses the "
                    "most. The log names the moment the clock runs out."
                ),
                standard=(
                    "Shed 80% of facility power. Per GPU the clock alone "
                    "carries a cut of 72.4% of GPU power at its floor of "
                    "half clock (0.12 + 0.88 × 0.5^2.5 = 0.276 of peak), "
                    "at 58.8% of speed. This request is past that, so the "
                    "engine holds the clock at 0.5 and sheds utilization "
                    "to 16.4%, and the log says the clock alone could not "
                    "carry it. The target, 0.171 MW, is met: 1.80 "
                    "factory-hours lost over two hours, against 2.20 by "
                    "shrinking (559 of 576 GPUs parked) and 2.25 by "
                    "stopping. With every GPU idle the site still draws "
                    "0.149 MW, so no request deeper than 82.5% can be met "
                    "at all. Estimates throughout."
                ),
                technical=(
                    "80% of facility MW. Clock floor 0.5: GPU power 0.276 "
                    "of peak, a 72.4% cut, speed 0.588. Beyond it u is "
                    "shed to 16.4%; target 0.171 MW met; 1.80 factory-h "
                    "vs shrink 2.20, stop 2.25. Idle floor of the site "
                    "0.149 MW (17.5% of baseline)."
                ),
                expert=(
                    "80%: φ pinned at 0.5 (72.4% GPU cut), u shed to "
                    "16.4%, 1.80 factory-h; shrink 2.20, stop 2.25. Site "
                    "idle floor 17.5% of baseline."
                ),
            ),
        ],
        question=(
            "Lower the request until the log no longer says the clock could "
            "not carry it. How deep a cut can the clock carry on its own?"
        ),
        scenario=Scenario(
            config=FACTORY, job=FRONTIER_LLM, duration_h=480,
            events=_curtail(0.8),
        ),
    ),
]

# --- Explain entries ----------------------------------------------------------

EXPLAINS = [
    Explain(
        id="tokens-per-s",
        title="Tokens per second",
        equation="tokens/s = GPUs × rate × (data_util × fabric_eff × (1 − ckpt tax) × ramp)",
        inputs=["GPUs online", "data availability", "fabric efficiency",
                "checkpoint tax", "tokens/s"],
        explanation=L(
            novice=(
                "A token is a small piece of text (or of an image) that "
                "the model learns from, and tokens per second is the "
                "factory's output. Start with what the GPUs could do — "
                "each one works through tokens at some rate when nothing "
                "holds it back — and "
                "then multiply by every gate that does hold it back: "
                "whether data arrives fast enough, how much the network "
                "loses coordinating thousands of chips, the time spent "
                "saving progress, and the early-days ramp while the run "
                "is being tuned. Each gate is a number between zero and "
                "one, so the gates only ever subtract. The factory's "
                "output is the product of its weakest links."
            ),
            standard=(
                "Peak throughput (GPUs × per-GPU rate — an illustrative "
                "200 tokens/s for a frontier model; Meta's Llama 3.1 405B "
                "figures work out to ~140 on H100s) is multiplied by "
                "four gates, each 0–1: data availability min(1, "
                "supply/demand), fabric efficiency (topology and "
                "oversubscription), the checkpoint write tax, and the "
                "ramp. The gates are the earlier sims in this suite, "
                "reduced to their one number each."
            ),
            expert=(
                "N·r·Πg, g ∈ {min(1,S/D), η_fabric, 1−τ_ckpt, ramp}. "
                "Each gate is one sibling sim's summary statistic."
            ),
        ),
    ),
    Explain(
        id="idle-data",
        title="GPU idle due to data",
        equation="idle% = (1 − min(1, storage GB/s ÷ demand GB/s)) × 100",
        inputs=["storage supply", "cluster demand", "idle %", "tokens/s"],
        explanation=L(
            novice=(
                "Every GPU wants a steady diet of training data. Add up "
                "the appetite of every GPU and compare it with what the "
                "storage can serve: if the kitchen can only deliver a "
                "quarter of the orders, the diners spend three quarters "
                "of their time waiting, no matter how fast they could "
                "eat. This gauge is that waiting, as a percentage — the "
                "single most common way expensive AI clusters are "
                "quietly wasted."
            ),
            standard=(
                "Demand is GPUs × per-GPU data rate; supply is the "
                "platform's aggregate GB/s. Utilization is their ratio, "
                "capped at 1, and this gauge is the shortfall. It is the "
                "GPU twin's memory-bound roofline regime one level up: "
                "same shape, the axis relabeled from HBM bandwidth to "
                "storage bandwidth."
            ),
            expert=(
                "1 − min(1, S/D). The roofline's memory-bound branch, "
                "promoted from HBM to the data platform."
            ),
        ),
    ),
    Explain(
        id="facility-mw",
        title="Facility power",
        equation="facility MW = (GPU + fabric + storage + other) × PUE ≤ budget",
        inputs=["GPU MW", "fabric MW", "storage MW", "PUE", "facility MW", "budget"],
        explanation=L(
            novice=(
                "Add up what the computers draw, then multiply by the "
                "building's overhead — mostly cooling, and the number on "
                "the PUE tile — to get what the "
                "utility actually bills. That total must fit under the "
                "building's limit at every moment. In this simulator, "
                "when it doesn't fit, the GPUs slow down until it does: "
                "the gentlest of the available failures, and one you can "
                "watch happen on a warm day."
            ),
            standard=(
                "The power identity, asserted every tick: subsystem "
                "draws sum to IT MW, facility = IT × PUE (≈1.15 liquid, "
                "≈1.45 air), and the budget is enforced by shedding GPU "
                "clocks — solving for the clock fraction at which facility "
                "sits exactly on the ceiling (the tile then reads "
                "CAPPED, with the clock beside it). The multiplier is the PUE tile's number. The "
                "R760Thermal and IR7000 "
                "sims are this identity at one-box and one-rack scale."
            ),
            expert=(
                "ΣP·PUE ≤ B enforced by solving φ (then u under the "
                "clock floor) s.t. equality. Same "
                "identity as R760Thermal/IR7000, top of the stack."
            ),
        ),
    ),
    Explain(
        id="pue",
        title="PUE — power usage effectiveness",
        equation="PUE = facility MW ÷ IT MW",
        inputs=["cooling type", "weather", "PUE", "facility MW", "budget"],
        explanation=L(
            novice=(
                "PUE stands for power usage effectiveness: total building "
                "power divided by the power the computers use. A PUE of "
                "1.15 means that for every 100 watts of computing the "
                "building draws 115, and the extra 15 goes mostly to "
                "cooling. Lower is better and 1.0 would be perfect. On a "
                "warm day the cooling works harder, so PUE rises, and the "
                "same computing needs more total power. If that total "
                "would go over the building's limit, the facility power "
                "tile reads CAPPED and the GPUs slow down to fit."
            ),
            standard=(
                "Power usage effectiveness: facility power ÷ IT power, "
                "the building's overhead multiplier. Here it is an input "
                "rather than a result: about 1.15 for direct liquid "
                "cooling and 1.45 for air (both estimates), plus whatever "
                "a warm-day event adds. Because facility = IT × PUE must "
                "stay under the budget, a PUE excursion at a tight budget "
                "comes straight out of GPU clocks. That is the CAPPED "
                "state on the facility power tile."
            ),
            expert=(
                "PUE = P_facility/P_IT; exogenous here (1.15 liquid, 1.45 "
                "air, + event Δ). At fixed B, ΔPUE maps to Δφ via the cap."
            ),
        ),
    ),
    Explain(
        id="usd-per-mtok",
        title="Cost per million tokens",
        equation="$/Mtok = (energy $ + amortized capex $) ÷ tokens produced",
        inputs=["facility MW", "$ per kWh", "hardware cost, spread over its life",
                "tokens total", "$/Mtok"],
        explanation=L(
            novice=(
                "The dollar figures here are illustrative, and 'charged so "
                "far' is not cash paid out: it is what the run has used "
                "up. Two meters run all the time: the electricity bill "
                "(facility power times the tariff) and the cost of the "
                "hardware itself, spread over its useful life — and the "
                "hardware meter is usually the bigger one. Divide "
                "everything spent by every token produced and you get "
                "the factory's unit price. Notice that anything that "
                "wastes tokens — starved storage, missed checkpoints, a "
                "warm day — raises this number without touching either "
                "meter."
            ),
            standard=(
                "Energy (facility MW × tariff) plus straight-line rack "
                "amortization ($3.0 M per rack over four years, "
                "illustrative), divided by cumulative tokens. The "
                "'charged so far' figure is that sum to date, not cash "
                "out. Amortization "
                "dominates at today's rack prices, which is why the idle "
                "gauge is priced in dollars: a GPU waiting for data costs "
                "nearly as much as one working. Every inefficiency on "
                "this dashboard reappears here, divided by fewer tokens."
            ),
            expert=(
                "(MW·tariff + capex/amort)/tokens; capex-dominated, so "
                "$/Mtok ≈ k/utilization. Idle is priced, not just shown."
            ),
        ),
    ),
    Explain(
        id="ttft",
        title="Time to the first training token",
        equation="TTFT = procure 72 h + racks × 2 h install + bring-up 24 h",
        inputs=["racks", "install hours per rack", "bring-up", "TTFT",
                "hardware cost, spread over its life"],
        explanation=L(
            novice=(
                "How long after the order until the first piece of work "
                "gets done. Three waits, added up: about three days to "
                "get the hardware (compressed here — in real life it is "
                "months), then roughly two hours for each rack to be "
                "installed and plumbed, then a day of testing the whole "
                "cluster before training starts. Eight racks make that "
                "72 + 16 + 24 = 112 hours. The tile counts down to it. "
                "The two hours per rack is the average pace xAI reached "
                "across its whole Colossus build, with many crews "
                "working at once — not how long one crew needs for one "
                "rack. This is the only tile that measures waiting, and "
                "the hardware meter runs through all of it."
            ),
            standard=(
                "Stand-up time, not serving latency: procurement (72 h, "
                "compressed for the sim) + racks × install_h_per_rack "
                "(2 h, the Colossus whole-project average — 122 days for "
                "about 1,500 racks with parallel crews, applied serially "
                "here as a floor) + bring-up (24 h, estimate). Eight "
                "racks give 112 h. Doubling the cluster lengthens only "
                "the middle term, so TTFT grows sub-linearly while "
                "amortization, which runs from hour zero, grows linearly "
                "— which is why the cost tile reads high on day one."
            ),
            expert=(
                "TTFT = 72 + 2N + 24 h (N racks); install rate is a "
                "project throughput applied serially. Only the 2N term "
                "scales; capex accrual is linear in N from t = 0, so "
                "$/Mtok at first token rises with N."
            ),
        ),
    ),
    Explain(
        id="checkpoint",
        title="Checkpoint economics",
        equation="overhead(I) = t_ckpt/(I + t_ckpt) + rollback(I)/MTBF  →  I* = √(2·t_ckpt·MTBF)",
        inputs=["checkpoint interval", "write time", "cluster MTBF", "overhead %"],
        explanation=L(
            novice=(
                "Saving your work costs a little time every time you do "
                "it; losing your work costs everything back to the last "
                "save. Save too often and the saving is the waste; too "
                "rarely and one failure erases hours. Because a big "
                "cluster fails on a near-schedule — one GPU's rarity "
                "divided by thousands of GPUs — the best interval is a "
                "formula, not a feeling, and the validation panel works "
                "it out for your build."
            ),
            standard=(
                "t_ckpt is the time one checkpoint write takes: state per "
                "GPU × GPUs ÷ storage GB/s, about 4.8 s on the default "
                "build (an estimate). I is the interval between "
                "checkpoints. The write tax is t_ckpt/(I + t_ckpt); the failure cost "
                "is the expected rollback per cluster-MTBF. They trade "
                "with an interior optimum at the Young/Daly point "
                "I* = √(2·t_ckpt·MTBF). In the engine the rollback is "
                "not a formula but an event: the token counter genuinely "
                "rewinds to the last checkpoint, so the optimum emerges "
                "in the totals. The engine ticks in whole hours, so "
                "rollback loss under an hour rounds away and intervals "
                "below 60 min score about the same."
            ),
            expert=(
                "Young/Daly: I* = √(2·t_c·M), t_c = state/S. Engine "
                "implements rollback literally on periodic (not "
                "memoryless) failures at a 1 h tick: flat below 60 min; "
                "interior optimum test-pinned at 5/60/480."
            ),
        ),
    ),
    Explain(
        id="clock-cap",
        title="Why a clock cap is cheap",
        equation=(
            "GPU W = idle + (peak − idle) × utilization × clock^2.5 ; "
            "speed = 1 ÷ ((1 − m) ÷ clock + m)"
        ),
        inputs=["budget", "PUE", "allowed GPU W", "clock", "tokens / second"],
        explanation=L(
            novice=(
                "When the building runs out of power, the GPUs are not "
                "switched off or left idle: their clock — how fast the "
                "chip ticks — is turned down a little, and the voltage "
                "with it. That saves power much faster than it loses "
                "speed. On top of that, part of every training step is "
                "spent waiting on memory, and that part takes the same "
                "time at any clock. In this model, cutting the working "
                "power by 10% costs about 3% of the tokens; cutting it by "
                "half costs about 18%. The model will not go below half "
                "clock; past that it makes the GPUs do less work "
                "instead, which costs tokens one for one. The exponent, "
                "the memory share and the half-clock floor are estimates."
            ),
            standard=(
                "The cap acts through the clock. Dynamic power is C·V²·f, "
                "and with voltage following frequency it falls as clock "
                "to the 2.5 (an estimate, the same exponent as the "
                "PhysicsCompute sim), while the step slows less than the "
                "clock because the memory-bound share m (0.3 by default) "
                "does not stretch. Allowing 90, 80, 70, 60 and 50% of "
                "dynamic power leaves 97.1, 93.9, 90.3, 86.3 and 81.7% of "
                "tokens, where shedding utilization would leave 90, 80, "
                "70, 60 and 50%. Below a clock floor of 0.5 the engine "
                "sheds utilization as well. 'Power cap acts on' in the "
                "build panel switches to the linear model for comparison. "
                "Simplification: the whole dynamic range is scaled by the "
                "clock, though HBM and fabric power do not follow the "
                "core clock, so the saving is slightly overstated; and "
                "real capping is firmware-driven, not one clock."
            ),
            expert=(
                "P = P_idle + ΔP·u·φ^α, α = 2.5; rate ∝ u/((1 − m)/φ + m), "
                "m = 0.3. φ* = (P_dyn,allowed/(ΔP·u))^(1/α); φ ≥ 0.5, then "
                "shed u. All of ΔP scaled by φ^α (overstates: HBM, "
                "fabric). cap_mode = utilization: rate ∝ P_dyn."
            ),
        ),
    ),
    Explain(
        id="curtailment",
        title="Shedding load for the utility",
        equation=(
            "GPU W = idle + (peak − idle) × clock^2.5 ; GPUs to park = "
            "cut ÷ (1 − idle share)"
        ),
        inputs=["request", "baseline MW", "target MW", "clock", "GPUs parked", "tokens lost"],
        explanation=L(
            novice=(
                "A power company can ask a large site to use less for a "
                "while. Slowing every GPU a little is the cheap way to "
                "agree, because a chip's power drops much faster than its "
                "speed: a fifth less power costs about a fourteenth of the "
                "tokens. Switching GPUs off sounds the same and is not. A "
                "switched-off GPU in this model still draws about an "
                "eighth of its full power, so nearly a quarter of them "
                "must be parked to save a fifth, and the job has to "
                "restart when it shrinks and again when it grows back. "
                "Many training jobs cannot shrink at all and would have "
                "to stop. Every chip figure here is an estimate."
            ),
            plain=(
                "To cut GPU power by 20% the clock goes to 0.902 and "
                "tokens fall 7.1%. Idling GPUs instead parks 22.7% of "
                "them, because an idle GPU still draws 12% of peak, and "
                "adds two restarts. The clock can carry a cut of up to "
                "72.4% of GPU power, at 41% fewer tokens; past that the "
                "engine holds work back as well. These are per-GPU "
                "figures at full load; the run on screen is the whole "
                "site, so its numbers differ a little."
            ),
            standard=(
                "Per GPU at full utilization, with idle share i = 0.12, "
                "exponent 2.5 and memory-bound share 0.3: a cut c needs "
                "clock ((1 − c − i) ÷ (1 − i))^(1/2.5) and leaves speed 1 "
                "÷ (0.3 + 0.7 ÷ clock). For 10, 20, 30, 40 and 60% the "
                "clock is 0.953, 0.902, 0.846, 0.785 and 0.633 and the "
                "tokens lost 3.3, 7.1, 11.3, 16.1 and 28.9%; parking "
                "GPUs for the same cuts takes 11.4, 22.7, 34.1, 45.5 and "
                "68.2% of them. The half-clock floor carries 72.4% at "
                "41.2% fewer tokens. The engine applies the request to "
                "facility megawatts, where the fabric, storage and other "
                "IT load do not shrink, so the GPU cut is deeper than the "
                "request. A shrink or a stop without notice to "
                "checkpoint also rewinds to the last checkpoint; on this "
                "model's one-hour tick that loss shows only when the "
                "checkpoint interval is longer than an hour. Elastic "
                "training is not universal. All constants are estimates "
                "and no utility programme's terms are modelled."
            ),
            technical=(
                "φ(c) = ((1 − c − i)/(1 − i))^(1/α), s = 1/(m + (1 − m)/φ); "
                "parked share c/(1 − i); floor cut (1 − i)(1 − φ_min^α) = "
                "0.724. Request is on facility MW: target = min(budget, "
                "(1 − value) × last hour's draw). Shrink and stop charge "
                "the build's restart time; rewind = tokens since the "
                "last checkpoint unless the notice covers a write."
            ),
            expert=(
                "φ = ((1 − c − i)/(1 − i))^(1/α); parked = c/(1 − i); "
                "floor 72.4% at s = 0.588. Facility-MW target; restart "
                "and rewind from the build. Estimates."
            ),
        ),
    ),
]
