"""Pure engine for one PowerSwitch Z9432F-ON, a 1U 400 GbE spine.

``simulate()`` returns the deterministic trace of one switch from dark to
service: AC on, the network OS, the check of 32 plugged optics against the
rule its airflow sets, links, traffic, a fan failure and a pulled supply.
Same purity rule as every other twin in this repo: no FastAPI, no IO, no
timers.

The one idea is a power budget a reader can add up from the faceplate. Dell
allows 15 W in every QSFP56-DD port and four ports of 20 W, but only when
the air enters at the ports. 4 x 20 + 28 x 15 = 500 W of optics in a box
whose maximum is 1,404 W. Turn the fans round and the same four optics are
refused. Every counter comes from ``app.budget.check_ports`` and from what
is powered; nothing is typed in.

The other builds (``simulate(build_id)``) are the same story on reverse
airflow, with a fifth 20 W optic, on a 100 to 127 V feed, or with a second
fan failing. The default trace does not change when one is asked for.

Sourced, quoted and illustrative figures are split in ``app/budget.py`` and
the README. Illustrative here: the optics' classes and where they sit, the
order of events, and every elapsed time.
"""

from __future__ import annotations

from .budget import (
    ALL_PORT_WATTS,
    BUFFER_MB,
    BUILD_BY_ID,
    BUILDS,
    DEFAULT_BUILD,
    FANS,
    FANS_NEEDED,
    FORWARDING_BPPS,
    HIGH_POWER_PORTS,
    HIGH_POWER_WATTS,
    MAX_WATTS,
    MIN_FRAME_BYTES,
    NORMAL,
    PUBLISHED_CAPACITY_GBPS,
    QSFP_DD_GBPS,
    QSFP_DD_PORTS,
    REJECTED,
    REVERSE,
    FITS_HIGH,
    HIGH_LINE,
    SFP_PLUS_PORTS,
    SUPPLIES,
    SWITCH_CHIP,
    TYPICAL_WATTS,
    Build,
    accepted,
    all_ports_at_15_watts,
    amps_at,
    box_line_rate_bpps,
    buffer_per_port_mb,
    buffer_per_port_us,
    chassis_peak_estimate_watts,
    check_ports,
    cooling_within_rating,
    high_power_allowed,
    line_rate_floor_bytes,
    line_rate_mpps,
    max_btu_per_hour,
    optics_ceiling_watts,
    optics_share_of_max,
    over_budget,
    port_sum_gbps,
    pps_per_port_mpps,
    supplies_redundant,
    survives_one_supply_loss,
    to_confirm,
)
from .leveling import L
from .models import (
    Arithmetic,
    BuildRow,
    CeilingCase,
    Forwarding,
    PortOptic,
    PowerBand,
    SwitchState,
)

PHASES = (
    "off", "standby", "boot", "optics", "links", "traffic", "fanfault", "psufault", "steady",
)

FAN_IDS = tuple(f"fan-{i}" for i in range(1, FANS + 1))
PSU_IDS = ("psu-1", "psu-2")
AIR_IDS = ("io-side-air", "psu-side-air")
#: Illustrative: which module fails. The trace's fan faults take the middle
#: fan first, then its neighbour; the pulled supply is the second.
FAILED_FANS = ("fan-4", "fan-5")
PULLED_SUPPLY = "psu-2"

QUOTED = (
    "Dell Z9432F-ON specification sheet and installation guide as quoted in the "
    "DCI-387 spec (the sheet read by its author on 2026-12-17). Both refused this "
    "project's request on 2026-12-18 (HTTP 403), so these are quoted, not re-read."
)
CHASSIS_ASSUMPTION = (
    "Estimate. It assumes Dell's 1,404 W maximum includes the optics in the row. "
    "The sheet, as quoted, does not say what its maximum assumes."
)
REVERSE_THRESHOLD = (
    "Dell: no high-power optics on reverse airflow. The threshold in watts was not "
    "read; the twin refuses optics over 15 W and marks the rest to confirm."
)
WHICH_FOUR = (
    "Dell's sheet, as quoted, does not say which four ports may hold 20 W. The twin "
    "lets any four: the first four in port order."
)
FORWARDING_ASSUMPTION = (
    "5.2 Bpps is Dell's. Everything else in this block is the twin's arithmetic: an "
    "even share over 32 ports, 20 bytes of preamble and gap per frame, and two "
    "readings of whether the figure counts one direction or both."
)


def watts_text(w: float) -> str:
    return f"{w:,.0f} W"


# --- the counters ------------------------------------------------------------


def _counters(
    build: Build,
    *,
    power: bool,
    nos: bool,
    checked: bool,
    links: bool,
    supplies_ok: int,
    fans_ok: int,
) -> dict:
    """Every counter of one step, from the build, whether the switch has
    power, whether the optics have been checked and whether links are up."""
    checks = check_ports(build.port_watts, build.airflow)
    reverse = check_ports(build.port_watts, REVERSE)
    optics = []
    for c in checks:
        powered = power and nos and checked and accepted(c)
        optics.append(PortOptic(
            port=c.port, watts=c.watts, ceiling_watts=c.ceiling, verdict=c.verdict,
            reason=c.reason if checked else "", checked=checked,
            powered=powered, link_up=powered and links,
        ))
    up = sum(o.link_up for o in optics)
    return dict(
        airflow=build.airflow,
        line_voltage=build.line,
        switch_on=power,
        nos_up=power and nos,
        supplies_ok=supplies_ok,
        supplies_redundant=supplies_ok == SUPPLIES and supplies_redundant(build.line),
        fans_ok=fans_ok,
        cooling_within_rating=(not power) or cooling_within_rating(fans_ok),
        port_optics=optics,
        optics_plugged=sum(c.watts > 0 for c in checks),
        optics_watts=sum(o.watts for o in optics if o.powered),
        optics_asked_watts=sum(c.watts for c in checks),
        optics_ceiling_watts=optics_ceiling_watts(build.airflow),
        high_power_ports_used=sum(c.verdict == FITS_HIGH for c in checks) if checked else 0,
        high_power_ports_allowed=high_power_allowed(build.airflow),
        rejected_optics=[c.port for c in checks if c.verdict == REJECTED] if checked else [],
        optics_over_budget=over_budget(checks) if checked else 0,
        reverse_airflow_over_budget=over_budget(reverse) if checked else 0,
        optics_to_confirm=to_confirm(checks) if checked else 0,
        links_up=up,
        link_gbps=up * QSFP_DD_GBPS,
    )


