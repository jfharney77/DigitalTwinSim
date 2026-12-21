"""The S5224F-ON's budget: ports, buffer and power, as pure arithmetic.

Every number the twin shows comes from a function here or from a constant
here that names where it was read. Nothing is rounded before it is used; the
models and the page round for display.

Read on 2026-12-18 (ordinary public access to dell.com):

* Dell's data-centre switches comparison page, PowerSwitch S5224F-ON row:
  "24x 25 GbE SFP28, 4x 100 GbE QSFP28", Broadcom Trident3-X5, switch
  capacity "1.08 Tbps", forwarding capacity printed "720 Bpps", buffer
  "32 MB", latency "881 ns".
* Dell's S5224F-ON product page (US): "1RU Fixed ports", "1.42 Bpps",
  100-240 VAC 50/60 Hz, 0 to 45 C, Contact Sales (no price).
* Dell's S Series 25/100GbE overview page (Canada): S5224F-ON "954 Mpps".

Not re-read: Dell's S5200-ON specification sheet refused this project's
request (HTTP 403, 2026-12-18). Its figures are carried as quoted in the
DCI-392 spec, whose author read the sheet on 2026-12-17: 200 W typical,
455 W maximum, 4.2 A at 110 VAC and 2.1 A at 220 VAC, 1,552 BTU/h, 720 Mpps,
two AC supplies, four fan modules, either airflow direction. They are
labelled "quoted, not re-read" wherever they appear.

The three forwarding-rate figures disagree and this module resolves none of
them. ``line_rate_mpps`` is the twin's own arithmetic, shown beside them.
"""

from __future__ import annotations

from typing import NamedTuple

# --- constants, each with its source ----------------------------------------

#: Dell comparison page (read 2026-12-18): "24x 25 GbE SFP28, 4x 100 GbE QSFP28".
SFP28_PORTS = 24
SFP28_GBPS = 25
QSFP28_PORTS = 4
QSFP28_GBPS = 100
#: Dell comparison page (read 2026-12-18): switch capacity "1.08 Tbps".
PUBLISHED_CAPACITY_GBPS = 1_080
#: Dell comparison page (read 2026-12-18): buffer size "32 MB".
BUFFER_MB = 32
#: Dell comparison page (read 2026-12-18): latency "881 ns".
LATENCY_NS = 881
#: Dell S5200-ON spec sheet as quoted in DCI-392; not re-read (403).
TYPICAL_WATTS = 200
MAX_WATTS = 455
MAX_AMPS_110V = 4.2
MAX_AMPS_220V = 2.1
MAX_BTU_PER_HOUR = 1_552
#: Physical constant: 1 W = 3.412142 BTU/h.
BTU_PER_HOUR_PER_WATT = 3.412142
#: Ethernet: a minimum frame is 64 bytes and occupies 84 on the wire (8 of
#: preamble, 12 of inter-frame gap), IEEE 802.3.
MIN_FRAME_WIRE_BYTES = 84

#: Where the pair link (VLTi) can sit. "none" is a switch with no peer.
VLTI_ON = ("100g", "25g", "none")


class ForwardingFigure(NamedTuple):
    """One of Dell's forwarding-rate figures, as printed, and where."""

    mpps: int
    printed: str
    source: str
    read: bool


#: Three figures for one switch. Carried, not resolved.
FORWARDING_FIGURES = (
    ForwardingFigure(
        720, "720 Bpps",
        "Dell data-centre switches comparison page (read 2026-12-18; the unit is "
        "printed Bpps). The S5200-ON spec sheet gives 720 Mpps as quoted in "
        "DCI-392; the sheet was not re-read",
        True,
    ),
    ForwardingFigure(
        954, "954 Mpps",
        "Dell S Series 25/100GbE overview page, Canada (read 2026-12-18)",
        True,
    ),
    ForwardingFigure(
        1_420, "1.42 Bpps",
        "Dell S5224F-ON product page, US (read 2026-12-18)",
        True,
    ),
)


class Budget(NamedTuple):
    """One switch's port budget for one build."""

    servers: int        # servers this switch has a port for
    down_gbps: int      # server-facing Gb/s
    up_gbps: int        # Gb/s to the spines
    ratio: float        # down / up
    vlti_gbps: int      # Gb/s on the pair link
    spine_ports: int    # QSFP28 ports facing the spines


def oversub(
    servers: int = SFP28_PORTS,
    server_gbps: int = SFP28_GBPS,
    uplinks: int = QSFP28_PORTS,
    uplink_gbps: int = QSFP28_GBPS,
    vlti_ports: int = 0,
    vlti_on: str = "none",
) -> Budget:
    """Down, up and their ratio for one switch.

    ``vlti_on`` says which ports the pair link takes: ``"100g"`` takes
    ``vlti_ports`` of the uplinks, ``"25g"`` takes ``vlti_ports`` of the
    server ports (so that many fewer servers fit), ``"none"`` takes nothing.
    """
    assert vlti_on in VLTI_ON
    assert 0 <= servers <= SFP28_PORTS and uplinks >= 1
    if vlti_on == "none":
        vlti_ports = 0
    spine_ports = uplinks - (vlti_ports if vlti_on == "100g" else 0)
    assert spine_ports >= 1, "no port left for the spines"
    if vlti_on == "25g":
        servers = min(servers, SFP28_PORTS - vlti_ports)
    down = servers * server_gbps
    up = spine_ports * uplink_gbps
    vlti = vlti_ports * (uplink_gbps if vlti_on == "100g" else server_gbps)
    return Budget(servers, down, up, down / up, vlti if vlti_on != "none" else 0, spine_ports)


