"""Presets and the teaching layer for the fabric simulator."""

from __future__ import annotations

from .leveling import L
from .models import (
    ConfigPreset,
    Explain,
    FabricConfig,
    GuidedScenario,
    Scenario,
    SimEvent,
    Workload,
    WorkloadPreset,
)

# --- Config presets --------------------------------------------------------

CAMPUS = FabricConfig(
    product="e3200", spines=1, leaves=4, endpoints_per_leaf=48,
    downlink_gbps=1, uplink_gbps=10,
    poe_aps=16, poe_cameras=10, poe_phones=31, poe_budget_w=740,
)

SN6000_STATIC = FabricConfig(
    product="sn6000", spines=4, leaves=8, endpoints_per_leaf=16,
    downlink_gbps=400, uplink_gbps=800,
    adaptive_routing=False, lossless_roce=True, cpo_optics=False,
)

SN6000_ADAPTIVE = SN6000_STATIC.model_copy(update={"adaptive_routing": True})

X800_FABRIC = FabricConfig(
    product="x800", spines=4, leaves=8, endpoints_per_leaf=16,
    downlink_gbps=400, uplink_gbps=800, sharp=True,
)

# DCI-393: the static fabric with every 800 Gb/s spine link made of two
# 400 Gb/s wires. "Polarized": the leaf and the spine both pick the wire from
# the hash value ECMP picked the spine with. "Fixed": a second, independent
# hash picks the wire.
LAG_POLARIZED = SN6000_STATIC.model_copy(update={
    "lag_members": 2, "lag_hash": "same", "spine_lag_hash": "same",
})
LAG_FIXED = SN6000_STATIC.model_copy(update={"lag_members": 2})

CONFIG_PRESETS = [
    ConfigPreset(id="campus", name="E3200 campus floor", config=CAMPUS,
                 blurb="4 access switches, 57 PoE devices — the human-scale fabric."),
    ConfigPreset(id="sn6000-static", compare_preset_id="sn6000-adaptive", name="SN6000 · static ECMP", config=SN6000_STATIC,
                 blurb="RoCE lossless, hashing left alone — collisions included."),
    ConfigPreset(id="sn6000-adaptive", name="SN6000 · adaptive", config=SN6000_ADAPTIVE,
                 blurb="Spectrum-X adaptive routing on — the before/after."),
    ConfigPreset(id="x800", compare_preset_id="sn6000-adaptive", name="Quantum-X800 + SHARP", config=X800_FABRIC,
                 blurb="Credit-lossless InfiniBand with in-network collectives."),
    ConfigPreset(id="lag-polarized", compare_preset_id="lag-fixed", name="SN6000 · LAG, one hash", config=LAG_POLARIZED,
                 blurb="Two 400G wires per spine link, wire chosen from the ECMP hash: half the wires carry nothing."),
    ConfigPreset(id="lag-fixed", name="SN6000 · LAG, second hash", config=LAG_FIXED,
                 blurb="The same wires with an independent LAG hash: all of them carry flows."),
]

# --- Workload presets ------------------------------------------------------

STEADY = Workload(demand_gbps=8000, pattern="uniform", collective_pct=0)
ALLREDUCE = Workload(demand_gbps=16000, pattern="alltoall", collective_pct=70)
INCAST = Workload(demand_gbps=12000, pattern="incast", collective_pct=0)
ELEPHANTS = Workload(demand_gbps=10000, pattern="elephant", collective_pct=0)
CAMPUS_DAY = Workload(demand_gbps=24, pattern="uniform", collective_pct=0)

WORKLOAD_PRESETS = [
    WorkloadPreset(id="steady", name="Steady uniform", workload=STEADY),
    WorkloadPreset(id="allreduce", name="Training all-reduce", workload=ALLREDUCE),
    WorkloadPreset(id="incast", name="Storage incast", workload=INCAST),
    WorkloadPreset(id="elephants", name="Elephant flows", workload=ELEPHANTS),
    WorkloadPreset(id="campus-day", name="Campus 9 a.m.", workload=CAMPUS_DAY),
]

