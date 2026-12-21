"""Every model constant with units and a source — fabric edition."""

from __future__ import annotations

from .models import Constant

_MODULIGHT = ("Vilokkinen, Savolainen and Sipilä, Reliability analysis of AlGaInAs lasers at 1.3 µm, "
              "Electronics Letters 40(23), 2004, "
              "https://modulight.com/pdf/Reliability_analysis_of_AlGaInAs_lasers_at_1.3_m.pdf")
_DFB_ML = ("Abdelli, Rafique, Grießer and Pachnicke, Lifetime Prediction of 1550 nm DFB Laser using "
           "Machine learning Techniques (2020), "
           "https://arxiv.org/pdf/2203.14762")

_DCQCN = ("Zhu et al., Congestion Control for Large-Scale RDMA Deployments, SIGCOMM 2015, "
          "https://conferences.sigcomm.org/sigcomm/2015/pdf/papers/p523.pdf")

CONSTANTS: dict[str, Constant] = {
    # --- Congestion mechanics ---------------------------------------------
    "queue_onset": Constant(
        value=0.90, unit="fraction of link",
        source="estimate — spec 03: queue delay rises steeply past ~90%",
        estimated=True,
        blurb="Utilization where the queue-delay curve starts to bite.",
    ),
    "rho_clamp": Constant(
        value=0.985, unit="—", source="1/(1−ρ) divergence guard — modeling choice",
        estimated=False,
        blurb="Utilization clamp in the queue-delay multiplier.",
    ),
    "base_hop_us": Constant(
        value=1.0, unit="µs/hop", source="estimate — cut-through switch + serialization",
        estimated=True,
        blurb="Per-hop latency at an idle fabric.",
    ),
    # --- ECMP & adaptive routing (DCI-048, MODEL.md section 3) -------------
    # The imbalance is no longer a constant: ecmp.py computes the expected
    # most-loaded link from the fabric's dials. These set the flow counts.
    "flows_per_endpoint_mice": Constant(
        value=8, unit="flows per endpoint",
        source=("estimate: RoCE traffic usually rides several queue pairs per connection; "
                "eight per endpoint for the uniform and incast patterns is illustrative. "
                "The Traffic panel's flows-per-endpoint dial overrides it"),
        estimated=True,
        blurb="Default flows per endpoint for the uniform and incast patterns.",
    ),
    "flows_per_endpoint_elephant": Constant(
        value=1, unit="flows per endpoint",
        source="definition: the elephant pattern is one large flow per endpoint",
        estimated=False,
        blurb="Default flows per endpoint for the elephant pattern.",
    ),
    "adaptive_chunks": Constant(
        value=8, unit="chunks per flow",
        source=("estimate: adaptive routing modelled as flowlet or per-chunk rebalancing onto "
                "the least-loaded link, eight chunks per flow; per-packet spraying would be "
                "many more and closer to zero imbalance. Illustrative"),
        estimated=True,
        blurb="Chunks per flow that adaptive routing places on the least-loaded link.",
    ),
    "incast_concentration": Constant(
        value=4.0, unit="× fair share",
        source="estimate — many senders, one receiver", estimated=True,
        blurb="Hot-leaf downlink concentration under the incast pattern.",
    ),
    # --- Loss / lossless ---------------------------------------------------
    "pps_per_gbps": Constant(
        value=83000, unit="packets/s per Gbps",
        source="1500 B packets — arithmetic", estimated=False,
        blurb="Packet rate per Gbps at 1500-byte packets, for the drop counter.",
    ),
    # --- Lossless Ethernet under overload: ECN, DCQCN, PFC (DCI-038) -------
    # Replaces pause_spread_factor and, on lossless Ethernet only,
    # incast_concentration. Derivation: MODEL.md section 2.
    "ecn_kmin_kb": Constant(
        value=5, unit="kB",
        source=(f"{_DCQCN}: \"We set Kmin = 5KB since we found it sufficient to maintain "
                "100% throughput\" (section 5)"),
        estimated=False,
        blurb="RED/ECN: below this queue depth nothing is marked.",
    ),
    "ecn_kmax_kb": Constant(
        value=200, unit="kB",
        source=(f"{_DCQCN}: \"we configure RED-ECN on switches with Kmax = 200KB and "
                "Pmax = 1%\" (section 5)"),
        estimated=False,
        blurb="RED/ECN: above this queue depth every packet is marked.",
    ),
    "ecn_pmax": Constant(
        value=0.01, unit="probability",
        source=f"{_DCQCN}: Kmax = 200KB and Pmax = 1% (section 5)",
        estimated=False,
        blurb="RED/ECN: marking probability just below Kmax.",
    ),
    "dcqcn_cnp_interval_us": Constant(
        value=50, unit="µs",
        source=(f"{_DCQCN}: \"the NIC generates at most one CNP packet every N microseconds "
                "for the flow ... We use N = 50µs in our deployment\" (section 3)"),
        estimated=False,
        blurb="Default CNP interval: a flow can be told to slow down at most once per interval.",
    ),
    "dcqcn_alpha_timer_us": Constant(
        value=55, unit="µs",
        source=f"{_DCQCN}: \"Our implementation uses K = 55µs\" (alpha update interval, section 3)",
        estimated=False,
        blurb="Interval of DCQCN's alpha decay.",
    ),
    "dcqcn_g": Constant(
        value=1 / 256, unit="—",
        source=f"{_DCQCN}: \"g = 1/256\" (section 5)",
        estimated=False,
        blurb="Gain of DCQCN's alpha update.",
    ),
    "dcqcn_rate_timer_us": Constant(
        value=55, unit="µs",
        source=f"{_DCQCN}: \"We also set rate increase timer as 55us, and byte counter to 10MB\"",
        estimated=False,
        blurb="Rate-increase timer T.",
    ),
    "dcqcn_byte_counter_mb": Constant(
        value=10, unit="MB",
        source=f"{_DCQCN}: byte counter 10MB (section 5)",
        estimated=False,
        blurb="Rate-increase byte counter B.",
    ),
    "dcqcn_fast_recovery_stages": Constant(
        value=5, unit="stages",
        source=f"{_DCQCN}: \"Fast recovery steps (fixed at 5)\" (Table 1)",
        estimated=False,
        blurb="Fast-recovery steps F before additive increase.",
    ),
    "dcqcn_rai_mbps": Constant(
        value=40, unit="Mb/s",
        source=f"{_DCQCN}: \"Rate increase step (fixed at 40Mbps)\" (Table 1)",
        estimated=False,
        blurb="Additive-increase step R_AI.",
    ),
    "dcqcn_feedback_delay_us": Constant(
        value=4, unit="µs",
        source=("estimate: one round trip inside a two-tier fabric plus NIC processing. "
                "The paper's fluid model assumes 50 µs, \"the maximum possible delay of CNP "
                "generation\"; a smaller value gives the smaller, kinder peak. Illustrative"),
        estimated=True,
        blurb="Marked packet to rate cut (tau-star).",
    ),
    "pfc_shared_buffer_mb": Constant(
        value=64, unit="MB per leaf switch",
        source=("estimate: tens of megabytes of shared packet buffer is the order of current "
                "data-centre switch ASICs. Dell's SN6000 pages read for this twin give no "
                "buffer size, so the app teaches senders-until-pause, not megabytes. Illustrative"),
        estimated=True,
        blurb="Shared buffer the lossless ports' XOFF thresholds and headroom come out of.",
    ),
    "pfc_dt_alpha": Constant(
        value=1, unit="×",
        source=("estimate: the dynamic-threshold alpha (Choudhury and Hahne, IEEE/ACM ToN "
                "1998; not re-read for this build). Switches set it per pool as a power of "
                "two. Dell's SN6000 pages read for this twin give neither the buffer size "
                "nor the alpha in use. Illustrative"),
        estimated=True,
        blurb="Under the dynamic buffer policy a lossless port may fill this many times the free shared buffer (alpha).",
    ),
    "pfc_cable_m": Constant(
        value=30, unit="m", source="estimate: a leaf-to-spine run inside one hall; illustrative",
        estimated=True,
        blurb="Cable length in the headroom term (bytes still on the wire after XOFF).",
    ),
    "pfc_response_us": Constant(
        value=1.0, unit="µs",
        source="estimate: the peer's time to act on a pause frame; illustrative",
        estimated=True,
        blurb="PFC response time in the headroom term.",
    ),
    "pfc_xon_fraction": Constant(
        value=0.5, unit="fraction of XOFF",
        source="estimate: XON at half of XOFF (hysteresis), a modeling choice; illustrative",
        estimated=True,
        blurb="A paused port resumes when its share falls below this fraction of XOFF.",
    ),
    "signal_m_per_s": Constant(
        value=2e8, unit="m/s",
        source="physics: light in glass fibre, about two thirds of c (refractive index near 1.5)",
        estimated=False,
        blurb="Propagation speed in the headroom term.",
    ),
    "incast_bursts_per_s": Constant(
        value=1, unit="bursts per second",
        source=("modeling choice: each one-second tick that is overloaded begins with one "
                "synchronized burst; a workload with a burst every collective step would "
                "multiply the pause count by its step rate"),
        estimated=False,
        blurb="Synchronized bursts per tick in the congestion episode.",
    ),
    # --- The gray link: SNR margin to goodput (DCI-033, MODEL.md) ----------
    "fec_n": Constant(
        value=544, unit="symbols per codeword",
        source=("IEEE 802.3 RS(544,514) \"KP4\" FEC (Clause 91 for 100G, Clause 119 PCS for 200G and 400G, "
                "Clause 134 for 50G), as described in IEEE 802.3ck task-force material: "
                "https://grouper.ieee.org/groups/802/3/ck/public/19_05/nicholl_3ck_01b_0519.pdf ; "
                "t = 15 correctable symbols in "
                "https://www.ieee802.org/3/cd/public/adhoc/archive/nicholl_062817_3cd_adhoc.pdf"),
        estimated=False,
        blurb="Reed-Solomon codeword length of the Ethernet RS(544,514) FEC.",
    ),
    "fec_k": Constant(
        value=514, unit="data symbols per codeword",
        source=("IEEE 802.3 RS(544,514) \"KP4\" FEC (Clause 91 for 100G, Clause 119 PCS for 200G and 400G, "
                "Clause 134 for 50G), as described in IEEE 802.3ck task-force material: "
                "https://grouper.ieee.org/groups/802/3/ck/public/19_05/nicholl_3ck_01b_0519.pdf ; "
                "t = 15 correctable symbols in "
                "https://www.ieee802.org/3/cd/public/adhoc/archive/nicholl_062817_3cd_adhoc.pdf"),
        estimated=False,
        blurb="Data symbols per codeword; the other 30 are parity, so 15 wrong symbols can be corrected.",
    ),
    "fec_symbol_bits": Constant(
        value=10, unit="bits per symbol",
        source=("estimate: ten-bit symbols, GF(2^10), is the usual description of RS(544,514) "
                "but was not confirmed on a page read for this build; illustrative"),
        estimated=True,
        blurb="RS(544,514) works over GF(2^10): one symbol is ten bits.",
    ),
    "ber_threshold": Constant(
        value=2.4e-4, unit="bit error ratio before FEC",
        source=("IEEE P802.3df logic ad hoc, June 2022: 100G/lane PMDs assume BERin = 2.4E-4 or "
                "better at the FEC input (a PMD budget figure, not a normative clause sentence): "
                "https://www.ieee802.org/3/df/public/adhoc/logic/22_0630/opsasnick_3df_logic_220630a.pdf"),
        estimated=False,
        blurb="Pre-FEC bit error ratio the FEC is specified for. Margin is measured from the SNR that produces it.",
    ),
    "lane_line_rate_gbps": Constant(
        value=106.25, unit="Gb/s per lane on the wire",
        source=("arithmetic: 53.125 GBd PAM4 at 2 bits per symbol. Signaling rate from NVIDIA's "
                "400G DR4 transceiver specification: "
                "https://networking-docs.nvidia.com/MMS1V00WM10/Specifications"),
        estimated=False,
        blurb="Line rate of one 100 Gb/s PAM4 lane, FEC overhead included.",
    ),
    "lane_gbps": Constant(
        value=100, unit="Gb/s of data per lane",
        source=("modeling choice: every port is treated as 100 Gb/s PAM4 lanes (an 800G "
                "port as eight). 200 Gb/s lanes add an inner code on some optics and are "
                "outside the model"),
        estimated=False,
        blurb="Data rate per electrical lane; sets the lane count of a port.",
    ),
    "roce_payload_bytes": Constant(
        value=4096, unit="bytes",
        source="modeling choice: a 4 KiB RDMA path MTU, the largest InfiniBand and RoCE allow",
        estimated=False,
        blurb="RoCE payload per frame.",
    ),
    "roce_header_bytes": Constant(
        value=62, unit="bytes",
        source=("arithmetic: Ethernet 14 + IPv4 20 + UDP 8 + InfiniBand BTH 12 + ICRC 4 + "
                "FCS 4 for a RoCEv2 data frame"),
        estimated=False,
        blurb="Headers and checksums around the payload; the frame spans 7 codewords.",
    ),
    "gbn_window_rtt_us": Constant(
        value=5, unit="µs",
        source=("estimate: round trip inside one fabric, a few switch hops and tens of "
                "metres of fibre. It sets the frames in flight that go-back-N resends; "
                "illustrative"),
        estimated=True,
        blurb="Round-trip time used for the go-back-N window (bandwidth times this delay).",
    ),
    "gray_margin_db": Constant(
        value=-1.11, unit="dB against the FEC threshold",
        source=("derived: the margin at which the model's frame loss ratio is 0.1%, the "
                "silent loss physics_specs/03 asked for (linkphy.margin_for_flr(1e-3) = "
                "-1.107 dB)"),
        estimated=False,
        blurb="Default margin of a gray link when the event names none.",
    ),
    "margin_watch_db": Constant(
        value=0.5, unit="dB",
        source="estimate: policy default from DCI-033, watch a lane at or below +0.5 dB",
        estimated=True,
        blurb="At or below this margin a lane is on watch.",
    ),
    "margin_drain_db": Constant(
        value=0.0, unit="dB",
        source=("estimate: policy default from DCI-033, drain at the design threshold, where the "
                "frame loss ratio is about 6e-12 and no job has felt it yet"),
        estimated=True,
        blurb="At or below this margin a lane should be drained.",
    ),
    # --- The transmit laser, read from the module's diagnostics (DCI-348) ---
    # Used by app/lanehealth.py through twinkit.laserlife; the engine and the
    # trace do not read them. What was read and what was not:
    # PhysicsFabric/spec_laserlife.md.
    "ea_laser_ev": Constant(
        value=0.40, unit="V",
        source=(f"{_MODULIGHT}: \"Telcordia default activation energy of Ea = 0.4 eV\", "
                "citing GR-468-CORE Issue 1 (1998). GR-468 itself was not read. Read 2026-12-19"),
        estimated=False,
        blurb=("Activation energy of gradual laser wear, 0.40 eV, written per unit charge (volts) "
               "because the shared unit vocabulary has no electronvolt."),
    ),
    "t_ref_c": Constant(
        value=50.0, unit="°C",
        source="modeling choice: the temperature every bias reading and every hour of wear is referred to",
        estimated=False,
        blurb="Reference temperature for corrected bias and equivalent hours.",
    ),
    "apc_headroom": Constant(
        value=0.5, unit="fraction",
        source=(f"estimate: taken equal to the 50% rise that {_MODULIGHT} (threshold current) and "
                f"{_DFB_ML} (operating current) use as end of life. How much current a given "
                "module's driver can still add is the module maker's figure and was not found"),
        estimated=True,
        blurb="Share of its starting bias the driver can still add before the current is at its ceiling.",
    ),
    "m_gradual": Constant(
        value=0.5, unit="—",
        source=("estimate: a square-root wear law, rise = A t^0.5. Both life tests read for this "
                "item extrapolate linearly (exponent 1); the report gives both"),
        estimated=True,
        blurb="Exponent of the gradual wear law.",
    ),
    "t0_laser_k": Constant(
        value=60.0, unit="K",
        source=(f"estimate for an InGaAsP laser. {_MODULIGHT} measures 81 K and 92 K on AlGaInAs "
                "lasers at 1.3 µm. It sets the synthetic readings only: the analysis fits each "
                "module's own value from its first 14 days"),
        estimated=True,
        blurb="Characteristic temperature the synthetic lasers' bias follows.",
    ),
    "rapid_window_days": Constant(
        value=28, unit="days",
        source="estimate: detector tuning from the seeded simulation (tools/fabric_laser_tables.py, seed 3480)",
        estimated=True,
        blurb="Days of corrected bias the curvature test fits.",
    ),
    "rapid_z": Constant(
        value=5.0, unit="—",
        source="estimate: detector tuning from the same simulation; curvature over its standard error",
        estimated=True,
        blurb="Curvature statistic above which a day counts toward a rapid-degradation flag.",
    ),
    "rapid_k": Constant(
        value=3, unit="days",
        source="estimate: detector tuning from the same simulation; one day alone alarms on noise",
        estimated=True,
        blurb="Days in a row the curvature statistic must stay above the line.",
    ),
    "rapid_fail_rise": Constant(
        value=0.3, unit="fraction",
        source="estimate: the size of the accelerating term at which the twin's defective laser stops lasing",
        estimated=True,
        blurb="Extra rise in bias at which a rapidly degrading laser is taken to fail.",
    ),
    "margin_db_per_optical_db": Constant(
        value=2.0, unit="—",
        source=("estimate: the textbook limit, not a measurement. A PIN receiver limited by thermal noise has "
                "SNR proportional to optical power squared. A shot-noise-limited receiver gives 1"),
        estimated=True,
        blurb="Electrical margin lost per dB of light lost.",
    ),
    "sudden_failure_per_year": Constant(
        value=0.005, unit="fraction per year",
        source=("estimate: lasers that stop with no trend in bias beforehand. No field rate was "
                "found; this is not an industry figure"),
        estimated=True,
        blurb="Share of lanes a year that fail with no warning in the bias.",
    ),
    "maintenance_window_days": Constant(
        value=14, unit="days",
        source="estimate: one planned maintenance window every two weeks",
        estimated=True,
        blurb="Days between planned maintenance windows.",
    ),
    "wear_watch_rise": Constant(
        value=0.02, unit="fraction",
        source="estimate: policy default, a lane whose corrected bias rose 2% over the record is on watch",
        estimated=True,
        blurb="Rise in corrected bias over the record that puts a lane on watch.",
    ),
    "lane_trend_z": Constant(
        value=4.0, unit="—",
        source="estimate: dead-band for a trend in power or margin, in standard errors of its own scatter",
        estimated=True,
        blurb="Standard errors a change must exceed to count as a trend.",
    ),
    "p_swap_threshold": Constant(
        value=0.1726, unit="probability",
        source=("derived from estimates: (labour $150 + 5% of a $1,200 module) / (a 1,024-GPU job "
                "losing 25 minutes at $2.50 a GPU-hour, $1,067, + $150 for an emergency swap). "
                "Every dollar figure is illustrative"),
        estimated=True,
        blurb="Chance of failing before the next chance to swap above which a planned swap is cheaper.",
    ),
    "gray_goodput_floor": Constant(
        value=0.01, unit="fraction", source="divergence guard on the FCT readout: modeling choice",
        estimated=False,
        blurb="Smallest goodput factor the flow-completion-time proxy divides by.",
    ),
    "sharp_link_relief": Constant(
        value=0.5, unit="fraction of collective traffic",
        source="estimate — in-network reduction halves what crosses the fabric",
        estimated=True,
        blurb="Share of all-reduce bytes SHARP keeps off the links.",
    ),
    "sharp_speedup": Constant(
        value=1.8, unit="× effective all-reduce rate",
        source="estimate — NVIDIA SHARP collective acceleration class",
        estimated=True,
        blurb="Effective all-reduce rate gain with SHARP on.",
    ),
    # --- Power --------------------------------------------------------------
    "asic_base_w": Constant(
        value=550, unit="W", source="estimate — Spectrum-class ASIC + board",
        estimated=True, blurb="Per-switch base power (ASIC, board, fans share).",
    ),
    "optic_pluggable_w": Constant(
        value=18, unit="W/port", source="estimate — spec 03: 15–25 W for 800G pluggables",
        estimated=True, blurb="Per-port pluggable optic power.",
    ),
    "optic_cpo_w": Constant(
        value=6, unit="W/port",
        source=("estimate — co-packaged optics at a third of the pluggable; "
                "Dell's SN6000 datasheet claims 5x better power efficiency for CPO models "
                "(vendor claim, system-level)"),
        estimated=True, blurb="Per-port co-packaged optic power.",
    ),
    "campus_switch_base_w": Constant(
        value=60, unit="W", source="estimate — access-switch base draw",
        estimated=True, blurb="E3200 per-switch base power (before PoE delivery).",
    ),
    # --- PoE reference facts (Dell documentation) ---------------------------
    "e3248p_poe_two_psu_w": Constant(
        value=1440, unit="W",
        source=("Dell N3200-ON/E3200-ON Installation Guide, PoE budget specifications — "
                "E3248P-ON, two internal 1050 W AC PSUs: "
                "https://www.dell.com/support/manuals/en-us/networking-n3200-series/"
                "n3200-on_e3200-on_install_pub/poe-budget-specifications"),
        estimated=False,
        blurb="Rated PoE budget of an E3248P-ON on two PSUs. Reference only; the sim's budget is the selector.",
    ),
    "e3248p_poe_one_psu_w": Constant(
        value=713, unit="W",
        source=("Dell N3200-ON/E3200-ON Installation Guide, PoE budget specifications — "
                "E3248P-ON, one internal PSU: 713 W low-line AC, 813 W high-line AC"),
        estimated=False,
        blurb="Rated PoE budget on one PSU (low-line AC) — about half, which is why the sim halves it.",
    ),
    # --- PoE (spec 03 device table) -----------------------------------------
    "poe_ap_w": Constant(
        value=20, unit="W", source="estimate — spec 03: AP 15–30 W", estimated=True,
        blurb="Per-access-point PoE draw.",
    ),
    "poe_camera_w": Constant(
        value=13, unit="W", source="estimate — spec 03", estimated=True,
        blurb="Per-camera PoE draw.",
    ),
    "poe_phone_w": Constant(
        value=7, unit="W", source="estimate — spec 03", estimated=True,
        blurb="Per-phone PoE draw.",
    ),
    "stp_failover_s": Constant(
        value=2, unit="s", source="estimate — rapid-STP reconvergence class",
        estimated=True,
        blurb="Outage seconds when an access uplink fails.",
    ),
    # --- FCT proxy ----------------------------------------------------------
    "fct_flow_mb": Constant(
        value=64, unit="MB", source="modeling choice", estimated=False,
        blurb="Reference flow size for the flow-completion-time proxy.",
    ),
}


# --- Where the gray link runs (DCI-106) -------------------------------------
# A deliberate teaching choice, not a measurement: the sick link is put on a
# fixed uplink that is not the most loaded one (the load pattern puts that on
# l0-s0), so the map shows load and health as independent. Source: deliberate
# choice, see DCI-106. If the margin is ever attached to a named port, use
# that port's key instead.
GRAY_LINK_LEAF = 0
GRAY_LINK_SPINE = 2
GRAY_LINK_KEY = f"l{GRAY_LINK_LEAF}-s{GRAY_LINK_SPINE}"
# Reserved for the campus tree. The engine does not apply the gray-link model
# there (1, 10 and 25 Gb/s NRZ links are outside PAM4 and RS(544,514)), so no
# trace carries this key today.
GRAY_LINK_KEY_CAMPUS = "a1-u0"


def value(name: str) -> float:
    return CONSTANTS[name].value
