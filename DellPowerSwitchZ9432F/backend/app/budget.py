"""The Z9432F-ON's budgets: optics against airflow, power, fans, forwarding.

Every number the twin shows comes from a function here or from a constant
here that names where it was read. Nothing is rounded before it is used; the
models and the page round for display. This module is pure arithmetic.

Read on 2026-12-18 (ordinary public access to dell.com):

* Dell's data-centre switches comparison page, PowerSwitch Z9432F-ON row:
  "32x 400 GbE QSFP56-DD, 2x 10 GbE SFP+", Broadcom Trident4-X11, switch
  capacity "12.8 Tbps", forwarding capacity "5.2 Bpps", buffer "132 MB". The
  row prints no latency.
* Dell's Z9432F-ON product page (US): "1RU Fixed ports", "Up to 5.2 Bpps",
  100-240 VAC 50/60 Hz, 0 to 45 C, 5 to 90% RH, Contact Sales (no price).
* Dell's Z-series overview pages (US and Canada): the same four figures.

Not re-read: Dell's Z9432F-ON specification sheet and its installation guide
both refused this project's request (HTTP 403, 2026-12-18). Their figures
are carried as quoted in the DCI-387 spec, whose author read the sheet on
2026-12-17 and a stored copy of the guide, and are labelled "quoted, not
re-read" wherever they appear:

* "Up to 15W optics in all QSFP56-DD ports";
* "Up to four ports of 20W optics when airflow is in the IO/PSU direction";
* installation guide: "Reverse airflow switches do not support high-power
  cables or optics";
* 1,404 W maximum, 900 W typical; two hot-swap supplies, 1+1; "the 100-127V
  lowline solution is non-redundant"; seven hot-swap fans, 6+1.

Never read by anybody on this project: the reverse-airflow threshold as a
number, which four ports may take 20 W, the wattage of one supply, any
optic's power class, and how Dell counts 5.2 Bpps. Each is an open question
here, not a constant.
"""

from __future__ import annotations

from typing import NamedTuple, Sequence

# --- constants, each with its source ----------------------------------------

#: Dell comparison page (read 2026-12-18): "32x 400 GbE QSFP56-DD, 2x 10 GbE SFP+".
QSFP_DD_PORTS = 32
QSFP_DD_GBPS = 400
SFP_PLUS_PORTS = 2
SFP_PLUS_GBPS = 10
#: Dell comparison page (read 2026-12-18): switch capacity "12.8 Tbps".
PUBLISHED_CAPACITY_GBPS = 12_800
#: Dell comparison page, product page and Z-series pages (read 2026-12-18).
FORWARDING_BPPS = 5.2
#: Dell comparison page (read 2026-12-18): buffer size "132 MB".
BUFFER_MB = 132
#: Dell comparison page (read 2026-12-18).
SWITCH_CHIP = "Broadcom Trident4-X11"

#: Dell Z9432F-ON spec sheet as quoted in DCI-387; not re-read (403).
ALL_PORT_WATTS = 15
HIGH_POWER_WATTS = 20
HIGH_POWER_PORTS = 4
MAX_WATTS = 1_404
TYPICAL_WATTS = 900
FANS = 7
FANS_NEEDED = 6
SUPPLIES = 2

#: Physical constant: 1 W = 3.412142 BTU/h.
BTU_PER_HOUR_PER_WATT = 3.412142
#: Ethernet (IEEE 802.3): every frame carries 8 bytes of preamble and 12 of
#: inter-frame gap on the wire; the smallest frame is 64 bytes.
FRAME_OVERHEAD_BYTES = 20
MIN_FRAME_BYTES = 64

#: Airflow directions, as Dell names them (quoted): I/O to PSU is the normal
#: direction, PSU to I/O the reverse.
NORMAL = "io-to-psu"
REVERSE = "psu-to-io"
AIRFLOWS = (NORMAL, REVERSE)

#: Input voltage bands (quoted): 200-240 V keeps the two supplies 1+1;
#: 100-127 V is "non-redundant".
HIGH_LINE = "200-240"
LOW_LINE = "100-127"
LINES = (HIGH_LINE, LOW_LINE)

#: Verdicts of the port check.
FITS = "fits"                  # at or under 15 W, normal airflow
FITS_HIGH = "fits-high-power"  # over 15 W, one of the four 20 W ports, normal airflow
TO_CONFIRM = "to-confirm"      # at or under 15 W, reverse airflow: threshold not published
REJECTED = "rejected"
EMPTY = "empty"
VERDICTS = (FITS, FITS_HIGH, TO_CONFIRM, REJECTED, EMPTY)

#: Why a port was refused.
OVER_20 = "over 20 W: above every ceiling Dell states"
FIFTH = "a fifth optic over 15 W: Dell allows four"
REVERSE_HIGH = "over 15 W on reverse airflow: Dell allows no high-power optic"


class PortCheck(NamedTuple):
    """One QSFP56-DD cage, its optic's watts, and whether the build takes it."""

    port: int        # 1..32
    watts: int       # the optic's class in watts; 0 is an empty cage
    ceiling: int     # the most this cage may hold in this build
    verdict: str
    reason: str      # empty unless rejected