# --- Guided scenarios ------------------------------------------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="wire-a-floor",
        title="Wire a floor",
        narration=[
            L(
                novice=(
                    "Four wiring-closet switches power a floor's Wi-Fi "
                    "points, cameras, and desk phones through their "
                    "network cables. The validation panel already "
                    "warned you: the electrical budget is nearly "
                    "spent while most ports are still free. At three "
                    "minutes a power supply dies, the budget halves, "
                    "and the switch sheds devices in priority order — "
                    "phones first, cameras next, Wi-Fi last. Choosing "
                    "that order is a real configuration decision that "
                    "someone in every building has quietly made for "
                    "you."
                ),
                standard=(
                    "The campus preset: 57 PoE devices ≈ 90% of the "
                    "illustrative 740 W budget (the rule that binds before port "
                    "count — spec 03's E3200 headline). At t=180 s a "
                    "PSU fails: budget halves, and the shed order "
                    "(phones → cameras → APs) executes. Watch "
                    "devices-powered against devices-total; then "
                    "reread the validation panel, which predicted the "
                    "whole run."
                ),
                expert=(
                    "ΣPoE ≈ 0.9× budget; PSU loss → ×0.5 → priority "
                    "shed. The budget, not the ports, is the "
                    "constraint. Validation predicted it."
                ),
            ),
        ],
        question="How many devices survived the PSU loss, and which class went first?",
        scenario=Scenario(
            config=CAMPUS, workload=CAMPUS_DAY, duration_s=600,
            events=[SimEvent(at_s=180, action="kill-psu")],
        ),
    ),
    GuidedScenario(
        id="uplink-down",
        title="One uplink down at 9 a.m.",
        narration=[
            L(
                novice=(
                    "Morning traffic is flowing when one of an access "
                    "switch's two uplink wires fails. For about two "
                    "seconds the floor goes dark while the switches "
                    "agree on the new path — then everything returns, "
                    "but the surviving wire now carries both wires' "
                    "load. Watch the utilization double and the "
                    "latency curve bend. Nothing is broken anymore; "
                    "there is simply half the road."
                ),
                standard=(
                    "An uplink fails at t=180 s: a ~2 s rapid-STP-class "
                    "outage (an estimate; a healthy LACP bundle fails "
                    "over faster — delivered drops to zero, the log admits "
                    "it), then the survivor at doubled utilization. "
                    "At the 9 a.m. demand level that lands the link "
                    "near the queue-onset knee: same 1/(1−ρ) curve as "
                    "the 800G fabrics, at 10G scale. The campus is "
                    "the rehearsal room."
                ),
                expert=(
                    "LAG −1 at t=180: 2 s dark, then ρ ×2 → knee. "
                    "Identical curve, smaller wire."
                ),
            ),
        ],
        question="How long was the outage, and where did the survivor's utilization settle?",
        scenario=Scenario(
            config=CAMPUS,
            workload=CAMPUS_DAY.model_copy(update={"demand_gbps": 60}),
            duration_s=600,
            events=[SimEvent(at_s=180, action="kill-uplink")],
        ),
    ),
    GuidedScenario(
        id="hash-collision",
        title="Hash collision",
        narration=[
            L(
                novice=(
                    "Traffic spreads across four parallel spine paths "
                    "by hashing — like assigning cars to lanes by "
                    "license plate. Usually fair; today, a handful of "
                    "enormous flows hash onto the same lane. Watch "
                    "the worst-link strip burn while the average "
                    "stays modest — the average is a liar. At five "
                    "minutes, adaptive routing switches on and "
                    "watches the actual lanes instead of the plates: "
                    "the hot strip cools, and delivered bandwidth "
                    "rises without one new cable."
                ),
                standard=(
                    "Elephant flows on static ECMP: each leaf hashes "
                    "16 elephants onto 4 spines, and across the "
                    "fabric's 64 links the unluckiest carries about "
                    "2.1 times its fair share, so the worst link reads "
                    "147% while the mean sits at 70%. At t=300 s "
                    "adaptive routing engages (Spectrum-X's pitch made "
                    "tangible): chunks of each flow go to the least-"
                    "loaded link, the skew falls to 3%, the worst link "
                    "to 73%, and delivered and FCT recover with zero "
                    "hardware change. Toggle it off again live and "
                    "watch the skew return."
                ),
                expert=(
                    "F = 16, S = 4, 16 groups: worst = fair × 2.09 "
                    "static → ×1.03 adaptive. Mean is a liar; the "
                    "strip is the truth. Software, not cables."
                ),
            ),
        ],
        question="What did the worst link read before and after adaptive routing engaged?",
        scenario=Scenario(
            config=SN6000_STATIC,
            workload=ELEPHANTS.model_copy(update={"demand_gbps": 18000}),
            duration_s=600,
            events=[SimEvent(at_s=300, action="toggle-adaptive")],
        ),
    ),
    GuidedScenario(
        id="placement",
        title="Where the job lands",
        narration=[
            L(
                novice=(
                    "A leaf is the switch your machines plug into. Two "
                    "machines on the same leaf talk through it and go no "
                    "further; two on different leaves must go up to a spine "
                    "switch and back down. Here 16 machines work on one job "
                    "and each sends to all the others at full speed. At "
                    "first the job scheduler has put all 16 on one leaf: the "
                    "wires up to the spine carry nothing at all. At five "
                    "minutes the same job is dealt out, four machines to "
                    "each of the four leaves. Now 12 of each machine's 15 "
                    "partners are somewhere else, and every leaf's two wires "
                    "up are 80% full. Nothing is paused and nothing is lost "
                    "yet. The job, the machines and the switches are the "
                    "same; only the seating changed. Then press Reset and "
                    "raise the job size to 64, the whole fabric: the wires "
                    "are asked for about three times what they can carry, "
                    "and seating no longer makes any difference."
                ),
                standard=(
                    "A 16-endpoint all-to-all job at 400 Gb/s a sender on 4 "
                    "leaves of 16, two 800 Gb/s uplinks each. Packed on one "
                    "leaf, every peer is local and every uplink reads 0%. At "
                    "t=300 s the same job is spread 4 to a leaf: each "
                    "endpoint's remote share is 12 of 15 peers, each leaf "
                    "sends 1,280 Gb/s up into 1,600, and the uplinks read "
                    "about 80%, 5,120 Gb/s crossing the spine in all. PFC "
                    "does not pause: the fabric is loaded and not yet over. "
                    "Press Reset and set the job to 64 and each leaf is "
                    "asked for 4,876 Gb/s, about 305%, packed or spread. The "
                    "figures are for uniform all-to-all traffic; ring and "
                    "tree collectives send less off the leaf, and "
                    "rail-optimised wiring, which changes which peers are "
                    "local, is not modeled. Sender rate and job sizes are "
                    "illustrative."
                ),
                expert=(
                    "Remote share = (J − n)/(J − 1). J = 16, 400G senders: "
                    "n = 16 gives 0 up; n = 4 gives 0.8, 1,280 Gb/s a leaf on "
                    "2 × 800G. J = 64: 48/63, 4,876 Gb/s a leaf, placement "
                    "moot. Uniform all-to-all only; no rails."
                ),
            ),
        ],
        question="What do the uplinks read with the job packed and with it spread, and did anything pause?",
        scenario=Scenario(
            config=SN6000_ADAPTIVE.model_copy(update={"spines": 2, "leaves": 4}),
            workload=Workload(pattern="alltoall", job_endpoints=16, placement="packed"),
            duration_s=600,
            events=[SimEvent(
                at_s=300, action="set-workload",
                workload=Workload(pattern="alltoall", job_endpoints=16, placement="spread"),
            )],
        ),
    ),
    GuidedScenario(
        id="lossless-vs-drop",
        title="Lossless under incast",
        narration=[
            L(
                novice=(
                    "Sixteen machines answer one asker at the same "
                    "moment, each at full speed, and the asker's link "
                    "is offered sixteen times what it can carry. On "
                    "ordinary Ethernet the excess would be thrown away "
                    "and sent again. Here the switch first marks "
                    "packets, and each sender is told to halve its "
                    "speed. That message can arrive only once every 50 "
                    "microseconds, so it takes four halvings before the "
                    "senders fit, and the queue keeps growing meanwhile. "
                    "With sixteen senders the queue outgrows the "
                    "switch's share for each incoming port, and the "
                    "switch sends 'pause' upstream. Nothing is lost, "
                    "but the jam now reaches the switches behind it. "
                    "Set the senders to 8 and the same overload never "
                    "pauses: the buffer holds it."
                ),
                standard=(
                    "A synchronized 16-way incast on one 400 Gb/s "
                    "port, RoCE lossless on. ECN marks every packet "
                    "once the queue passes Kmax, and each flow halves "
                    "its rate on each CNP, at most once per 50 µs CNP "
                    "interval. It takes ceil(log2 16) = 4 cuts to fit, "
                    "and each extra sender adds about one interval of "
                    "line rate (2.5 MB) to the peak. The peak, about "
                    "31 MB, is shared over the four spine uplinks it "
                    "arrives on; each share passes XOFF, so those four "
                    "ports pause for about 0.7 ms. Drops stay at zero. "
                    "With 8 senders the same buffer absorbs the burst "
                    "and PFC never fires: the readout shows how many "
                    "senders this switch takes before it pauses. "
                    "Rerun with lossless off and drops appear instead."
                ),
                expert=(
                    "N = 16, C = 400G: q_peak = (N-1)C tau* + Kmax + "
                    "tau C sum(N 2^-k - 1) = 30.7 MB, /4 ingress > "
                    "XOFF, PFC on 4 ports. N = 8 stays under XOFF. "
                    "The lever is tau, not Kmin or Kmax."
                ),
            ),
        ],
        question="With 16 senders, does PFC fire, and how many senders does this switch take before it pauses?",
        scenario=Scenario(
            config=SN6000_ADAPTIVE,
            workload=INCAST.model_copy(update={"demand_gbps": 40000, "senders": 16}),
            duration_s=600,
        ),
    ),
    GuidedScenario(
        id="dt-incast",
        title="Sharing the buffer",
        narration=[
            L(
                novice=(
                    "This is the same crowd as before: sixteen machines "
                    "answer one asker at once. The only change is how "
                    "the switch hands out its memory. Before, each of "
                    "its twenty ports owned a fixed slice, about 3 MB, "
                    "whether the port was busy or idle, and the four "
                    "busy ports ran out and sent 'pause'. Now a port "
                    "may keep filling as long as it holds less than "
                    "what is still free in the whole switch. Sixteen "
                    "idle ports need nothing, so the four busy ones "
                    "each get about 12 MB and the burst fits with no "
                    "pause at all. The same switch now takes 23 senders "
                    "before the first pause, where it took 8. The cost "
                    "is in what is left over. The busy ports can take "
                    "so much that a port which was quiet finds less "
                    "free memory when its own burst arrives. Turn the "
                    "alpha dial up and that gets worse quickly, while "
                    "the number of senders barely moves."
                ),
                standard=(
                    "The 16-way incast of the previous scenario with "
                    "one setting changed: the buffer policy is the "
                    "dynamic threshold, alpha = 1. A lossless port may "
                    "queue while it holds less than alpha times the "
                    "shared buffer that is free right now. With four "
                    "uplinks hot and sixteen ports idle each hot port "
                    "settles at alpha·B_s/(1 + 4·alpha) = 12.25 MB "
                    "in place of its 3.06 MB slice, the burst's 7.7 MB "
                    "a port stays under it, and PFC never fires. The "
                    "first pause moves from 9 senders to 24. The price "
                    "is the reserve: 12.25 MB stays free at alpha = 1 "
                    "and 1.86 MB at alpha = 8, which buys only four "
                    "more senders. Static slices give a port more only "
                    "when more than P − 1/alpha = 19 of the 20 ports "
                    "are hot at once. Set the senders to 24 to see the "
                    "pause, or the policy back to static to see four "
                    "ports pause at 16. The 64 MB buffer and alpha are "
                    "estimates."
                ),
                expert=(
                    "DT, alpha = 1, S = 4 hot of P = 20: Q* = "
                    "alpha·B_s/(1 + alpha·S) = 12.25 MB vs static "
                    "B_s/P = 3.06 MB. N = 16 gives 7.7 MB a port, no "
                    "PFC; first pause N = 24 (static 9). Reserve "
                    "B_s/(1 + alpha·S): 12.25 MB, 1.86 MB at alpha = 8 "
                    "for N = 28. Static wins iff S > P − 1/alpha."
                ),
            ),
        ],
        question="How many senders does the same switch take before it pauses once ports share the free buffer, and what is left for a port that was quiet?",
        scenario=Scenario(
            config=SN6000_ADAPTIVE.model_copy(update={"buffer_policy": "dynamic"}),
            workload=INCAST.model_copy(update={"demand_gbps": 40000, "senders": 16}),
            duration_s=600,
        ),
    ),
    GuidedScenario(
        id="ib-vs-ethernet",
        title="Ethernet vs InfiniBand, same topology",
        narration=[
            L(
                novice=(
                    "This is the InfiniBand personality under the "
                    "same training traffic you can run on the "
                    "Ethernet preset — same switches, same cables, "
                    "different constitution. Here a sender may not "
                    "transmit until the receiver has granted it "
                    "room, so the drop counter cannot move: watch "
                    "the stall gauge instead, which counts the "
                    "microseconds senders spend waiting. Run the "
                    "SN6000 preset with the same load afterward and "
                    "compare which costs you more where. This A/B is "
                    "the suite's networking exam."
                ),
                standard=(
                    "The X800 under the all-reduce profile: drops "
                    "structurally zero (credit-based flow control — "
                    "the violation is unexpressible at the link "
                    "layer), congestion visible only as stall-µs/s. "
                    "Against the SN6000 on identical traffic: "
                    "reactive losslessness (PFC pauses in time) vs "
                    "constructive (credits before transmission) — the "
                    "DellQuantumX800 twin's architectural contrast, "
                    "priced live. The spec calls this the suite's "
                    "best A/B lesson; run both and disagree with your "
                    "own priors."
                ),
                expert=(
                    "Credits: drops unexpressible, stalls the cost. "
                    "vs PFC: reactive-in-time vs constructive. Same "
                    "topology, different constitution — run the A/B."
                ),
            ),
        ],
        question="Where does the congestion cost surface on each fabric — and which one can even express a drop?",
        scenario=Scenario(
            config=X800_FABRIC.model_copy(update={"sharp": False}),
            workload=ALLREDUCE.model_copy(update={"demand_gbps": 40000}),
            duration_s=600,
        ),
    ),
    GuidedScenario(
        id="sharp",
        title="Collectives in the network",
        narration=[
            L(
                novice=(
                    "Training thousands of GPUs means constantly "
                    "adding everyone's results together. Normally "
                    "every number crosses the fabric several times. "
                    "At five minutes the switches themselves start "
                    "doing the addition as data passes through: the "
                    "wires suddenly carry half as much, while the "
                    "effective speed of the addition nearly doubles. "
                    "Two gauges cross in opposite directions — less "
                    "traffic, more math. The network became a "
                    "calculator."
                ),
                standard=(
                    "All-reduce at 70% of traffic; SHARP engages at "
                    "t=300 s (toggle in the preset): bytes crossing "
                    "links fall by half of the collective share while "
                    "effective all-reduce rate rises ×1.8 — fabric "
                    "throughput down, work rate up, the counters "
                    "crossing exactly as the DellQuantumX800 twin "
                    "pins in its trace. In-network computing is the "
                    "rare feature whose success shows as *less* "
                    "traffic."
                ),
                expert=(
                    "SHARP: link bytes ×(1−0.5·coll), allreduce "
                    "×1.8. Counters cross; success = less traffic. "
                    "The twin's invariant, continuous."
                ),
            ),
        ],
        question="Which counter fell and which rose when SHARP engaged — and by how much each?",
        scenario=Scenario(
            config=X800_FABRIC.model_copy(update={"sharp": False}),
            workload=ALLREDUCE, duration_s=600,
            events=[SimEvent(at_s=300, action="toggle-sharp")],
        ),
    ),
    GuidedScenario(
        id="gray-failure",
        title="Gray failure",
        narration=[
            L(
                novice=(
                    "Every link in this fabric makes bit errors all the "
                    "time, and a repair code called FEC fixes them before "
                    "anyone notices. How much room the link has before the "
                    "repair code runs out is its margin, measured in "
                    "decibels. At three minutes (t=180 s) one link's margin "
                    "falls to -1.11 dB and it starts silently losing about "
                    "one frame in a thousand. No alarm sounds, the status "
                    "readout stays green for the rest of the run, and the "
                    "row labeled drops (switch-reported) stays at 0. The "
                    "flows crossing the sick link keep re-sending and lose "
                    "about 11% of their useful traffic (the affected flows "
                    "row). FCT, the time one 64 MB transfer takes on that "
                    "link, goes from about 0.68 ms to 0.78 ms. At t=400 s "
                    "the margin slips another 0.14 dB, to -1.25 dB. That "
                    "small step multiplies the frame loss by five, to "
                    "0.56%, and the affected flows now lose about 41%. FCT "
                    "reaches 1.21 ms. This is the cliff: a link is either "
                    "perfect or nearly useless, and the gap between the two "
                    "is about one decibel. The only instrument that saw it "
                    "coming is the link-health panel, which counts the "
                    "errors FEC repaired."
                ),
                standard=(
                    "At t=180 s one link's SNR margin falls to -1.11 dB "
                    "against the FEC threshold and it starts silently "
                    "losing 0.1% of its frames. The status light stays "
                    "green for the rest of the run and the switch-reported "
                    "drops row stays at 0. Under go-back-N, each lost frame "
                    "costs the 122 frames in flight behind it, so goodput "
                    "on the flows crossing the link falls about 11% (the "
                    "affected flows row) and their flow completion time "
                    "(FCT) for a 64 MB transfer goes from 0.68 ms to "
                    "0.78 ms. Those flows are one leaf's share, one eighth "
                    "of this fabric, so fabric-wide delivery falls 1.4%. At "
                    "t=400 s the margin slips 0.14 dB further, to -1.25 dB: "
                    "frame loss rises to 0.56%, the affected flows lose "
                    "41%, fabric-wide delivery is down 5.1% and FCT reaches "
                    "1.21 ms. The link-health panel is the instrument that "
                    "sees it: corrected symbols per second and the "
                    "per-codeword histogram, whose tail reaches the "
                    "uncorrectable bin. The chain from margin to goodput is "
                    "derived in MODEL.md; the round trip that sets the "
                    "go-back-N window is an estimate."
                ),
                expert=(
                    "Margin -1.11 dB at t=180: FLR 1.0e-3, go-back-N "
                    "(W = 122) goodput -11.4% on a 1/8 share, FCT 0.68 to "
                    "0.78 ms. -1.25 dB at t=400: FLR 5.6e-3, -40.8%, FCT "
                    "1.21 ms. Status green, switch drops 0. The FEC "
                    "histogram is the only witness."
                ),
            ),
        ],
        question="At t=300 s and at t=500 s, what do the status light, the affected flows row and the link-health margin read, and how far apart are the two margins?",
        scenario=Scenario(
            config=SN6000_ADAPTIVE, workload=STEADY, duration_s=600,
            events=[
                SimEvent(at_s=180, action="gray-failure"),
                SimEvent(at_s=400, action="gray-failure", value=-1.25),
            ],
        ),
    ),
    GuidedScenario(
        id="drain-or-keep",
        title="Drain now or later?",
        narration=[
            L(
                novice=(
                    "A link that quietly loses frames can be taken out of "
                    "service: this is called draining it. Its traffic then "
                    "moves to the other links on the same leaf switch. Here "
                    "each leaf has four uplinks, so after a drain three "
                    "links carry what four did, and each one is a third "
                    "busier. Whether that is a good trade depends on how "
                    "busy the fabric is. At one minute (t=60 s) the link "
                    "l0-s2 goes gray at -1.11 dB under light traffic. The "
                    "Link health panel says drain: keeping the link costs "
                    "the average flow a factor of 1.124, draining costs "
                    "1.114. At t=150 s it is drained. The busiest link "
                    "rises from 42.8% to 57.1%, nothing queues, and the "
                    "transfer time (FCT) returns from 0.80 ms to 0.71 ms. "
                    "At t=240 s the link is put back and a training job "
                    "starts. Training waits for its slowest flow, so the "
                    "panel now judges by the sick link's own flows, and it "
                    "says drain later: the busiest link is already at "
                    "68.6%, and a third more would be 91.4%, past the 90% "
                    "point where queues build. At t=330 s the link is "
                    "drained anyway. Latency goes from 2.27 to 23.33 "
                    "microseconds and FCT from 0.83 ms to 7.47 ms: the cure "
                    "is worse than the fault. At t=420 s the link is put "
                    "back. At t=480 s adaptive routing is turned on, which "
                    "evens the load to 62.5%. Now the panel says drain, and "
                    "the drain at t=540 s lifts the links to 83.4% with no "
                    "queue. The status readout stays green throughout."
                ),
                standard=(
                    "Draining a gray link moves its leaf's traffic onto the "
                    "other uplinks: with four spines, three carry what four "
                    "did, and each survivor's load rises by 4/3. At t=60 s "
                    "link l0-s2 falls to -1.11 dB under the steady "
                    "workload. The Link health panel compares keeping it "
                    "(mean flow 1.124) with draining it (1.114) and says "
                    "drain. The drain at t=150 s takes the worst link from "
                    "42.8% to 57.1%; FCT returns from 0.80 ms to 0.71 ms. "
                    "At t=240 s the link goes back in service and the "
                    "all-reduce starts. A synchronous step waits for its "
                    "slowest flow, so the keep cost is now the sick link's "
                    "own, 1.303, and the advice is drain later: the worst "
                    "link is at 68.6%, and 4/3 of that is 91.4%, past the "
                    "0.9 queue onset, where the drain costs 11.66. The "
                    "drain at t=330 s shows it: latency 2.27 to 23.33 µs, "
                    "FCT 0.83 to 7.47 ms. The link returns at t=420 s. At "
                    "t=480 s adaptive routing flattens the worst link to "
                    "62.5%, the survivors would sit at 83.4%, and the "
                    "advice becomes drain (1.167 against 1.288); the drain "
                    "at t=540 s holds latency at 2.33 µs. The spread over "
                    "the survivors is even, which is an approximation of "
                    "what hashing does after a drain, and the costs are "
                    "completion-time factors from this engine's queue "
                    "rule, illustrative."
                ),
                expert=(
                    "S = 4, -1.11 dB, G = 0.886. Steady: keep (mean) 1.124 "
                    "vs drain 1.114, worst 42.8 to 57.1%. All-reduce: keep "
                    "(slowest) 1.303 vs drain 11.66, 68.6 to 91.4% past "
                    "the 0.9 onset, latency 2.27 to 23.33 µs: drain later. "
                    "Adaptive on: 62.5 to 83.4%, drain 1.167 vs keep 1.288."
                ),
            ),
        ],
        question="At t=300 s the advice is drain later and at t=500 s it is drain, on the same link at the same margin. Which two numbers in the Link health panel changed?",
        scenario=Scenario(
            config=SN6000_STATIC, workload=STEADY, duration_s=600,
            events=[
                SimEvent(at_s=60, action="gray-failure"),
                SimEvent(at_s=150, action="drain-gray"),
                SimEvent(at_s=240, action="undrain-gray"),
                SimEvent(at_s=240, action="set-workload", workload=ALLREDUCE),
                SimEvent(at_s=330, action="drain-gray"),
                SimEvent(at_s=420, action="undrain-gray"),
                SimEvent(at_s=480, action="toggle-adaptive"),
                SimEvent(at_s=540, action="drain-gray"),
            ],
        ),
    ),
    GuidedScenario(
        id="lag-polarized",
        title="Half the wires dark",
        narration=[
            L(
                novice=(
                    "Each leaf switch here is joined to each of the four "
                    "spine switches by two wires instead of one, bundled so "
                    "they act as one link. That is 8 wires going up from "
                    "every leaf. For each flow of traffic the leaf makes two "
                    "choices: which spine, and then which of the two wires. "
                    "It makes both from one number worked out from the "
                    "flow's addresses, called a hash. The spine is the "
                    "remainder when that number is divided by 4, and the "
                    "wire is the remainder when it is divided by 2. Those "
                    "two remainders are tied together. Any number that picks "
                    "spine 0 or 2 is even, so it always picks wire 0. Any "
                    "number that picks spine 1 or 3 is odd, so it always "
                    "picks wire 1. Half of the wires are never chosen by any "
                    "flow. Sixteen large flows from each leaf crowd onto 4 "
                    "wires, and somewhere in the fabric one wire ends up "
                    "with about 8 of them, when a fair share would be 2. "
                    "That wire is 98% full while the average wire is 23% "
                    "full. Four single wires would have done exactly as "
                    "well, so the second wire in each pair bought nothing. "
                    "At 200 seconds a spine fails. With three spines the "
                    "remainders no longer line up, all 6 remaining wires "
                    "carry traffic, and the fullest wire drops to 80%: the "
                    "fabric got smaller and the jam got better. At 400 "
                    "seconds the spine comes back and the dark wires go "
                    "dark again. Then load the build called 'LAG, second "
                    "hash', where the wire is picked from a different "
                    "number: all 8 wires carry traffic and the fullest "
                    "reads 70%."
                ),
                plain=(
                    "Every leaf has two wires to each of four spines, 8 "
                    "wires up in all. The leaf chooses a spine and then a "
                    "wire for each flow, and it uses the same hash number "
                    "for both: divide by 4 for the spine, divide by 2 for "
                    "the wire, keep the remainder. An even number can only "
                    "pick spine 0 or 2 and wire 0. An odd number can only "
                    "pick spine 1 or 3 and wire 1. So 4 of the 8 wires get "
                    "every flow and 4 get none. With 16 big flows a leaf, "
                    "the unluckiest wire in the fabric carries about 8.3 "
                    "flows where 2 would be fair, and reads 98% while the "
                    "average is 23%. That is the same as having one wire "
                    "per spine. When a spine fails at 200 s, three spines "
                    "and two wires have no common factor, all 6 wires left "
                    "are used and the worst falls to 80%. It returns to 98% "
                    "when the spine comes back at 400 s. The 'LAG, second "
                    "hash' build uses a different hash for the wire and "
                    "reads 70%."
                ),
                standard=(
                    "Each leaf reaches each of 4 spines over a port-channel "
                    "of two 400 Gb/s wires, 8 wires a leaf, and picks the "
                    "spine and then the wire from one hash value: spine = h "
                    "mod 4, wire = h mod 2. A flow on spine 0 or 2 has an "
                    "even h and always takes wire 0; a flow on spine 1 or 3 "
                    "always takes wire 1. Four of each leaf's 8 wires carry "
                    "every flow and four carry none: the share reached is "
                    "1 ÷ gcd(4, 2). Sixteen elephants a leaf land on 4 "
                    "wires, the unluckiest wire in the fabric holds 8.34 "
                    "flows against a fair 2.00, and it reads 98% while the "
                    "mean over all wires is 23%. That is exactly the worst "
                    "link of four single 400 Gb/s links, so the second wire "
                    "bought nothing. At t=200 s a spine fails. Three spines "
                    "and two wires share no factor, the hash reaches all 6 "
                    "surviving wires, and the worst wire falls to 6.84 "
                    "flows and 80% on a smaller fabric. At t=400 s the "
                    "spine returns and so does the dark half. Load the "
                    "'LAG, second hash' build for the cure: 8 wires lit, "
                    "6.00 flows, 70%. The hash is taken as uniform over "
                    "flows; real 5-tuples with sequential ports can do "
                    "worse, and that is not modeled."
                ),
                technical=(
                    "S = 4, m = 2, one hash with modulo selection at both "
                    "stages. By the Chinese remainder theorem (h mod 4, h "
                    "mod 2) is fixed by h mod lcm = 4, so member ≡ spine "
                    "(mod 2): n_eff = S·m ÷ gcd = 4 of 8 wires. F = 16 on "
                    "4 bins over 16 groups: E[max] = 8.34 against 2.00 "
                    "fair, 98% worst, 23% mean, identical to S = 4 with no "
                    "LAG. Kill a spine at 200 s: gcd(3, 2) = 1, 6 of 6 "
                    "lit, E[max] = 6.84, 80%. Restore at 400 s. An "
                    "independent LAG hash gives n_eff = 8, E[max] = 6.00, "
                    "70%. A seed that is a CRC initial value or an XOR "
                    "only relabels the members. Uniform hash assumed."
                ),
                expert=(
                    "h mod 4 then h mod 2: member ≡ spine (mod 2), 4 of 8 "
                    "wires. E[max] 8.34 vs fair 2.00, 98%, same as no LAG. "
                    "S → 3: gcd 1, 6.84, 80%. Independent hash: 6.00, 70%."
                ),
            ),
        ],
        question="You doubled each spine link into a 2-member LAG. Why did the hottest wire not cool?",
        scenario=Scenario(
            config=LAG_POLARIZED,
            workload=ELEPHANTS.model_copy(update={"demand_gbps": 6000}),
            duration_s=600,
            events=[
                SimEvent(at_s=200, action="kill-spine"),
                SimEvent(at_s=400, action="restore-spine"),
            ],
        ),
    ),
]

