"""Failure scenarios for the SN6000 fabric twin — pure traces beside the
happy path.

``engine.simulate()`` is the fabric working. This module holds what happens
when part of it stops working, under the same rules: no FastAPI, no IO, no
timers, no randomness, and the same ``FabricState`` model (extended only with
fields that default to "nothing is wrong"). ``tests/test_gray_link.py`` runs
the engine's purity check against this module too.

There are two scenarios, the **gray link** and the **pause storm**.

The pause storm (TI-061) is the failure of the lossless machinery itself. One
NIC stops taking data and sends pause without end; each switch behind it fills
and pauses its own upstream, until every drawn link is held and nothing moves,
with every link up and nothing dropped. A PFC watchdog ends it by discarding
the hung port's packets and ignoring its pauses. Grounding:

- Guo et al., "RDMA over Commodity Ethernet at Scale" (SIGCOMM 2016),
  section 4.3, reports exactly this "NIC PFC pause frame storm", the order it
  spreads in (NIC, its switch, the next tier and back down to the servers),
  and a switch watchdog that discards the NIC's lossless packets. It is a
  2016 network of another vendor's switches, not an SN6000.
- NVIDIA's Cumulus Linux QoS page: watchdog enabled per interface, polled
  every 100 ms, mitigating after 3 intervals, restoring after 2 quiet ones.
- The SONiC design wiki: detection disabled by default; on a storm the
  queued and later packets are dropped and the pauses ignored. The model
  discards queued packets as SONiC describes.

Not read: the watchdog's default state or timers on Dell's shipped SN6000
software. The traffic matrix, the spread times, the queue size and the late
discards are illustrative. The spread order, the stopped links, the victims
and every throughput figure are computed from the map and that matrix.

The **gray link**. The happy path proves the
fabric never discards a packet for want of buffer. A gray failure attacks
from the other side: one leaf-to-spine optic degrades, its bit errors outrun
forward error correction, and frames start arriving corrupt. The receiving
port discards them at the frame check and the sending NIC sends them again.
Nothing is lost for good, no buffer ever overflowed, so ``dropped_packets``
is still zero — and the link never goes down, so every status page is green
while the all-reduce takes nearly twice as long. The cure is not congestion
control. It is per-link error counters, and then taking a link that reports
"up" out of service on purpose.

How the behaviour here is grounded (sources ride on the scenario):

- NVIDIA's Spectrum-X telemetry write-up describes exactly this hunt on the
  Israel-1 system: NIC counters showed RoCE retransmissions, switch telemetry
  "pinpointed symbol errors on a specific port" of a spine, and "after
  disabling the faulty port, bandwidth usage fully recovered". That account
  goes straight to disabling the port. This trace splits the recovery in
  two — withdraw routing from the link first, shut the port second — which
  is ordinary operator practice (RFC 8326 is the BGP form of it), not
  something the NVIDIA write-up describes.
- NVIDIA's fabric-resiliency write-up is the reason a few corrupt frames
  matter: NCCL has no heavy error recovery, so small loss stalls the step.
- SprayCheck (Krebs, Amir, Landau Feibish, Silberstein) is the reason
  adaptive routing does not save you unaided: per-packet spraying puts every
  flow across the sick link, which spreads the damage instead of containing
  it. NVIDIA's Cumulus Linux documentation says adaptive routing chooses by
  queue occupancy and port utilization, and a corrupting link is not
  congested.

Three honest limits. Each drawn uplink is a bundle of eight 800 Gb/s links
(the healthy trace's own reading of the map), so the gray optic is one member
of leaf 2's bundle to spine 1. The damage is the same — per-packet spraying
puts every flow that crosses the bundle across the bad member — but the
recovery here drains the whole drawn uplink, where an operator would shut the
one erring port and lose an eighth of it. The capacity dip from the steer step
on is therefore a worst case, and the step-0 text says so.

A link that errs badly enough does take itself down: the
Ethernet physical layer declares a fault above a symbol-error threshold. The
gray window is the band between "FEC no longer repairs everything" and that
threshold, and this trace sits inside it. And turning adaptive routing off on
one port would not move traffic off it (the port would still be an
equal-cost next hop), which is why the steer step withdraws routing instead.

Error counts are computed, not typed (DCI-033). Each step gives the sick
link an SNR margin over the FEC's design threshold, and ``twinkit.linkphy``
carries it through PAM4 symbol errors and RS(544,514) to the corrected-symbol
count, the correction histogram, the uncorrectable codewords, the frame loss
ratio and the go-back-N goodput. The margins are chosen (illustrative); what
follows from them is the model. The port is modelled as four 200 Gb/s PAM4
lanes, as NVIDIA's SN6000 hardware manual lists it, under RS(544,514) alone
(``linkphy.LANE_200G``, IEEE P802.3dj's RS-only mode, read 2026-12-26; the
manual names no FEC mode, so that part is assumed). Until 2026-12-26 it was eight 100 Gb/s
lanes; under independent errors the two give the same port counts to the
last digit (each 200 Gb/s lane carries twice the codewords at the same
per-codeword odds), and ``tests/test_gray_link.py`` holds that. The counts
are of the right kind and order, not a reading from an SN6000. Rates and
times are illustrative. The
ordering is the content. PhysicsFabric's gray-failure margin is the same
lesson with a dial on it.
"""

from __future__ import annotations

from twinkit import linkphy

from .engine import _endpoints, _leaves, _spines, simulate
from .leveling import L
from .models import FabricState, PausedLink, Scenario, SourceLink

HEALTHY = "healthy"
GRAY_LINK = "gray-link"
PAUSE_STORM = "pause-storm"

# The link that goes gray: leaf 2's uplink to spine 1.
SICK_LEAF = "leaf-l2"
SICK_SPINE = "spine-s1"
SICK_LINK = f"{SICK_LEAF}:{SICK_SPINE}"
# Leaf 2's other uplink, which carries the work of two while routing is
# withdrawn from the sick one. It runs hot (92%) and ECN keeps it lossless.
SURVIVOR_LINK = f"{SICK_LEAF}:spine-s2"

# The happy path's sustained rate and its all-reduce time at that rate.
HEALTHY_STEADY_TBPS = 29
HEALTHY_COLLECTIVE_MS = 120

GRAY_LINK_PHASES = [
    "steady", "degrade", "blind", "telemetry",
    "steer", "drain", "replace", "restored",
]

# Phases in which the sick link is carrying job traffic and nobody knows.
BLIND_PHASES = {"blind"}

GRAY_LINK_SOURCES = [
    SourceLink(
        label=(
            "NVIDIA — Next-generation AI factory telemetry with Spectrum-X "
            "Ethernet (symbol errors on one spine port; disabling the port "
            "restored bandwidth)"
        ),
        url=(
            "https://developer.nvidia.com/blog/next-generation-ai-factory-"
            "telemetry-with-nvidia-spectrum-x-ethernet/"
        ),
    ),
    SourceLink(
        label=(
            "NVIDIA — AI fabric resiliency and why network convergence "
            "matters (NCCL has no heavy error recovery; small loss stalls "
            "training)"
        ),
        url=(
            "https://developer.nvidia.com/blog/ai-fabric-resiliency-and-why-"
            "network-convergence-matters/"
        ),
    ),
    SourceLink(
        label=(
            "Krebs, Amir, Landau Feibish, Silberstein — SprayCheck: finding "
            "gray failures in adaptive routing networks (arXiv 2605.03702)"
        ),
        url="https://arxiv.org/abs/2605.03702",
    ),
    SourceLink(
        label=(
            "NVIDIA Cumulus Linux — Equal cost multipath and adaptive "
            "routing (paths chosen by queue occupancy and port utilization)"
        ),
        url=(
            "https://docs.nvidia.com/networking-ethernet-software/"
            "cumulus-linux-514/Layer-3/Routing/"
            "Equal-Cost-Multipath-Load-Sharing/"
        ),
    ),
    SourceLink(
        label=(
            "IETF RFC 8326 — Graceful BGP session shutdown (move traffic "
            "off a link before taking it down)"
        ),
        url="https://www.rfc-editor.org/rfc/rfc8326",
    ),
]


# --- The sick link's physics (DCI-033) ----------------------------------------
#
# One 800 Gb/s port, modelled as four 200 Gb/s PAM4 lanes at one margin, each
# under RS(544,514) alone (twinkit.linkphy.LANE_200G and KP4; Spectrum-6 runs
# 200 Gb/s lanes). A 4 KiB RoCE frame with headers (4,158 bytes, seven
# codewords) and 122 frames in flight are the model's own defaults; go-back-N
# is the retransmission mode assumed.
LANE = linkphy.LANE_200G
PORT_GBPS = 800
PORT_LANES = linkphy.lanes_per_port(PORT_GBPS, LANE)
FRAME_BYTES = 4158
WINDOW_FRAMES = 122.0

