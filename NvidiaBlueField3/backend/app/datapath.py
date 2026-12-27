"""What the hardware pipeline is worth in host cores (DCI-400).

The trace prices overlay encapsulation, the stateful firewall and encryption
at 0 cores in every mode, because the card's pipeline does them. This module
prices the same three tasks as host software, as a what-if beside the mode
table. Pure, like ``engine.py``: arithmetic only. The trace, the mode table
and the two hero counters do not read it.

    wire_bits         = 8 x (frame_bytes + 20)
    pps               = link_rate x load / mean wire_bits
    switching_cores   = pps / pps_per_core
    encryption_cores  = pps x 8 x mean frame_bytes x share / crypto_rate
    needed            = control_cores + switching_cores + encryption_cores
    shortfall         = max(0, needed - host_cores)

A software data path spends core time on each packet, so its cost follows
packets per second. The 20 bytes are Ethernet's preamble (8) and inter-frame
gap (12); they occupy the wire and are never encrypted, so encryption is
counted on the frame bytes alone.

What is sourced and what is not:

* 400 Gb/s is NVIDIA's port figure, already in ``anatomy.py``.
* The control-plane cores (5) and the host's 64 cores are the engine's own
  illustrative figures, read from it, never retyped.
* Switching, measured: Open vSwitch 3.0.0's userspace (DPDK) datapath on one
  core of a 2.3 GHz Xeon Gold 5118 forwarded 1.8 M packets/s with connection
  tracking and long-lived connections, and 4.2 M packets/s with connection
  tracking off (https://people.redhat.com/~rjarry/posts/conntrack-benchmarking/,
  Robin Jarry, Red Hat, 28 September 2022). Neither run had overlay
  encapsulation. No measured per-core rate with encapsulation and connection
  tracking together was found, so the default, 3 M packets/s, is the twin's
  estimate and is labelled so wherever it is shown.
* Encryption, measured: one core (1C1T) of a Xeon Platinum 8468H running
  AES-GCM-128 in DPDK's crypto-perf test: 73.26 Gb/s of 1,500-byte buffers,
  39.02 Gb/s at a 7:4:1 mix of 64, 590 and 1,514 bytes, 13.65 Gb/s at 64 bytes
  (https://fast.dpdk.org/doc/perf/DPDK_25_11_Intel_crypto_performance_report.pdf,
  Test Case 3). The test encrypts buffers in memory and moves no packets, so
  the encryption cores here are a floor. The catalogue item's flat 5 GB/s per
  core is kept as ``AES_GBYTES_PER_CORE_ESTIMATE`` for comparison only.
* NVIDIA's own figure, "up to 300 CPU cores"
  (https://nvidianews.nvidia.com/news/nvidia-extends-data-center-infrastructure-processing-roadmap-with-bluefield-3),
  states no traffic and no list of services. It is served beside the twin's
  count and never enters it.

A ConnectX adapter offloads virtual switching itself (ASAP2:
https://network.nvidia.com/files/doc-2020/sb-asap2.pdf), and NVIDIA says a
BlueField-3 in NIC mode functions as one. So "no offload" is a third case
the twin adds. It is not what NIC mode means.
"""

from __future__ import annotations

from typing import NamedTuple

from . import engine
from .leveling import L
from .models import (
    DataPathCase,
    DataPathMix,
    DataPathPoint,
    DataPathResponse,
    SwitchRate,
)

#: The fastest port rate NVIDIA's datasheet lists for BlueField-3.
LINK_GBPS = 400.0

#: Preamble (8 bytes) plus inter-frame gap (12 bytes): on the wire with every
#: frame, never encrypted.
WIRE_OVERHEAD_BYTES = 20

#: Packet-size mixes as (frame bytes, weight). "imix" is the simple 7:4:1 mix.
MIXES: dict[str, tuple[tuple[int, int], ...]] = {
    "large": ((1518, 1),),
    "imix": ((64, 7), (594, 4), (1518, 1)),
    "small": ((64, 1),),
}
MIX_LABELS: dict[str, str] = {
    "large": "1,518-byte frames",
    "imix": "7:4:1 mix of 64, 594 and 1,518 bytes",
    "small": "64-byte frames (the smallest)",
}
DEFAULT_MIX = "imix"