# --- Explain-mode entries --------------------------------------------------

EXPLAINS = [
    Explain(
        id="oversub",
        title="Oversubscription",
        equation="ratio = Σ downlink capacity ÷ Σ uplink capacity, per leaf",
        inputs=["downlinks", "uplinks", "ratio", "congestion location"],
        explanation=L(
            novice=(
                "Count the bandwidth entering a switch from below and "
                "the bandwidth leaving it upward. If three times as "
                "much can arrive as can leave, the ratio is 3:1, and "
                "when everyone talks at once the traffic jam forms "
                "exactly at that switch's uplinks — predictably, "
                "before any packet is sent. AI fabrics are built 1:1 "
                "because GPUs do all talk at once."
            ),
            standard=(
                "The first-class ratio (spec 03 lesson #1): "
                "endpoints × downlink over spines × uplink, shown "
                "before any traffic runs. Congestion appears exactly "
                "where the ratio predicts because it is arithmetic, "
                "not weather. Campus trees run 4:1–20:1 and mostly "
                "get away with it; training fabrics run 1:1 because "
                "all-to-all traffic offers no statistical mercy."
            ),
            expert=(
                "Σdown/Σup per leaf. Campus: statistical multiplexing "
                "forgives 10:1. All-to-all: forgives nothing → 1:1."
            ),
        ),
    ),
    Explain(
        id="placement",
        title="Job placement",
        equation="leaf uplink demand = n × send rate × (J − n)/(J − 1), n of the job's J endpoints on the leaf",
        inputs=["job size", "placement", "remote share", "uplink demand", "worst link"],
        explanation=L(
            novice=(
                "Only traffic that leaves a leaf switch uses the wires up to "
                "the spine. A machine sending evenly to all its partners "
                "sends up only the part addressed to partners on other "
                "leaves. Put the whole job on one leaf and that part is "
                "nothing; deal it across the leaves and it is most of it."
            ),
            standard=(
                "For an all-to-all job each endpoint's remote share is "
                "1 − (same-leaf peers)/(job − 1), and a leaf's uplinks carry "
                "that share of what its endpoints send. The busiest leaf "
                "sets the worst link. Spreading never lowers the total that "
                "crosses the spine, though it can lower the busiest leaf's "
                "load when a packed job fills a few leaves completely. Ring "
                "and tree collectives have a different remote share, and "
                "rail-optimised wiring is not modeled."
            ),
            expert=(
                "n(J − n)/(J − 1) × rate per leaf; total (J² − Σn²)/(J − 1) "
                "× rate, so even spread maximizes it. Busiest leaf is not "
                "monotone in spreading."
            ),
        ),
    ),
    Explain(
        id="queue-delay",
        title="The queue-delay curve",
        equation="latency = hops × base × 1/(1−ρ) past ~90% utilization",
        inputs=["worst link ρ", "queue multiplier", "latency", "FCT"],
        explanation=L(
            novice=(
                "A link at 80% full is fine; at 95% it is a parking "
                "lot. Waiting time explodes as a link approaches "
                "full, on the same curve the storage simulator uses "
                "for disks — one law for every queue in this repo. "
                "The last 10% of a link's capacity is bought with "
                "unbounded patience."
            ),
            standard=(
                "The same 1/(1−ρ) shape as PhysicsStorage's knee, "
                "applied per link past the ~90% onset (spec 03 "
                "points out the rhyme deliberately). The worst link "
                "— not the mean — sets tail latency and FCT, which "
                "is why the map gives it its own strip and why "
                "adaptive routing is worth a switch generation."
            ),
            expert=(
                "Same curve as storage, per-link; onset ~0.9. Tail "
                "= f(worst link). Mean is marketing."
            ),
        ),
    ),
    Explain(
        id="ecmp",
        title="ECMP & adaptive routing",
        equation="worst link = fair share × E[max flows per link] ÷ (F/S);  adaptive ⇒ imbalance ≤ S/(F·k)",
        inputs=["flows", "hash", "imbalance", "worst link", "delivered"],
        explanation=L(
            novice=(
                "Spreading traffic by hashing flow labels is fair "
                "only on average. A few giant flows can land on one "
                "path and jam it while parallel paths sit idle — bad "
                "luck, industrialized. The fewer and bigger the flows, "
                "and the more paths there are, the worse the "
                "unluckiest path gets: sixteen elephants over eight "
                "spines leave one link near three times its fair "
                "share, while hundreds of small flows spread almost "
                "evenly. Adaptive routing cuts flows into pieces and "
                "sends each piece down the emptiest path, which "
                "removes nearly all of it. This model assumes a "
                "perfect hash; a poor real hash collides more."
            ),
            standard=(
                "Static ECMP hashes each flow once onto one of S "
                "spines, which fixes its uplink and its downlink, so "
                "the fabric is 2L groups of S links with F flows "
                "dealt into each. The worst link is the exact "
                "expected maximum of that multinomial over all 2L·S "
                "links. Imbalance grows with S for a fixed F and "
                "shrinks like 1/sqrt(F): elephants (F = 16) collide "
                "hard, an all-to-all (hundreds of flows) barely. "
                "Adaptive routing is modelled as 8 chunks per flow "
                "placed on the least-loaded link, within one chunk "
                "of the mean: imbalance at most S/(F·8)."
            ),
            expert=(
                "E[max of Multinomial(F; 1/S)] over 2L groups, exact "
                "to F = 2,048, normal beyond. AR ≤ S/(8F). Ideal hash."
            ),
        ),
    ),
    Explain(
        id="lossless",
        title="Three answers to congestion",
        equation="Ethernet: drop · RoCE: pause upstream · InfiniBand: stall the sender",
        inputs=["excess demand", "personality", "drops / pauses / stalls", "radius"],
        explanation=L(
            novice=(
                "When more arrives than a link can carry, something "
                "must give. Plain Ethernet throws the excess away "
                "and lets endpoints re-send. Lossless Ethernet "
                "tells the senders to slow down and, when that is "
                "too slow, shouts 'pause' upstream. Nothing is lost, "
                "but the jam spreads backward. InfiniBand never lets the "
                "excess leave the sender at all: permission comes "
                "before transmission. Three philosophies; this app "
                "prices all three."
            ),
            standard=(
                "Drop mode: excess → drops (counted in pps), "
                "delivered = capacity, radius small. Lossless RoCE: "
                "drops structurally zero; DCQCN holds the excess at "
                "the senders, and PFC pauses the ingress ports only "
                "if a burst outruns DCQCN's reaction (see the DCQCN "
                "card). Credit-based IB: the "
                "violation is unexpressible — excess waits at the "
                "source as stall-µs. Note what is conserved in all "
                "three: demand = delivered + (lost | waiting). Flow "
                "conservation is this app's power-balance identity."
            ),
            expert=(
                "drop | pause | stall — damage relocated, never "
                "destroyed. Conservation: D = delivered + lost + "
                "deferred, asserted."
            ),
        ),
    ),
    Explain(
        id="dcqcn",
        title="How many senders until PFC fires",
        equation=(
            "q_peak = (N−1)·C·τ* + Kmax + τ·C·Σ_k (N·2^−k − 1);  "
            "PFC iff q_peak ÷ ingress ports > XOFF = (B − P·H) ÷ P"
        ),
        inputs=["senders N", "port rate C", "CNP interval τ", "shared buffer B", "XOFF", "pauses"],
        explanation=L(
            novice=(
                "When many senders answer one receiver at once, they "
                "all start at full speed. The switch marks packets "
                "once its queue is deep, and the receiver tells each "
                "sender to halve its speed. It may only do that once "
                "every 50 microseconds, so sixteen senders need four "
                "halvings before they fit, and the queue grows the "
                "whole time. Each extra sender adds about 50 "
                "microseconds of a full link to the queue. Pause "
                "frames are sent only if the queue outgrows the "
                "switch's buffer share for each incoming port. That "
                "is why a few senders never cause a pause and many "
                "always do, and why a faster reaction helps more "
                "than any marking threshold. Real senders rarely "
                "start in perfect step, so this is the worst case."
            ),
            standard=(
                "DCQCN (Zhu et al., SIGCOMM 2015) starts flows at "
                "line rate. Past Kmax every packet is marked, so each "
                "flow gets a CNP every τ and halves its rate on each, "
                "the first τ* after marking starts. The aggregate fits "
                "after ceil(log2 N) cuts, so each extra sender adds "
                "about τ·C to the peak (2.5 MB at 400 Gb/s and 50 µs) "
                "while Kmax appears once. The burst arrives through "
                "the receiving leaf's spine uplinks, and PFC fires if "
                "a port's share passes XOFF, which is what the shared "
                "buffer leaves after every lossless port's headroom. "
                "The buffer size is an estimate, so read the senders-"
                "until-pause count, not the megabytes. Left out: "
                "hyper increase, staggered starts, several "
                "priorities, and pauses that cascade across hops."
            ),
            expert=(
                "Synchronized N-way incast, per-CNP halving with α = 1. "
                "Peak linear in τ·C·N. PFC iff peak/ingress > XOFF. "
                "No hyper increase; worst-case alignment."
            ),
        ),
    ),
    Explain(
        id="buffer-sharing",
        title="Who gets the buffer",
        equation=(
            "static: XOFF = B_s ÷ P;  dynamic: XOFF = α·(B_s − Q_total) "
            "→ α·B_s ÷ (1 + α·S),  B_s = B − P·H"
        ),
        inputs=["shared buffer B", "lossless ports P", "headroom H", "α", "hot ports S", "XOFF", "reserve"],
        explanation=L(
            novice=(
                "A switch keeps packets it cannot send yet in one "
                "block of memory that all its ports share. There are "
                "two ways to share it. With fixed slices every port "
                "owns the same small piece, busy or not, so a busy "
                "port runs out while its idle neighbours' pieces sit "
                "empty. With the dynamic rule a port may keep filling "
                "as long as it holds less than a set multiple, called "
                "alpha, of the memory that is free at that moment. A "
                "few busy ports can then use most of the memory, and "
                "the rule tightens by itself as it fills. The catch is "
                "the port that was quiet. The larger alpha is, the less "
                "memory is left free, and the less that port can take "
                "when its own burst arrives. Fixed slices are better "
                "only when nearly every port is busy at the same time."
            ),
            standard=(
                "Dynamic thresholds (Choudhury and Hahne, 1998): a "
                "queue may grow while it is below α times the free "
                "shared pool. With S ports hot together each settles "
                "at α·B_s/(1 + α·S) and B_s/(1 + α·S) stays free, so "
                "one hot port may take α/(1 + α) of the pool. A quiet "
                "port whose burst starts then can queue α/(1 + α) of "
                "that reserve before the hot ports give anything back. "
                "Raising α moves the first pause by a few senders and "
                "shrinks the reserve in proportion. Static slices give "
                "a port more only when S > P − 1/α. Any α stays "
                "lossless, because P ports at their limit plus P "
                "headrooms is less than B. Left out: a guaranteed "
                "minimum per queue, and α set per pool and per "
                "priority. B and α are estimates."
            ),
            expert=(
                "T(t) = α(B_s − ΣQ). Fixed point Q* = αB_s/(1 + αS), "
                "reserve B_s/(1 + αS), stable for any α > 0. Static "
                "wins iff S > P − 1/α. One pool, no per-queue minimum."
            ),
        ),
    ),
    Explain(
        id="optics-power",
        title="The optics ledger",
        equation="P_optics = ports × (18 W pluggable | 6 W CPO);  compare P_asic",
        inputs=["ports", "optic type", "optics W", "ASIC W", "fabric W"],
        explanation=L(
            novice=(
                "Every port's fiber plug contains a tiny laser "
                "transceiver drawing real power. One is trivial; "
                "hundreds rival the switch's own processor. "
                "Co-packaged optics move the lasers inside the chip "
                "package, cutting that by two-thirds — at hundreds "
                "of thousands of ports, that is a building's worth "
                "of electricity."
            ),
            standard=(
                "~18 W per 800G pluggable × hundreds of ports ≈ the "
                "ASIC's own draw — the toggle makes the fabric-power "
                "instrument jump, which is the whole lesson. CPO "
                "(~6 W/port; both figures are estimates — Dell's "
                "datasheet claims 5x better power efficiency for the "
                "co-packaged models) is why the SN6000 generation offers it, "
                "and why the liquid-cooling option follows: the "
                "power you save still has to not-exist somewhere."
            ),
            expert=(
                "128×18 ≈ ASIC. CPO ×⅓. At cluster scale the "
                "optics line item is a substation."
            ),
        ),
    ),
]