def check_ports(port_watts: Sequence[int], airflow: str = NORMAL) -> list[PortCheck]:
    """Check every cage's optic against Dell's two sentences.

    Normal airflow: every port may hold up to 15 W, and up to four ports may
    hold more than 15 W and at most 20 W. Dell's sheet (as quoted) does not
    say which four, so the twin lets any four: the first four in port order.

    Reverse airflow: nothing over 15 W, because the 20 W allowance is stated
    for the I/O-to-PSU direction only. Optics at or under 15 W are marked
    ``to-confirm``: the sheet's all-port line covers them, but the
    installation guide refuses "high-power" optics on reverse airflow
    without giving the threshold, which may be lower than 15 W.
    """
    assert airflow in AIRFLOWS
    assert len(port_watts) == QSFP_DD_PORTS
    checks = []
    high_used = 0
    for i, w in enumerate(port_watts):
        assert w >= 0
        port = i + 1
        if w == 0:
            checks.append(PortCheck(port, 0, ALL_PORT_WATTS, EMPTY, ""))
        elif w > HIGH_POWER_WATTS:
            checks.append(PortCheck(port, w, ALL_PORT_WATTS, REJECTED, OVER_20))
        elif w > ALL_PORT_WATTS:
            if airflow == REVERSE:
                checks.append(PortCheck(port, w, ALL_PORT_WATTS, REJECTED, REVERSE_HIGH))
            elif high_used >= HIGH_POWER_PORTS:
                checks.append(PortCheck(port, w, ALL_PORT_WATTS, REJECTED, FIFTH))
            else:
                high_used += 1
                checks.append(PortCheck(port, w, HIGH_POWER_WATTS, FITS_HIGH, ""))
        else:
            verdict = FITS if airflow == NORMAL else TO_CONFIRM
            checks.append(PortCheck(port, w, ALL_PORT_WATTS, verdict, ""))
    return checks


def accepted(check: PortCheck) -> bool:
    """True when the build powers this optic."""
    return check.verdict in (FITS, FITS_HIGH, TO_CONFIRM)


def optics_watts(checks: Sequence[PortCheck]) -> int:
    """The optics ledger: the sum of every accepted optic's class watts."""
    return sum(c.watts for c in checks if accepted(c))


def over_budget(checks: Sequence[PortCheck]) -> int:
    """Optics the build refuses. The hero counter."""
    return sum(c.verdict == REJECTED for c in checks)


def to_confirm(checks: Sequence[PortCheck]) -> int:
    return sum(c.verdict == TO_CONFIRM for c in checks)


def high_power_used(checks: Sequence[PortCheck]) -> int:
    return sum(c.verdict == FITS_HIGH for c in checks)


def high_power_allowed(airflow: str) -> int:
    """Ports that may hold more than 15 W: four on normal airflow, none on
    reverse."""
    assert airflow in AIRFLOWS
    return HIGH_POWER_PORTS if airflow == NORMAL else 0


def optics_ceiling_watts(airflow: str = NORMAL) -> int:
    """Every port at the most Dell's sentences allow: 4 x 20 + 28 x 15 = 500
    on normal airflow, 32 x 15 = 480 on reverse (an upper bound there, since
    the reverse threshold was not read)."""
    high = high_power_allowed(airflow)
    return high * HIGH_POWER_WATTS + (QSFP_DD_PORTS - high) * ALL_PORT_WATTS


def all_ports_at_15_watts() -> int:
    """32 x 15 = 480 W: the all-port ceiling with no 20 W port used."""
    return QSFP_DD_PORTS * ALL_PORT_WATTS


def optics_share_of_max(optics: float) -> float:
    """Optics watts as a fraction of Dell's maximum draw."""
    return optics / MAX_WATTS


def chassis_peak_estimate_watts(optics_assumed: float) -> float:
    """What the box without optics would peak at IF Dell's 1,404 W maximum
    includes ``optics_assumed`` watts of optics. An estimate: the sheet (as
    quoted) does not say what its maximum assumes."""
    return MAX_WATTS - optics_assumed


# --- supplies and fans --------------------------------------------------------


def supplies_redundant(line: str) -> bool:
    """Dell (quoted): 1+1 on 200-240 V, "non-redundant" on 100-127 V."""
    assert line in LINES
    return line == HIGH_LINE


def survives_one_supply_loss(line: str) -> bool:
    """The twin's reading of "non-redundant": at the build's full optics
    load, one supply on low line does not carry the switch. Dell does not
    publish the supply's wattage, so this is the stated rule and not a sum."""
    return supplies_redundant(line)


def cooling_within_rating(fans_ok: int) -> bool:
    """Dell (quoted): 6+1. Six of seven fans is inside the rating."""
    assert 0 <= fans_ok <= FANS
    return fans_ok >= FANS_NEEDED


def max_btu_per_hour() -> float:
    """1,404 W as heat: watts x 3.412142. The twin's arithmetic."""
    return MAX_WATTS * BTU_PER_HOUR_PER_WATT


