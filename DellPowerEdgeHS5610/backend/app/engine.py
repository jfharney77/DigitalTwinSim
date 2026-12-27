"""Pure service-story engine for the Dell PowerEdge HS5610.

``simulate()`` returns the deterministic trace of one HS5610 from racking to
a replaced DIMM and back in service, told for two builds side by side: the
standard rear-I/O build and the cold-aisle-service build on Dell's
blind-mate power rails. Same purity rule as every twin in this repo: no
FastAPI, no IO, no timers, no randomness.

The one idea is **where the technician stands**. Each step says, for each
build, whether the work is done from the cold aisle (the front of the rack),
the hot aisle (the back, where every server's exhaust goes) or away from the
rack, and counts the walks into the hot aisle.

Sourced (Dell InfoHub, "Dell PowerEdge HS5610 cold aisle service blind mate
rail kit", read 2026-12-10):

* the rails exist "to allow for the ability to connect power and then remove
  or service the HS5610 without needing hot-aisle access";
* they are "static rails that include extra power pass-through bracket
  assemblies": PSU pigtails are plugged in when the chassis members are
  fitted, external power plugs into the outer bracket's receptacles;
* the installation's last step reads "Go around to the hot aisle and plug in
  the PSUs to power on the server." The twin shows that walk and attributes
  it to Dell; it does not explain it away;
* the rails "do not allow for hot-swapping of internal components or in-rack
  serviceability", so the DIMM swap powers the server down in both builds;
* they "are not compatible with strain relief bars (SRBs) or cable
  management arms (CMAs)", and "Any cables that do not come out the front
  need to have blind-mate functionality."

The twin's own, labelled as such: the rear-I/O build's procedure (plug the
cords in at the back, unplug them before the server slides out, plug them
back in); every duration in minutes; the server's power and airflow. Only
power cords are counted: neither the article nor the product page says how
the cold-aisle build's network cables run, so network cabling is outside the
model for both builds.

``simulate("psu-fails")`` is a second story: a power supply fails in a server
already in service, and three policies replace it (rear-I/O; cold-aisle build
walking round the back; cold-aisle build staying in front). Sourced (Dell
HS5610 Installation and Service Manual, read 2026-12-12): the two supplies are
at the rear of the chassis ("Rear view of the system"), a supply slides out of
its bay after its cord is disconnected, and on power-redundant systems one may
be replaced while the system is powered on ("Removing a power supply unit").
Assumed, because neither the manual page nor the rail article says: that the
rail's pass-through bracket leaves room to pull a supply from the hot aisle;
and that both supplies are rated to carry the whole load alone. Downtime
minutes are the twin's estimates.

The one physics line is the energy balance of the air through the server,
``exhaust = inlet + P / (rho * c_p * Vdot)``.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import air

from .leveling import L
from .models import (
    BuildState,
    ConfigCheck,
    EnergyBalance,
    PolicyCost,
    PsuSide,
    PsuState,
    ServiceState,
)

# --- Air (the twin's one physics line) ---------------------------------------
RHO_AIR = air.CONSTANT_DENSITY  # 1.2 kg/m^3, air near sea level and room temperature
CP_AIR = 1005.0        # J/(kg K)
RHO_CP = RHO_AIR * CP_AIR   # 1206 J/(m^3 K)
M3S_PER_CFM = 0.0004719474  # 1 cubic foot per minute in m^3/s

# Illustrative operating point, labelled in the UI: Dell publishes neither.
INLET_C = 24.0         # cold-aisle supply air
SERVER_POWER_W = 800.0
AIRFLOW_CFM = 80.0

# --- The rack (Dell InfoHub article; product page) ----------------------------
PSU_COUNT = 2          # two PSU bays at the rear

# --- Illustrative durations, minutes, of the hot-aisle steps -----------------
MIN_PLUG_CORDS = 4.0     # walk round, plug two cords in, check the LEDs
MIN_UNPLUG_CORDS = 3.0   # walk round, unplug two cords
MIN_PLUG_PSUS = 4.0      # Dell's step 3 in the cold-aisle build

# --- Illustrative downtime minutes: power-off to back in service --------------
# Used by the psu-fails scenario and the planner; the default trace does not
# serve them.
MIN_SHUT_DOWN = 3.0
MIN_SLIDE_OUT = 3.0
MIN_SWAP_DIMM = 7.0      # cover off, DIMM changed, cover on
MIN_SLIDE_IN = 3.0
MIN_POWER_ON = 5.0       # button press until it is back in service

# The same kind of estimate for a live supply swap, spent in the hot aisle.
MIN_WALK_AND_UNPLUG_ONE = 2.0
MIN_PULL_PSU = 1.0
MIN_FIT_PSU_AND_PLUG = 3.0
MIN_SWAP_PSU_ON_BENCH = 4.0   # unplug the pigtail, change the supply, replug

PSU_FAILS = "psu-fails"
SCENARIO_IDS = ("baseline", PSU_FAILS)

#: The three ways to replace a supply, and the planner's three rows.
POLICIES = (
    ("rear", "Rear-I/O build"),
    ("walk", "Cold-aisle build, walk round the back"),
    ("stay", "Cold-aisle build, stay in front"),
)

#: Dell's sentences the configuration checks quote.
SRC_RAILS = "Dell InfoHub: Dell PowerEdge HS5610 cold aisle service blind mate rail kit"
SENTENCE_CMA = (
    "Blind mate power rails are not compatible with strain relief bars (SRBs) "
    "or cable management arms (CMAs)."
)
SENTENCE_BLIND_MATE = "Any cables that do not come out the front need to have blind-mate functionality."
SENTENCE_STEP_3 = "Go around to the hot aisle and plug in the PSUs to power on the server."


def airflow_m3s(cfm: float = AIRFLOW_CFM) -> float:
    return cfm * M3S_PER_CFM


def rise_k(power_w: float, cfm: float = AIRFLOW_CFM) -> float:
    """Temperature rise of the air through the server, from the energy
    balance: all the electrical power leaves as heat in the air."""
    if power_w <= 0:
        return 0.0
    return power_w / (RHO_CP * airflow_m3s(cfm))


def exhaust_c(powered: bool, inlet_c: float = INLET_C, power_w: float = SERVER_POWER_W) -> float:
    return inlet_c + (rise_k(power_w) if powered else 0.0)


def hot_aisle_floor_c() -> float:
    """The least the hot aisle can be while servers like this one run: one
    running server's exhaust. Neighbours add heat, so the real aisle is at
    least this; recirculation is out of scope."""
    return exhaust_c(True)


def balance() -> EnergyBalance:
    return EnergyBalance(
        inlet_c=INLET_C,
        power_w=SERVER_POWER_W,
        airflow_cfm=AIRFLOW_CFM,
        airflow_m3s=round(airflow_m3s(), 6),
        rho_cp=RHO_CP,
        rise_k=round(rise_k(SERVER_POWER_W), 2),
        exhaust_c=round(exhaust_c(True), 2),
    )


# --- Configuration checks ----------------------------------------------------

def check(build: str, cma: bool = False, rear_cable_without_blind_mate: bool = False) -> ConfigCheck:
    """Whether Dell's rail article allows a configuration, and the sentence
    that decides. The rear-I/O build is the ordinary server: nothing here
    refuses it."""
    if build not in ("rear-io", "cold-aisle"):
        raise ValueError(f"unknown build {build!r}")
    allowed, reason, source = True, "Nothing in Dell's rail article rules this out.", SRC_RAILS
    if build == "cold-aisle" and cma:
        allowed, reason = False, SENTENCE_CMA
    elif build == "cold-aisle" and rear_cable_without_blind_mate:
        allowed, reason = False, SENTENCE_BLIND_MATE
    ident = f"{build}{'-cma' if cma else ''}{'-rear-cable' if rear_cable_without_blind_mate else ''}"
    return ConfigCheck(
        id=ident,
        build=build,  # type: ignore[arg-type]
        cma=cma,
        rear_cable_without_blind_mate=rear_cable_without_blind_mate,
        allowed=allowed,
        reason=reason,
        source=source,
    )


def checks() -> list[ConfigCheck]:
    """The worked checks the trace page shows: the two refusals, and the
    same asks on the rear-I/O build, which Dell's article does not govern."""
    return [
        check("cold-aisle"),
        check("cold-aisle", cma=True),
        check("cold-aisle", rear_cable_without_blind_mate=True),
        check("rear-io", cma=True),
    ]