def port_sum_gbps() -> int:
    """Every port at full rate, one direction: 24 x 25 + 4 x 100."""
    return SFP28_PORTS * SFP28_GBPS + QSFP28_PORTS * QSFP28_GBPS


def line_rate_mpps(gbps: float) -> float:
    """Minimum-size frames per second, in millions, that ``gbps`` of Ethernet
    carries: bits per second over 84 bytes x 8. The twin's arithmetic."""
    return gbps * 1e9 / (MIN_FRAME_WIRE_BYTES * 8) / 1e6


def buffer_per_port_mb(buffer_mb: float = BUFFER_MB, ports: int = SFP28_PORTS) -> float:
    """The buffer split evenly over ``ports``. The real buffer is shared,
    not split; this is the share a port would have if it were."""
    return buffer_mb / ports


def buffer_per_port_ms(
    buffer_mb: float = BUFFER_MB, ports: int = SFP28_PORTS, gbps: float = SFP28_GBPS,
) -> float:
    """Milliseconds a port at ``gbps`` takes to drain its even share of the
    buffer (decimal megabytes): share x 8 / rate."""
    return buffer_per_port_mb(buffer_mb, ports) * 1e6 * 8 / (gbps * 1e9) * 1e3


def burst_fill_us(
    ingress_gbps: float,
    egress_gbps: float = SFP28_GBPS,
    buffer_mb: float = BUFFER_MB,
    ports: int = SFP28_PORTS,
) -> float:
    """Microseconds a burst arriving at ``ingress_gbps`` for a port that
    drains at ``egress_gbps`` takes to fill that port's even share."""
    assert ingress_gbps > egress_gbps
    share_bits = buffer_per_port_mb(buffer_mb, ports) * 1e6 * 8
    return share_bits / ((ingress_gbps - egress_gbps) * 1e9) * 1e6


class PowerBand(NamedTuple):
    """Dell's two power figures and what follows from them."""

    typical_watts: int
    max_watts: int
    amps_110v: float            # Dell's, quoted
    amps_220v: float            # Dell's, quoted
    btu_per_hour: int           # Dell's, quoted
    computed_btu_per_hour: float   # max_watts x 3.412
    computed_amps_110v: float      # max_watts / 110
    computed_amps_220v: float      # max_watts / 220
    headroom_watts: int         # max - typical: optics, fans, traffic; not split


def power_band() -> PowerBand:
    """The sheet's typical and maximum draw, its currents and thermal output,
    and the same three recomputed from 455 W so a reader can check them."""
    return PowerBand(
        typical_watts=TYPICAL_WATTS,
        max_watts=MAX_WATTS,
        amps_110v=MAX_AMPS_110V,
        amps_220v=MAX_AMPS_220V,
        btu_per_hour=MAX_BTU_PER_HOUR,
        computed_btu_per_hour=MAX_WATTS * BTU_PER_HOUR_PER_WATT,
        computed_amps_110v=MAX_WATTS / 110,
        computed_amps_220v=MAX_WATTS / 220,
        headroom_watts=MAX_WATTS - TYPICAL_WATTS,
    )


class Build(NamedTuple):
    """One way to build the rack. ``id`` is the scenario id; the default
    trace is ``vlt-pair-100g``."""

    id: str
    name: str
    pair: bool
    vlti_on: str
    vlti_ports: int
    note: str


BUILDS = (
    Build("one-switch", "One switch, all four ports up", False, "none", 0,
          "No second switch: a reload takes every server down."),
    Build("vlt-pair-100g", "VLT pair, pair link on 2 x 100 GbE per switch", True, "100g", 2,
          "The default trace. Half of each switch's uplink ports tie the pair together."),
    Build("vlt-pair-100g-one-link", "VLT pair, pair link on 1 x 100 GbE per switch", True, "100g", 1,
          "One cable between the switches: if it fails, the pair link is gone."),
    Build("vlt-pair-25g", "VLT pair, pair link on 2 x 25 GbE server ports", True, "25g", 2,
          "To confirm: the OS10 VLT guide's port rules were not read. Two fewer servers per switch."),
)
BUILD_BY_ID = {b.id: b for b in BUILDS}
DEFAULT_BUILD = BUILD_BY_ID["vlt-pair-100g"]


def build_budget(build: Build, servers: int = SFP28_PORTS) -> Budget:
    """The per-switch budget of one build."""
    return oversub(servers=servers, vlti_ports=build.vlti_ports, vlti_on=build.vlti_on)


def reload_budget(build: Build, servers: int = SFP28_PORTS) -> Budget:
    """The budget of the switch left running while its peer reloads. The
    ports configured for the pair link stay configured for it, so the
    survivor's uplink does not grow back. With one switch there is no
    survivor and this is the same switch's own budget."""
    return build_budget(build, servers)