def amps_at(volts: float, watts: float = MAX_WATTS) -> float:
    """Watts over volts, no power factor assumed. The twin's arithmetic."""
    return watts / volts


# --- forwarding ---------------------------------------------------------------


def port_sum_gbps() -> int:
    """The 32 QSFP56-DD ports at full rate, one direction: 32 x 400."""
    return QSFP_DD_PORTS * QSFP_DD_GBPS


def pps_per_port_mpps(directions: int = 1) -> float:
    """5.2 Bpps shared evenly by 32 ports, in millions per second. With
    ``directions=1`` the figure is read as packets one way across all
    ports (162.5); with 2 it is read as counting both ways (81.25). Dell's
    pages do not say which. The two SFP+ ports are left out: at 10 GbE they
    carry under 0.6% of the box's packets."""
    assert directions in (1, 2)
    return FORWARDING_BPPS * 1e9 / QSFP_DD_PORTS / directions / 1e6


def line_rate_mpps(gbps: float, frame_bytes: float = MIN_FRAME_BYTES) -> float:
    """Frames per second, in millions, that ``gbps`` of Ethernet carries at
    ``frame_bytes`` per frame: bits per second over (frame + 20) x 8."""
    return gbps * 1e9 / ((frame_bytes + FRAME_OVERHEAD_BYTES) * 8) / 1e6


def line_rate_floor_bytes(directions: int = 1) -> float:
    """The smallest frame at which a 400 GbE port's line rate needs no more
    packets per second than its even share of 5.2 Bpps:
    400e9 / (8 x pps) - 20. An estimate, because the share is."""
    pps = pps_per_port_mpps(directions) * 1e6
    return QSFP_DD_GBPS * 1e9 / (8 * pps) - FRAME_OVERHEAD_BYTES


def box_line_rate_bpps(frame_bytes: float = MIN_FRAME_BYTES) -> float:
    """Billions of frames per second all 32 ports carry at line rate, one
    direction, at ``frame_bytes``."""
    return QSFP_DD_PORTS * line_rate_mpps(QSFP_DD_GBPS, frame_bytes) / 1e3


def buffer_per_port_mb() -> float:
    """The buffer split evenly over the 32 ports. The real buffer is shared;
    this is the share a port would have if it were split."""
    return BUFFER_MB / QSFP_DD_PORTS


def buffer_per_port_us() -> float:
    """Microseconds a 400 GbE port takes to drain its even share of the
    buffer (decimal megabytes): share x 8 / rate."""
    return buffer_per_port_mb() * 1e6 * 8 / (QSFP_DD_GBPS * 1e9) * 1e6


# --- the builds ---------------------------------------------------------------

#: Illustrative optic classes, by watts only. No Dell part is named: Dell's
#: optics sheet was not read, so the twin does not say which transceiver
#: draws what.
LOW_OPTIC = ALL_PORT_WATTS     # an optic at the all-port ceiling
HIGH_OPTIC = HIGH_POWER_WATTS  # an optic at the four-port ceiling


def port_map(high_power_optics: int) -> tuple[int, ...]:
    """A full faceplate: the first ``high_power_optics`` ports hold 20 W
    optics and the rest hold 15 W optics. Illustrative."""
    assert 0 <= high_power_optics <= QSFP_DD_PORTS
    return (HIGH_OPTIC,) * high_power_optics + (LOW_OPTIC,) * (QSFP_DD_PORTS - high_power_optics)


class Build(NamedTuple):
    """One way to install and fill the switch. ``id`` is the scenario id;
    the default trace is ``normal-airflow``."""

    id: str
    name: str
    airflow: str
    line: str
    port_watts: tuple[int, ...]
    fans_failed: int
    note: str


BUILDS = (
    Build("normal-airflow", "I/O-to-PSU airflow, four 20 W optics, 200 to 240 V",
          NORMAL, HIGH_LINE, port_map(4), 1,
          "The default trace. Every port at the most Dell allows: 4 x 20 + 28 x 15 W."),
    Build("reverse-airflow", "PSU-to-I/O airflow, the same optics",
          REVERSE, HIGH_LINE, port_map(4), 1,
          "The four 20 W optics are refused. The reverse threshold was not read, "
          "so the 28 others are marked to confirm."),
    Build("fifth-20w-optic", "I/O-to-PSU airflow, five 20 W optics",
          NORMAL, HIGH_LINE, port_map(5), 1,
          "Dell allows four ports over 15 W. The fifth is refused."),
    Build("low-line", "I/O-to-PSU airflow on 100 to 127 V",
          NORMAL, LOW_LINE, port_map(4), 1,
          "Dell: non-redundant on low line. Pulling one supply powers the switch off."),
    Build("second-fan-fault", "I/O-to-PSU airflow, two fans fail",
          NORMAL, HIGH_LINE, port_map(4), 2,
          "Dell states 6+1. Five of seven fans is outside it; what the switch "
          "then does was not read."),
)
BUILD_BY_ID = {b.id: b for b in BUILDS}
DEFAULT_BUILD = BUILD_BY_ID["normal-airflow"]