# --- The story ---------------------------------------------------------------

class Act(NamedTuple):
    """One build's part in one step, before the running totals are added."""

    action: str
    where: str               # "cold", "hot" or "away"
    minutes: float           # minutes this step keeps the technician in the hot aisle
    cords: int               # power-cord plug or unplug actions at this step
    powered: bool
    position: str            # "racked" or "slid-out"
    dell: bool = False
    down: float = 0.0        # minutes of downtime this step adds (not in the default wire)


class Beat(NamedTuple):
    phase: str
    label: str
    description: str
    rear: Act
    cold: Act
    regions: tuple[str, ...]
    cycle_cost: int = 1


def _story() -> list[Beat]:
    """The eleven steps. Each one's two Acts are the only place a location,
    a cord or a powered flag is written; the totals are summed below."""
    return [
        Beat(
            "install",
            "Racked from the front",
            L(
                novice=(
                    "A new server goes into a rack. Racks stand in rows, and "
                    "the rows face each other in pairs. Cool air is blown into "
                    "the aisle in front of the servers, the cold aisle, and "
                    "every server pushes its warm air out of the back into the "
                    "aisle behind, the hot aisle. The technician slides the "
                    "server in from the cold aisle in both builds. In the "
                    "cold-aisle build the server rides on special rails, and "
                    "its power leads were plugged into its power supplies at "
                    "the factory bench, before it ever reached the rack."
                ),
                standard=(
                    "Both builds go in from the cold aisle. The cold-aisle "
                    "build rides Dell's blind-mate power rails: static rails "
                    "with power pass-through brackets. Dell's step 1 plugs the "
                    "power-cord pigtails into the PSUs when the chassis "
                    "members are fitted, so the server arrives with its power "
                    "already run to the rear of the rail. Nobody has been in "
                    "the hot aisle yet."
                ),
                expert=(
                    "Both racked from the cold aisle. Cold-aisle build: "
                    "blind-mate rails, PSU pigtails pre-plugged (Dell step 1). "
                    "Hot-aisle entries 0/0."
                ),
            ),
            Act("Slide the server in on its rails", "cold", 0, 0, False, "racked"),
            Act("Stab the chassis in on the blind-mate rails until the ears latch", "cold", 0, 0, False, "racked", dell=True),
            ("cold-aisle", "front-bays", "rail-bracket-1", "rail-bracket-2"),
        ),
        Beat(
            "install",
            "Power connected: both builds go round the back",
            L(
                novice=(
                    "Now the server needs electricity. In the ordinary build "
                    "the power sockets are on the back, so the technician "
                    "walks round to the hot aisle and plugs two power leads "
                    "in. In the cold-aisle build you might expect to skip "
                    "this, but Dell's own instructions say the same thing "
                    "here: go round to the hot aisle and plug the power "
                    "supplies in. So on the first day both technicians make "
                    "one trip to the hot aisle. The twin shows that trip "
                    "because Dell wrote it; it does not guess why."
                ),
                standard=(
                    "First power. The rear-I/O build's cords plug into its two "
                    "PSUs at the back: one walk into the hot aisle. The "
                    "cold-aisle build would seem to need none, yet Dell's "
                    "procedure for the rails ends with \"Go around to the hot "
                    "aisle and plug in the PSUs to power on the server.\" The "
                    "twin shows that walk as Dell's documented step and does "
                    "not resolve it: one hot-aisle entry each."
                ),
                expert=(
                    "First power: rear-I/O plugs 2 cords at the rear; "
                    "cold-aisle follows Dell's step 3 (\"Go around to the hot "
                    "aisle and plug in the PSUs\"). Entries 1/1."
                ),
            ),
            Act("Walk to the hot aisle and plug both power cords into the PSUs", "hot", MIN_PLUG_CORDS, PSU_COUNT, False, "racked"),
            Act("Go around to the hot aisle and plug in the PSUs (Dell's step 3)", "hot", MIN_PLUG_PSUS, PSU_COUNT, False, "racked", dell=True),
            ("hot-aisle", "psu-1", "psu-2", "rail-bracket-1", "rail-bracket-2"),
            2,
        ),
        Beat(
            "running",
            "Powered on and running",
            L(
                novice=(
                    "The server is switched on from the front and starts "
                    "working. It turns electricity into heat, and its fans "
                    "carry that heat out of the back. The twin works out how "
                    "warm that air is: 800 watts carried away by 80 cubic "
                    "feet of air a minute warms it by 17.6 degrees, so 24 "
                    "degree air in the front leaves the back at 41.6 degrees. "
                    "Those two inputs are the twin's examples, not Dell's "
                    "figures. That is the air a technician in the hot aisle "
                    "stands in, at the least."
                ),
                standard=(
                    "Powered on from the front in both builds. The exhaust "
                    "follows from the energy balance: 800 W through 80 CFM "
                    "(0.0378 m3/s) raises the air by 800 / (1206 x 0.0378) = "
                    "17.6 K, so 24 C inlet leaves at 41.6 C. Power and "
                    "airflow are illustrative, not Dell figures. A hot aisle "
                    "of such servers is at least this warm, because "
                    "neighbours add heat."
                ),
                expert=(
                    "Running. dT = P / (rho c_p Vdot) = 800 / (1206 x "
                    "0.0378) = 17.6 K; exhaust 41.6 C at 24 C inlet "
                    "(illustrative P, Vdot)."
                ),
            ),
            Act("Press the power button at the front", "cold", 0, 0, True, "racked"),
            Act("Press the power button at the front", "cold", 0, 0, True, "racked"),
            ("cold-aisle", "cpu-1", "cpu-2", "fans", "hot-aisle"),
        ),
        Beat(
            "running",
            "A DIMM reports errors",
            L(
                novice=(
                    "Months later the server's management chip reports that "
                    "one memory stick keeps making errors. The stick has to "
                    "be replaced. Nobody is at the rack; the message arrives "
                    "over the network."
                ),
                standard=(
                    "In service, the BMC logs correctable errors on one DIMM "
                    "and the operator schedules a replacement. The fault is "
                    "the twin's example. Nobody is at the rack."
                ),
                expert="Correctable-error alert on one DIMM (illustrative). Tech away.",
            ),
            Act("Alert read remotely", "away", 0, 0, True, "racked"),
            Act("Alert read remotely", "away", 0, 0, True, "racked"),
            ("bmc", "dimm-a1"),
        ),
        Beat(
            "service",
            "Powered down from the front",
            L(
                novice=(
                    "Memory cannot be changed while the server is running, in "
                    "either build. Dell says the special rails do not allow "
                    "parts inside to be swapped while it runs. So the "
                    "technician shuts the server down from the front. Its "
                    "exhaust drops back to the temperature of the air going "
                    "in. The aisle behind stays hot, because the servers "
                    "around it keep running."
                ),
                standard=(
                    "A DIMM is not hot-swappable, and Dell says the "
                    "blind-mate rails \"do not allow for hot-swapping of "
                    "internal components or in-rack serviceability\". Both "
                    "builds power down from the front. This server's exhaust "
                    "falls to the inlet temperature; the hot aisle does not, "
                    "since its neighbours run on."
                ),
                expert="Power down, both builds (rails: no hot-swap, no in-rack service). Exhaust = inlet.",
            ),
            Act("Shut down from the front panel", "cold", 0, 0, False, "racked", down=MIN_SHUT_DOWN),
            Act("Shut down from the front panel", "cold", 0, 0, False, "racked", down=MIN_SHUT_DOWN),
            ("cold-aisle",),
        ),
        Beat(
            "service",
            "Power disconnected: unplugged at the back, or nothing to unplug",
            L(
                novice=(
                    "Before the server can come out of the rack its power "
                    "has to be disconnected. In the ordinary build the power "
                    "leads are plugged into the back, so the technician walks "
                    "round to the hot aisle a second time and pulls them out. "
                    "In the cold-aisle build there is nothing to pull: the "
                    "power runs through the rails, and the connection opens "
                    "by itself when the server slides forward."
                ),
                standard=(
                    "The rear-I/O build's cords must come out before the "
                    "chassis can slide: a second walk into the hot aisle. "
                    "The cold-aisle build's power passes through the rail "
                    "brackets and parts as the chassis slides, which is what "
                    "Dell's article means by connecting power and then "
                    "removing the server \"without needing hot-aisle "
                    "access\". The unplugging steps are the twin's procedure "
                    "for an ordinary rear-cabled server."
                ),
                expert="Rear-I/O: unplug 2 cords at the rear (entry 2). Cold-aisle: blind-mate parts on slide-out.",
            ),
            Act("Walk to the hot aisle and unplug both power cords", "hot", MIN_UNPLUG_CORDS, PSU_COUNT, False, "racked", down=MIN_UNPLUG_CORDS),
            Act("Nothing to unplug: power parts at the rail brackets as the chassis slides", "cold", 0, 0, False, "racked", dell=True),
            ("hot-aisle", "cold-aisle", "psu-1", "psu-2", "rail-bracket-1", "rail-bracket-2"),
        ),
        Beat(
            "service",
            "Out of the rack, DIMM replaced",
            L(
                novice=(
                    "The server slides out of the front of the rack onto a "
                    "bench. Its lid comes off, the bad memory stick comes "
                    "out and a new one goes in. All of this happens in the "
                    "cool aisle in front, in both builds."
                ),
                standard=(
                    "The chassis comes out of the front onto a bench, the "
                    "cover comes off and the DIMM is replaced. The rails are "
                    "static, so there is no service position on the rails; "
                    "the server comes all the way out. Both builds do this "
                    "from the cold aisle."
                ),
                expert="Slide out (static rails, no on-rail service position), swap DIMM A1. Cold aisle, both.",
            ),
            Act("Slide out to the bench and replace the DIMM", "cold", 0, 0, False, "slid-out", down=MIN_SLIDE_OUT + MIN_SWAP_DIMM),
            Act("Slide out to the bench and replace the DIMM", "cold", 0, 0, False, "slid-out", dell=True, down=MIN_SLIDE_OUT + MIN_SWAP_DIMM),
            ("cold-aisle", "dimm-a1", "cpu-1"),
        ),
        Beat(
            "service",
            "Slid back in",
            L(
                novice=(
                    "The lid goes back on and the server slides back into "
                    "the rack from the front. In the cold-aisle build, the "
                    "power reconnects by itself as it slides home, like a "
                    "plug pushed into a socket."
                ),
                standard=(
                    "Back into the rack from the cold aisle. In the "
                    "cold-aisle build the chassis blind-mates with the rail "
                    "brackets as it latches, and power is back. In the "
                    "rear-I/O build the cords are still lying unplugged at "
                    "the back."
                ),
                expert="Slide in. Cold-aisle build blind-mates power on latching; rear-I/O cords still out.",
            ),
            Act("Slide the server back in", "cold", 0, 0, False, "racked", down=MIN_SLIDE_IN),
            Act("Stab the chassis back in; power blind-mates as the ears latch", "cold", 0, 0, False, "racked", dell=True, down=MIN_SLIDE_IN),
            ("cold-aisle", "rail-bracket-1", "rail-bracket-2"),
        ),
        Beat(
            "service",
            "Power back: blind-mated, or a third walk round the back",
            L(
                novice=(
                    "Here the two builds come apart. The ordinary build "
                    "needs its power leads plugged back in, so the "
                    "technician walks into the hot aisle for the third time, "
                    "standing in air at least 41.6 degrees warm from the "
                    "servers around it. The cold-aisle technician never left "
                    "the cool aisle: the whole repair, from switching off to "
                    "sliding back in, happened at the front. Over the "
                    "server's life so far that is three trips round the back "
                    "against one, and the one was the first day's, which "
                    "Dell's own instructions ask for."
                ),
                standard=(
                    "The rear-I/O build's cords go back in: a third walk "
                    "into a hot aisle at least 41.6 C. The cold-aisle build "
                    "was repaired without one: power down, slide out, swap, "
                    "slide in, all from the front. Over the story the "
                    "count is three hot-aisle entries against one, and the "
                    "one is Dell's step 3 on the first day. The repair "
                    "itself cost the cold-aisle technician no trip."
                ),
                expert=(
                    "Rear-I/O: replug 2 cords, entry 3, aisle >= 41.6 C. "
                    "Cold-aisle: service cycle with 0 entries; lifetime "
                    "total 1 (Dell step 3)."
                ),
            ),
            Act("Walk to the hot aisle and plug both power cords back in", "hot", MIN_PLUG_CORDS, PSU_COUNT, False, "racked", down=MIN_PLUG_CORDS),
            Act("Nothing to plug: power came back through the rails", "cold", 0, 0, False, "racked", dell=True),
            ("hot-aisle", "cold-aisle", "psu-1", "psu-2", "rail-bracket-1", "rail-bracket-2"),
            4,
        ),
        Beat(
            "restored",
            "Powered on again",
            L(
                novice=(
                    "Both servers are switched on again from the front. The "
                    "new memory stick is in use and the exhaust is back at "
                    "41.6 degrees."
                ),
                standard=(
                    "Powered on from the front in both builds; the exhaust "
                    "returns to 41.6 C on the twin's illustrative 800 W and "
                    "80 CFM."
                ),
                expert="Power on, front. Exhaust 41.6 C.",
            ),
            Act("Press the power button at the front", "cold", 0, 0, True, "racked", down=MIN_POWER_ON),
            Act("Press the power button at the front", "cold", 0, 0, True, "racked", down=MIN_POWER_ON),
            ("cold-aisle", "cpu-1", "cpu-2", "dimm-a1"),
        ),
        Beat(
            "restored",
            "Back in service",
            L(
                novice=(
                    "The job is done and the technicians leave. Counting "
                    "the trips into the hot aisle: three in the ordinary "
                    "build, one in the cold-aisle build. Every later repair "
                    "of the same kind adds two more trips for the first "
                    "build, one to unplug and one to plug back in, and "
                    "none for the second."
                ),
                standard=(
                    "Both servers back in service. Totals: three hot-aisle "
                    "entries and six cord actions for the rear-I/O build, "
                    "one entry and two cord actions for the cold-aisle "
                    "build. Each further repair like this one adds two "
                    "entries to the first and none to the second."
                ),
                expert="Totals: entries 3/1, cord actions 6/2. Each repeat repair: +2/+0.",
            ),
            Act("Leave the rack", "away", 0, 0, True, "racked"),
            Act("Leave the rack", "away", 0, 0, True, "racked"),
            ("cpu-1", "cpu-2"),
        ),
    ]