# --- Explain entries the graded labs cite (app/labs.py) ---------------------
# Appended rather than inlined so the list above stays as it was authored.

EXPLAINS += [
    Explain(
        id="sharp",
        title="Collectives in the network",
        equation="all-reduce = delivered × collective share × 1.8 with SHARP;  link bytes × (1 − 0.5 × collective share)",
        inputs=["collective share", "SHARP on/off", "link bytes", "all-reduce rate"],
        explanation=L(
            novice=(
                "When many GPUs train one model they keep adding their "
                "numbers together — a step called all-reduce. Normally "
                "every number crosses the network to be added at a GPU. "
                "SHARP lets the InfiniBand switches do the adding while "
                "the data passes through, so about half of those bytes "
                "never need to travel, and the adding finishes about 1.8 "
                "times faster. Less traffic on the wires, more useful "
                "work done: the two counters move in opposite directions. "
                "Both figures are estimates in this model."
            ),
            standard=(
                "SHARP aggregates in the switch ASICs: the collective "
                "share of traffic puts half as many bytes on the links "
                "(relief 0.5) and completes 1.8× faster (both modeled "
                "estimates). Fabric bytes fall while the effective "
                "all-reduce rate rises — the counters cross. It is an "
                "InfiniBand-personality feature; on Ethernet the "
                "collective share rides the links at full weight."
            ),
            expert=(
                "In-network reduction: link relief 0.5 × collective "
                "share, speedup 1.8 (estimates). Bytes down, all-reduce up."
            ),
        ),
    ),
    Explain(
        id="gray-failure",
        title="The gray failure",
        equation="goodput = delivered × (1 − (1 − G) ÷ leaves);  G = (1 − FLR) ÷ (1 + FLR × W) go-back-N, 1 − FLR selective;  status = green",
        inputs=["margin (dB)", "frame loss ratio FLR", "window W", "affected share 1 ÷ leaves", "goodput", "status lights"],
        explanation=L(
            novice=(
                "A gray failure is a link that is not down, just slightly "
                "broken: it quietly loses a few frames in a thousand. No "
                "alarm fires and every status light stays green. How badly "
                "that hurts depends on how the sender recovers. With "
                "go-back-N, the sender does not resend only the lost frame; "
                "it goes back and resends everything it had sent after it, "
                "about 122 frames on an 800 gigabit link. So losing one "
                "frame in a thousand costs about 11% of the useful speed, "
                "and losing five in a thousand costs about 41%. With "
                "selective repeat only the lost frame is sent again, and "
                "the cost is the loss itself. The flows that suffer are the "
                "ones on one leaf switch, so the share of the whole fabric "
                "that suffers is one divided by the number of leaves."
            ),
            standard=(
                "One link's margin falls below the FEC threshold and it "
                "loses a fraction FLR of its frames. Flows crossing it, a "
                "1 ÷ leaves share of the fabric, keep a goodput factor G: "
                "(1 − FLR) ÷ (1 + FLR × W) under go-back-N, where W is the "
                "frames in flight (122 at 800 Gb/s and an estimated 5 µs "
                "round trip), or 1 − FLR under selective repeat. At the "
                "default margin of -1.11 dB, FLR is 0.1% and go-back-N "
                "loses 11.4%; selective repeat loses 0.1%. Every device "
                "status stays green and the switch drop counter stays at "
                "zero. The FEC counters are the instrument that sees it."
            ),
            expert=(
                "FLR from margin; G = (1 − FLR)/(1 + FLR·W) go-back-N, "
                "1 − FLR selective; tax = (1 − G)/L. Status green."
            ),
        ),
    ),
    Explain(
        id="link-margin",
        title="Link margin",
        equation="margin = SNR − SNR_thr (dB);  BER = 0.75 × Q(√(SNR ÷ 5)) for PAM4;  SNR_thr = 17.66 dB at BER 2.4e-4",
        inputs=["signal-to-noise ratio", "PAM4 levels", "pre-FEC bit error ratio", "FEC threshold", "margin (dB)"],
        explanation=L(
            novice=(
                "A fast link sends each symbol as one of four voltage "
                "levels. Noise pushes the received level around, and when "
                "it lands closer to a neighbouring level the receiver "
                "reads the wrong one. So every link makes bit errors all "
                "the time, even a healthy one: about one bit in twenty "
                "thousand is normal. A repair code then fixes them. The "
                "link was designed so the repair code copes as long as the "
                "signal is at least a certain strength above the noise. "
                "Margin is how far above that line the link is, in "
                "decibels. Plus one decibel is comfortable. Zero is the "
                "design limit. One decibel below it, the link is losing "
                "frames. Dirt on a connector or an ageing laser eats "
                "margin slowly, which is why it is worth watching."
            ),
            plain=(
                "A link sends four voltage levels per symbol (PAM4). Noise "
                "makes the receiver misread some of them, so every link "
                "has a bit error ratio before correction, set by its "
                "signal-to-noise ratio. The repair code is specified for a "
                "bit error ratio of 2.4e-4, which PAM4 reaches at 17.66 dB. "
                "Margin is the link's signal-to-noise ratio minus that "
                "figure. A dirty connector or an ageing laser lowers it a "
                "little at a time."
            ),
            standard=(
                "For Gray-coded PAM4 in Gaussian noise the pre-FEC bit "
                "error ratio is 0.75 × Q(√(SNR ÷ 5)), with SNR on average "
                "signal power. RS(544,514) is specified for 2.4e-4, which "
                "that formula reaches at 17.66 dB. Margin is SNR minus "
                "that threshold. At +1 dB the BER is 4.8e-5; at 0 dB, "
                "2.4e-4; at -1 dB, 8.8e-4. If the receiver is thermal-noise "
                "limited, 1 dB of optical loss costs about 2 dB of "
                "electrical margin. That, Gaussian noise and independent "
                "errors are modelling assumptions, listed in MODEL.md."
            ),
            technical=(
                "BER = 0.75·Q(√(SNR/5)), Gray-coded PAM4, AWGN, SNR on "
                "mean power. Threshold 2.4e-4 at 17.66 dB; margin is the "
                "difference. +1 dB: 4.8e-5. -1 dB: 8.8e-4. Thermal-noise "
                "limited receivers lose 2 dB electrical per optical dB. "
                "Independent errors assumed."
            ),
            expert=(
                "μ = SNR − 17.66 dB (PAM4, BER_thr 2.4e-4). AWGN, "
                "independent errors."
            ),
        ),
    ),
    Explain(
        id="fec-histogram",
        title="The FEC histogram",
        equation="corrected per codeword ~ Binomial(544, p_s);  p_s = 1 − (1 − BER)^10;  p̂_s = Σ k·n_k ÷ (544 × Σ n_k)",
        inputs=["codewords per second", "symbols corrected per codeword", "bins 0 to 15", "uncorrectable bin", "estimated margin"],
        explanation=L(
            novice=(
                "The repair code works on blocks of 544 symbols called "
                "codewords and can fix up to 15 wrong symbols in each. A "
                "switch can count how many codewords needed 0 fixes, how "
                "many needed 1, how many needed 2, and so on up to 15, "
                "plus one last count for codewords it could not fix. That "
                "table is the FEC histogram. On a healthy link nearly "
                "every codeword is in the first few columns, and the port "
                "still repairs millions of symbols a second, so a counter "
                "that is not zero means nothing by itself. What matters is "
                "how far to the right the columns reach. When they reach "
                "the last column, frames are being lost. Read early, the "
                "histogram also tells you the margin, so you can see a "
                "link getting worse weeks before it fails."
            ),
            plain=(
                "A codeword is 544 symbols and up to 15 wrong ones can be "
                "repaired. The histogram counts codewords by how many "
                "symbols were repaired, from 0 to 15, with one more bin "
                "for codewords that could not be repaired. A healthy port "
                "repairs millions of symbols a second. Health is how far "
                "the tail reaches toward bin 15, and the average of the "
                "histogram gives the link's margin."
            ),
            standard=(
                "A ten-bit symbol is wrong with probability p_s = 1 − (1 − "
                "BER)^10, and with independent errors the number of wrong "
                "symbols in a 544-symbol codeword is binomial. The decoder "
                "corrects up to 15, so the histogram's bins 0 to 15 are "
                "that binomial and the last bin is its tail. At +1 dB one "
                "100 Gb/s lane corrects about 5 million symbols a second "
                "and reaches bin 10 once every two days. Run backwards, "
                "the histogram's mean gives p_s, then BER, then margin: "
                "the estimate behind a drain date. Errors that arrive in "
                "bursts fatten bins 8 to 15 beyond the binomial, and the "
                "burst check reports that instead of a date."
            ),
            technical=(
                "Corrected symbols per codeword ~ Binomial(544, p_s), p_s "
                "= 1 − (1 − BER)^10; t = 15. Bins 0..15 plus the "
                "uncorrectable tail. MLE p̂_s = Σk·n_k/(544·Σn_k) inverts "
                "to margin. Tail bins 8..15 above the fitted binomial "
                "mean bursts: margin optimistic."
            ),
            expert=(
                "Binomial(544, p_s) truncated at t = 15; mean gives "
                "margin, tail excess gives bursts."
            ),
        ),
    ),
    Explain(
        id="fec-cliff",
        title="The FEC cliff",
        equation="P_cw = P(Binomial(544, p_s) > 15);  FLR = 1 − (1 − P_cw)^7;  1e-12 to 1e-3 in 1.19 dB",
        inputs=["margin (dB)", "codeword failure probability", "codewords per frame", "frame loss ratio", "goodput"],
        explanation=L(
            novice=(
                "The repair code fixes up to 15 wrong symbols in a "
                "codeword and none at all if there are 16. So a link does "
                "not get gradually worse the way a noisy phone call does. "
                "While the margin is above the line, 16 errors in one "
                "codeword almost never happens and the link is perfect. A "
                "little below the line it happens thousands of times a "
                "second. In this model the link goes from losing one frame "
                "in a trillion to one in a thousand across about 1.2 "
                "decibels, which is a very small change in signal "
                "strength. That is why a link that is up and losing frames "
                "is rare and hard to catch: it has to sit in that narrow "
                "band. It is also why you want to see it coming from the "
                "histogram while it is still perfect."
            ),
            plain=(
                "The code repairs 15 wrong symbols per codeword and fails "
                "at 16. Above the threshold a failure almost never "
                "happens; just below it, failures are common. The frame "
                "loss ratio goes from one in a trillion to one in a "
                "thousand across about 1.2 dB of margin. A link that is up "
                "and losing frames lives inside that band."
            ),
            standard=(
                "A codeword fails when more than 15 of its 544 symbols are "
                "wrong, a binomial tail that falls off very steeply, and a "
                "4 KiB RoCE frame is lost when any of the 7 codewords "
                "carrying it fails. The frame loss ratio is 1e-12 at "
                "+0.08 dB of margin, 1e-9 at -0.25 dB, 1e-6 at -0.64 dB "
                "and 1e-3 at -1.11 dB: nine decades in 1.19 dB. Go-back-N "
                "then multiplies the loss by the window, so 0.56% frame "
                "loss at -1.25 dB is a 41% goodput loss. Above the band "
                "the link is perfect and below it useless, which is why "
                "the drain line is the threshold itself."
            ),
            technical=(
                "P_cw = P(Bin(544, p_s) > 15); FLR = 1 − (1 − P_cw)^7 for "
                "a 4 KiB frame. FLR 1e-12 at +0.08 dB, 1e-3 at -1.11 dB. "
                "Go-back-N: G = (1 − FLR)/(1 + 122·FLR), so 0.56% loss "
                "costs 41%."
            ),
            expert=(
                "Nine decades of FLR in 1.19 dB; go-back-N multiplies by W."
            ),
        ),
    ),
    Explain(
        id="drain-or-keep",
        title="Drain or keep the gray link",
        equation="keep (mean) = (S − 1)/S × Q(ρ) + 1/S × Q(ρ ÷ G) ÷ G;  keep (slowest) = Q(ρ ÷ G) ÷ G;  drain = Q(S × ρ ÷ (S − 1))",
        inputs=["margin (dB)", "goodput factor G", "leaf uplink load ρ", "live uplinks S", "queue factor Q", "keep cost against drain cost"],
        explanation=L(
            novice=(
                "There are two ways to live with a sick link. Keep it, and "
                "the flows that cross it are slowed by its re-sent frames. "
                "Drain it, and every flow on that leaf switch shares one "
                "link fewer, so each remaining link is busier. The panel "
                "works out both as a slowdown factor, where 1 means no "
                "slowdown, and recommends the smaller one. For ordinary "
                "traffic it uses the average flow. For training traffic it "
                "uses the slowest flow, because a training step cannot "
                "finish until its last flow does. When the remaining links "
                "would go past 90% busy, queues build quickly and the drain "
                "is expensive: the advice is then to drain later, when "
                "traffic is lighter, or to turn on adaptive routing first."
            ),
            standard=(
                "S live uplinks on the leaf at load ρ, one of them gray "
                "with goodput factor G. Retransmitted frames ride the same "
                "wire, so the gray link's effective load is ρ ÷ G. Keeping "
                "it costs the mean flow (S − 1)/S × Q(ρ) + 1/S × Q(ρ ÷ G) ÷ G "
                "and the slowest flow Q(ρ ÷ G) ÷ G; all-to-all and "
                "collective traffic are judged by the slowest. Draining it "
                "costs every flow Q(S × ρ ÷ (S − 1)). Q is this engine's "
                "queue rule, 1 + 0.2ρ up to the 0.9 onset and 1/(1 − ρ) "
                "past it, and ρ is the leaf's worst uplink. The advice is "
                "drain when the drain cost is lower, drain later when the "
                "drain would pay at a quiet load but the survivors are past "
                "the onset now, and keep otherwise. The drain line is the "
                "margin at which the two costs meet, found by bisection. "
                "The survivors share the load evenly, an approximation, "
                "and the costs are completion-time factors, not a business "
                "cost. A margin that is still falling argues for draining "
                "earlier than the line."
            ),
            expert=(
                "Keep: Q(ρ/G)/G slowest, (S−1)/S·Q(ρ) + Q(ρ/G)/(S·G) mean. "
                "Drain: Q(Sρ/(S−1)). Engine queue rule, onset 0.9; even "
                "spread over S − 1; drain line by bisection."
            ),
        ),
    ),
    Explain(
        id="polarization",
        title="Hash polarization on a LAG",
        equation=(
            "wires reached = S·m ÷ gcd(S, m);  worst wire = E[max of F "
            "flows on the wires reached];  fair = F ÷ (S·m)"
        ),
        inputs=["spines S", "LAG members m", "LAG hash", "gcd(S, m)", "wires reached", "worst wire"],
        explanation=L(
            novice=(
                "When a leaf has several wires to each spine, it chooses "
                "twice for every flow: first the spine, then the wire. If "
                "it works both choices out from the same number, by "
                "dividing and keeping the remainder, the second choice is "
                "decided by the first. With 4 spines and 2 wires, even "
                "numbers go to spines 0 and 2 and always to wire 0, and odd "
                "numbers go to spines 1 and 3 and always to wire 1. Half "
                "the wires never carry a flow. How many are wasted depends "
                "on the largest number that divides both counts: 4 and 2 "
                "share 2, so half are used; 4 and 4 share 4, so a quarter "
                "are; 3 and 2 share nothing, so all are. Starting the "
                "calculation from a different seed does not help when the "
                "seed only flips the same bits for every flow: the wires "
                "swap names and the same number stay empty. What does help "
                "is a truly different calculation for the second choice, "
                "using different bits of the number for each choice, or "
                "adaptive routing, which looks at how full the wires are "
                "and ignores the hash."
            ),
            plain=(
                "A leaf with a bundle of m wires to each of S spines picks "
                "a spine and then a wire. Picking both from one hash "
                "number by remainder ties the two together, and the leaf "
                "can only ever use S·m ÷ gcd(S, m) of its S·m wires. For "
                "4 spines and 2 wires that is 4 of 8; for 4 and 4 it is 4 "
                "of 16; for 3 and 2 it is all 6. A seed that is added in "
                "as a fixed XOR only renames the wires. A second hash "
                "function, separate bits for each choice, or adaptive "
                "routing uses them all. The worst wire is then worked out "
                "exactly as for single links, on the wires that can be "
                "reached, and compared with a fair share over all the "
                "wires that were bought."
            ),
            standard=(
                "ECMP picks spine a = h mod S and the LAG picks member "
                "b = g(h) mod m. If g is the identity, the Chinese "
                "remainder theorem gives b ≡ a (mod d), d = gcd(S, m): a "
                "leaf reaches S·m/d of its S·m wires. A seed that enters a "
                "CRC as its initial value, as a constant XORed into the "
                "key or as bytes placed before it only XORs the result "
                "with a constant, which relabels members modulo a power "
                "of two: the power-of-two part of d survives every seed. "
                "A different polynomial, or disjoint bit slices of one "
                "hash, makes b independent of a. The worst wire is the "
                "exact expected maximum of F flows over the reachable "
                "wires of 2L groups, set against the fair share F/(S·m) "
                "over all wires. Adaptive routing places by load and does "
                "not see the hash. The hash is assumed uniform; no "
                "vendor's seeding is claimed to be of either kind."
            ),
            technical=(
                "(h mod S, h mod m) is a bijection of h mod lcm(S, m) "
                "onto pairs agreeing mod d = gcd(S, m), so n_eff = S·m/d "
                "per group, up to a bias below lcm/2^34 for a 32-bit "
                "hash. CRC_s(x) = CRC_0(x) ⊕ c(s) for an initial-value, "
                "XOR-in-key or prefix seed at fixed key length; a suffix "
                "multiplies the register by x^k mod P and is not of that "
                "form. Two coprime degree-32 polynomials give a rank-64 "
                "map, so the pair is uniform. E[max] over L uplink groups "
                "on n_up bins and L downlink groups on n_down, imbalance "
                "against F/(S·m)."
            ),
            expert=(
                "n_eff = S·m/gcd(S, m) (CRT). XOR seeds keep the 2-part "
                "of the gcd. Other polynomial or disjoint bits: "
                "independent. E[max] on n_eff bins vs F/(S·m)."
            ),
        ),
    ),
]