#: Estimate, flagged: one host core switching with overlay encapsulation and
#: connection tracking. Sits between the two measured rates below.
SW_PPS_PER_CORE = 3.0e6
#: Measured (Jarry, Red Hat, 2022): OVS 3.0.0, one Xeon Gold 5118 core,
#: connection tracking on, long-lived connections, no encapsulation.
SW_PPS_PER_CORE_CONNTRACK = 1.8e6
#: Measured, same test with connection tracking off.
SW_PPS_PER_CORE_NO_CONNTRACK = 4.2e6

#: (id, packets/s per core, kind, label, basis)
SWITCH_RATES: tuple[tuple[str, float, str, str, str], ...] = (
    (
        "measured-conntrack",
        SW_PPS_PER_CORE_CONNTRACK,
        "measured",
        "1.8 M packets/s per core (measured, firewall on, no overlay)",
        "Open vSwitch 3.0.0 with DPDK, one 2.3 GHz Xeon Gold 5118 core, "
        "connection tracking on, long-lived connections, no overlay "
        "encapsulation (Robin Jarry, Red Hat, 28 September 2022).",
    ),
    (
        "estimate",
        SW_PPS_PER_CORE,
        "estimate",
        "3 M packets/s per core (the twin's estimate)",
        "The twin's estimate for overlay encapsulation and connection "
        "tracking together on a current core. It sits between the two "
        "measured rates; no measurement of both together was found.",
    ),
    (
        "measured-no-conntrack",
        SW_PPS_PER_CORE_NO_CONNTRACK,
        "measured",
        "4.2 M packets/s per core (measured, firewall off, no overlay)",
        "The same Red Hat test with connection tracking off: forwarding "
        "alone, so it leaves out two of the three tasks.",
    ),
)
DEFAULT_SWITCH_RATE = "estimate"

#: Measured (Intel, DPDK 25.11 crypto report, Test Case 3, 1C1T, Xeon Platinum
#: 8468H): Gb/s of AES-GCM-128 one core encrypts, by buffer size. The report's
#: 1,500-byte, IMIX (64/590/1,514 at 28:16:4) and 64-byte rows.
AES_GCM_GBPS_PER_CORE: dict[str, float] = {
    "large": 73.26,
    "imix": 39.02,
    "small": 13.65,
}
#: Estimate, flagged, from the catalogue item: 5 GB/s per core at any packet
#: size. Not used in the served table; tests show what it would give.
AES_GBYTES_PER_CORE_ESTIMATE = 5.0

#: Encryption on the wire is not always on. The table assumes all of it is.
ENCRYPTED_SHARE = 1.0

#: Where the load slider stops, in percent of line rate.
LOADS: tuple[int, ...] = (10, 20, 30, 40, 50, 60, 70, 80, 90, 100)
DEFAULT_LOAD = 50

#: NVIDIA's launch announcement, 12 April 2021. Shown, never used.
VENDOR_CLAIM_CORES = 300


class Cores(NamedTuple):
    packets_per_s: float
    switching: float
    encryption: float
    data_path: float
    needed: float
    tenant: float
    shortfall: float
    carried_share: float


def wire_bits(frame_bytes: float) -> float:
    """Bits one frame occupies on the wire, preamble and gap included."""
    if frame_bytes <= 0:
        raise ValueError("a frame has at least one byte")
    return 8 * (frame_bytes + WIRE_OVERHEAD_BYTES)


def mean_frame_bytes(mix: tuple[tuple[int, int], ...]) -> float:
    """The weighted mean frame size of a (size, weight) mix."""
    total = sum(weight for _, weight in mix)
    if not mix or total <= 0 or any(w < 0 or size <= 0 for size, w in mix):
        raise ValueError("a mix needs positive sizes and a positive total weight")
    return sum(size * weight for size, weight in mix) / total


def pps(link_gbps: float, mix: tuple[tuple[int, int], ...], utilisation: float = 1.0) -> float:
    """Packets per second on a link at ``utilisation`` of its rate."""
    if link_gbps < 0 or not 0 <= utilisation <= 1:
        raise ValueError("link rate is not negative and utilisation is 0 to 1")
    return link_gbps * 1e9 * utilisation / wire_bits(mean_frame_bytes(mix))