def _air(where: str, powered: bool) -> float:
    """The air the technician stands in. The cold aisle is supply air; the
    hot aisle is at least one running server's exhaust (its neighbours keep
    running while this one is off); away from the rack it is not modelled."""
    if where == "cold":
        return INLET_C
    if where == "hot":
        return round(hot_aisle_floor_c(), 2)
    return 0.0


def simulate(scenario: str | None = None) -> list[ServiceState] | list[PsuState]:
    """The trace for ``scenario``; ``None`` (or "baseline") is the DIMM story."""
    if scenario == PSU_FAILS:
        return _simulate_psu()
    if scenario not in (None, "baseline"):
        raise KeyError(scenario)
    return _simulate_dimm()


def _simulate_dimm() -> list[ServiceState]:
    """The story, with running totals summed from each step's Act, so no
    count is written independently of the steps that make it."""
    totals = {"rear": [0, 0.0, 0, "cold"], "cold": [0, 0.0, 0, "cold"]}
    states: list[ServiceState] = []
    for i, beat in enumerate(_story()):
        sides = {}
        for key, act in (("rear", beat.rear), ("cold", beat.cold)):
            t = totals[key]
            if act.where == "hot" and t[3] != "hot":
                t[0] += 1
            t[1] += act.minutes
            t[2] += act.cords
            t[3] = act.where
            sides[key] = BuildState(
                build="rear-io" if key == "rear" else "cold-aisle",
                action=act.action,
                tech_location=act.where,  # type: ignore[arg-type]
                hot_aisle_entries=t[0],
                hot_aisle_minutes=t[1],
                power_cords_touched=t[2],
                server_powered=act.powered,
                server_position=act.position,  # type: ignore[arg-type]
                exhaust_c=round(exhaust_c(act.powered), 2),
                tech_air_c=_air(act.where, act.powered),
                dell_documented=act.dell,
            )
        states.append(
            ServiceState(
                step=i,
                phase=beat.phase,  # type: ignore[arg-type]
                label=beat.label,
                description=beat.description,
                active_regions=list(beat.regions),
                rear=sides["rear"],
                cold=sides["cold"],
                inlet_c=INLET_C,
                hot_aisle_floor_c=round(hot_aisle_floor_c(), 2),
                entries_saved=sides["rear"].hot_aisle_entries - sides["cold"].hot_aisle_entries,
                rear_entries=sides["rear"].hot_aisle_entries,
                cold_entries=sides["cold"].hot_aisle_entries,
                rear_exhaust_c=sides["rear"].exhaust_c,
                cycle_cost=beat.cycle_cost,
            )
        )
    return states


