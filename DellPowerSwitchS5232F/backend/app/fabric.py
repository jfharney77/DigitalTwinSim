"""The S5232F-ON as a spine: how many leaves its ports hold, what losing a
spine costs a leaf, and how long its buffer lasts, as pure arithmetic.

Every number the twin shows comes from a function here or from a constant
here that names where it was read. Nothing is rounded before it is used.

Read on 2026-12-19 (ordinary public access to dell.com):

* Dell's data-centre switches comparison page, S5232F-ON row: "32x 100 GbE
  QSFP28, 2x 10 GbE SFP+", Broadcom Trident3-X7, "3.2 Tbps", "2.4 Bpps",
  "32 MB", "877 ns". S5248F-ON row (the leaf this twin puts under it):
  "48x 25 GbE SFP28, 4x 100 GbE QSFP28, 2x 200 GbE QSFP28-DD".
* Dell's S5232F-ON product page (US): "32-port 100GbE multi-rate
  spine/leaf switch", "1RU Fixed ports", "4.8 Bpps", 100-240 VAC, 0 to 45 C,
  10 to 85% RH, Contact Sales.
* Dell's S Series 25/100GbE overview page (US): "S5296F-ON & S5232F-ON:
  4.8 Bpps". The same page for Canada: "S5296F-ON & S5232F-ON: 1.5 Bpps".

Not re-read: Dell's S5200-ON specification sheet refused this project's
request (HTTP 403, 2026-12-19). Its figures are carried as quoted in the
DCI-232 spec, whose author read the sheet on 2026-12-12: 360 W typical,
635 W maximum, two AC supplies, four fan modules, either airflow direction.
They are labelled "quoted, not re-read" wherever they appear.

Dell prints three packet rates for this switch and this module resolves
none of them. The leaf design (every leaf an S5248F-ON with all four QSFP28
ports as uplinks, in VLT pairs) is the twin's illustration, and the share
of the buffer one congested port may take is an estimate.
"""

from __future__ import annotations

from typing import NamedTuple

# --- constants, each with its source ----------------------------------------

#: Dell comparison page (read 2026-12-19): "32x 100 GbE QSFP28, 2x 10 GbE SFP+".
SPINE_PORTS = 32
PORT_GBPS = 100
SFP_PORTS = 2
SFP_GBPS = 10
#: Dell comparison page (read 2026-12-19): switch capacity "3.2 Tbps".
CAPACITY_GBPS = 3_200
#: Dell comparison page (read 2026-12-19): buffer "32 MB", latency "877 ns".
BUFFER_MB = 32
LATENCY_NS = 877
#: Dell comparison page (read 2026-12-19), S5248F-ON row: "48x 25 GbE SFP28,
#: 4x 100 GbE QSFP28, 2x 200 GbE QSFP28-DD".
LEAF_SERVER_PORTS = 48
LEAF_SERVER_GBPS = 25
LEAF_UPLINKS = 4
LEAF_PEER_PORTS = 2
LEAF_PEER_GBPS = 200
#: Dell S5200-ON spec sheet as quoted in DCI-232; not re-read (403).
TYPICAL_WATTS = 360
MAX_WATTS = 635
#: Estimate, not a Dell figure: the share of the shared buffer one congested
#: queue may take under a dynamic threshold. Dell gives only the total.
BUFFER_SHARE_ESTIMATE = 0.5
#: Ethernet: a minimum frame is 64 bytes and occupies 84 on the wire (8 of
#: preamble, 12 of inter-frame gap), IEEE 802.3.
MIN_FRAME_BYTES = 64
WIRE_OVERHEAD_BYTES = 20

QUOTED_NOTE = (
    "Dell S5200-ON specification sheet as quoted in the DCI-232 spec (read by its "
    "author on 2026-12-12). The sheet refused this project's request on 2026-12-19 "
    "(HTTP 403), so these are quoted, not re-read."
)


class ForwardingFigure(NamedTuple):
    """One of Dell's packet-rate figures, as printed, and where."""

    bpps: float
    printed: str
    source: str


#: Three figures for one switch. Carried, not resolved.
FORWARDING_FIGURES = (
    ForwardingFigure(
        4.8, "4.8 Bpps",
        "Dell S5232F-ON product page and S Series overview page, US (read 2026-12-19)",
    ),
    ForwardingFigure(
        2.4, "2.4 Bpps",
        "Dell data-centre switches comparison page (read 2026-12-19); the S5200-ON "
        "spec sheet gives the same as quoted in DCI-232",
    ),
    ForwardingFigure(
        1.5, "1.5 Bpps",
        "Dell S Series 25/100GbE overview page, Canada (read 2026-12-19)",
    ),
)