# --- the arithmetic block ----------------------------------------------------


def ceiling_cases() -> list[CeilingCase]:
    def row(i: str, name: str, text: str, watts: int, note: str) -> CeilingCase:
        return CeilingCase(
            id=i, name=name, sum=text, optics_watts=watts,
            share_of_max_percent=round(100 * optics_share_of_max(watts), 1),
            chassis_estimate_watts=round(chassis_peak_estimate_watts(watts)),
            note=note,
        )

    k = HIGH_POWER_PORTS
    return [
        row("all-15", "Every port at 15 W, either airflow",
            f"{QSFP_DD_PORTS} x {ALL_PORT_WATTS}", all_ports_at_15_watts(),
            "On reverse airflow this is an upper bound: the threshold was not read."),
        row("four-20", "Four ports at 20 W, I/O-to-PSU airflow only",
            f"{k} x {HIGH_POWER_WATTS} + {QSFP_DD_PORTS - k} x {ALL_PORT_WATTS}",
            optics_ceiling_watts(NORMAL),
            "The most Dell's two sentences allow."),
    ]


def build_rows() -> list[BuildRow]:
    rows = []
    for b in BUILDS:
        trace = simulate(b.id)
        served = next(s for s in trace if s.phase == "traffic")
        pulled = next(s for s in trace if s.phase == "psufault")
        rows.append(BuildRow(
            id=b.id, name=b.name, airflow=b.airflow, line_voltage=b.line,
            optics_asked_watts=served.optics_asked_watts,
            optics_watts=served.optics_watts,
            optics_over_budget=served.optics_over_budget,
            optics_to_confirm=served.optics_to_confirm,
            links_up=served.links_up,
            survives_supply_loss=pulled.switch_on,
            note=b.note,
        ))
    return rows


def arithmetic(build_id: str = DEFAULT_BUILD.id) -> Arithmetic:
    build = BUILD_BY_ID[build_id]
    served = next(s for s in simulate(build_id) if s.phase == "traffic")
    return Arithmetic(
        build_id=build.id,
        airflow=build.airflow,
        line_voltage=build.line,
        qsfp_dd_ports=QSFP_DD_PORTS,
        qsfp_dd_gbps=QSFP_DD_GBPS,
        sfp_plus_ports=SFP_PLUS_PORTS,
        port_sum_gbps=port_sum_gbps(),
        published_capacity_gbps=PUBLISHED_CAPACITY_GBPS,
        switch_chip=SWITCH_CHIP,
        all_port_watts=ALL_PORT_WATTS,
        high_power_watts=HIGH_POWER_WATTS,
        high_power_ports=HIGH_POWER_PORTS,
        optics_asked_watts=served.optics_asked_watts,
        optics_watts=served.optics_watts,
        optics_ceiling_watts=served.optics_ceiling_watts,
        optics_share_of_max_percent=round(100 * optics_share_of_max(served.optics_watts), 1),
        chassis_assumption=CHASSIS_ASSUMPTION,
        reverse_threshold=REVERSE_THRESHOLD,
        which_four_ports=WHICH_FOUR,
        ceilings=ceiling_cases(),
        builds=build_rows(),
        forwarding=Forwarding(
            published_bpps=FORWARDING_BPPS,
            pps_per_port_mpps=round(pps_per_port_mpps(1), 2),
            pps_per_port_both_ways_mpps=round(pps_per_port_mpps(2), 2),
            line_rate_floor_bytes=round(line_rate_floor_bytes(1), 1),
            line_rate_floor_both_ways_bytes=round(line_rate_floor_bytes(2), 1),
            min_frame_port_mpps=round(line_rate_mpps(QSFP_DD_GBPS), 1),
            min_frame_box_bpps=round(box_line_rate_bpps(), 2),
            assumption=FORWARDING_ASSUMPTION,
        ),
        buffer_mb=BUFFER_MB,
        buffer_per_port_mb=round(buffer_per_port_mb(), 3),
        buffer_per_port_us=round(buffer_per_port_us(), 1),
        power=PowerBand(
            typical_watts=TYPICAL_WATTS,
            max_watts=MAX_WATTS,
            headroom_watts=MAX_WATTS - TYPICAL_WATTS,
            computed_btu_per_hour=round(max_btu_per_hour(), 1),
            computed_amps_at_200=round(amps_at(200), 2),
            computed_amps_at_100=round(amps_at(100), 2),
            supplies=SUPPLIES,
            fans=FANS,
            fans_needed=FANS_NEEDED,
            provenance=QUOTED,
        ),
    )


# --- the trace ---------------------------------------------------------------


def _ports_text(ports: list[int]) -> str:
    """[1, 2, 3, 4] -> "ports 1 to 4"; [5] -> "port 5"."""
    if len(ports) == 1:
        return f"port {ports[0]}"
    if ports == list(range(ports[0], ports[-1] + 1)):
        return f"ports {ports[0]} to {ports[-1]}"
    return "ports " + ", ".join(str(p) for p in ports)