# --- psu-fails: a power supply fails -----------------------------------------

class PsuBeat(NamedTuple):
    phase: str
    label: str
    description: str
    rear: Act
    walk: Act
    stay: Act
    regions: tuple[str, ...]
    cycle_cost: int = 1


def _psu_story() -> list[PsuBeat]:
    """Seven steps. The rear-I/O build and the walk-round option do the same
    thing with their hands, so they share one Act."""
    def live(action: str, where: str, minutes: float, cords: int, dell: bool = False) -> tuple[Act, Act]:
        a = Act(action, where, minutes, cords, True, "racked", dell)
        return a, a

    def stay(action: str, where: str, cords: int, powered: bool, position: str,
             down: float, dell: bool = False) -> Act:
        return Act(action, where, 0, cords, powered, position, dell, down)

    supplies = ("psu-1", "psu-2")
    brackets = ("rail-bracket-1", "rail-bracket-2")
    return [
        PsuBeat(
            "running",
            "A power supply fails",
            L(
                novice=(
                    "The server has two power supplies, the boxes that turn "
                    "mains electricity into what the server uses. One of them "
                    "fails. The other carries the whole load, so the server "
                    "keeps working and nobody using it notices. The failed one "
                    "still has to be replaced. Both supplies are at the back of "
                    "the server, which is the hot aisle side of the rack."
                ),
                plain=(
                    "One of the two power supplies fails. The other takes the "
                    "whole load and the server keeps running. The supplies are "
                    "at the back of the server, on the hot aisle side, in both "
                    "builds."
                ),
                standard=(
                    "PSU 2 fails and PSU 1 carries the load; the server stays "
                    "up. Both supplies sit at the rear of the chassis in both "
                    "builds. The twin assumes each is rated to carry the whole "
                    "server alone."
                ),
                technical=(
                    "PSU 2 fault; redundancy lost, no outage. Rear-mounted "
                    "PSU bays in both builds; 1+1 sizing assumed."
                ),
                expert="PSU 2 fault, 1+1 assumed. Rear bays.",
            ),
            *live("Alert read remotely", "away", 0, 0),
            Act("Alert read remotely", "away", 0, 0, True, "racked"),
            ("bmc", "psu-2"),
        ),
        PsuBeat(
            "service",
            "Two walk round the back, one shuts the server down",
            L(
                novice=(
                    "Here the three choices part. In the ordinary build the "
                    "technician walks into the hot aisle and pulls the power "
                    "lead out of the failed supply, while the server keeps "
                    "running. In the cold-aisle build one choice is to do "
                    "exactly the same, walking round after all. The other is "
                    "to stay in the cool aisle, and then the only way to reach "
                    "the back of the server is to switch it off and pull the "
                    "whole server out."
                ),
                plain=(
                    "Rear-I/O: walk into the hot aisle and unplug the failed "
                    "supply, server still running. Cold-aisle build: either do "
                    "the same, or stay in front, which means shutting the "
                    "server down so it can be pulled out."
                ),
                standard=(
                    "The rear-I/O build and the walk-round option enter the hot "
                    "aisle and disconnect the failed supply's cord; the server "
                    "stays up. The stay-in-front option keeps out of the hot "
                    "aisle by shutting the server down, because the supply can "
                    "only be reached there once the chassis is out. Its "
                    "downtime starts now."
                ),
                technical=(
                    "Rear-I/O and walk-round: hot-aisle entry, disconnect PSU 2, "
                    "host up. Stay-in-front: graceful shutdown; downtime clock "
                    "starts."
                ),
                expert="Rear/walk: entry, unplug PSU 2, live. Stay: shutdown.",
            ),
            *live("Walk to the hot aisle and unplug the failed supply's cord", "hot",
                  MIN_WALK_AND_UNPLUG_ONE, 1, True),
            stay("Shut down from the front panel", "cold", 0, False, "racked", MIN_SHUT_DOWN),
            ("hot-aisle", "cold-aisle", "psu-2"),
            3,
        ),
        PsuBeat(
            "service",
            "Failed supply pulled live, or the whole server pulled out",
            L(
                novice=(
                    "In the hot aisle the technician squeezes a catch and "
                    "slides the failed supply out of its slot. Dell's manual "
                    "allows this with the server running, one supply at a "
                    "time. In the cool aisle, the other technician slides the "
                    "switched-off server out of the front of the rack onto a "
                    "bench; its power connection through the rails comes apart "
                    "on the way."
                ),
                plain=(
                    "Hot aisle: press the latch and slide the failed supply "
                    "out, with the server running. Cold aisle: slide the whole "
                    "switched-off server out to a bench."
                ),
                standard=(
                    "Release latch, then the failed supply slides out of its "
                    "bay with the server powered, as Dell's manual allows on a "
                    "redundant pair. The stay-in-front chassis comes out of the "
                    "front onto a bench and its power parts at the rail "
                    "brackets."
                ),
                technical=(
                    "PSU 2 withdrawn live (manual: one at a time when "
                    "redundant). Stay-in-front: chassis to bench, blind-mate "
                    "disengages."
                ),
                expert="PSU 2 out live. Stay: chassis to bench.",
            ),
            *live("Release the latch and slide the failed supply out of its bay", "hot",
                  MIN_PULL_PSU, 0, True),
            stay("Slide the server out to the bench; power parts at the rail brackets",
                 "cold", 0, False, "slid-out", MIN_SLIDE_OUT, True),
            ("hot-aisle", "cold-aisle", "psu-2", *brackets),
        ),
        PsuBeat(
            "service",
            "New supply fitted",
            L(
                novice=(
                    "A new supply slides in and its power lead goes back. In "
                    "the hot aisle this happens with the server still running. "
                    "On the bench the server is off and out of the rack: the "
                    "technician unplugs the short lead that travels with the "
                    "server, swaps the supply at the back of the case, and "
                    "plugs the lead into the new one."
                ),
                plain=(
                    "Fit the new supply and reconnect it. The hot-aisle "
                    "technicians do it live. The bench technician does it at "
                    "the back of the switched-off server."
                ),
                standard=(
                    "The new supply goes in and its cord is reconnected, live "
                    "for the two hot-aisle options. On the bench the "
                    "pre-fitted pigtail moves from the failed supply to the new "
                    "one. Each option handles the cord twice."
                ),
                technical=(
                    "Fit replacement, reconnect. Bench: move the pigtail from "
                    "failed to new PSU. Two cord actions per option."
                ),
                expert="New PSU in; 2 cord actions each.",
            ),
            *live("Slide the new supply in and plug its cord back", "hot",
                  MIN_FIT_PSU_AND_PLUG, 1, True),
            stay("Unplug the pigtail, swap the supply at the back of the chassis, plug the new one",
                 "cold", 2, False, "slid-out", MIN_SWAP_PSU_ON_BENCH),
            ("hot-aisle", "cold-aisle", "psu-2"),
        ),
        PsuBeat(
            "service",
            "The bench server goes back in",
            L(
                novice=(
                    "The two technicians who walked round are finished and "
                    "leave the hot aisle. Their servers never stopped. The "
                    "third technician slides the server back into the rack "
                    "from the front, and power reconnects through the rails. "
                    "It is still switched off."
                ),
                plain=(
                    "The live swaps are done. The bench server slides back in "
                    "and gets power through the rails, but is still switched "
                    "off."
                ),
                standard=(
                    "The live swaps are finished with no downtime. The "
                    "stay-in-front chassis slides home and blind-mates power; "
                    "it has not been switched on yet."
                ),
                technical="Live swaps complete. Stay-in-front: reseat, blind-mate, still off.",
                expert="Stay: reseated, off.",
            ),
            *live("Leave the hot aisle", "away", 0, 0),
            stay("Stab the chassis back in; power blind-mates as the ears latch",
                 "cold", 0, False, "racked", MIN_SLIDE_IN, True),
            ("cold-aisle", *supplies, *brackets),
        ),
        PsuBeat(
            "restored",
            "Powered on again from the front",
            L(
                novice=(
                    "The third server is switched on and starts up. Only now "
                    "is it working again. The time it was off is the price of "
                    "not walking into the hot aisle. The other two servers "
                    "were working the whole time."
                ),
                plain=(
                    "The bench server is switched on. Its downtime ends here. "
                    "The other two never stopped."
                ),
                standard=(
                    "Stay-in-front powers on and its downtime ends. It never "
                    "entered the hot aisle and paid for that with an outage; "
                    "the other two options entered once and had none."
                ),
                technical="Stay-in-front boots; downtime closes. Others: zero downtime, one entry each.",
                expert="Stay: boot. 0 entries, outage. Others: 1 entry, 0 min.",
            ),
            *live("Nothing to do: it never powered down", "away", 0, 0),
            stay("Press the power button at the front", "cold", 0, True, "racked", MIN_POWER_ON),
            ("cold-aisle", *supplies),
        ),
        PsuBeat(
            "restored",
            "Both supplies back",
            L(
                novice=(
                    "All three servers have two working supplies again. For "
                    "this repair the cold-aisle build has no advantage left: "
                    "its owner either walks into the hot aisle once, just as "
                    "for the ordinary server, or stays in front and has the "
                    "server off for a while."
                ),
                plain=(
                    "Redundancy is back. For a supply swap the cold-aisle "
                    "build either walks round like the ordinary build or takes "
                    "an outage."
                ),
                standard=(
                    "Redundancy restored in all three. A power supply swap is "
                    "where cold-aisle service costs: one hot-aisle entry, the "
                    "same as rear-I/O, or zero entries and an outage that "
                    "rear-I/O does not have."
                ),
                technical=(
                    "1+1 restored. Cold-aisle build: parity with rear-I/O on "
                    "entries, or an outage to avoid them."
                ),
                expert="1+1. Cold-aisle: 1 entry, or downtime.",
            ),
            *live("Leave the rack", "away", 0, 0),
            Act("Leave the rack", "away", 0, 0, True, "racked"),
            supplies,
        ),
    ]