# The margins the story is told at, dB over the FEC's design threshold
# (pre-FEC BER 2.4e-4). Chosen, and so illustrative; everything else follows.
MARGIN_HEALTHY_DB = 1.5    # a clean optic: the FEC corrects ~16 million symbols/s
MARGIN_DEGRADE_DB = 0.5    # the watch line: still corrects everything
MARGIN_GRAY_DB = -1.25     # inside the cliff: one frame in ~180 fails


def _health(margin_db: float) -> linkphy.LinkHealth:
    return linkphy.link_health(
        margin_db, LANE, frame_bytes=FRAME_BYTES, window_frames=WINDOW_FRAMES
    )


def _link(margin_db: float, load_percent: int = 0) -> dict:
    """The counter fields for a live sick link at ``margin_db``.
    ``load_percent`` is the job traffic on it; zero (routing withdrawn) still
    counts symbol errors, because a live link signals idles at line rate,
    and retransmits nothing."""
    h = _health(margin_db)
    frames_per_s = PORT_GBPS * 1e9 * load_percent / 100 / (FRAME_BYTES * 8)
    return {
        "link_margin_db": margin_db,
        "symbol_errors_per_sec": round(PORT_LANES * h.corrected_symbols_per_s),
        "uncorrectable_codewords_per_sec": round(PORT_LANES * h.hist_per_s[-1]),
        "fec_histogram_per_sec": [
            float(f"{PORT_LANES * v:.3g}") for v in h.hist_per_s
        ],
        "link_state": linkphy.lane_state(margin_db),
        "retransmits_per_sec": round(h.flr * frames_per_s),
    }


def _gray_tbps() -> int:
    """What the fabric delivers while every flow crosses the gray link: the
    healthy rate times the link's go-back-N goodput. The all-reduce runs at
    the pace of its slowest flow, and per-packet spraying puts every leaf-2
    flow across the gray member, so the member's goodput paces the job (an
    approximation; it charges the whole fabric what the slowest flow pays)."""
    return round(HEALTHY_STEADY_TBPS * _health(MARGIN_GRAY_DB).goodput_gbn)


GRAY_TBPS = _gray_tbps()


def _fabric() -> list[str]:
    return _spines() + _leaves() + _endpoints()