# --- how many leaves, and what one spine is worth ---------------------------


def links_per_leaf_per_spine(spines: int, uplinks_per_leaf: int = LEAF_UPLINKS) -> int:
    """A leaf spreads its uplinks evenly over the spines."""
    assert spines >= 1 and uplinks_per_leaf % spines == 0, "uplinks do not spread evenly"
    return uplinks_per_leaf // spines


def max_leaves(
    spines: int, uplinks_per_leaf: int = LEAF_UPLINKS, ports_per_spine: int = SPINE_PORTS,
) -> int:
    """Leaves a spine layer holds: each spine gives every leaf
    ``uplinks_per_leaf / spines`` ports, so its port count over that."""
    return ports_per_spine // links_per_leaf_per_spine(spines, uplinks_per_leaf)


def leaf_down_gbps() -> int:
    return LEAF_SERVER_PORTS * LEAF_SERVER_GBPS


def leaf_up_gbps(spines: int, spines_up: int | None = None) -> int:
    """Gb/s one leaf has to the spines that are up."""
    spines_up = spines if spines_up is None else spines_up
    assert 0 <= spines_up <= spines
    return links_per_leaf_per_spine(spines) * spines_up * PORT_GBPS


def ratio(down_gbps: float, up_gbps: float) -> float:
    """Oversubscription: server-facing over spine-facing. No uplink, no ratio."""
    return down_gbps / up_gbps if up_gbps else 0.0


def ratio_after_loss(spines: int, lost: int = 1) -> float:
    """A leaf's ratio with ``lost`` spines away."""
    return ratio(leaf_down_gbps(), leaf_up_gbps(spines, spines - lost))


def share_lost(spines: int) -> float:
    """The fraction of a leaf's uplink one spine carries."""
    return 1 / spines


def server_ports(leaves: int) -> int:
    return leaves * LEAF_SERVER_PORTS


def paths_per_server(spines_up: int, links: int, leaves_per_server: int = 2) -> int:
    """Leaf-to-spine links a dual-homed server's traffic can leave on."""
    return leaves_per_server * links * spines_up


def spine_watts(spines: int, each: int = TYPICAL_WATTS) -> int:
    return spines * each


class Design(NamedTuple):
    """One row of the table: a number of spines and what follows."""

    spines: int
    links: int
    leaves: int
    pairs: int
    server_ports: int
    ratio: float
    up_gbps_one_down: int
    ratio_one_down: float
    share_lost_pct: float
    typical_watts: int


def design(spines: int) -> Design:
    leaves = max_leaves(spines)
    return Design(
        spines=spines,
        links=links_per_leaf_per_spine(spines),
        leaves=leaves,
        pairs=leaves // 2,
        server_ports=server_ports(leaves),
        ratio=ratio(leaf_down_gbps(), leaf_up_gbps(spines)),
        up_gbps_one_down=leaf_up_gbps(spines, spines - 1),
        ratio_one_down=ratio_after_loss(spines),
        share_lost_pct=100 * share_lost(spines),
        typical_watts=spine_watts(spines),
    )


#: The designs the table shows. One spine is there for contrast.
DESIGN_SPINES = (1, 2, 4)


# --- packets -----------------------------------------------------------------


def port_sum_gbps() -> int:
    """Every port at full rate, one direction: 32 x 100 + 2 x 10."""
    return SPINE_PORTS * PORT_GBPS + SFP_PORTS * SFP_GBPS


def line_rate_bpps(gbps: float = CAPACITY_GBPS, frame_bytes: float = MIN_FRAME_BYTES) -> float:
    """Billions of frames a second that ``gbps`` carries at one frame size."""
    return gbps * 1e9 / ((frame_bytes + WIRE_OVERHEAD_BYTES) * 8) / 1e9


def frame_bytes_at(bpps: float, gbps: float = CAPACITY_GBPS) -> float:
    """The frame size at which ``bpps`` is exactly line rate for ``gbps``."""
    return gbps * 1e9 / (bpps * 1e9 * 8) - WIRE_OVERHEAD_BYTES


# --- the buffer --------------------------------------------------------------


def incast_ms(
    buffer_mb: float = BUFFER_MB,
    share: float = BUFFER_SHARE_ESTIMATE,
    senders: int = 4,
    port_gbps: float = PORT_GBPS,
) -> float:
    """Milliseconds ``senders`` ports at full rate into one port of the same
    speed take to fill ``share`` of the buffer (decimal megabytes). The port
    drains one sender's worth, so the queue grows at (senders - 1) x rate."""
    assert senders >= 2 and 0 < share <= 1
    bits = buffer_mb * 1e6 * 8 * share
    return bits / ((senders - 1) * port_gbps * 1e9) * 1e3
