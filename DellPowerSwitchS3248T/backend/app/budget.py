"""The S3248T-ON's budget: ports, packets, power and how many racks one
switch manages, as pure arithmetic.

Every number the twin shows comes from a function here or from a constant
here that names where it was read. Nothing is rounded before it is used; the
models and the page round for display.

Read on 2026-12-19 (ordinary public access to dell.com):

* Dell's S3248T-ON product page (US): "48x RJ45 10M/100M/1G auto-sensing
  ports, 4x 10G SFP+ ports, 2 integrated rear 100GbE QSFP28 uplink ports",
  "Switch fabric capacity (full duplex): 576Gbps", "Forwarding rate:
  800Mpps", "Power consumption max (watts): 212", "Maximum thermal output
  (BTU/hr): 349.06", "Power supply efficiency: 80% or better in all
  operating modes", 100-240 VAC, 0 to 45 C, 6.99 kg, and two 550 W AC
  supplies listed under "Optional Power Supplies", each described as "adds
  redundancy to S3248T-ON".
* Dell's data-centre switches comparison page, S3248T-ON row: Broadcom
  Trident3-X3, "288 Gbps", "400 Mpps", "8 MB", "2.38 us".
* Dell's blog "Dell PowerSwitch S3248T-ON: The Future of Out-of-Band
  Management": the out-of-band role in GenAI fabrics, either airflow
  direction, "dual internal hot-swappable 80PLUS Platinum certified power
  supplies", Enterprise SONiC 4.4.

Not read: Dell's S3248T-ON spec sheet refused this project's request (HTTP
403, 2026-12-19). Nothing here is taken from it.

Dell's pages disagree with each other in three places (capacity and
forwarding rate, a factor of two each; thermal output against watts;
supply efficiency wording) and this module resolves none of them.

The per-rack endpoint counts are the twin's illustration, not Dell figures.
"""

from __future__ import annotations

from typing import NamedTuple

# --- constants, each with its source ----------------------------------------

#: Dell product page (read 2026-12-19): "48x RJ45 10M/100M/1G auto-sensing ports".
COPPER_PORTS = 48
COPPER_GBPS = 1
#: Dell product page (read 2026-12-19): "4x 10G SFP+ ports".
FIBRE_PORTS = 4
FIBRE_GBPS = 10
#: Dell product page (read 2026-12-19): "2 integrated rear 100GbE QSFP28 uplink ports".
UPLINK_PORTS = 2
UPLINK_GBPS = 100
#: Dell product page (read 2026-12-19): "Switch fabric capacity (full duplex): 576Gbps".
FABRIC_GBPS = 576
#: Dell product page (read 2026-12-19): "Forwarding rate: 800Mpps".
FORWARD_MPPS = 800
#: Dell comparison page (read 2026-12-19), S3248T-ON row: "288 Gbps", "400 Mpps".
COMPARISON_CAPACITY_GBPS = 288
COMPARISON_MPPS = 400
#: Dell comparison page (read 2026-12-19): "8 MB", "2.38 us", Trident3-X3.
BUFFER_MB = 8
LATENCY_US = 2.38
#: Dell product page (read 2026-12-19): "Power consumption max (watts): 212".
MAX_WATTS = 212
#: Dell product page (read 2026-12-19): "Maximum thermal output (BTU/hr): 349.06".
MAX_BTU_PER_HOUR = 349.06
#: Dell product page (read 2026-12-19): "550W AC hot swappable".
PSU_WATTS = 550
#: Physical constant: 1 W = 3.412142 BTU/h.
BTU_PER_HOUR_PER_WATT = 3.412142
#: Ethernet: a minimum frame is 64 bytes and occupies 84 on the wire (8 of
#: preamble, 12 of inter-frame gap), IEEE 802.3.
MIN_FRAME_BYTES = 64
WIRE_OVERHEAD_BYTES = 20

PRODUCT_PAGE_NOTE = "Dell S3248T-ON product page, US (read 2026-12-19)"
COMPARISON_PAGE_NOTE = "Dell data-centre switches comparison page (read 2026-12-19)"


class ForwardingFigure(NamedTuple):
    """One of Dell's forwarding-rate figures, as printed, and where."""

    mpps: int
    printed: str
    source: str


#: Two figures for one switch. Carried, not resolved.
FORWARDING_FIGURES = (
    ForwardingFigure(FORWARD_MPPS, "800Mpps", PRODUCT_PAGE_NOTE),
    ForwardingFigure(COMPARISON_MPPS, "400 Mpps", COMPARISON_PAGE_NOTE),
)