def _optics_step(build: Build) -> tuple[str, str]:
    """Label and description of the ``optics`` step, which differs by what
    the port check says for this build."""
    checks = check_ports(build.port_watts, build.airflow)
    high = [c.port for c in checks if c.watts > ALL_PORT_WATTS]
    refused = [c.port for c in checks if c.verdict == REJECTED]
    low_n = sum(c.watts <= ALL_PORT_WATTS for c in checks)
    asked = sum(c.watts for c in checks)
    watts = sum(c.watts for c in checks if accepted(c))
    share = 100 * optics_share_of_max(watts)
    on = QSFP_DD_PORTS - len(refused)
    hp, ap, k = HIGH_POWER_WATTS, ALL_PORT_WATTS, HIGH_POWER_PORTS
    rev_refused = over_budget(check_ports(build.port_watts, REVERSE))

    if build.airflow == REVERSE:
        label = (
            f"Reverse airflow refuses all {len(refused)} optics at {hp} W: "
            f"{watts} W on {on} ports"
        )
        text = L(
            novice=(
                f"The switch now looks at each of the 32 plug-in modules and "
                f"reads how much power it wants. Dell's rule has two parts. "
                f"Any port may hold a module of up to {ap} watts. Four ports "
                f"may hold a {hp}-watt module, but only when the air comes in "
                f"at the ports, so that those modules get the coolest air. "
                f"This switch was ordered the other way round: its ports sit "
                f"where the air leaves, already warmed by the chips and the "
                f"power supplies. So the {len(refused)} modules of {hp} watts "
                f"in {_ports_text(refused)} are refused and stay off. The "
                f"other {low_n} are powered: {low_n} times {ap} is {watts} "
                f"watts, out of the {asked} that were plugged in. One caution. "
                f"Dell's installation guide says switches with reverse "
                f"airflow do not take high-power modules, and this project "
                f"has not read where Dell draws that line. It may be below "
                f"{ap} watts. So the {low_n} powered modules are marked as "
                f"something to confirm, not as approved."
            ),
            plain=(
                f"The switch checks all 32 optics. Dell allows up to {ap} W "
                f"in any port, and {hp} W in four ports only when air enters "
                f"at the ports. This switch has reverse airflow, with the "
                f"ports at the warm end, so the {len(refused)} optics at "
                f"{hp} W in {_ports_text(refused)} are refused. The other "
                f"{low_n} are powered: {watts} W of the {asked} W plugged "
                f"in. Dell does not publish its limit for reverse airflow as "
                f"a number, so those {low_n} are marked to confirm."
            ),
            standard=(
                f"The switch checks all 32 optics. Dell (quoted, not "
                f"re-read): up to {ap} W in every QSFP56-DD port; the "
                f"allowance of {k} ports at {hp} W is stated for I/O-to-PSU "
                f"airflow only, and the installation guide says reverse "
                f"airflow switches do not support high-power optics. This "
                f"build is PSU to I/O, so the {len(refused)} optics at "
                f"{hp} W in {_ports_text(refused)} are refused: {low_n} x "
                f"{ap} = {watts} W powered of {asked} W asked. Dell gives no "
                f"number for high-power on reverse airflow in the documents "
                f"quoted, so the {low_n} optics at {ap} W are marked to "
                f"confirm: the sheet's all-port line covers them, and the "
                f"threshold may sit lower."
            ),
            technical=(
                f"Port check, PSU-to-I/O: {hp} W allowance does not apply "
                f"(I/O-to-PSU only, quoted); {_ports_text(refused)} "
                f"refused. {low_n} x {ap} W = {watts} W powered of {asked} W "
                f"asked. Reverse high-power threshold unpublished in the "
                f"quoted documents: {low_n} ports flagged to confirm."
            ),
            expert=(
                f"PSU-to-I/O: {len(refused)} x {hp} W refused, {watts}/{asked} W, "
                f"{low_n} to confirm (threshold unread)."
            ),
        )
        return label, text

    if refused:
        label = (
            f"The fifth {hp} W optic is refused: {watts} W on {on} ports"
        )
        text = L(
            novice=(
                f"The switch now looks at each of the 32 plug-in modules and "
                f"reads how much power it wants. Dell's rule has two parts. "
                f"Any port may hold a module of up to {ap} watts. Up to four "
                f"ports may hold a {hp}-watt module, when the air comes in at "
                f"the ports, as it does here. This faceplate has "
                f"{len(high)} modules of {hp} watts. The first four, in "
                f"{_ports_text(high[:k])}, are accepted. The fifth, in "
                f"{_ports_text(refused)}, is one too many: it is refused and "
                f"stays off, and that port will have no link. The switch "
                f"powers {watts} watts of modules out of the {asked} that "
                f"were plugged in. Dell does not say which four ports, so "
                f"this twin simply takes the first four it meets."
            ),
            plain=(
                f"The switch checks all 32 optics. Dell allows up to {ap} W "
                f"in any port and {hp} W in up to four, with air entering at "
                f"the ports. {len(high)} optics here are {hp} W. Four fit; "
                f"the fifth, in {_ports_text(refused)}, is refused. "
                f"{watts} W is powered of {asked} W plugged in, and one port "
                f"stays dark."
            ),
            standard=(
                f"The switch checks all 32 optics. Dell (quoted, not "
                f"re-read): up to {ap} W in every QSFP56-DD port, and up to "
                f"{k} ports of {hp} W when airflow is I/O to PSU. This build "
                f"has that airflow and {len(high)} optics at {hp} W. "
                f"{_ports_text(high[:k]).capitalize()} take theirs; the "
                f"fifth, in {_ports_text(refused)}, is refused: {k} x {hp} + "
                f"{low_n} x {ap} = {watts} W powered of {asked} W asked, "
                f"{len(refused)} refused. The sheet does not say which four "
                f"ports, so the twin lets the first four in port order."
            ),
            technical=(
                f"Port check, I/O-to-PSU: {len(high)} optics over {ap} W "
                f"against an allowance of {k}. {_ports_text(refused).capitalize()} "
                f"refused; {k} x {hp} + {low_n} x {ap} = {watts} W of "
                f"{asked} W asked. Which four ports: unpublished, first four "
                f"in port order here."
            ),
            expert=(
                f"I/O-to-PSU: {len(high)} x {hp} W vs {k} allowed; "
                f"{_ports_text(refused)} refused, {watts}/{asked} W."
            ),
        )
        return label, text

    label = (
        f"32 optics checked against the airflow: four at {hp} W fit, {watts} W in all"
    )
    text = L(
        novice=(
            f"The switch now looks at each of the 32 plug-in modules and "
            f"reads how much power it wants. Every watt a module draws "
            f"becomes heat inside a box only one rack slot tall, so Dell "
            f"sets a rule with two parts. Any port may hold a module of up "
            f"to {ap} watts. Up to four ports may hold a {hp}-watt module, "
            f"but only when the air comes in at the ports, so that those "
            f"modules get the coolest air. This switch was ordered that way. "
            f"So the four {hp}-watt modules in {_ports_text(high)} are "
            f"accepted, and so are the {low_n} modules of {ap} watts. Add "
            f"them up: four times {hp} plus {low_n} times {ap} is {watts} "
            f"watts of modules. That is about a third of the most this "
            f"switch ever draws. No module is refused. The counter beside "
            f"it shows what the same modules would meet in a switch whose "
            f"fans blow the other way: {rev_refused} refused."
        ),
        plain=(
            f"The switch checks all 32 optics. Dell allows up to {ap} W in "
            f"any port, and {hp} W in up to four ports when air enters at "
            f"the ports. This switch has that airflow, so the four optics "
            f"at {hp} W fit and so do the {low_n} at {ap} W. Together they "
            f"draw {watts} W, about {share:.0f}% of the switch's "
            f"{MAX_WATTS:,} W maximum. None is refused. With the fans "
            f"reversed, {rev_refused} would be."
        ),
        standard=(
            f"The switch checks all 32 optics. Dell (quoted, not re-read): "
            f"up to {ap} W in every QSFP56-DD port, and up to {k} ports of "
            f"{hp} W when airflow is I/O to PSU. This build has that "
            f"airflow, so the four optics at {hp} W in {_ports_text(high)} "
            f"fit and so do the {low_n} at {ap} W: {k} x {hp} + {low_n} x "
            f"{ap} = {watts} W of optics, 0 refused. That is {share:.1f}% of "
            f"the switch's {MAX_WATTS:,} W maximum, in a 1U box. The sheet "
            f"does not say which four ports; the twin lets any four. On "
            f"reverse airflow the same faceplate would have "
            f"{rev_refused} optics refused."
        ),
        technical=(
            f"Port check, I/O-to-PSU: {k} x {hp} W ({_ports_text(high)}) "
            f"within the {k}-port allowance, {low_n} x {ap} W within the "
            f"all-port ceiling (both quoted). {watts} W of optics, "
            f"{share:.1f}% of {MAX_WATTS:,} W max, 0 refused. Same map on "
            f"PSU-to-I/O: {rev_refused} refused."
        ),
        expert=(
            f"I/O-to-PSU: {k} x {hp} + {low_n} x {ap} = {watts} W, 0 refused; "
            f"PSU-to-I/O would refuse {rev_refused}."
        ),
    )
    return label, text