def _collective_ms(tbps: int) -> int:
    """All-reduce time scales inversely with what the fabric delivers: the
    same gradients, moved at a lower rate. Integer arithmetic, no clock."""
    return (HEALTHY_COLLECTIVE_MS * HEALTHY_STEADY_TBPS + tbps // 2) // tbps


def simulate_gray_link() -> list[FabricState]:
    """One leaf-spine link degrades while staying up; telemetry finds it."""
    return [
        FabricState(
            step=0,
            phase="steady",
            label="Steady state — eight clean uplinks",
            description=L(
                novice=(
                    "The network is days into a training job and everything "
                    "is working. Four lower switches (leaves) each have a "
                    "cable to both upper switches (spines), so there are "
                    "eight of these up-cables in the picture, which the panel "
                    "calls uplinks, and the job's traffic is shared across "
                    "all of them. Each line on the map is really a bundle of "
                    "eight cables, which is how so small a drawing carries so "
                    "much traffic, and the part that goes bad here is one "
                    "cable inside one bundle. The drawing cannot show that, "
                    "so it takes the whole bundle out of service later; a "
                    "real repair takes out the one bad cable and costs less. "
                    "One round of the "
                    "processors swapping their results, called an all-reduce, "
                    "takes about 120 milliseconds; it is the top row of the "
                    "panel. "
                    "That number is what the people running the job watch, "
                    "and it is the number this scenario is about. All the "
                    "figures here are illustrative."
                ),
                standard=(
                    "The fabric is days into a training job, in the same "
                    "steady state the healthy trace ends on: 29 Tb/s, "
                    "busiest link 68%, nothing dropped. Four leaves times "
                    "two spines gives eight uplinks, and adaptive routing "
                    "sprays the job's packets across all of them. Each drawn "
                    "uplink stands for a bundle of eight 800 Gb/s links, as "
                    "the healthy trace's note says, and the optic that goes "
                    "gray here is one member of leaf 2's bundle to spine 1. "
                    "Per-packet spraying puts every flow that crosses the "
                    "bundle across that member, so the damage below is what "
                    "it would be; the recovery is drawn coarser than a real "
                    "one, withdrawing and shutting the whole uplink where an "
                    "operator shuts the one erring port and loses an eighth "
                    "of it. The capacity dip late in this trace is therefore "
                    "a worst case. The ordering is the content. One "
                    "all-reduce — every GPU exchanging gradients — completes "
                    "in about 120 ms. That completion time is what the "
                    "training team feels, and it is this scenario's hero "
                    "number. Figures are illustrative."
                ),
                expert=(
                    "Steady: 29 Tb/s, 68% peak, zero drops, eight drawn "
                    "uplinks of 8x 800G under per-packet AR. The gray optic "
                    "is one member of leaf 2's bundle to spine 1; the "
                    "recovery below drains the whole uplink, so its capacity "
                    "cost is a worst case. All-reduce ≈120 ms "
                    "(illustrative) — the hero number."
                ),
            ),
            active_regions=_fabric() + ["optics", "telemetry", "cooling", "mgmt"],
            fabric_tbps=HEALTHY_STEADY_TBPS,
            peak_link_percent=68,
            elapsed_seconds=0,
            sick_link=SICK_LINK,
            sick_link_status="up",
            **_link(MARGIN_HEALTHY_DB, 68),
            collective_ms=_collective_ms(HEALTHY_STEADY_TBPS),
        ),
        FabricState(
            step=1,
            phase="degrade",
            label="One optic starts to err — error correction hides it",
            description=L(
                novice=(
                    "The optical part at one end of the cable between lower "
                    "switch 2 and upper switch 1 (leaf 2 and spine 1 on the "
                    "map) starts to wear out, or has "
                    "a speck of dust on its connector. Some bits now arrive "
                    "wrong. Links this fast expect that: every link carries "
                    "extra check bits so the receiver can repair a few wrong "
                    "bits by itself, which is called forward error "
                    "correction. For now it repairs all of them. The job "
                    "runs at full speed and nothing looks different. The "
                    "only trace is in the repair counters of one port. A link "
                    "this fast always has damaged bits to repair, about 16 "
                    "million a second even on a good cable, so the count of "
                    "repairs (engineers call them symbol errors) is never "
                    "zero. What changes is that it climbs about six times, to "
                    "95 million a second, and the worst-damaged blocks come "
                    "closer to the most the correction can fix. Nobody is "
                    "looking at it. The panel's symbol errors row says so: "
                    "not on any dashboard."
                ),
                standard=(
                    "The optic on leaf 2's uplink to spine 1 begins to "
                    "degrade — an ageing laser, a dirty connector, a lane "
                    "running marginal. Raw bit errors rise. At these speeds "
                    "every link runs forward error correction (FEC): "
                    "redundant bits that let the receiver repair a bounded "
                    "number of errors without asking for anything again. For "
                    "now FEC repairs all of them, so throughput and "
                    "all-reduce time are unchanged. The only evidence is in "
                    "one port's FEC counters. A healthy 800 Gb/s port already "
                    "corrects about 16 million symbols a second, so the "
                    "counter is never zero; here the link's margin has "
                    "fallen from +1.5 dB to +0.5 dB over the FEC's design "
                    "threshold, the count is up sixfold to about 95 million "
                    "a second, and the correction histogram's tail now "
                    "reaches codewords needing 12 of the 15 repairs the code "
                    "can make. That tail and its trend are the early warning "
                    "a fleet with tens of thousands of optics has to be "
                    "watching for, and a margin policy would already have "
                    "this link on watch."
                ),
                expert=(
                    "Optic on leaf-2↔spine-1 goes marginal. Pre-FEC BER "
                    "rises, FEC corrects everything, goodput unchanged. "
                    "Margin +1.5 → +0.5 dB: corrected symbols ≈16M → ≈95M/s "
                    "per port, histogram tail out to bin 12 of 15, zero "
                    "uncorrectable. Policy state: watch. The only signal, "
                    "and an early one."
                ),
            ),
            active_regions=_fabric() + ["optics"],
            fabric_tbps=HEALTHY_STEADY_TBPS,
            peak_link_percent=68,
            elapsed_seconds=3600,
            sick_link=SICK_LINK,
            sick_link_status="up",
            **_link(MARGIN_DEGRADE_DB, 68),
            collective_ms=_collective_ms(HEALTHY_STEADY_TBPS),
        ),
        FabricState(
            step=2,
            phase="blind",
            label="Errors outrun correction — the link stays up, the job slows",
            description=L(
                novice=(
                    "The wrong bits now come too often to repair. About one "
                    "block in 1,250 has more damage than the correction can "
                    "fix, and a message spans seven blocks, so about one "
                    "message in 180 arrives damaged. "
                    "A damaged message fails its checksum at the receiving "
                    "port and is thrown away there, and the sending network "
                    "card (a NIC) has to notice and send it again; the "
                    "panel's NIC retransmits row counts those. Nothing is lost "
                    "for good, and no switch ever ran out of room, so the "
                    "dropped-packet counter still reads zero. But a round of "
                    "result-swapping finishes only when its slowest message "
                    "arrives, and every round now contains some re-sent "
                    "messages. Each re-send also repeats the messages sent "
                    "after the damaged one, which is why so small a share of "
                    "damage costs so much time. The round takes 205 ms "
                    "instead of 120. The "
                    "network spreads each conversation across all the "
                    "up-cables, so every conversation through lower switch 2 "
                    "touches the bad cable. A cable that got much worse "
                    "than this would switch itself off, and the network "
                    "would route around it. This one is not bad enough for "
                    "that, so it still reports that it is up."
                ),
                standard=(
                    "The margin is now 1.25 dB below the FEC's design "
                    "threshold, inside the cliff where the code stops "
                    "coping: about one codeword in 1,250 carries more than "
                    "the 15 bad symbols RS(544,514) can repair, and a 4 KB "
                    "frame rides on seven codewords, so about one frame in "
                    "180 arrives corrupt. It fails its frame check at the "
                    "receiving port and is discarded there; the sending NIC "
                    "detects the gap and goes back N, resending the lost "
                    "frame and every frame sent behind it, so 0.56% frame "
                    "loss costs about 40% of the link's goodput. Nothing is lost for "
                    "good and no buffer overflowed, so dropped packets — "
                    "congestion loss — is still zero. But the collective "
                    "library has no heavy error recovery, and an all-reduce "
                    "completes at the pace of its slowest message: 120 ms "
                    "becomes 205 ms and the fabric delivers 17 Tb/s instead "
                    "of 29. Adaptive routing makes this worse, not better. "
                    "It picks paths by queue depth and port utilization, "
                    "the sick link is not congested, and per-packet spraying "
                    "puts every flow through leaf 2 across it. A link that "
                    "errs badly enough is taken down by its own physical "
                    "layer, and a down link is easy. This one sits below "
                    "that threshold: its state is up and it has not flapped "
                    "once."
                ),
                expert=(
                    "Margin −1.25 dB: P_cw ≈ 8e-4, FLR ≈ 5.6e-3 on 4 KiB "
                    "frames; corrupt frames fail FCS at ingress, go-back-N "
                    "retransmit (W = 122) leaves goodput ×0.59. Congestion "
                    "loss still zero. "
                    "All-reduce 120 → 205 ms, 29 → 17 Tb/s. Per-packet AR "
                    "selects on queue occupancy and utilization, so it "
                    "sprays every leaf-2 flow across the erring link. Error "
                    "rate is under the PHY's own link-fault threshold: oper "
                    "state up, no flap."
                ),
            ),
            active_regions=_fabric() + ["optics"],
            fabric_tbps=GRAY_TBPS,
            peak_link_percent=41,
            elapsed_seconds=10800,
            cycle_cost=2,
            sick_link=SICK_LINK,
            sick_link_status="up",
            **_link(MARGIN_GRAY_DB, 41),
            collective_ms=_collective_ms(GRAY_TBPS),
        ),
        FabricState(
            step=3,
            phase="blind",
            label="Every dashboard is green — the hunt starts in the wrong place",
            description=L(
                novice=(
                    "The training team reports that each step of the job "
                    "takes almost twice as long. The network team checks "
                    "what network teams check first. All eight up-cables "
                    "report up. No switch has logged a cable going down and "
                    "coming back. No cable is anywhere near full; the "
                    "busiest sits at 41%, lower than before, because the "
                    "stalled job is offering less traffic. A test message "
                    "between any two racks gets through. Every sign says the "
                    "network is healthy, so the search moves to the "
                    "processors, the storage and the software, where there "
                    "is nothing to find. This is the longest stage, and the "
                    "map shows the bad cable exactly like the good ones, "
                    "because that is all anyone can see."
                ),
                standard=(
                    "The training team reports step time nearly doubled. "
                    "The network team checks the usual things. All eight "
                    "uplinks report up. There are no link-flap events in any "
                    "log. No link is saturated — the busiest reads 41%, "
                    "lower than before, because a stalled job offers less "
                    "load. A ping between any two racks succeeds. Every "
                    "coarse signal says the fabric is healthy, so the hunt "
                    "moves to GPUs, storage and the framework, where there "
                    "is nothing to find. This is the longest stage of the "
                    "failure, and the map draws the sick link exactly like "
                    "the other seven on purpose: that is the operator's "
                    "actual position."
                ),
                expert=(
                    "Step time ≈2×. Link state 8/8 up, no flap events, peak "
                    "41% (offered load fell), reachability fine. Coarse "
                    "health is green, so the hunt goes to GPUs, storage and "
                    "framework. Longest stage. The map draws the sick link "
                    "as healthy — deliberately."
                ),
            ),
            active_regions=_fabric() + ["optics"],
            fabric_tbps=GRAY_TBPS,
            peak_link_percent=41,
            elapsed_seconds=21600,
            cycle_cost=5,
            sick_link=SICK_LINK,
            sick_link_status="up",
            **_link(MARGIN_GRAY_DB, 41),
            collective_ms=_collective_ms(GRAY_TBPS),
        ),
        FabricState(
            step=4,
            phase="telemetry",
            label="Per-link error counters name the port",
            description=L(
                novice=(
                    "The answer is in counters nobody had on a dashboard. "
                    "The network cards in the racks count how often they "
                    "re-send, and the cards in rack 2 are re-sending "
                    "constantly (the NIC retransmits row). The switches count "
                    "repaired bits on each port (the symbol errors row) and "
                    "the blocks too damaged to repair (the uncorrectable "
                    "row). Every port repairs millions of bits a second, but "
                    "one port on upper switch 1 — the one facing "
                    "lower switch 2 — also has about 124,000 blocks a second "
                    "it cannot repair, while the other seven have none. The "
                    "two counters point at the "
                    "same cable. It is now drawn in the warning colour. It "
                    "still reports up, and the job is still slow: knowing "
                    "which cable is bad has not yet fixed anything."
                ),
                standard=(
                    "The answer is in per-link counters, not link state. "
                    "NIC telemetry shows RoCE retransmission counters "
                    "climbing on the hosts behind leaf 2. Switch telemetry, "
                    "streamed at high frequency per port, shows about 124,000 "
                    "uncorrectable FEC codewords a second on one spine-1 port "
                    "— the one facing leaf 2 — and none on the other seven "
                    "uplinks, whose FEC repairs every error it sees. Its "
                    "corrected-symbol count is near a billion a second and "
                    "its correction histogram runs off the end of the code. "
                    "The two ends agree, and the link is located. "
                    "From here the map draws it in the error colour. Its "
                    "state is still up and the job is still slow: locating "
                    "the fault has not yet moved a single packet."
                ),
                expert=(
                    "NIC RoCE retransmit counters high behind leaf 2; "
                    "per-port switch telemetry shows ≈124k uncorrectable "
                    "codewords/s (≈1e9 corrected symbols/s, histogram past "
                    "bin 15) on one spine-1 port, zero uncorrectable on the "
                    "other seven. Located. Still oper-up, still 17 Tb/s."
                ),
            ),
            active_regions=_fabric() + ["optics", "telemetry", "mgmt"],
            fabric_tbps=GRAY_TBPS,
            peak_link_percent=41,
            elapsed_seconds=25200,
            cycle_cost=2,
            sick_link=SICK_LINK,
            sick_link_status="up",
            sick_link_located=True,
            **_link(MARGIN_GRAY_DB, 41),
            collective_ms=_collective_ms(GRAY_TBPS),
        ),
        FabricState(
            step=5,
            phase="steer",
            label="Routing is withdrawn from the sick link while it is still up",
            description=L(
                novice=(
                    "An operator tells the two switches to stop offering "
                    "the bad cable as a path. It stays plugged in and still "
                    "reports up, but no job traffic is sent over it, and "
                    "traffic for rack 2 now reaches it only through upper "
                    "switch 2. The network did not do this unprompted: it "
                    "chooses paths by how busy they are, and the bad cable "
                    "never looked busy. Re-sending stops at once and a "
                    "round of result-swapping drops from 205 ms to 134 ms. "
                    "It does not return to 120, because lower switch 2 now "
                    "has one up-cable doing the work of two, and that cable "
                    "runs at 92%. The job got its speed back only at this "
                    "step — not when the fault was found, but when traffic "
                    "stopped crossing it. The cable still counts damaged "
                    "bits, because a fast link sends filler even when idle."
                ),
                standard=(
                    "An operator withdraws routing from the link: the "
                    "routing session that runs over it is shut down (or "
                    "signalled for graceful shutdown), so neither switch "
                    "offers it as a next hop and it leaves the equal-cost "
                    "group that adaptive routing sprays across. The link "
                    "itself stays up. Turning adaptive routing off on the "
                    "port would not have done this; the port would still be "
                    "a valid path. Other leaves now reach rack 2 only "
                    "through spine 2. Retransmissions stop immediately and "
                    "the all-reduce falls from 205 ms to 134 ms, the fabric "
                    "back to 26 Tb/s. It is not 29, because leaf 2 now has "
                    "one uplink doing the work of two, and that survivor "
                    "runs at 92%, drawn in amber — the healthy trace's "
                    "congestion machinery is what keeps it lossless there, "
                    "with a few percent of its packets ECN-marked. Throughput recovered "
                    "at this step and not before: finding the link changed "
                    "nothing, moving traffic off it changed everything. The "
                    "link still counts symbol errors, since an idle "
                    "high-speed link keeps signalling."
                ),
                expert=(
                    "Routing session on the link shut (or graceful-shutdown): "
                    "next hop leaves the ECMP/AR group, link stays oper-up "
                    "and idle; rack 2 reachable via spine 2 only. Disabling "
                    "AR on the port would not drain it. Retransmits → 0, "
                    "all-reduce 205 → 134 ms, 26 Tb/s. Not 29: leaf 2 is on "
                    "one uplink at 92%, held lossless by ECN/PFC. Recovery "
                    "happens here, not at detection."
                ),
            ),
            active_regions=_fabric() + ["telemetry", "mgmt"],
            fabric_tbps=26,
            peak_link_percent=92,
            hot_link=SURVIVOR_LINK,
            ecn_marked_percent=4,
            elapsed_seconds=25500,
            sick_link=SICK_LINK,
            sick_link_status="up",
            sick_link_located=True,
            traffic_steered=True,
            **_link(MARGIN_GRAY_DB),
            collective_ms=_collective_ms(26),
        ),
        FabricState(
            step=6,
            phase="drain",
            label="The port is shut down on purpose",
            description=L(
                novice=(
                    "An operator switches the port off from the management "
                    "software. This is the first moment in the whole story "
                    "that the cable reports anything other than up, and a "
                    "person did it, not the hardware. Because no traffic was "
                    "using the cable any more, switching it off interrupts "
                    "nothing. A cable that is cleanly off is much better "
                    "than one that is half-working: the network plans "
                    "around what it knows is gone, and cannot plan around "
                    "what claims to be fine."
                ),
                standard=(
                    "An operator administratively disables the port from "
                    "fabric management. This is the first time in the "
                    "scenario that the link reports anything but up, and a "
                    "person did it, not the hardware. Because traffic had "
                    "already moved, the shutdown interrupts nothing — no "
                    "packets in flight on the link, no reconvergence under "
                    "load, no stalled collective. A link that is cleanly "
                    "down is better than one that is half up: routing plans "
                    "around what it knows is gone, and cannot plan around "
                    "what claims to be healthy. NVIDIA's account of this "
                    "fault on its own Israel-1 system goes straight here: "
                    "disable the faulty port, and bandwidth returns. Moving "
                    "traffic first is the more careful version of the same "
                    "cure."
                ),
                expert=(
                    "Port admin-down from fabric management — first "
                    "non-up state in the trace, and operator-initiated. "
                    "Traffic already moved, so nothing in flight and no "
                    "reconvergence under load. Clean-down beats half-up. "
                    "NVIDIA's Israel-1 account skips the prior step and "
                    "disables the port directly."
                ),
            ),
            active_regions=_fabric() + ["mgmt"],
            fabric_tbps=26,
            peak_link_percent=92,
            hot_link=SURVIVOR_LINK,
            ecn_marked_percent=4,
            elapsed_seconds=26100,
            sick_link=SICK_LINK,
            sick_link_status="admin-down",
            sick_link_located=True,
            traffic_steered=True,
            collective_ms=_collective_ms(26),
        ),
        FabricState(
            step=7,
            phase="replace",
            label="The optic is replaced and the link retrains",
            description=L(
                novice=(
                    "A technician cleans the connector and swaps the "
                    "optical part, which on a switch with plug-in optics is "
                    "a job done from the front panel with the switch "
                    "running. The two ends then tune themselves to the new "
                    "part, the same training every cable went through when "
                    "the network was first powered on. The cable is held "
                    "out of use until it has gone a while with no block it "
                    "could not repair and no more repairs than a good cable "
                    "makes, so a marginal repair is caught here "
                    "and not by the job. The job keeps running on seven "
                    "up-cables throughout."
                ),
                standard=(
                    "A technician cleans the connector and replaces the "
                    "transceiver — on a switch with pluggable optics, a "
                    "front-panel job with the switch in service. With "
                    "co-packaged optics the engine is part of the switch "
                    "package, and the field-replaceable pieces are the "
                    "fibre and the external laser source, which is one "
                    "reason that option's reliability figures matter. The "
                    "link retrains, exactly as in the healthy trace's link "
                    "training, and routing stays withdrawn until its error "
                    "counters show no uncorrectable codewords and a correction "
                    "histogram back to a healthy link's tail. The job runs on seven "
                    "uplinks throughout."
                ),
                expert=(
                    "Connector cleaned, transceiver swapped hot (CPO: fibre "
                    "or external laser source instead). Link retrains, soaks "
                    "at zero uncorrectable and a healthy histogram tail "
                    "before routing is restored. Job "
                    "continues on seven uplinks."
                ),
            ),
            active_regions=_fabric() + ["optics", "mgmt"],
            fabric_tbps=26,
            peak_link_percent=92,
            hot_link=SURVIVOR_LINK,
            ecn_marked_percent=4,
            elapsed_seconds=28800,
            cycle_cost=3,
            sick_link=SICK_LINK,
            sick_link_status="training",
            sick_link_located=True,
            traffic_steered=True,
            collective_ms=_collective_ms(26),
        ),
        FabricState(
            step=8,
            phase="restored",
            label="Eight clean uplinks — back to 120 ms",
            description=L(
                novice=(
                    "The repaired cable is offered as a path again. "
                    "Traffic spreads across all eight "
                    "up-cables again, the busiest drops back to 68%, and a "
                    "round of result-swapping is back to 120 ms. Through "
                    "the whole episode the network never threw a packet "
                    "away for lack of room, and no cable ever failed by "
                    "itself. What it lost was hours of training time, "
                    "during which every status light was green. The lesson "
                    "is to watch the per-cable error counters, not the "
                    "lights. The PhysicsFabric simulator in this repo has "
                    "the same fault as a switch you can flip."
                ),
                standard=(
                    "Routing is restored on the link and it rejoins the "
                    "group adaptive routing sprays across. Traffic "
                    "spreads across eight uplinks, the busiest falls back "
                    "to 68%, and the all-reduce is back to 120 ms at "
                    "29 Tb/s. Across the whole episode the fabric never "
                    "discarded a packet for want of buffer and no link ever "
                    "went down by itself. What was lost was hours of "
                    "training time, during which link state was green. "
                    "Lossless under congestion and healthy under corruption "
                    "are different guarantees with different instruments, "
                    "and the second one is per-link error telemetry. "
                    "PhysicsFabric's gray-failure toggle is this same fault "
                    "with a dial on it."
                ),
                expert=(
                    "Routing restored, link back in the ECMP/AR group: "
                    "29 Tb/s, 68%, 120 ms. Zero "
                    "congestion drops and zero unplanned link-down events "
                    "end to end; the cost was hours at 17 Tb/s behind green "
                    "link state. See PhysicsFabric's gray-failure toggle."
                ),
            ),
            active_regions=_fabric() + ["optics", "telemetry", "cooling", "mgmt"],
            fabric_tbps=HEALTHY_STEADY_TBPS,
            peak_link_percent=68,
            elapsed_seconds=30600,
            sick_link=SICK_LINK,
            sick_link_status="up",
            sick_link_located=True,
            **_link(MARGIN_HEALTHY_DB, 68),
            collective_ms=_collective_ms(HEALTHY_STEADY_TBPS),
        ),
    ]


# --- The pause storm (TI-061) -------------------------------------------------

STORM_PHASES = [
    "steady", "hang", "fill", "leafpause", "spinepause", "stopped",
    "watchdog", "isolated", "restored",
]

# The one NIC that hangs is in rack 2, behind leaf 2. A drawn leaf-to-rack
# line stands for many ports; the NIC hangs on one of them.
HUNG_LEAF = "leaf-l2"
HUNG_RACK = "endpoint-e2"
HUNG_PORT = f"{HUNG_LEAF}:{HUNG_RACK}"

# What the fabric is carrying: (job, sending rack, receiving rack, tenths of
# Tb/s, goes to the hung NIC). All of it shares one lossless traffic class.
# Job A is the all-reduce that includes the hung NIC (racks 1 and 2). Job B
# runs on racks 3 and 4 and other servers in rack 2, and never sends that NIC
# a byte. The rates sum to the healthy 29 Tb/s. Illustrative.
FLOWS = (
    ("A", 1, 2, 8, True),
    ("A", 1, 2, 77, False),
    ("A", 2, 1, 57, False),
    ("B", 2, 3, 15, False),
    ("B", 2, 4, 15, False),
    ("B", 3, 4, 44, False),
    ("B", 3, 2, 15, False),
    ("B", 4, 3, 44, False),
    ("B", 4, 2, 15, False),
)

# Each drawn uplink is eight 800 Gb/s links.
UPLINK_TBPS = 6.4

# The watchdog, on the figures NVIDIA documents for Cumulus Linux.
WATCHDOG_POLL_MS = 100
WATCHDOG_INTERVALS = 3
WATCHDOG_DETECT_MS = WATCHDOG_POLL_MS * WATCHDOG_INTERVALS
WATCHDOG_RESTORE_MS = WATCHDOG_POLL_MS * 2

# A pause frame holds a queue for at most 65,535 quanta of 512 bit times, so
# keeping an 800 Gb/s port stopped takes at least this many frames a second.
PAUSE_FRAMES_PER_SEC = round(800e9 / (65535 * 512))

# Discards: the packets queued for the hung port (8 MB of 4 KiB frames), plus
# what senders push at it before they give up. Both sizes are illustrative.
QUEUED_PACKETS = 8_000_000 // FRAME_BYTES
LATE_PACKETS = QUEUED_PACKETS // 2


def _number(region_id: str) -> int:
    return int(region_id.rsplit("-", 1)[1][1:])


def _spread() -> list[PausedLink]:
    """The links pause reaches, hop by hop, from the map's adjacency (every
    leaf to every spine, leaf N to rack N) and from who sends toward the hung
    leaf. Nothing here is typed per step."""
    links = [PausedLink(link=HUNG_PORT, paused_by=HUNG_RACK, hop=0)]
    links += [
        PausedLink(link=f"{HUNG_LEAF}:{sp}", paused_by=HUNG_LEAF, hop=1)
        for sp in _spines()
    ]
    feeders = sorted(
        {src for _, src, dst, _, _ in FLOWS if dst == _number(HUNG_LEAF) and src != dst}
    )
    behind = [lf for lf in _leaves() if _number(lf) in feeders]
    links += [
        PausedLink(link=f"{lf}:{sp}", paused_by=sp, hop=2)
        for lf in behind for sp in _spines()
    ]
    links += [
        PausedLink(link=f"{lf}:{_endpoints()[_leaves().index(lf)]}", paused_by=lf, hop=3)
        for lf in behind
    ]
    return links


def _paused_to(hop: int) -> list[PausedLink]:
    return [p for p in _spread() if p.hop <= hop]


def _stopped_by_pause(src: int, dst: int, to_hung: bool, hop: int) -> bool:
    """Is this flow held once pause has spread ``hop`` links out? From hop 1
    the hung leaf takes nothing from the spines and, pausing its other ports,
    nothing from its own rack. From hop 2 a leaf the spines have paused can
    send nothing up, whatever it is addressed to."""
    hung = _number(HUNG_LEAF)
    if to_hung:
        return hop >= 0
    if hop >= 1 and hung in (src, dst):
        return True
    paused_leaves = {
        _number(p.link.split(":")[0]) for p in _paused_to(hop) if p.hop == 2
    }
    return src in paused_leaves


def _victims(hop: int) -> list[str]:
    racks = {
        rack
        for _, src, dst, _, to_hung in FLOWS
        if not to_hung and _stopped_by_pause(src, dst, to_hung, hop)
        for rack in (src, dst)
    }
    return [e for e in _endpoints() if _number(e) in racks]


def _rates(flows) -> dict:
    """Throughput and the busiest uplink for the flows still moving. Spraying
    splits each leaf's traffic evenly over its two uplinks."""
    by_leaf: dict[int, int] = {}
    for _, src, _, tenths, _ in flows:
        by_leaf[src] = by_leaf.get(src, 0) + tenths
    busiest = max(by_leaf.values(), default=0) / 10 / len(_spines())
    return {
        "fabric_tbps": (sum(f[3] for f in flows) + 5) // 10,
        "peak_link_percent": round(100 * busiest / UPLINK_TBPS),
    }


def _storm(hop: int) -> dict:
    """Counters while pause has spread ``hop`` links and nothing has cut it."""
    return {
        **_rates([f for f in FLOWS if not _stopped_by_pause(f[1], f[2], f[4], hop)]),
        "paused_links": _paused_to(hop),
        "victim_endpoints": _victims(hop),
        "pfc_pauses_per_sec": PAUSE_FRAMES_PER_SEC,
        "links_up": len(_spread()),
    }


def _after_watchdog() -> dict:
    """The hung port's packets are discarded, so nothing is paused. Job B runs
    again. Job A waits for a rank that is gone, so it offers no traffic."""
    return {
        **_rates([f for f in FLOWS if f[0] == "B"]),
        "pfc_pauses_per_sec": 0,
        "links_up": len(_spread()),
        "isolated_port": HUNG_PORT,
    }


def simulate_pause_storm(watchdog: bool = True) -> list[FabricState]:
    """One NIC sends pause without end. With ``watchdog`` off the trace ends
    with the fabric stopped, which is where it stays."""
    stopped = _storm(3)
    healthy = _rates(FLOWS)
    after = _after_watchdog()
    fabric = _spines() + _leaves() + _endpoints()
    steps = [
        FabricState(
            step=0,
            phase="steady",
            label="Steady state — two jobs, one lossless class",
            description=L(
                novice=(
                    "The network is carrying two training jobs. Job A runs on "
                    "racks 1 and 2 and does an all-reduce, the step where its "
                    "processors (GPUs) swap results. Job B runs on racks 3 and "
                    "4 and on other machines in rack 2. Both are sent as the "
                    "same kind of traffic, one the network promises never to "
                    "throw away. It keeps that promise with a pause: a box "
                    "that is filling up tells the box feeding it to stop for a "
                    f"moment. Together they move {healthy['fabric_tbps']} "
                    "terabits a second. Figures are illustrative."
                ),
                standard=(
                    f"The fabric carries {healthy['fabric_tbps']} Tb/s for two "
                    "jobs. Job A is the drawn all-reduce, on racks 1 and 2. "
                    "Job B runs on racks 3 and 4 and on other servers in rack "
                    "2. Both use one lossless traffic class, protected by "
                    "priority flow control (PFC): a switch whose buffer is "
                    "filling tells whoever feeds it to stop sending that "
                    "class. Normally a pause lasts microseconds and ends by "
                    "itself. Figures are illustrative."
                ),
                expert=(
                    f"{healthy['fabric_tbps']} Tb/s, two jobs sharing one "
                    "lossless class: A (racks 1, 2), B (racks 3, 4 and other "
                    "rack-2 hosts). PFC pauses transient. Illustrative."
                ),
            ),
            active_regions=fabric + ["telemetry", "cooling", "mgmt"],
            elapsed_seconds=240,
            links_up=len(_spread()),
            **healthy,
        ),
        FabricState(
            step=1,
            phase="hang",
            label="One NIC in rack 2 hangs and sends pause without end",
            description=L(
                novice=(
                    "One network card (a NIC) in rack 2 gets stuck. It stops "
                    "taking in data but goes on sending the pause message, "
                    "over and over. Its cable is fine and reports up. The "
                    "lower switch it plugs into, leaf 2, does as it is told "
                    "and stops sending to that one port."
                ),
                standard=(
                    "One NIC in rack 2 hangs: its receive side stops draining, "
                    "so it sends PFC pause and keeps sending it. Holding an "
                    "800 Gb/s port stopped takes a fresh pause about "
                    f"{PAUSE_FRAMES_PER_SEC:,} times a second, and it manages "
                    "that easily. Leaf 2 obeys and stops transmitting to that "
                    "port. The link is up, no error counter moves, and the "
                    "only sign is the pause counter on one port."
                ),
                expert=(
                    "Rack-2 NIC receive pipeline wedged; continuous XOFF "
                    f"(≥{PAUSE_FRAMES_PER_SEC:,} frames/s at max quanta). Leaf 2 "
                    "stops that egress. Link up, no errors."
                ),
            ),
            active_regions=[HUNG_RACK, HUNG_LEAF],
            elapsed_seconds=240,
            since_hang_ms=0,
            **_storm(0),
        ),
        FabricState(
            step=2,
            phase="fill",
            label="The queue for that port fills leaf 2's buffer",
            description=L(
                novice=(
                    "Racks 1 and 3 are still sending data that leaf 2 cannot "
                    "deliver, so it piles up in the switch's waiting space, "
                    "its buffer. Ordinary slowing down does not work here. "
                    "Senders slow when the receiver reports that the path is "
                    "crowded, and this receiver reports nothing at all. It "
                    "only says stop."
                ),
                standard=(
                    "Packets for the hung port cannot leave, so its queue "
                    "grows and takes leaf 2's share of buffer for this class. "
                    "End-to-end congestion control does not rescue it: it "
                    "works by the receiver echoing ECN marks back to the "
                    "sender, and this receiver echoes nothing. A receiver that "
                    "signals only pause is outside that loop."
                ),
                expert=(
                    "Egress queue to the hung port grows into shared buffer. "
                    "No CNPs come back from a wedged receiver, so the ECN "
                    "loop cannot throttle senders."
                ),
            ),
            active_regions=[HUNG_RACK, HUNG_LEAF, "endpoint-e1", "endpoint-e3"],
            elapsed_seconds=240,
            since_hang_ms=0.1,
            **_storm(0),
        ),
        FabricState(
            step=3,
            phase="leafpause",
            label="Leaf 2 pauses both spines",
            description=L(
                novice=(
                    "Leaf 2 is nearly full, so it protects itself the only "
                    "way it may without throwing data away: it tells the two "
                    "upper switches (spines) and its own other machines to "
                    "stop. A pause cannot say 'only the data for the stuck "
                    "card'. It stops everything of this kind, so healthy "
                    "machines in rack 2 lose their data too."
                ),
                standard=(
                    "Leaf 2's buffer for the class passes its threshold and it "
                    "pauses upstream: both spines, and its own other server "
                    "ports. PFC names a traffic class on a port, not a "
                    "destination, so traffic for healthy servers in rack 2 "
                    "stops with the traffic for the hung one. This is "
                    "head-of-line blocking, and every rack now has something "
                    "stuck behind it."
                ),
                expert=(
                    "Leaf 2 crosses XOFF and pauses spines and its other "
                    "server ports. Per-port, per-priority: all rack-2 traffic "
                    "blocks, not just the hung destination."
                ),
            ),
            active_regions=[HUNG_RACK, HUNG_LEAF] + _spines(),
            elapsed_seconds=240,
            since_hang_ms=0.3,
            **_storm(1),
        ),
        FabricState(
            step=4,
            phase="spinepause",
            label="Both spines pause the other leaves",
            description=L(
                novice=(
                    "Now the upper switches fill, holding data they may not "
                    "pass to leaf 2. They tell lower switches 1, 3 and 4 to "
                    "stop. Those are told to stop everything of this kind, "
                    "including data going from rack 3 to rack 4, which never "
                    "goes near the stuck card. The network now carries "
                    "nothing."
                ),
                standard=(
                    "The spines cannot drain what is bound for leaf 2, fill, "
                    "and pause every leaf that was feeding it: leaves 1, 3 and "
                    "4. Those pauses hold the whole class on each uplink, so "
                    "rack 3 can no longer reach rack 4, two racks that never "
                    "sent the hung NIC a byte. Throughput is zero."
                ),
                expert=(
                    "Spines XOFF leaves 1, 3, 4 (every ingress with leaf-2 "
                    "bytes queued). All inter-rack paths held, 3↔4 included. "
                    "0 Tb/s."
                ),
            ),
            active_regions=_spines() + _leaves(),
            elapsed_seconds=240,
            since_hang_ms=0.6,
            **_storm(2),
        ),
        FabricState(
            step=5,
            phase="stopped",
            label=(
                "The whole fabric is stopped — links up, nothing dropped"
                if watchdog else
                "Stopped, and it stays stopped — no watchdog is running"
            ),
            description=L(
                novice=(
                    "The last lower switches pause their own racks. All twelve "
                    "cables on the drawing are on hold. Every one still "
                    "reports up and not one packet has been thrown away, so "
                    "the network has kept its promise while doing no work at "
                    "all. "
                    + (
                        "Each switch is now timing how long its queue has "
                        "been held."
                        if watchdog else
                        "Nothing here will end it. It lasts until a person "
                        "finds the stuck card and resets it or unplugs it."
                    )
                ),
                standard=(
                    "Leaves 1, 3 and 4 pause their racks, and all twelve drawn "
                    "links are held. All twelve report up, the dropped-packet "
                    "counter reads zero, and the fabric delivers nothing. Job "
                    "B never addressed the hung NIC and is stopped with job A. "
                    + (
                        "The switches are now counting how long each queue has "
                        "been paused: the watchdog polls every "
                        f"{WATCHDOG_POLL_MS} ms and acts after "
                        f"{WATCHDOG_INTERVALS} intervals."
                        if watchdog else
                        "With the watchdog off nothing in the protocol ends "
                        "this. It lasts until someone finds the NIC and resets "
                        "or unplugs it."
                    )
                ),
                expert=(
                    "12/12 drawn links held, 12/12 up, 0 drops, 0 Tb/s. "
                    + (
                        f"Watchdog detection window {WATCHDOG_DETECT_MS} ms."
                        if watchdog else
                        "No watchdog: the state is stable until the NIC is reset."
                    )
                ),
            ),
            active_regions=fabric,
            elapsed_seconds=240,
            since_hang_ms=1,
            cycle_cost=5,
            **stopped,
        ),
    ]
    if not watchdog:
        return steps
    dropped = QUEUED_PACKETS
    total = QUEUED_PACKETS + LATE_PACKETS
    steps += [
        FabricState(
            step=6,
            phase="watchdog",
            label="The watchdog fires — the switch discards on purpose",
            description=L(
                novice=(
                    f"After {WATCHDOG_DETECT_MS} thousandths of a second on "
                    "hold, leaf 2's safety timer, the PFC watchdog, gives up "
                    "on the stuck port. It throws away the data waiting for "
                    "that card and stops obeying its pause messages. The "
                    "dropped packets row rises for the first time. That frees "
                    "the waiting space, the pauses unwind, and job B moves "
                    "again."
                ),
                standard=(
                    f"The queue has been paused for {WATCHDOG_DETECT_MS} ms, "
                    "so leaf 2's PFC watchdog declares a storm on that port. "
                    f"It discards the {dropped:,} packets queued for it and "
                    "ignores its pause frames. The buffer drains, leaf 2 "
                    "releases the spines, the spines release the leaves, and "
                    "no link is paused. The dropped-packet counter is no "
                    "longer zero. That is the limit of the lossless promise: "
                    "it covers congestion, not a receiver that never drains. "
                    "The feature has to be enabled; in the documentation read "
                    "for this twin it is not something to assume is on."
                ),
                expert=(
                    f"PFC watchdog, {WATCHDOG_POLL_MS} ms × {WATCHDOG_INTERVALS}: "
                    f"{dropped:,} queued packets dropped, RX pause ignored on "
                    "that queue, pause tree unwinds. Opt-in in the docs read."
                ),
            ),
            active_regions=[HUNG_RACK, HUNG_LEAF, "telemetry", "mgmt"],
            elapsed_seconds=240,
            since_hang_ms=WATCHDOG_DETECT_MS,
            cycle_cost=2,
            dropped_packets=dropped,
            watchdog_dropped=dropped,
            **after,
        ),
        FabricState(
            step=7,
            phase="isolated",
            label="One port stays cut off; job A is still waiting",
            description=L(
                novice=(
                    "Only the stuck card's port is cut off. Everyone else's "
                    "data flows, including job B's. Job A is another matter: "
                    "an all-reduce needs every member, and one is missing, so "
                    "job A waits until the card is fixed or the job is started "
                    "again without it."
                ),
                standard=(
                    "The port stays in mitigation while it keeps sending "
                    "pause, and only that port: rack 2's other servers are "
                    f"reachable again. Job B is back at {after['fabric_tbps']} "
                    "Tb/s. Job A does not come back by itself. Its all-reduce "
                    "includes the hung NIC, so its other ranks wait for data "
                    "that will not arrive until the NIC is reset or the job "
                    "restarts from a checkpoint. The watchdog saves the "
                    "fabric, not the job that owns the fault."
                ),
                expert=(
                    "Mitigation persists on the one port. Job B at "
                    f"{after['fabric_tbps']} Tb/s; job A stalled on the lost "
                    "rank until reset or checkpoint restart."
                ),
            ),
            active_regions=fabric + ["telemetry", "mgmt"],
            elapsed_seconds=241,
            since_hang_ms=1000,
            dropped_packets=total,
            watchdog_dropped=total,
            **after,
        ),
        FabricState(
            step=8,
            phase="restored",
            label="NIC reset, lossless mode restored, job A restarted",
            description=L(
                novice=(
                    "Someone resets the stuck card. Once the pause messages "
                    "have stayed away for a short while, the switch puts the "
                    "port back to normal, and job A starts again from its last "
                    "saved point. The count of thrown-away packets stays on "
                    "the panel. It is the price that was paid so that one card "
                    "could not stop everyone."
                ),
                standard=(
                    "The NIC is reset. After "
                    f"{WATCHDOG_RESTORE_MS} ms without a pause the watchdog "
                    "restores PFC on the port, and job A restarts from its "
                    f"checkpoint: {healthy['fabric_tbps']} Tb/s again. "
                    f"{total:,} packets were discarded, all of them for one "
                    "port. A lossless fabric with a watchdog is lossless up to "
                    "a stated bound, and past it chooses to drop."
                ),
                expert=(
                    f"NIC reset; PFC restored after {WATCHDOG_RESTORE_MS} ms "
                    "quiet; job A restarts from checkpoint. "
                    f"{total:,} discards, one port."
                ),
            ),
            active_regions=fabric + ["telemetry", "cooling", "mgmt"],
            elapsed_seconds=840,
            since_hang_ms=600_000,
            dropped_packets=total,
            watchdog_dropped=total,
            links_up=len(_spread()),
            **healthy,
        ),
    ]
    return steps


PAUSE_STORM_SOURCES = [
    SourceLink(
        label=(
            "Guo et al., RDMA over Commodity Ethernet at Scale, SIGCOMM 2016, "
            "section 4.3 (a NIC pause storm that stops a network, and the "
            "switch watchdog against it)"
        ),
        url=(
            "https://www.microsoft.com/en-us/research/wp-content/uploads/2016/11/rdma_sigcomm2016.pdf"
        ),
    ),
    SourceLink(
        label=(
            "NVIDIA Cumulus Linux — Quality of Service, PFC watchdog (enabled "
            "per interface; 100 ms polls, 3 intervals)"
        ),
        url=(
            "https://docs.nvidia.com/networking-ethernet-software/"
            "cumulus-linux/Layer-1-and-Switch-Ports/Quality-of-Service/"
        ),
    ),
    SourceLink(
        label="SONiC — PFC Watchdog design (drop and ignore pause; off by default)",
        url="https://github.com/sonic-net/SONiC/wiki/PFC-Watchdog-Design",
    ),
]


SCENARIOS: list[Scenario] = [
    Scenario(
        id=HEALTHY,
        name="Healthy bring-up",
        summary=L(
            novice=(
                "The network powers on, its cables tune themselves, and it "
                "carries a training job through a traffic jam without "
                "throwing anything away."
            ),
            standard=(
                "The fabric comes up, trains its links, and carries a "
                "collective through an incast without dropping a packet."
            ),
            expert="Bring-up, then a collective through incast. Zero drops.",
        ),
        hero_field="droppedPackets",
        hero_label="dropped packets",
        intro=L(
            novice=(
                "Data crosses a network in small pieces called packets. When "
                "a switch, the box that passes packets between computers, runs "
                "out of waiting space (its buffer), an ordinary network throws "
                "packets away, and the sender notices and sends them again. "
                "For most uses that is fine. It is very bad for training an AI "
                "model, where many processors (GPUs) work as one team: after "
                "every step they all swap results, called an all-reduce, and "
                "nobody can start the next step until everyone has finished. "
                "One re-sent packet makes the whole team wait. This network, "
                "four lower switches called leaves each cabled to two upper "
                "switches called spines, is built never to throw a packet "
                "away. It warns senders early, pauses traffic for an instant, "
                "and moves traffic onto a second route. Play the trace and "
                "watch the dropped packets row stay at zero while the busiest "
                "link reaches 98%. Figures are illustrative."
            ),
            standard=(
                "Ordinary Ethernet drops packets when a buffer fills: the "
                "sender notices, backs off, retransmits, and the network keeps "
                "working. That bargain is catastrophic for distributed "
                "training, where every GPU must finish the same all-reduce "
                "before any of them can start the next step, so one "
                "retransmission stalls the entire fleet. This fabric is built "
                "never to drop: it signals congestion early, pauses "
                "selectively, and moves flows onto the alternate paths "
                "leaf/spine provides. Play the trace and watch the "
                "dropped-packet counter stay at zero while the busiest link "
                "hits 98%, and watch what that costs in the marks and pauses "
                "rows. Figures are illustrative."
            ),
            expert=(
                "Lossy Ethernet plus a synchronous collective means one "
                "retransmit stalls every rank. This fabric trades drops for "
                "ECN marks, PFC pauses and adaptive routing. Watch drops hold "
                "at zero with the busiest link at 98%, and the mark and pause "
                "rows that pay for it. Illustrative."
            ),
        ),
        telemetry_note=L(
            novice=(
                "The dropped packets row is the whole promise, so watch it on "
                "the congestion step: the busiest link reaches 98% and the "
                "row still reads zero. An ordinary network would be throwing "
                "packets away there, and every re-send would hold up every "
                "GPU in the job. The two rows under it are the price. Marked "
                "packets tell senders to slow down, and a pause stops one "
                "kind of traffic for an instant, innocent traffic behind it "
                "included. Each line on the map stands for a bundle of eight "
                "800 gigabit cables, and throughput adds up the traffic "
                "climbing from the leaves to the spines. Values are "
                "illustrative."
            ),
            standard=(
                "The dropped-packet row is the product claim, so watch it "
                "during the congestion step: the busiest link hits 98% and the "
                "counter still reads zero. The two rows under it are what "
                "that costs. ECN marks slow the senders, and each PFC pause "
                "stops a whole traffic class on the link behind it, "
                "uncongested flows included. Each drawn leaf-to-spine line "
                "stands for a bundle of eight 800 Gb/s links (6.4 Tb/s), and "
                "fabric throughput is leaf-to-spine traffic summed over the "
                "eight bundles. Values are illustrative, meant to show shape "
                "and order of magnitude."
            ),
            expert=(
                "Drops stay 0 at 98%. Cost rows: ECN-marked share and PFC "
                "pause frames/s on the hot port. Each drawn uplink is 8x 800G; "
                "throughput is summed leaf-to-spine (51.2 Tb/s capacity). "
                "Illustrative."
            ),
        ),
        playback_hint=L(
            novice=(
                "The sequence is worked out in advance by the backend, and Run "
                "only plays it back. Step moves one event at a time. The "
                "slowest real-world stage, tuning every cable at 800 gigabits "
                "per second, stays on screen longer."
            ),
            standard=(
                "The fabric sequence is a fixed trace computed by the backend; "
                "Run only plays it back. Step walks one event at a time. The "
                "longest real-world stage (training every link at 800 Gb/s) "
                "dwells on screen longer."
            ),
            expert="Fixed backend trace; Run replays it. Link training holds the longest dwell.",
        ),
        phases=[
            "off", "power", "linktrain", "topology", "ready",
            "collective", "congestion", "reroute", "steady",
        ],
    ),
    Scenario(
        id=GRAY_LINK,
        name="Gray link failure",
        summary=L(
            novice=(
                "One cable goes bad without going down. Every status light "
                "stays green, and per-cable error counters are the only place "
                "the fault shows. The training job takes nearly twice as long "
                "and stays that way until a person moves traffic off the cable."
            ),
            standard=(
                "One leaf-spine link degrades but stays up. Link state stays "
                "green and per-link error counters are the only place the "
                "fault shows. The all-reduce stretches from 120 ms to 205 ms "
                "and stays there until an operator steers traffic off the link."
            ),
            expert=(
                "One uplink errs past FEC while oper-up. Link state green; "
                "per-port counters are the only signal. All-reduce "
                "120 → 205 ms until routing is withdrawn from the link."
            ),
        ),
        hero_field="collectiveMs",
        hero_label="all-reduce time",
        intro=L(
            novice=(
                "A training job is many processors (GPUs) working as one team. "
                "After every step they all swap results, called an all-reduce, "
                "and nobody starts the next step until everyone has finished. "
                "Their data crosses the network in small pieces called "
                "packets. Here the optical part at one end of one cable, the "
                "part that turns electrical signals into light, starts to "
                "fail. Some bits arrive damaged. Every link carries spare "
                "check bits that repair a few damaged bits, called forward "
                "error correction, but these come too fast to repair. A "
                "damaged packet is thrown away where it arrives, and the "
                "sending network card (a NIC) sends it again. No switch ran "
                "out of room, so the dropped packets row still reads zero, "
                "and the cable never reports down, so every status light is "
                "green while each all-reduce takes nearly twice as long. Play "
                "the trace and watch the all-reduce time. It recovers when a "
                "person moves traffic off the cable, not when the cable is "
                "found. Until the counters name it, the map draws the bad "
                "cable like the other seven, which is all anyone can see. "
                "Figures are illustrative."
            ),
            standard=(
                "One leaf-to-spine optic degrades. Its errors outrun forward "
                "error correction, corrupt frames are discarded at the "
                "receiving port, and the NICs send them again. No buffer "
                "overflowed, so the dropped-packet counter still reads zero, "
                "and the link never goes down, so every status page is green "
                "while the all-reduce takes nearly twice as long. Play the "
                "trace and watch the all-reduce time: it recovers when an "
                "operator moves traffic off the link, not when the link is "
                "found, and adaptive routing does not move it unprompted. "
                "Until telemetry names it, the map draws the sick link like "
                "the other seven, which is all the operator can see either. "
                "Figures are illustrative."
            ),
            expert=(
                "One uplink optic errs past FEC while oper-up: FCS discards, "
                "NIC retransmits, zero congestion drops, green link state, "
                "all-reduce near 2x. Recovery comes when routing is "
                "withdrawn, not at detection; AR selects on load and will not avoid it. The "
                "link is drawn healthy until located. Illustrative."
            ),
        ),
        telemetry_note=L(
            novice=(
                "Dropped packets counts packets thrown away because a switch "
                "ran out of room, and it stays at zero here too. Damaged "
                "packets are a different loss. The receiving port checks each "
                "one, throws away any that arrive damaged, and the sending "
                "network card (NIC) sends them again. That shows up in the "
                "NIC retransmits row and in the all-reduce time. Symbol "
                "errors are the damaged bits themselves, counted per cable. "
                "Watch where the time recovers: when a person moves traffic "
                "off the cable, not when the counters find it. Values are "
                "illustrative."
            ),
            standard=(
                "Dropped packets counts frames discarded for want of buffer, "
                "and it stays at zero here too. Corrupt frames are a "
                "different loss: the receiving port discards them at the "
                "frame check and the NIC sends them again, which shows up as "
                "retransmits and as all-reduce time. Watch where the time "
                "recovers: when an operator moves traffic off the link, not "
                "when telemetry finds it. Values are illustrative."
            ),
            expert=(
                "Drops = congestion loss, still 0. Corruption loss shows as "
                "NIC retransmits and all-reduce time. Recovery when routing "
                "is withdrawn, not at detection. Illustrative."
            ),
        ),
        playback_hint=L(
            novice=(
                "The sequence is worked out in advance by the backend, and Run "
                "only plays it back. Step moves one event at a time. The "
                "longest stage here, the hunt while every light is green, "
                "stays on screen longer."
            ),
            standard=(
                "The failure sequence is a fixed trace computed by the "
                "backend; Run only plays it back. Step walks one event at a "
                "time. The longest stage (the hunt while every dashboard is "
                "green) dwells on screen longer."
            ),
            expert="Fixed backend trace; Run replays it. The blind hunt holds the longest dwell.",
        ),
        phases=GRAY_LINK_PHASES,
        sources=GRAY_LINK_SOURCES,
    ),
    Scenario(
        id=PAUSE_STORM,
        name="Pause storm",
        summary=L(
            novice=(
                "One stuck network card tells the network to wait, and never "
                "stops. The waiting spreads until nothing moves. A safety "
                "timer ends it by throwing that card's data away."
            ),
            standard=(
                "One hung NIC sends PFC pause without end. Pause spreads hop "
                "by hop until the fabric is stopped with every link up and "
                "nothing dropped. The PFC watchdog ends it by discarding."
            ),
            expert=(
                "NIC pause storm: PFC tree stops the fabric, 0 drops, all "
                "links up; watchdog drops and isolates one port."
            ),
        ),
        hero_field="fabricTbps",
        hero_label="fabric throughput",
        intro=L(
            novice=(
                "This network promises never to throw data away, and keeps "
                "the promise by telling senders to wait. Here one network "
                "card (a NIC) gets stuck and says wait for ever. Play the "
                "trace and watch the amber lines spread from that one cable to "
                "all twelve. Every cable still reports up and the dropped "
                "packets row still reads zero, but nothing is moving. It ends "
                "only when a safety timer in the switch, the watchdog, throws "
                "the stuck card's data away. Figures are illustrative."
            ),
            standard=(
                "Priority flow control keeps the fabric lossless by pausing "
                "whoever is upstream, which assumes the receiver will drain. "
                "Play the trace and watch one hung NIC break that assumption: "
                "pause spreads endpoint to leaf, leaf to spine, spine to leaf, "
                "until nothing moves with every link up and zero drops. The "
                "PFC watchdog then discards the hung port's packets on "
                "purpose. Turn it off to see where the trace ends without it. "
                "Figures are illustrative."
            ),
            expert=(
                "Wedged NIC, continuous XOFF, pause tree across the fabric: "
                "0 Tb/s, 0 drops, links up. Watchdog trades drops on one port "
                "for everyone else. Toggle it off for the terminal state. "
                "Illustrative."
            ),
        ),
        telemetry_note=L(
            novice=(
                "Watch two rows together. Dropped packets stays at zero while "
                "throughput falls to nothing, so a zero there does not mean "
                "the network is working. After the watchdog the drops rise "
                "and the throughput comes back for job B. The amber lines "
                "are the cables on hold, the newest ones drawn heaviest."
            ),
            standard=(
                "Read dropped packets beside throughput: zero drops and zero "
                "traffic at once is the storm's signature, and no link status "
                "shows it. Paused links are drawn in amber, the newest hop "
                "heaviest. The discards are the watchdog's, on one port. "
                "Pause rates, spread times and traffic are illustrative."
            ),
            expert=(
                "Signature: 0 drops with 0 Tb/s and 12/12 up. Discards are "
                "watchdog-only. Illustrative."
            ),
        ),
        playback_hint=L(
            novice=(
                "The sequence is worked out in advance by the backend, and Run "
                "only plays it back. Step moves one event at a time. The "
                "stopped network stays on screen longest."
            ),
            standard=(
                "A fixed trace computed by the backend. The spread takes about "
                "a millisecond and the watchdog "
                f"{WATCHDOG_DETECT_MS} ms; playback stretches both so each "
                "hop can be seen. The stopped state dwells longest."
            ),
            expert="Fixed backend trace, time stretched. Stopped state holds longest.",
        ),
        phases=STORM_PHASES,
        sources=PAUSE_STORM_SOURCES,
    ),
]

TRACES = {
    HEALTHY: simulate,
    GRAY_LINK: simulate_gray_link,
    PAUSE_STORM: simulate_pause_storm,
}