def control_cores() -> int:
    """Host cores the control software takes with no second computer: the
    engine's NIC-mode row, read from its task ledger."""
    return engine.host_cores_spent_on_infrastructure(engine.tasks_under("nic"))


def pipeline_cores() -> int:
    """Cores the pipeline's tasks occupy when the card does them, at any load:
    the engine's own figure for its hardware tasks."""
    return sum(
        task.cores
        for task in engine.tasks_under("zero-trust")
        if task.region_id == "hw-pipeline"
    )


def software_cores(
    link_gbps: float,
    mix: tuple[tuple[int, int], ...],
    utilisation: float,
    pps_per_core: float,
    crypto_gbps_per_core: float,
    encrypted_share: float = ENCRYPTED_SHARE,
    host_cores: int = engine.HOST_CORES,
    control: int | None = None,
) -> Cores:
    """Host cores the three data-path tasks would take as software."""
    if pps_per_core <= 0 or crypto_gbps_per_core <= 0:
        raise ValueError("per-core rates are positive")
    if not 0 <= encrypted_share <= 1:
        raise ValueError("the encrypted share is 0 to 1")
    held = control_cores() if control is None else control
    rate = pps(link_gbps, mix, utilisation)
    switching = rate / pps_per_core
    frame_bits = rate * 8 * mean_frame_bytes(mix)
    encryption = frame_bits * encrypted_share / (crypto_gbps_per_core * 1e9)
    data_path = switching + encryption
    needed = held + data_path
    shortfall = max(0.0, needed - host_cores)
    left = host_cores - held
    carried = 1.0 if shortfall == 0 else left / data_path
    return Cores(
        packets_per_s=rate,
        switching=switching,
        encryption=encryption,
        data_path=data_path,
        needed=needed,
        tenant=max(0.0, host_cores - needed),
        shortfall=shortfall,
        carried_share=carried,
    )


def switch_rate(rate_id: str) -> float:
    for rid, rate, _, _, _ in SWITCH_RATES:
        if rid == rate_id:
            return rate
    raise KeyError(rate_id)


def cores_at(mix_id: str, load_pct: int, rate_id: str = DEFAULT_SWITCH_RATE) -> Cores:
    """One cell of the served table."""
    return software_cores(
        LINK_GBPS,
        MIXES[mix_id],
        load_pct / 100,
        switch_rate(rate_id),
        AES_GCM_GBPS_PER_CORE[mix_id],
    )


def point(mix_id: str, load_pct: int, rate_id: str) -> DataPathPoint:
    c = cores_at(mix_id, load_pct, rate_id)
    return DataPathPoint(
        load_pct=load_pct,
        offered_gbps=LINK_GBPS * load_pct / 100,
        packets_per_s=c.packets_per_s,
        switching_cores=c.switching,
        encryption_cores=c.encryption,
        data_path_cores=c.data_path,
        host_cores_needed=c.needed,
        tenant_cores=c.tenant,
        shortfall_cores=c.shortfall,
        carried_share=c.carried_share,
        dropped_packets_per_s=c.packets_per_s * (1 - c.carried_share),
    )