def simulate(build_id: str = DEFAULT_BUILD.id) -> list[SwitchState]:
    """One switch from dark to service, then a fan fault and a pulled
    supply. ``build_id`` picks the build (``app.budget.BUILDS``); the
    default is I/O-to-PSU airflow with four 20 W optics on 200 to 240 V."""
    build = BUILD_BY_ID[build_id]
    checks = check_ports(build.port_watts, build.airflow)
    normal = build.airflow == NORMAL
    high_line = build.line == HIGH_LINE
    n_high = sum(c.watts > ALL_PORT_WATTS for c in checks)
    n_low = QSFP_DD_PORTS - n_high
    refused = [c.port for c in checks if c.verdict == REJECTED]
    on = QSFP_DD_PORTS - len(refused)
    watts = sum(c.watts for c in checks if accepted(c))
    hp, ap = HIGH_POWER_WATTS, ALL_PORT_WATTS
    volts = "200 to 240 V" if high_line else "100 to 127 V"
    air_in, air_out = ("ports", "supplies") if normal else ("supplies", "ports")
    air_name = "I/O to PSU" if normal else "PSU to I/O"
    survives = survives_one_supply_loss(build.line)
    two_fans = build.fans_failed >= 2
    fans_left = FANS - build.fans_failed
    dark_note = (
        f" {_ports_text(refused).capitalize()} "
        f"{'has' if len(refused) == 1 else 'have'} no link: "
        f"{'its optic was' if len(refused) == 1 else 'their optics were'} refused."
        if refused else ""
    )
    floor = line_rate_floor_bytes(1)
    floor2 = line_rate_floor_bytes(2)
    per_port = pps_per_port_mpps(1)
    min_port = line_rate_mpps(QSFP_DD_GBPS)
    min_box = box_line_rate_bpps()
    chassis = chassis_peak_estimate_watts(all_ports_at_15_watts())
    optics_label, optics_text = _optics_step(build)

    c = lambda **kw: _counters(build, **kw)  # noqa: E731
    all_fans = list(FAN_IDS)
    fans_after_fault = [f for f in FAN_IDS if f not in FAILED_FANS[:build.fans_failed]]
    all_psus = list(PSU_IDS)
    one_psu = [p for p in PSU_IDS if p != PULLED_SUPPLY]
    air = list(AIR_IDS)
    everything = [*all_psus, *all_fans, "cpu", "asic", "ports", "sfp-ports", *air]

    t_fan = 86_400
    t_psu = t_fan + 3_600
    t_steady = t_psu + (1_800 if survives else 2_100)

    states = [
        SwitchState(
            step=0,
            phase="off",
            label=f"A 1U 400 GbE spine with air set {air_name}, dark",
            description=L(
                novice=(
                    f"This is one network switch, seen from above with its "
                    f"lid off. A switch passes data between computers; this "
                    f"one sits in the middle of a data centre and joins "
                    f"other switches together. Along its front are 32 "
                    f"sockets. Each takes a plug-in module, called an optic, "
                    f"that turns the switch's electrical signals into light "
                    f"for a fibre cable. Behind them are the main chip, a "
                    f"small computer that runs the switch, seven fans and "
                    f"two power supplies. The whole box is one rack slot "
                    f"tall. When this switch was ordered, someone chose "
                    f"which way its fans blow. Here the air comes in at the "
                    f"{air_in} and goes out at the {air_out}. That choice "
                    f"cannot be changed with a setting, and this twin is "
                    f"about what it decides. All 32 sockets already hold an "
                    f"optic: {n_high} that draw {hp} watts each and {n_low} "
                    f"that draw {ap}. Nothing has power yet."
                ),
                plain=(
                    f"One Dell spine switch, dark, drawn from above. It is "
                    f"one rack unit tall, with 32 ports at 400 gigabits per "
                    f"second, seven fans and two power supplies. Its fans "
                    f"were ordered to move air from the {air_in} to the "
                    f"{air_out}. Every port holds an optic: {n_high} at "
                    f"{hp} W and {n_low} at {ap} W. Whether the switch "
                    f"accepts them depends on that airflow."
                ),
                standard=(
                    f"A PowerSwitch Z9432F-ON sits in one rack unit, dark. "
                    f"Its face has 32 QSFP56-DD cages at 400 GbE and two "
                    f"10 GbE SFP+ ports (Dell). Behind them are the switch "
                    f"chip, a control processor, seven fan modules and two "
                    f"power supplies. This one was ordered with "
                    f"{air_name} airflow: air enters at the {air_in} and "
                    f"leaves at the {air_out}. All 32 cages hold an optic: "
                    f"{n_high} of a {hp} W class and {n_low} of a {ap} W "
                    f"class (illustrative classes; no Dell part is named). "
                    f"Whether the switch takes them depends on that airflow."
                ),
                technical=(
                    f"Z9432F-ON, 1RU, 32 x 400G QSFP56-DD + 2 x 10G SFP+ "
                    f"({SWITCH_CHIP} per Dell's comparison page), "
                    f"{air_name} airflow, dark. Cages populated: {n_high} x "
                    f"{hp} W, {n_low} x {ap} W (illustrative classes). "
                    f"{sum(build.port_watts)} W of optics "
                    f"asked."
                ),
                expert=(
                    f"Z9432F-ON, {air_name}, dark. {n_high} x {hp} W + "
                    f"{n_low} x {ap} W plugged."
                ),
            ),
            active_regions=[],
            elapsed_seconds=0,
            cycle_cost=1,
            **c(power=False, nos=False, checked=False, links=False, supplies_ok=0, fans_ok=0),
        ),
        SwitchState(
            step=1,
            phase="standby",
            label=f"AC reaches both supplies on {volts} and seven fans turn",
            description=L(
                novice=(
                    f"Mains power is connected to both power supplies, and "
                    f"the seven fans start to turn. They push air from the "
                    f"{air_in} toward the {air_out}. The supply voltage "
                    f"matters here. This room feeds the switch at "
                    f"{volts}. Dell says that on 200 to 240 volts the two "
                    f"supplies back each other up, so one can fail and the "
                    f"switch stays on. On 100 to 127 volts Dell says they "
                    f"do not. "
                    + (
                        "So this switch has a spare supply."
                        if high_line else
                        "So this switch has no spare supply, even though "
                        "two are fitted."
                    )
                    + " The optics have no power yet. These statements come "
                    "from notes on Dell's sheet, which could not be opened "
                    "today."
                ),
                plain=(
                    f"AC is connected to both supplies at {volts} and the "
                    f"seven fans start, moving air from the {air_in} to the "
                    f"{air_out}. Dell says the two supplies are redundant "
                    f"on 200 to 240 V and not on 100 to 127 V, so this "
                    f"switch {'has' if high_line else 'does not have'} a "
                    f"spare. No optic is powered yet."
                ),
                standard=(
                    f"AC reaches both supplies on a {volts} feed and the "
                    f"seven fan modules start, pushing air from the "
                    f"{air_in} toward the {air_out}. Dell's sheet (quoted, "
                    f"not re-read) calls the supplies 1+1 and says the 100 "
                    f"to 127 V arrangement is non-redundant; it does not "
                    f"give one supply's wattage. On this feed the pair is "
                    f"{'redundant' if high_line else 'not redundant'}. No "
                    f"optic is powered yet."
                ),
                technical=(
                    f"AC on both PSUs, {volts}: "
                    f"{'1+1' if high_line else 'non-redundant per Dell (quoted)'}"
                    f". 7 fan modules running, {air_name}. PSU wattage "
                    f"unpublished in the quoted sheet. Optics unpowered."
                ),
                expert=(
                    f"AC on, {volts} "
                    f"({'1+1' if high_line else 'non-redundant'}), 7 fans, "
                    f"{air_name}."
                ),
            ),
            active_regions=[*all_psus, *all_fans, *air],
            elapsed_seconds=5,
            cycle_cost=1,
            **c(power=True, nos=False, checked=False, links=False,
                supplies_ok=SUPPLIES, fans_ok=FANS),
        ),
        SwitchState(
            step=2,
            phase="boot",
            label="The switch loads its network OS",
            description=L(
                novice=(
                    "The small computer inside the switch starts its "
                    "operating system, the software that decides where "
                    "data goes. Dell sells this switch with a choice of "
                    "two. Then it wakes the main chip, the part that "
                    "actually moves the data. The 32 optics are still off. "
                    "A module of this kind starts in a low-power state and "
                    "waits to be asked what it is, and the switch has not "
                    f"asked yet. The fans keep moving air from the {air_in} "
                    f"to the {air_out}."
                ),
                plain=(
                    "The control processor boots the network operating "
                    "system and brings up the switch chip. Dell lists two "
                    "operating systems for this switch. The optics stay "
                    "off until the switch has read what each one is. Air "
                    f"still moves from the {air_in} to the {air_out}."
                ),
                standard=(
                    "The control processor loads the network OS; Dell "
                    "lists Enterprise SONiC and SmartFabric OS10 for this "
                    f"switch. The switch chip, a {SWITCH_CHIP} (Dell's "
                    "comparison page), is initialised. The cages are still "
                    "unpowered: by the QSFP-DD convention a module starts "
                    "in a low-power state and the switch reads its power "
                    "class before turning it up. The twin plays that check "
                    f"as the next step. Airflow stays {air_name}."
                ),
                technical=(
                    f"NOS boot (Enterprise SONiC or OS10 per Dell), "
                    f"{SWITCH_CHIP} initialised. QSFP-DD modules held in "
                    f"low-power mode pending the class read. {air_name}."
                ),
                expert=f"NOS up, {SWITCH_CHIP} init, modules in low power. {air_name}.",
            ),
            active_regions=[*all_psus, *all_fans, "cpu", "asic"],
            elapsed_seconds=150,
            cycle_cost=2,
            **c(power=True, nos=True, checked=False, links=False,
                supplies_ok=SUPPLIES, fans_ok=FANS),
        ),
        SwitchState(
            step=3,
            phase="optics",
            label=optics_label,
            description=optics_text,
            active_regions=["ports", *all_fans, *air],
            elapsed_seconds=180,
            cycle_cost=2,
            **c(power=True, nos=True, checked=True, links=False,
                supplies_ok=SUPPLIES, fans_ok=FANS),
        ),
        SwitchState(
            step=4,
            phase="links",
            label=f"{on} links up at 400 GbE: {on * QSFP_DD_GBPS:,} Gb/s",
            description=L(
                novice=(
                    f"Each accepted optic now lights its fibre and finds "
                    f"the switch at the other end. {on} of the 32 ports "
                    f"have a working link, each able to carry 400 gigabits "
                    f"every second. {on} times 400 is "
                    f"{on * QSFP_DD_GBPS:,}.{dark_note} With all 32 working "
                    f"the total is {port_sum_gbps():,} gigabits per second, "
                    f"which is the capacity Dell prints for this switch. "
                    f"The optics on these {on} ports are drawing "
                    f"{watts} watts between them the whole time, whether "
                    f"or not any data is moving."
                ),
                plain=(
                    f"The accepted optics bring their links up: {on} ports "
                    f"at 400 gigabits per second, {on * QSFP_DD_GBPS:,} "
                    f"Gb/s in all.{dark_note} All 32 together would be "
                    f"{port_sum_gbps():,} Gb/s, the capacity Dell lists. "
                    f"The optics draw {watts} W."
                ),
                standard=(
                    f"{on} ports bring up 400 GbE links: {on} x 400 = "
                    f"{on * QSFP_DD_GBPS:,} Gb/s.{dark_note} With all 32 up "
                    f"the port sum is {port_sum_gbps():,} Gb/s one way, "
                    f"which matches the "
                    f"{PUBLISHED_CAPACITY_GBPS / 1000:g} Tbps switch "
                    f"capacity on Dell's comparison page. The powered "
                    f"optics hold {watts} W of the budget for as long as "
                    f"they are plugged in."
                ),
                technical=(
                    f"{on} x 400G up = {on * QSFP_DD_GBPS:,} Gb/s"
                    f"{' (' + _ports_text(refused) + ' dark, optic refused)' if refused else ''}"
                    f". Port sum {port_sum_gbps():,} Gb/s = Dell's "
                    f"{PUBLISHED_CAPACITY_GBPS / 1000:g} Tbps. Optics load "
                    f"{watts} W, steady."
                ),
                expert=f"{on} x 400G up, {on * QSFP_DD_GBPS:,} Gb/s; optics {watts} W.",
            ),
            active_regions=["ports", "asic"],
            elapsed_seconds=200,
            cycle_cost=1,
            **c(power=True, nos=True, checked=True, links=True,
                supplies_ok=SUPPLIES, fans_ok=FANS),
        ),
        SwitchState(
            step=5,
            phase="traffic",
            label=(
                f"Traffic flows: line rate holds from about {floor:.0f}-byte "
                f"frames up (estimate), on {on} links"
            ),
            description=L(
                novice=(
                    f"Data is moving through the {on} working links. It "
                    f"travels in packets, and a switch has two limits: how "
                    f"many bits it can pass each second, and how many "
                    f"packets it can look at each second. Dell gives the "
                    f"second as {FORWARDING_BPPS} billion packets a second. "
                    f"Shared equally by 32 ports that is {per_port:.1f} "
                    f"million packets a second for each port. A 400-gigabit "
                    f"port filled with large packets sends fewer than that, "
                    f"so it runs at full speed. Filled with the smallest "
                    f"packets it would send about {min_port:.0f} million a "
                    f"second, more than its share. By this twin's "
                    f"arithmetic the crossover is at packets of about "
                    f"{floor:.0f} bytes. That is an estimate: Dell does not "
                    f"say whether its figure counts traffic in one "
                    f"direction or both, and counting both moves the "
                    f"crossover to about {floor2:.0f} bytes."
                ),
                plain=(
                    f"Traffic flows on {on} links. Dell gives a forwarding "
                    f"rate of {FORWARDING_BPPS} billion packets per second. "
                    f"Split evenly over 32 ports that is {per_port:.1f} "
                    f"million per port, which covers a full 400 GbE port "
                    f"for packets of about {floor:.0f} bytes and larger "
                    f"(estimate). At the smallest packets a port would "
                    f"need {min_port:.0f} million a second. If Dell counts "
                    f"both directions, the size moves to about "
                    f"{floor2:.0f} bytes."
                ),
                standard=(
                    f"Traffic flows on {on} links. Dell gives a forwarding "
                    f"rate of {FORWARDING_BPPS} Bpps. Shared evenly by 32 "
                    f"ports and read as one direction, that is "
                    f"{per_port:.1f} Mpps a port. A 400 GbE port at line "
                    f"rate sends 400e9 / ((L + 20) x 8) frames a second, "
                    f"so the share covers line rate for frames of about "
                    f"{floor:.0f} bytes and up (estimate). At "
                    f"{MIN_FRAME_BYTES}-byte frames a port would need "
                    f"{min_port:.0f} Mpps and the box {min_box:.1f} Bpps. "
                    f"If Dell counts both directions the floor moves to "
                    f"about {floor2:.0f} bytes; none of the Dell pages "
                    f"read says which."
                ),
                technical=(
                    f"{on} links forwarding. {FORWARDING_BPPS} Bpps / 32 = "
                    f"{per_port:.1f} Mpps per port (one direction): line "
                    f"rate at 400G for L >= {floor:.1f} B (estimate). "
                    f"{MIN_FRAME_BYTES} B line rate = {min_port:.0f} Mpps "
                    f"per port, {min_box:.1f} Bpps per box. Both-direction "
                    f"reading: floor {floor2:.0f} B. Convention "
                    f"unpublished."
                ),
                expert=(
                    f"{FORWARDING_BPPS} Bpps / 32 = {per_port:.1f} Mpps: line "
                    f"rate from ~{floor:.0f} B (est.), ~{floor2:.0f} B if "
                    f"bidirectional."
                ),
            ),
            active_regions=["ports", "asic", "cpu", *air],
            elapsed_seconds=600,
            cycle_cost=1,
            **c(power=True, nos=True, checked=True, links=True,
                supplies_ok=SUPPLIES, fans_ok=FANS),
        ),
        SwitchState(
            step=6,
            phase="fanfault",
            label=(
                "A second fan fails: five of seven is outside Dell's 6+1"
                if two_fans else
                "One fan fails, and six are enough"
            ),
            description=(
                L(
                    novice=(
                        f"A day later one of the seven fans stops. Before "
                        f"anyone replaces it, the fan next to it stops too. "
                        f"Dell says the switch is built to run on six fans "
                        f"with the seventh as a spare. Five is fewer than "
                        f"that. What the switch does next was not in any "
                        f"Dell document this project could read: it might "
                        f"run its other fans faster, switch off some "
                        f"optics, or shut down. So this twin does not "
                        f"guess. It leaves the {on} links and the {watts} "
                        f"watts of optics as they were and marks the "
                        f"cooling as outside what Dell promises."
                    ),
                    plain=(
                        f"A day later two fans have failed. Dell states "
                        f"six fans plus one spare, so five working fans is "
                        f"outside the rating. This project did not read "
                        f"what the switch does then, so the twin changes "
                        f"nothing else: {on} links, {watts} W of optics, "
                        f"cooling marked outside the rating."
                    ),
                    standard=(
                        f"A day later one fan module fails, then a second "
                        f"before the first is replaced. Dell (quoted) "
                        f"states seven hot-swap fans, 6+1; {fans_left} of "
                        f"{FANS} is outside it. What the switch does then "
                        f"(faster fans, optics turned down, a shutdown) "
                        f"was not read from any Dell document, so the twin "
                        f"changes nothing else and marks the cooling as "
                        f"outside the rating: {on} links, {watts} W of "
                        f"optics."
                    ),
                    technical=(
                        f"Two fan modules failed: {fans_left}/{FANS} "
                        f"against 6+1 (quoted). Outside the rating; the "
                        f"platform's response is unread, so no derating is "
                        f"modelled. {on} links, {watts} W of optics "
                        f"unchanged."
                    ),
                    expert=(
                        f"{fans_left}/{FANS} fans: outside 6+1; response "
                        f"unread, nothing else modelled."
                    ),
                )
                if two_fans else
                L(
                    novice=(
                        f"A day later one of the seven fans stops. Dell "
                        f"says the switch is built to run on six, with the "
                        f"seventh as a spare, so nothing else changes. The "
                        f"six that are left still move enough air from the "
                        f"{air_in} to the {air_out}. All {on} links stay "
                        f"up and the optics keep their {watts} watts. "
                        f"Someone can pull the dead fan out and push a new "
                        f"one in while the switch runs."
                    ),
                    plain=(
                        f"A day later one fan fails. Dell states six fans "
                        f"plus one spare, so six working fans is inside "
                        f"the rating. Nothing is turned down: {on} links, "
                        f"{watts} W of optics. The fan is replaced with "
                        f"the switch running."
                    ),
                    standard=(
                        f"A day later one fan module fails. Dell (quoted, "
                        f"not re-read): seven hot-swap fans, 6+1. "
                        f"{fans_left} are turning, which is inside the "
                        f"rating, so no optic is turned down and no link "
                        f"drops: {watts} W of optics, {on} links. The "
                        f"module is swapped with the switch running."
                    ),
                    technical=(
                        f"One fan module failed: {fans_left}/{FANS}, "
                        f"within 6+1 (quoted). No derating: {on} links, "
                        f"{watts} W of optics. Hot-swap replacement."
                    ),
                    expert=f"{fans_left}/{FANS} fans, within 6+1; {on} links, {watts} W.",
                )
            ),
            active_regions=[*fans_after_fault, "ports", *air],
            elapsed_seconds=t_fan,
            cycle_cost=1,
            **c(power=True, nos=True, checked=True, links=True,
                supplies_ok=SUPPLIES, fans_ok=fans_left),
        ),
        SwitchState(
            step=7,
            phase="psufault",
            label=(
                f"One supply is pulled on {volts}: the other carries the switch"
                if survives else
                f"One supply is pulled on {volts}: the switch goes dark"
            ),
            description=(
                L(
                    novice=(
                        f"The fans are all working again. Now one of the "
                        f"two power supplies is pulled out to be replaced. "
                        f"This room feeds the switch at {volts}, and at "
                        f"that voltage Dell says each supply can carry the "
                        f"switch alone. So nothing goes off. All {on} "
                        f"links stay up and the optics keep their {watts} "
                        f"watts. The one thing lost is the spare: until "
                        f"the second supply is back, a fault in the first "
                        f"would stop the switch."
                    ),
                    plain=(
                        f"One power supply is pulled. On {volts} Dell "
                        f"calls the two supplies redundant, so the other "
                        f"one carries the switch: {on} links stay up and "
                        f"{watts} W of optics stay powered. There is no "
                        f"spare until it is back."
                    ),
                    standard=(
                        f"With seven fans turning again, one supply is "
                        f"pulled for replacement. On {volts} Dell (quoted) "
                        f"calls the two supplies 1+1, so the other carries "
                        f"the whole switch: {on} links stay up and "
                        f"{watts} W of optics stay powered. Until the "
                        f"supply is back there is no spare."
                    ),
                    technical=(
                        f"PSU 2 pulled, {volts}: 1+1 (quoted), PSU 1 "
                        f"carries the load. {on} links, {watts} W of "
                        f"optics, no redundancy until it is replaced."
                    ),
                    expert=f"PSU pulled, {volts}: 1+1 holds; {on} links, {watts} W.",
                )
                if survives else
                L(
                    novice=(
                        f"The fans are all working again. Now one of the "
                        f"two power supplies is pulled out to be replaced. "
                        f"This room feeds the switch at {volts}. A supply "
                        f"can deliver less power from a lower voltage, and "
                        f"at this voltage Dell says the pair is not "
                        f"redundant. This twin reads that plainly: with "
                        f"every port full, one supply cannot carry the "
                        f"switch. It goes dark. All {on} links drop at "
                        f"once and the optics lose power. Two supplies "
                        f"were fitted, and they were never a spare for "
                        f"each other here. Dell does not publish how many "
                        f"watts one supply gives, so the twin shows the "
                        f"rule and no sum."
                    ),
                    plain=(
                        f"One power supply is pulled. On {volts} Dell says "
                        f"the two supplies are not redundant. The twin "
                        f"reads that as: at this load one supply cannot "
                        f"carry the switch, so it powers off. All {on} "
                        f"links drop. Dell does not give one supply's "
                        f"wattage, so there is no sum to show."
                    ),
                    standard=(
                        f"With seven fans turning again, one supply is "
                        f"pulled for replacement. On {volts} Dell (quoted) "
                        f"says the arrangement is non-redundant. The twin "
                        f"reads that as: at this load one supply does not "
                        f"carry the switch, so it goes dark. All {on} "
                        f"links drop and the optics lose power. Dell does "
                        f"not publish one supply's wattage, so the twin "
                        f"shows the stated rule and no sum; at a lighter "
                        f"load a real switch might stay up."
                    ),
                    technical=(
                        f"PSU 2 pulled, {volts}: non-redundant (quoted). "
                        f"Modelled as loss of the switch at this load: "
                        f"{on} links down, optics unpowered. PSU wattage "
                        f"unpublished, so no load sum; behaviour at "
                        f"partial load not modelled."
                    ),
                    expert=f"PSU pulled, {volts}: non-redundant, switch off, {on} links down.",
                )
            ),
            active_regions=(
                [*one_psu, *all_fans, "ports", "asic"] if survives else []
            ),
            elapsed_seconds=t_psu,
            cycle_cost=1,
            **(
                c(power=True, nos=True, checked=True, links=True,
                  supplies_ok=SUPPLIES - 1, fans_ok=FANS)
                if survives else
                c(power=False, nos=False, checked=True, links=False,
                  supplies_ok=SUPPLIES - 1, fans_ok=0)
            ),
        ),
        SwitchState(
            step=8,
            phase="steady",
            label=(
                f"Whole again: {watts} W of optics on {on} links in 1U"
                if survives else
                f"The supply is back and the switch has booted again: {on} links"
            ),
            description=L(
                novice=(
                    (
                        f"Both supplies and all seven fans are in place and "
                        f"the switch is whole. "
                        if survives else
                        f"The supply is back in, the switch has started up "
                        f"again from nothing, and its links have returned. "
                        f"Everything that crossed this switch was cut off "
                        f"for those minutes. "
                    )
                    + f"{on} links are up and the optics draw {watts} "
                    f"watts"
                    + (f", with {len(refused)} refused" if refused else "")
                    + f". Dell says the most this switch ever draws is "
                    f"{MAX_WATTS:,} watts. If that figure assumes every "
                    f"port holds a {ap}-watt optic, which Dell's sheet "
                    f"does not say, then the box itself, without optics, "
                    f"peaks at about {MAX_WATTS:,} minus "
                    f"{all_ports_at_15_watts()}, which is {chassis:,.0f} "
                    f"watts. That is this twin's estimate. The point to "
                    f"take away is that in a switch this thin the optics "
                    f"are about a third of the power, and the direction "
                    f"of the air, chosen once on the order form, decides "
                    f"which optics may be used."
                ),
                plain=(
                    (
                        "Whole again: two supplies, seven fans. "
                        if survives else
                        "The supply is back and the switch has rebooted; "
                        "traffic stopped while it was dark. "
                    )
                    + f"{on} links are up and the optics draw {watts} W"
                    + (f", with {len(refused)} refused" if refused else "")
                    + f". If Dell's {MAX_WATTS:,} W maximum assumes every "
                    f"port at {ap} W, the box without optics peaks near "
                    f"{chassis:,.0f} W (estimate). The airflow chosen at "
                    f"purchase decided which optics fit."
                ),
                standard=(
                    (
                        "Whole again: two supplies, seven fans. "
                        if survives else
                        "The supply is back, the switch has booted again "
                        "and its links have returned; everything through "
                        "it was down in between. "
                    )
                    + f"{on} links, {watts} W of optics"
                    + (f", {len(refused)} refused" if refused else ", 0 refused")
                    + f" on {air_name} airflow. If Dell's {MAX_WATTS:,} W "
                    f"maximum assumes every port at {ap} W (the sheet does "
                    f"not say), the chassis without optics peaks near "
                    f"{MAX_WATTS:,} - {all_ports_at_15_watts()} = "
                    f"{chassis:,.0f} W (estimate). The airflow direction, "
                    f"set at order, is what decided which optics fit."
                ),
                technical=(
                    (
                        "Restored: 2 PSUs, 7 fans. "
                        if survives else
                        "PSU restored, cold boot complete; outage for the "
                        "duration. "
                    )
                    + f"{on} links, {watts} W of optics, "
                    f"{len(refused)} refused, {air_name}. Chassis ex-optics "
                    f"peak ~{chassis:,.0f} W if the {MAX_WATTS:,} W maximum "
                    f"assumes 32 x {ap} W (estimate; assumption unstated "
                    f"by Dell)."
                ),
                expert=(
                    ("Restored. " if survives else "PSU back, rebooted. ")
                    + f"{on} links, {watts} W optics, {len(refused)} refused; "
                    f"chassis ~{chassis:,.0f} W ex-optics (est.)."
                ),
            ),
            active_regions=everything,
            elapsed_seconds=t_steady,
            cycle_cost=1,
            **c(power=True, nos=True, checked=True, links=True,
                supplies_ok=SUPPLIES, fans_ok=FANS),
        ),
    ]
    return states


ARITHMETIC = arithmetic()