def _side(key: str, act: Act, totals: list) -> PsuSide:
    """Add one Act to a policy's running totals [entries, hot minutes, cords,
    where, downtime] and return that policy's side of the step."""
    if act.where == "hot" and totals[3] != "hot":
        totals[0] += 1
    totals[1] += act.minutes
    totals[2] += act.cords
    totals[3] = act.where
    totals[4] += act.down
    return PsuSide(
        build="rear-io" if key == "rear" else "cold-aisle",
        action=act.action,
        tech_location=act.where,  # type: ignore[arg-type]
        hot_aisle_entries=totals[0],
        hot_aisle_minutes=totals[1],
        power_cords_touched=totals[2],
        server_powered=act.powered,
        server_position=act.position,  # type: ignore[arg-type]
        exhaust_c=round(exhaust_c(act.powered), 2),
        tech_air_c=_air(act.where, act.powered),
        dell_documented=act.dell,
        downtime_minutes=totals[4],
    )


def _simulate_psu() -> list[PsuState]:
    totals = {key: [0, 0.0, 0, "cold", 0.0] for key, _ in POLICIES}
    states: list[PsuState] = []
    for i, beat in enumerate(_psu_story()):
        sides = {key: _side(key, getattr(beat, key), totals[key]) for key, _ in POLICIES}
        states.append(
            PsuState(
                step=i,
                phase=beat.phase,  # type: ignore[arg-type]
                label=beat.label,
                description=beat.description,
                active_regions=list(beat.regions),
                inlet_c=INLET_C,
                hot_aisle_floor_c=round(hot_aisle_floor_c(), 2),
                rear_entries=sides["rear"].hot_aisle_entries,
                walk_entries=sides["walk"].hot_aisle_entries,
                stay_entries=sides["stay"].hot_aisle_entries,
                rear_downtime=sides["rear"].downtime_minutes,
                walk_downtime=sides["walk"].downtime_minutes,
                stay_downtime=sides["stay"].downtime_minutes,
                cycle_cost=beat.cycle_cost,
                **sides,
            )
        )
    return states


# --- The planner -------------------------------------------------------------

def _repair_cost(acts: list[Act]) -> tuple[int, float]:
    """(hot-aisle entries, downtime minutes) of one repair's acts."""
    entries, where = 0, "cold"
    for act in acts:
        if act.where == "hot" and where != "hot":
            entries += 1
        where = act.where
    return entries, sum(act.down for act in acts)


def policy_costs() -> list[PolicyCost]:
    """What one DIMM fault and one PSU fault cost each policy, summed from the
    two stories' acts. The DIMM repair is the default story's service and
    restored steps (install day is not paid again); both cold-aisle options
    repair a DIMM the same way."""
    dimm = [b for b in _story() if b.phase in ("service", "restored")]
    psu = _psu_story()
    out = []
    for key, name in POLICIES:
        d_entries, d_down = _repair_cost([b.rear if key == "rear" else b.cold for b in dimm])
        p_entries, p_down = _repair_cost([getattr(b, key) for b in psu])
        out.append(PolicyCost(
            id=key, name=name,
            dimm_entries=d_entries, dimm_downtime_minutes=d_down,
            psu_entries=p_entries, psu_downtime_minutes=p_down,
        ))
    return out