def response() -> DataPathResponse:
    """Everything the panel draws: the controls only pick from this."""
    host = engine.HOST_CORES
    held = control_cores()
    modes = dict((row.id, row.host_cores_spent_on_infrastructure) for row in engine.mode_rows())
    mpps = dict((mid, pps(LINK_GBPS, mix) / 1e6) for mid, mix in MIXES.items())
    mean = mean_frame_bytes(MIXES["imix"])
    d = cores_at(DEFAULT_MIX, DEFAULT_LOAD)
    big = cores_at("large", 100)
    mixed = cores_at("imix", 100)
    tiny = cores_at("small", 100)
    est = SW_PPS_PER_CORE / 1e6
    lo = SW_PPS_PER_CORE_CONNTRACK / 1e6
    hi = SW_PPS_PER_CORE_NO_CONNTRACK / 1e6
    aes = AES_GCM_GBPS_PER_CORE
    return DataPathResponse(
        title="What the pipeline is worth in host cores",
        explain=L(
            standard=(
                f"The mode table counts {modes['zero-trust']} host cores in "
                f"DPU mode and {held} in NIC mode. Both come from the control "
                f"software alone: overlay encapsulation, the firewall and "
                f"encryption are priced at {pipeline_cores()} cores in every "
                f"mode because the card's pipeline does them. This panel "
                f"prices those three as host software. A software switch "
                f"spends core time on every packet, so its cost follows "
                f"packets per second. A {LINK_GBPS:.0f} Gb/s link carries "
                f"{mpps['large']:.1f} million 1,518-byte frames a second, "
                f"{mpps['imix']:.1f} million at a 7:4:1 mix of 64, 594 and "
                f"1,518 bytes, and {mpps['small']:.1f} million at 64 bytes. "
                f"At the mix and half of line rate, with one core switching "
                f"an estimated {est:.0f} million packets a second, the data "
                f"path takes {d.data_path:.1f} cores. With the {held} "
                f"control-plane cores that is {d.needed:.1f} of the host's "
                f"{host}. In DPU mode the same row reads "
                f"{modes['zero-trust']}."
            ),
            novice=(
                f"A server's processor is made of cores, and this server has "
                f"{host}. A customer rents them to run their own programs. "
                f"Every network packet also needs work done on it: wrapping "
                f"it for the cloud's private network, checking it against "
                f"the firewall rules, and scrambling it so nobody on the "
                f"wire can read it. On this card, packet hardware does that "
                f"work, which is why the first counter says no server cores "
                f"are spent. This panel asks what would happen with a plain "
                f"network card, where the server's own cores must do the "
                f"same work as software. Software handles packets one at a "
                f"time, so the cost depends on how many packets arrive each "
                f"second, and small packets mean many more of them. A full "
                f"{LINK_GBPS:.0f} gigabit link carries {mpps['large']:.1f} "
                f"million large packets a second, or {mpps['small']:.1f} "
                f"million of the smallest. With a typical blend of sizes and "
                f"the link half full, and guessing that one core can handle "
                f"{est:.0f} million packets a second, the packet work takes "
                f"{d.data_path:.1f} cores. Add the {held} cores for the "
                f"control software and {d.needed:.1f} of the {host} cores "
                f"are gone before the customer runs anything. With the card "
                f"doing the work, that number is {modes['zero-trust']}."
            ),
            plain=(
                f"The mode table says the card saves {held} host cores "
                f"compared with NIC mode. Those {held} are only the control "
                f"programs. The heavier work is done on every packet: "
                f"wrapping it for the overlay network, checking it against "
                f"the firewall and encrypting it. The card's hardware does "
                f"that, so it costs the host nothing. This panel works out "
                f"what the host would pay if software did it instead. The "
                f"cost depends on packets per second. A {LINK_GBPS:.0f} Gb/s "
                f"link moves {mpps['large']:.1f} million large frames a "
                f"second, {mpps['imix']:.1f} million at a typical blend of "
                f"sizes, and {mpps['small']:.1f} million of the smallest. "
                f"Take the blend at half of full speed, and assume one core "
                f"switches {est:.0f} million packets a second. The packet "
                f"work then needs {d.data_path:.1f} cores, and with the "
                f"{held} control cores the host gives up {d.needed:.1f} of "
                f"its {host}. In DPU mode it gives up "
                f"{modes['zero-trust']}."
            ),
            technical=(
                f"The mode table's {modes['zero-trust']} and {held} count "
                f"control-plane tasks; encapsulation, connection tracking "
                f"and encryption are {pipeline_cores()} cores in every mode. "
                f"Priced as host software they scale with packet rate: "
                f"{LINK_GBPS:.0f} Gb/s is {mpps['large']:.1f} Mpps at "
                f"1,518 B, {mpps['imix']:.1f} Mpps at simple IMIX (mean "
                f"{mean:.1f} B) and {mpps['small']:.1f} Mpps at 64 B, "
                f"counting 20 B of preamble and gap per frame. IMIX at 50% "
                f"load with an estimated {est:.0f} Mpps per core: "
                f"{d.switching:.1f} switching plus {d.encryption:.1f} "
                f"encryption cores, {d.needed:.1f} of {host} with the "
                f"control plane. DPU mode: {modes['zero-trust']}."
            ),
            expert=(
                f"cores = pps / pps_per_core + frame bits / crypto rate. "
                f"{LINK_GBPS:.0f} Gb/s: {mpps['large']:.1f} / "
                f"{mpps['imix']:.1f} / {mpps['small']:.1f} Mpps at 1,518 B / "
                f"IMIX / 64 B. IMIX, 50% load, {est:.0f} Mpps per core "
                f"(estimate): {d.data_path:.1f} data-path + {held} control = "
                f"{d.needed:.1f} of {host}. DPU mode: "
                f"{modes['zero-trust']}."
            ),
        ),
        third_case_note=L(
            standard=(
                "The third row is this twin's what-if. It is not what NIC "
                "mode means: NVIDIA says a card in NIC mode works as a "
                "ConnectX adapter, and a ConnectX adapter can offload "
                "virtual switching itself. The row prices a card with no "
                "offload at all."
            ),
            novice=(
                "The third row is a made-up comparison, added by this twin. "
                "It is not one of the card's three real modes. Even in NIC "
                "mode this card's packet hardware can still do the heavy "
                "work. The row shows a plain network card with no packet "
                "hardware, so that you can see what the hardware is saving."
            ),
            expert=(
                "Third row: the twin's counterfactual, not an NVIDIA mode. "
                "NIC mode keeps ConnectX hardware offload (ASAP2)."
            ),
        ),
        rates_note=L(
            standard=(
                f"The switching rate is a setting. {lo:.1f} million packets "
                f"a second is what Red Hat measured for Open vSwitch 3.0.0 "
                f"on one 2.3 GHz Xeon Gold 5118 core with connection "
                f"tracking on; {hi:.1f} million is the same test with it "
                f"off. Neither test had overlay encapsulation. {est:.0f} "
                f"million is the twin's estimate, placed between them. The "
                f"encryption rate is Intel's measurement of AES-GCM-128 on "
                f"one core of a Xeon Platinum 8468H: {aes['large']:.2f} Gb/s "
                f"of 1,500-byte buffers, {aes['imix']:.2f} Gb/s at the "
                f"7:4:1 mix and {aes['small']:.2f} Gb/s at 64 bytes. That "
                f"test encrypts buffers in memory and moves no packets, so "
                f"the encryption cores are a floor."
            ),
            novice=(
                f"Two guesses sit under these numbers, and you can change "
                f"the first. One is how many packets a single core can "
                f"switch each second. Red Hat measured {lo:.1f} million with "
                f"the firewall's connection tracking switched on and "
                f"{hi:.1f} million with it off, on a 2017 server processor, "
                f"and neither test wrapped the packets for an overlay "
                f"network. This twin's own guess is {est:.0f} million, "
                f"between the two. The other is how fast one core can "
                f"encrypt. Intel measured that on a 2023 processor: "
                f"{aes['large']:.2f} gigabits a second for large packets, "
                f"{aes['imix']:.2f} for the blend and {aes['small']:.2f} for "
                f"the smallest. Intel's test only encrypts data sitting in "
                f"memory. A real server also has to move the packets, so it "
                f"would need more cores than shown."
            ),
            expert=(
                f"Switching: {lo:.1f} Mpps (OVS 3.0.0 DPDK, 1 core Xeon "
                f"Gold 5118, conntrack, measured), {hi:.1f} Mpps (same, no "
                f"conntrack), {est:.0f} Mpps (estimate); none with "
                f"encapsulation. AES-GCM-128, 1C1T Xeon Platinum 8468H, "
                f"DPDK 25.11 crypto-perf: {aes['large']:.2f} / "
                f"{aes['imix']:.2f} / {aes['small']:.2f} Gb/s at 1,500 B / "
                f"IMIX / 64 B, crypto only."
            ),
        ),
        limits=L(
            standard=(
                f"A sizing rule with its inputs shown, not a benchmark. "
                f"Per-core rates vary several times over with the "
                f"processor, the number of flows and the features switched "
                f"on. One direction of one {LINK_GBPS:.0f} Gb/s port is "
                f"counted, with all of it encrypted and cores scaling "
                f"without loss. The host's {host} cores and the {held} "
                f"control-plane cores are the trace's illustrative figures. "
                f"At full rate the three packet sizes need "
                f"{big.data_path:.1f}, {mixed.data_path:.1f} and "
                f"{tiny.data_path:.1f} data-path cores; past {host} the "
                f"panel shows what the host drops. The card's own "
                f"packet-rate limit for small frames is not modelled."
            ),
            novice=(
                f"Treat this as a rule of thumb with its guesses on show. "
                f"It is not a measured speed for any real server. How much "
                f"one core can do changes a lot with the processor, with "
                f"how many connections are open and with which features are "
                f"on. The panel counts traffic in one direction on one "
                f"{LINK_GBPS:.0f} gigabit port, assumes all of it is "
                f"encrypted, and assumes twice the cores do exactly twice "
                f"the work, which real machines fall short of. The {host} "
                f"cores and the {held} control cores are example figures "
                f"from the trace. With the link full, the three packet "
                f"sizes need {big.data_path:.1f}, {mixed.data_path:.1f} and "
                f"{tiny.data_path:.1f} cores for packet work. When that is "
                f"more than the server has, the panel shows how much "
                f"traffic is lost instead. The card's hardware has a top "
                f"speed of its own for tiny packets, which is left out."
            ),
            expert=(
                f"What-if. One direction, one {LINK_GBPS:.0f} Gb/s port, "
                f"encrypted share 1, linear core scaling. {host} host and "
                f"{held} control cores illustrative. Full rate: "
                f"{big.data_path:.1f} / {mixed.data_path:.1f} / "
                f"{tiny.data_path:.1f} data-path cores at 1,518 B / IMIX / "
                f"64 B. Pipeline Mpps limit not modelled."
            ),
        ),
        vendor_claim=L(
            standard=(
                f"NVIDIA's launch announcement of 12 April 2021 says one "
                f"BlueField-3 \"delivers the equivalent data center "
                f"services of up to {VENDOR_CLAIM_CORES} CPU cores\". It "
                f"states no traffic, list of services or processor, so it "
                f"is shown beside the twin's count and is not used in it."
            ),
            novice=(
                f"NVIDIA has a number of its own. When it announced the "
                f"card on 12 April 2021 it said one BlueField-3 \"delivers "
                f"the equivalent data center services of up to "
                f"{VENDOR_CLAIM_CORES} CPU cores\". NVIDIA did not say how "
                f"much traffic, which jobs or which processor that assumes. "
                f"So this panel shows the claim next to its own sum and "
                f"does not mix the two."
            ),
            expert=(
                f"NVIDIA, 12 April 2021: \"up to {VENDOR_CLAIM_CORES} CPU "
                f"cores\", workload unstated. Shown, not used."
            ),
        ),
        vendor_claim_cores=VENDOR_CLAIM_CORES,
        line_rate_gbps=LINK_GBPS,
        wire_overhead_bytes=WIRE_OVERHEAD_BYTES,
        host_cores=host,
        dpu_mode_host_cores=modes["zero-trust"],
        nic_mode_host_cores=modes["nic"],
        pipeline_cores=pipeline_cores(),
        encrypted_share=ENCRYPTED_SHARE,
        default_mix_id=DEFAULT_MIX,
        default_load_pct=DEFAULT_LOAD,
        default_switch_rate_id=DEFAULT_SWITCH_RATE,
        switch_rates=[
            SwitchRate(id=rid, label=label, mpps_per_core=rate / 1e6, kind=kind, basis=basis)
            for rid, rate, kind, label, basis in SWITCH_RATES
        ],
        mixes=[
            DataPathMix(
                id=mid,
                label=MIX_LABELS[mid],
                mean_frame_bytes=mean_frame_bytes(mix),
                packets_per_s_at_line_rate=pps(LINK_GBPS, mix),
                crypto_gbps_per_core=AES_GCM_GBPS_PER_CORE[mid],
                cases=[
                    DataPathCase(
                        switch_rate_id=rid,
                        points=[point(mid, load, rid) for load in LOADS],
                    )
                    for rid, _, _, _, _ in SWITCH_RATES
                ],
            )
            for mid, mix in MIXES.items()
        ],
    )