# --- Page introduction -----------------------------------------------------

INTRO = L(
    novice=(
        "A network fabric is the set of switches and cables that carries "
        "traffic between computers. This page runs three of them, and you "
        "watch where traffic backs up and what each one does about it. "
        "Start with a guided scenario below. In every one, the number to "
        "watch is the busiest single link, because one full link slows "
        "everything that crosses it even when the average looks fine."
    ),
    standard=(
        "One flow-level engine, three answers to congestion: the E3200 "
        "campus tree (where the PoE budget binds before the ports do), "
        "the SN6000 AI Ethernet fabric (hash collisions, adaptive "
        "routing, PFC losslessness, and an optics power ledger), and the "
        "Quantum-X800, whose credit-based InfiniBand cannot express a "
        "drop and whose switches do the collective's math in flight. "
        "Oversubscription is arithmetic, the queue curve is the same "
        "1/(1−ρ) knee the PhysicsStorage app draws, and the worst link, "
        "not the average, is always the story."
    ),
    expert=(
        "Flow-level engine, three personalities: E3200 (PoE-bound campus "
        "tree), SN6000 (ECMP collisions, adaptive routing, PFC, optics "
        "ledger), Quantum-X800 (credit flow control, SHARP). "
        "Oversubscription, the 1/(1−ρ) knee, worst link over mean."
    ),
)