# --- ports and packets -------------------------------------------------------


def port_sum_gbps() -> int:
    """Every port at full rate, one direction: 48 x 1 + 4 x 10 + 2 x 100."""
    return (COPPER_PORTS * COPPER_GBPS + FIBRE_PORTS * FIBRE_GBPS
            + UPLINK_PORTS * UPLINK_GBPS)


def line_rate_mpps(gbps: float, frame_bytes: int = MIN_FRAME_BYTES) -> float:
    """Frames per second, in millions, that ``gbps`` of Ethernet carries at
    one frame size: bits per second over (frame + 20 bytes of preamble and
    gap) x 8. The twin's arithmetic."""
    return gbps * 1e9 / ((frame_bytes + WIRE_OVERHEAD_BYTES) * 8) / 1e6


def min_frame_mpps() -> float:
    """The port sum in minimum-size frames."""
    return line_rate_mpps(port_sum_gbps())


def frame_bytes_at(mpps: float, gbps: float | None = None) -> float:
    """The frame size at which ``mpps`` is exactly line rate for ``gbps``
    (default the port sum)."""
    gbps = port_sum_gbps() if gbps is None else gbps
    return gbps * 1e9 / (mpps * 1e6 * 8) - WIRE_OVERHEAD_BYTES


def downlink_gbps() -> int:
    return COPPER_PORTS * COPPER_GBPS


def uplink_gbps(uplinks: int = UPLINK_PORTS) -> int:
    return uplinks * UPLINK_GBPS


def oversubscription() -> float:
    """Copper over uplink: 48 / 200 = 0.24. Under 1 means the uplinks could
    carry every copper port at full rate four times over."""
    return downlink_gbps() / uplink_gbps()


# --- power -------------------------------------------------------------------


def psu_load(n_supplies: int, watts: float = MAX_WATTS) -> float:
    """Fraction of each supply's rating used when ``n_supplies`` share
    ``watts`` evenly. With no supply there is no load."""
    assert 0 <= n_supplies <= 2
    return watts / (PSU_WATTS * n_supplies) if n_supplies else 0.0


def btu_from_watts(watts: float = MAX_WATTS) -> float:
    return watts * BTU_PER_HOUR_PER_WATT


def watts_from_btu(btu: float = MAX_BTU_PER_HOUR) -> float:
    return btu / BTU_PER_HOUR_PER_WATT


# --- how many racks one switch manages (illustrative) ------------------------


class RackMgmt(NamedTuple):
    """The management endpoints of one rack. Illustrative defaults; every
    field is an input, none is a Dell figure."""

    servers: int = 8            # one iDRAC port each
    second_bmc: bool = False    # a second management port per server
    fabric_switches: int = 2    # data-fabric switches, one management port each
    pdus: int = 2               # rack PDUs with a network card
    controllers: int = 1        # rack controller or CDU


DEFAULT_RACK = RackMgmt()


def endpoints(rack: RackMgmt = DEFAULT_RACK) -> int:
    """Management ports one rack needs."""
    return (rack.servers * (2 if rack.second_bmc else 1)
            + rack.fabric_switches + rack.pdus + rack.controllers)


def racks_per_switch(rack: RackMgmt = DEFAULT_RACK, ports: int = COPPER_PORTS) -> int:
    """Whole racks one switch's copper ports cover."""
    per = endpoints(rack)
    return ports // per if per else 0


def ports_used(rack: RackMgmt = DEFAULT_RACK) -> int:
    return racks_per_switch(rack) * endpoints(rack)


def ports_spare(rack: RackMgmt = DEFAULT_RACK) -> int:
    return COPPER_PORTS - ports_used(rack)


class Build(NamedTuple):
    """One way to cable the row. ``id`` is the scenario id; the default
    trace is ``one-port-per-server``."""

    id: str
    name: str
    rack: RackMgmt
    note: str


BUILDS = (
    Build("one-port-per-server", "One iDRAC port per server", DEFAULT_RACK,
          "The default trace. 13 management ports a rack."),
    Build("second-bmc-port", "A second management port per server",
          DEFAULT_RACK._replace(second_bmc=True),
          "A DPU's own BMC, or a second port kept as a fallback: 21 ports a rack."),
)
BUILD_BY_ID = {b.id: b for b in BUILDS}
DEFAULT_BUILD = BUILDS[0]
