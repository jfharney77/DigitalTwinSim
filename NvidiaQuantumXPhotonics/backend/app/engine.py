"""Pure light-path engine for NVIDIA's co-packaged-optics switch.

``simulate()`` returns the deterministic trace of one bit leaving a
Quantum-X Photonics Q3450-LD through a port, then the power and loss ledger,
then the two failures that price the design. Same purity rule as every other
twin in this repo: no FastAPI, no IO, no timers. The frontend owns the
playback clock, and each ``LightState`` is plain data.

The one idea is that the pluggable transceiver is deleted, so the model is a
pair of optical paths run through the same functions:

* ``CPO_PATH``: ASIC, package trace, optical engine, fibre, connector.
* ``PLUGGABLE_PATH``: ASIC, board trace, cage, DSP module, connector.

``transceivers_in(path, ports)`` counts the modules a build needs, and the
hero counter is that function applied to the real path: 0. Applied to the
pluggable path it is 72, one twin-port module per two 800 Gb/s ports, which
is how the Quantum-X800 Q3400-RA presents the same 144 ports.

The counts NVIDIA publishes balance exactly, and the tests pin each sum:

* 4 ASIC packages x 6 optical sub-assemblies x 3 engines = 72 engines.
* 72 engines x 8 lanes = 576 lanes = 144 ports x 4 lanes.
* 18 external laser sources x 8 lasers = 144 lasers = 72 engines x 2 inputs.
* 576 lanes / 144 lasers = 4 lanes per laser; one ELS lights 32 lanes.
* 18 engines x (8 + 8 + 2) fibres = 324 fibres per package.

What is NVIDIA's and what is the twin's:

* Electrical loss (about 4 dB against up to 22 dB) and power per interface
  (as low as 9 W against often 30 W) are NVIDIA's figures. The twin reads
  "interface" as one 1.6 Tb/s twin-port interface, which is how NVIDIA's
  other post sizes the 30 W module. Multiplying by 72 is the twin's.
* 22 dB - 4 dB = 18 dB, a power ratio of 10**1.8 = 63. NVIDIA claims 63x
  signal integrity; the twin's arithmetic reproduces it.
* The pluggable laser count assumes one laser per lane, which reproduces
  NVIDIA's "4x fewer lasers".
* Whole-switch power (3.95 kW against 7.0 kW) is Lambda's. The optics ledger
  explains 1,512 W of the 3,050 W difference; the rest is not itemised by
  any source, and the engine carries it as exactly that.
* Ports lost per failed laser module follow NVIDIA's hardware manual
  (v1.6): each of a module's eight lasers is mapped one-to-one to an MPO
  connector, so eight ports. Ports lost per optical sub-assembly are the
  twin's arithmetic on the published counts. The manual documents no way
  for remaining lasers to cover for a failed one, and no field procedure
  for an optical sub-assembly (its replaceable units on this switch are
  the laser modules and the fans); the trace models that fault as a
  chassis repair and says so.
* Which ports sit behind which laser module or sub-assembly
  (``ports_of``, and the ``dark_ports`` / ``crossed_ports`` the map draws)
  is the twin's reading: contiguous blocks, because NVIDIA publishes no
  slot-to-connector table. Only the block sizes follow from the counts.

* The last step's resiliency figures (DCI-130) are the twin's model on
  these counts and on failure rates that are all estimates
  (``availability.py``, ``constants.py``). NVIDIA publishes no baseline for
  its ten-times claim and no source gives the rates.

Timings are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import Arithmetic, LightState, Resiliency

# --- the published counts (NVIDIA) -------------------------------------------

PORTS = 144
PORT_GBPS = 800
LANE_GBPS = 200
ASIC_PACKAGES = 4
OSAS_PER_PACKAGE = 6
ENGINES_PER_OSA = 3
LANES_PER_ENGINE = 8
LASER_INPUTS_PER_ENGINE = 2
ELS_MODULES = 18
LASERS_PER_ELS = 8

#: NVIDIA: electrical loss between ASIC and optics for a 200 Gb/s channel.
CPO_LOSS_DB = 4
PLUGGABLE_LOSS_DB = 22
#: NVIDIA: optics power per interface ("as low as" / "often").
CPO_WATTS_PER_INTERFACE = 9
PLUGGABLE_WATTS_PER_INTERFACE = 30
#: Lambda: whole-switch power, CPO against "a standard switch".
SWITCH_WATTS = 3_950
CF_SWITCH_WATTS = 7_000

# --- the counterfactual's shape (Quantum-X800 Q3400-RA) ----------------------

#: One twin-port 1.6 Tb/s OSFP module carries two 800 Gb/s ports.
PORTS_PER_MODULE = 2
#: The twin's assumption; it reproduces NVIDIA's "4x fewer lasers".
CF_LASERS_PER_LANE = 1

# --- the two optical paths ----------------------------------------------------

CPO_PATH = ("asic", "package-trace", "optical-engine", "fibre", "connector")
PLUGGABLE_PATH = ("asic", "board-trace", "cage", "dsp-module", "connector")

OSAS = [f"osa-{i}" for i in range(1, OSAS_PER_PACKAGE + 1)]
GHOST_TRACE = "ghost-trace"
GHOST_CAGES = "ghost-cages"
GHOSTS = (GHOST_TRACE, GHOST_CAGES)
#: The sub-assembly the fault step fails.
FAILED_OSA = "osa-2"
#: Which of the 18 laser modules fails, 1 to 18. Arbitrary: the manual gives
#: no reason one module would fail before another. The failure scenario
#: (app/scenarios.py) plays out the same module.
FAILED_ELS = 7
REAL_REGIONS = [
    "cooling", "busbar", "asic", *OSAS, "data-fiber", "laser-fiber", "mpo",
    "els-bank", "far-end", "other-packages",
]


# --- the arithmetic ----------------------------------------------------------


def lanes_per_port() -> int:
    return PORT_GBPS // LANE_GBPS


def lanes(ports: int) -> int:
    """200 Gb/s lanes behind ``ports`` ports of 800 Gb/s."""
    return ports * lanes_per_port()


def optical_sub_assemblies() -> int:
    return ASIC_PACKAGES * OSAS_PER_PACKAGE


def optical_engines() -> int:
    return optical_sub_assemblies() * ENGINES_PER_OSA


def lasers() -> int:
    """Lasers in the external sources."""
    return ELS_MODULES * LASERS_PER_ELS


def lanes_per_laser() -> int:
    return lanes(PORTS) // lasers()


def fibres_per_package() -> int:
    """Eight out, eight in and two laser inputs for every engine."""
    engines = OSAS_PER_PACKAGE * ENGINES_PER_OSA
    return engines * (2 * LANES_PER_ENGINE + LASER_INPUTS_PER_ENGINE)


def transceivers_in(path: tuple[str, ...], ports: int) -> int:
    """Pluggable modules a build needs: one per cage, if the path has cages."""
    if "cage" not in path:
        return 0
    return -(-ports // PORTS_PER_MODULE)


def interfaces(ports: int) -> int:
    """1.6 Tb/s interfaces, the unit NVIDIA's per-interface watts apply to."""
    return -(-ports // PORTS_PER_MODULE)


def cf_lasers(ports: int) -> int:
    """Lasers in the pluggable build: one per lane (the twin's assumption)."""
    return lanes(ports) * CF_LASERS_PER_LANE


def electrical_loss_db(path: tuple[str, ...]) -> int:
    """NVIDIA's loss figure for the electrical run the path contains."""
    return PLUGGABLE_LOSS_DB if "board-trace" in path else CPO_LOSS_DB


def loss_ratio(db: int) -> float:
    """A loss difference in dB as a power ratio."""
    return 10 ** (db / 10)


def optics_watts(path: tuple[str, ...], ports: int) -> int:
    per = (
        PLUGGABLE_WATTS_PER_INTERFACE if "cage" in path else CPO_WATTS_PER_INTERFACE
    )
    return interfaces(ports) * per


def ports_per_els() -> int:
    """Ports that depend on one external laser source, worst case."""
    return LASERS_PER_ELS * lanes_per_laser() // lanes_per_port()


def ports_per_osa() -> int:
    """Ports that depend on one optical sub-assembly."""
    return ENGINES_PER_OSA * LANES_PER_ENGINE // lanes_per_port()


def ports_lost(path: tuple[str, ...], unit: str) -> int:
    """Ports one failed ``unit`` takes down in the build ``path`` describes.

    In the pluggable build the laser and the optical engine both live in the
    module, so either failure is one module."""
    if "cage" in path:
        return PORTS_PER_MODULE
    return {"els": ports_per_els(), "osa": ports_per_osa()}[unit]


def ports_of(unit: str, index: int) -> list[int]:
    """The port indices (0 to 143) behind one unit, for the drawing.

    ``unit`` is ``"els"`` (``index`` 0 to 17) or ``"osa"`` (``index`` 0 to
    23, the six of the drawn package first). Each unit is given a contiguous
    block: laser module k ports 8k to 8k + 7, sub-assembly j ports 6j to
    6j + 5. That is the twin's reading. NVIDIA's manual maps each laser
    one-to-one to an MPO connector but publishes no slot-to-connector table,
    and nothing published says which ports a sub-assembly carries. Only the
    block sizes (``ports_per_els``, ``ports_per_osa``) come from the counts."""
    size, units = {
        "els": (ports_per_els(), ELS_MODULES),
        "osa": (ports_per_osa(), optical_sub_assemblies()),
    }[unit]
    if not 0 <= index < units:
        raise ValueError(f"{unit} index {index} is outside 0..{units - 1}")
    return list(range(size * index, size * (index + 1)))


def failure_marks(unit: str | None) -> dict:
    """The drawing fields for one failed ``unit`` (or none): the ports a
    faceplate repair brings back are dark, the ones it does not are
    crossed, and a failed sub-assembly is named so the map can hatch it."""
    if unit == "els":
        return dict(
            failed_osa=None,
            dark_ports=ports_of("els", FAILED_ELS - 1),
            crossed_ports=[],
        )
    if unit == "osa":
        return dict(
            failed_osa=FAILED_OSA,
            dark_ports=[],
            crossed_ports=ports_of("osa", OSAS.index(FAILED_OSA)),
        )
    return dict(failed_osa=None, dark_ports=[], crossed_ports=[])


def repairable_at_faceplate(path: tuple[str, ...], unit: str) -> bool:
    """A module or an ELS is replaced at the front (the ELS by a documented
    service procedure, with the system powered). An optical sub-assembly is
    on the package, inside a sealed liquid-cooled chassis."""
    return "cage" in path or unit == "els"


_SAVED = optics_watts(PLUGGABLE_PATH, PORTS) - optics_watts(CPO_PATH, PORTS)

ARITHMETIC = Arithmetic(
    ports=PORTS,
    lanes=lanes(PORTS),
    asic_packages=ASIC_PACKAGES,
    optical_sub_assemblies=optical_sub_assemblies(),
    optical_engines=optical_engines(),
    els_modules=ELS_MODULES,
    lasers=lasers(),
    cf_modules=transceivers_in(PLUGGABLE_PATH, PORTS),
    cf_lasers=cf_lasers(PORTS),
    ports_per_els=ports_per_els(),
    ports_per_sub_assembly=ports_per_osa(),
    ports_per_module=PORTS_PER_MODULE,
    watts_per_interface=CPO_WATTS_PER_INTERFACE,
    cf_watts_per_interface=PLUGGABLE_WATTS_PER_INTERFACE,
    optics_watts_saved=_SAVED,
    electrical_loss_db=CPO_LOSS_DB,
    cf_electrical_loss_db=PLUGGABLE_LOSS_DB,
    loss_ratio=round(loss_ratio(PLUGGABLE_LOSS_DB - CPO_LOSS_DB)),
    switch_watts=SWITCH_WATTS,
    cf_switch_watts=CF_SWITCH_WATTS,
    switch_watts_saved=CF_SWITCH_WATTS - SWITCH_WATTS,
    switch_watts_not_itemised=CF_SWITCH_WATTS - SWITCH_WATTS - _SAVED,
)


def _build(*, lit: bool, driven: bool, up: int, fault: str | None = None) -> dict:
    """Both builds' counters. ``lit``: the lasers are on. ``driven``: the
    trace has reached the electrical hop. ``fault``: the unit that has just
    failed, if any."""
    down = ports_lost(CPO_PATH, fault) if fault else 0
    return dict(
        ports_up=up - down,
        pluggable_transceivers=transceivers_in(CPO_PATH, PORTS),
        cf_pluggable_transceivers=transceivers_in(PLUGGABLE_PATH, PORTS),
        lasers_lit=lasers() if lit else 0,
        cf_lasers_lit=cf_lasers(PORTS) if lit else 0,
        electrical_loss_db=electrical_loss_db(CPO_PATH) if driven else 0,
        cf_electrical_loss_db=electrical_loss_db(PLUGGABLE_PATH) if driven else 0,
        optics_watts=optics_watts(CPO_PATH, PORTS) if lit else 0,
        cf_optics_watts=optics_watts(PLUGGABLE_PATH, PORTS) if lit else 0,
        ports_down=down,
        cf_ports_down=ports_lost(PLUGGABLE_PATH, fault) if fault else 0,
        repair_at_faceplate=(
            repairable_at_faceplate(CPO_PATH, fault) if fault else True
        ),
        **failure_marks(fault),
    )


def _resiliency_step(step: int) -> LightState:
    """A year on: the model the ten-times claim can be held against.

    ``availability`` builds on this module's count functions, so it is
    imported here and not at the top. Every figure in the copy is computed
    from it, and every rate it names is an estimate (``constants.py``)."""
    from . import availability as av
    from .constants import ESTIMATES as E

    r = av.DEFAULT_RATES
    c = av.counts()
    ours = av.faceplate_port_hours(r)
    cf = av.expected_port_hours(PLUGGABLE_PATH, r)
    ceiling = av.ceiling_ratio(r)
    per_fit = av.port_hours_per_engine_fit(r)
    parity = av.engine_fit_for(1, r)
    ten_x = av.engine_fit_for(10, r)
    need = round(av.module_fit_for(10, r), -2)
    laser, els, module = (
        int(E[k].value) for k in ("laser_fit", "els_fit", "module_fit")
    )
    wait, dark, out = (
        int(E[k].value) for k in ("wait_hours", "osa_dark_hours", "switch_out_hours")
    )
    swap_min = int(E["swap_hours"].value * 60)
    sub = ports_per_osa()
    return LightState(
        step=step,
        phase="resiliency",
        label=f"Ten times, tested: at most {ceiling:.2f}x on these estimates",
        description=L(
            novice=(
                "A year later. NVIDIA says this design is ten times more "
                "resilient and does not say compared with what. This twin "
                "cannot check that, because nobody publishes how often "
                "these parts fail. It can say what the claim would need. "
                "Count one port out of action for one hour as a "
                "port-hour. Now guess the failure rates, and they are "
                f"guesses: {laser} FIT for a laser, {els} for the rest of "
                f"a laser module, {module} for the rest of a plug-in "
                "transceiver (one FIT is one failure in a billion hours), "
                f"a {wait}-hour wait for a technician and a "
                f"{swap_min}-minute swap. On those guesses the ordinary "
                f"switch loses {cf:.2f} port-hours a year and this one "
                f"{ours:.2f}, about {ceiling:.0f} times less, and only if "
                "the light-making parts beside the chips never fail. If "
                f"one of those fails, the twin assumes {sub} ports are "
                f"dark for {dark} hours and then the whole switch is out "
                f"for {out}, which is another guess. With that, a rate "
                f"above {parity:.1f} FIT for each of those parts makes "
                "this switch the worse of the two. Ten times better is "
                "not reached at any rate."
            ),
            plain=(
                "A year on. NVIDIA claims ten times the resiliency and "
                "gives no baseline, so the twin states a model on its own "
                "counts: expected port-hours lost per switch per year. "
                f"Every rate is an estimate: {laser} FIT per laser, {els} "
                f"per laser module, {module} for the rest of a pluggable "
                f"module, a {wait}-hour wait and a {swap_min}-minute swap. "
                f"On them the pluggable build loses {cf:.2f} port-hours a "
                f"year and this one {ours:.2f}, a ratio of {ceiling:.2f}, "
                "if the optical engines never fail. Each FIT of engine "
                f"failure rate adds {per_fit:.2f}, on the estimate that a "
                f"failed engine leaves {sub} ports dark for {dark} hours "
                f"and then takes the switch out for {out}. Above "
                f"{parity:.1f} FIT per engine this build loses more than "
                "the pluggable one. No engine rate reaches ten times."
            ),
            standard=(
                "A year on, what NVIDIA's ten-times claim needs. NVIDIA "
                "gives no baseline, so the twin states a model on its own "
                "counts: expected port-hours lost per switch per year. "
                "Every rate in it is an estimate, not a measurement: "
                f"{laser} FIT per laser, {els} for a laser module's "
                f"electronics, {module} for the rest of a pluggable "
                f"module, a {wait}-hour wait for a technician and a "
                f"{swap_min}-minute swap (one FIT is one failure in a "
                "billion hours). On those estimates the pluggable build "
                f"loses {cf:.2f} port-hours a year and this one {ours:.2f} "
                f"to its laser modules: a ratio of {ceiling:.2f}, with "
                "engines that never fail. Each FIT of engine failure rate "
                f"adds {per_fit:.2f} port-hours, on the twin's assumption, "
                f"also an estimate, that a failed engine leaves {sub} "
                f"ports dark for {dark} hours and then takes the switch "
                f"out for {out}. Above {parity:.1f} FIT per engine this "
                "build loses more than the pluggable one. Ten times is "
                "reached at no engine rate; it needs the pluggable's "
                f"electronics near {need:,.0f} FIT and engines that almost "
                "never fail. No source publishes any of these rates."
            ),
            technical=(
                "Expected port-hours lost per switch-year, all rates "
                f"estimated. l_laser {laser} FIT, l_els {els}, l_module "
                f"{module} (non-laser), T_wait {wait} h, T_swap "
                f"{swap_min} min, T_dark {dark} h, T_out {out} h. E_pl = "
                f"{c['modules']} x ({c['lasers_per_module']} l_laser + "
                f"l_module) x {c['ports_per_module']} x (T_wait + T_swap) "
                f"= {cf:.2f}. E_els = {c['lasers']} l_laser (T_wait + "
                f"{c['ports_per_els']} T_swap) + {c['els_modules']} l_els "
                f"x {c['ports_per_els']} (T_wait + T_swap) = {ours:.2f}. "
                f"Ratio {ceiling:.2f} at l_engine = 0. E_osa = "
                f"{c['engines']} l_engine x ({sub} T_dark + {c['ports']} "
                f"T_out) = {per_fit:.3f} per FIT. "
                f"Parity at {parity:.1f} FIT per engine; 10x unreachable "
                f"unless l_module is about {need:,.0f} FIT. Chassis "
                "service for an engine is the twin's reading."
            ),
            expert=(
                f"Estimated rates: E_pl {cf:.2f}, E_els {ours:.2f} "
                f"port-h/yr, {ceiling:.2f}x at best. Parity at "
                f"{parity:.1f} FIT per engine. No 10x."
            ),
        ),
        active_regions=list(REAL_REGIONS),
        elapsed_seconds=31_536_000,
        cycle_cost=3,
        resiliency=Resiliency(
            port_hours_per_year=round(ours, 4),
            cf_port_hours_per_year=round(cf, 4),
            resiliency_ratio=round(ceiling, 4),
            port_hours_per_engine_fit=round(per_fit, 4),
            engine_fit_for_parity=None if parity is None else round(parity, 4),
            engine_fit_for_ten_x=None if ten_x is None else round(ten_x, 4),
        ),
        **_build(lit=True, driven=True, up=PORTS),
    )


def simulate() -> list[LightState]:
    """One bit out through a port, the ledger, two failures, and what the
    resiliency claim needs."""
    n_cf = transceivers_in(PLUGGABLE_PATH, PORTS)
    w, cf_w = optics_watts(CPO_PATH, PORTS), optics_watts(PLUGGABLE_PATH, PORTS)
    return [*_original_steps(n_cf, w, cf_w), _resiliency_step(ORIGINAL_STEPS)]


#: Steps the trace had before the resiliency step was added (DCI-130). They
#: are pinned byte-identical in ``tests/test_scenarios.py``.
ORIGINAL_STEPS = 11


def _original_steps(n_cf: int, w: int, cf_w: int) -> list[LightState]:
    return [
        LightState(
            step=0,
            phase="dark",
            label="Racked, plumbed and cabled, dark",
            description=L(
                novice=(
                    "A network switch sits in a rack, switched off. A switch "
                    "passes data between computers; in an AI data center it "
                    "joins thousands of GPUs, the chips that train AI "
                    "models. Look at the front of this one. An ordinary "
                    "switch of this size has 72 sockets there, each holding "
                    "a transceiver, a plug-in module that turns electrical "
                    "signals into light. This switch has plain fibre "
                    "connectors instead, and a row of eighteen laser "
                    "modules. The transceiver counter on the right already "
                    "reads zero, against 72 for the ordinary switch. The "
                    "rest of the trace shows where that job went."
                ),
                plain=(
                    "A Q3450-LD sits racked, with coolant hoses, power and "
                    "fibre attached, and no light yet. Its faceplate has 144 "
                    "MPO fibre connectors and 18 laser modules, and no "
                    "transceiver cages. The same 144 ports on the pluggable "
                    "version of this switch need 72 twin-port transceiver "
                    "modules. That count is fixed by the build, so the "
                    "counters show it from the first step: 0 against 72."
                ),
                standard=(
                    "A Quantum-X Photonics Q3450-LD sits racked, plumbed and "
                    "cabled, dark: 4U, liquid cooled, four Quantum-X800 "
                    "ASICs, 144 ports of 800 Gb/s InfiniBand. Its faceplate "
                    "is 144 MPO fibre connectors and 18 external laser "
                    "source modules. There are no transceiver cages. The "
                    "Q3400-RA, the pluggable switch with the same ASICs, "
                    "presents the same 144 ports through 72 OSFP cages, "
                    "each taking a twin-port module. The transceiver count "
                    "is a property of the build, so it reads 0 against 72 "
                    "before anything is powered."
                ),
                technical=(
                    "Q3450-LD: 4 x Quantum-X800, 115.2 Tb/s, 144 x 800G XDR "
                    "on MPO, 18 ELS, 48 V busbar, liquid cooled. "
                    "Counterfactual: Q3400-RA, 144 ports over 72 OSFP cages "
                    "with twin-port 1.6T DSP modules. pluggableTransceivers "
                    "= transceivers_in(CPO_PATH) = 0; cf = 144 / 2 = 72. "
                    "Dark."
                ),
                expert="Q3450-LD, 144 x 800G on MPO. 0 pluggables vs 72. Dark.",
            ),
            active_regions=[],
            elapsed_seconds=0,
            **_build(lit=False, driven=False, up=0),
        ),
        LightState(
            step=1,
            phase="power",
            label="Coolant flowing, busbar live",
            description=L(
                novice=(
                    "Coolant starts to flow and power arrives. Liquid, not "
                    "air, carries the chips' heat away through hoses at "
                    "the back; two small fans remain for the rest of the "
                    "box. The four switch chips inside wake up. Cooling "
                    "matters more "
                    "than usual here, because the parts that will handle "
                    "light sit right against the chips, and they drift when "
                    "their temperature changes. Nothing is lit yet. The "
                    "lasers are still off."
                ),
                plain=(
                    "Coolant flows through the switch's two internal loops "
                    "and the 48 V busbar goes live. The four switch ASICs "
                    "power up. The optical engines on each package are "
                    "powered too, but they have no light to work with: the "
                    "lasers are in separate modules at the faceplate and "
                    "are still off."
                ),
                standard=(
                    "Coolant flows through four quick-disconnect connections "
                    "into two internal loops, and the 48 V DC busbar goes "
                    "live (Lambda's teardown; NVIDIA's hardware manual "
                    "agrees, and adds two fans). The four "
                    "Quantum-X800 ASICs come out of reset. NVIDIA gives the "
                    "reason for liquid cooling as the onboard silicon "
                    "photonics: the micro-ring modulators on each package "
                    "are sensitive to temperature. The external laser "
                    "sources are still off, so no port has light."
                ),
                technical=(
                    "4 x UQD04 coolant connections, two parallel loops, "
                    "PG25; 40-60 V busbar; 2 fans (NVIDIA manual v1.6, "
                    "Lambda). ASICs out of reset. Photonic ICs "
                    "biased; MRMs need thermal control, hence liquid on the "
                    "package and lasers off it. ELS dark, 0 of 144 lasers."
                ),
                expert="Loop and 48 V up, ASICs out of reset. ELS dark.",
            ),
            active_regions=["cooling", "busbar", "asic", "other-packages"],
            elapsed_seconds=120,
            **_build(lit=False, driven=False, up=0),
        ),
        LightState(
            step=2,
            phase="light",
            label="External lasers on: 144 lasers for 576 lanes",
            description=L(
                novice=(
                    "The lasers switch on. They are not inside the switch's "
                    "works. They sit in eighteen modules on the front, "
                    "eight lasers in each, 144 in all, and their light "
                    "travels back into the switch along glass fibres. This "
                    "light carries no data yet. It is a steady beam, like a "
                    "torch held still. One laser's light is split to serve "
                    "four data lanes. An ordinary switch would have a laser "
                    "for every lane, inside its transceivers: 576 of them "
                    "for the same ports. Lasers are the part most likely to "
                    "wear out, so having a quarter as many matters."
                ),
                plain=(
                    "The 18 external laser source modules switch on. Each "
                    "holds eight lasers, 144 in all, and sends steady, "
                    "unmodulated light along fibres to the optical engines. "
                    "Each laser feeds four of the switch's 576 lanes. A "
                    "pluggable build has a laser per lane inside its "
                    "modules, 576 for the same ports, which is where "
                    "NVIDIA's claim of four times fewer lasers comes from."
                ),
                standard=(
                    "The external laser sources (ELS) switch on: 18 modules "
                    "in the faceplate, eight continuous-wave lasers each, "
                    "144 lasers. Their light carries no data. It runs along "
                    "fibre to the optical engines, two laser inputs per "
                    "engine, and 72 engines take exactly 144. Each laser "
                    "lights four of the 576 lanes of 200 Gb/s. A pluggable "
                    "build puts the lasers inside the modules, one per lane "
                    "by the twin's count: 576. That ratio is NVIDIA's "
                    "four-times-fewer-lasers claim, reproduced. Lasers sit "
                    "at the faceplate because they are the part that fails "
                    "and the part that dislikes heat."
                ),
                technical=(
                    "18 ELS x 8 CW lasers = 144 = 72 engines x 2 laser "
                    "inputs. 576 lanes / 144 = 4 lanes per laser; one ELS "
                    "lights 32 lanes (NVIDIA states 32 of 576). CF: 576 "
                    "lasers at one per lane (assumption; yields NVIDIA's "
                    "4x). ELS is thermally separate from the package."
                ),
                expert="ELS on: 18 x 8 = 144 CW lasers, 4 lanes each. CF 576.",
            ),
            active_regions=["els-bank", "laser-fiber", *OSAS],
            elapsed_seconds=180,
            cycle_cost=2,
            **_build(lit=True, driven=False, up=0),
        ),
        LightState(
            step=3,
            phase="serdes",
            label="One bit crosses the package: about 4 dB, not 22",
            description=L(
                novice=(
                    "Now follow one bit. It leaves the switch chip as a "
                    "very fast electrical pulse, one of 200 billion a "
                    "second on its lane. Electrical signals that fast fade "
                    "quickly in copper. In an ordinary switch the pulse "
                    "must cross more than a foot of circuit board to reach "
                    "a transceiver at the front, and it arrives so weak "
                    "that a special chip has to rebuild it. Here the "
                    "converter is on the same small carrier as the switch "
                    "chip, under half an inch away. The dashed bar on the "
                    "map is the long copper run this switch does not have. "
                    "By NVIDIA's figures the signal keeps about 63 times "
                    "more of its strength."
                ),
                plain=(
                    "The ASIC sends a bit down one 200 Gb/s lane. In this "
                    "switch the lane crosses the chip package to an optical "
                    "engine under half an inch away, losing about 4 dB. In "
                    "a pluggable switch the same lane runs 14 to 16 inches "
                    "of board to a cage at the faceplate and loses up to "
                    "22 dB (both NVIDIA's figures). The 18 dB difference is "
                    "a factor of 63 in signal power. The dashed trace on "
                    "the map is that missing board run."
                ),
                standard=(
                    "The ASIC's SerDes, the circuit that drives each "
                    "high-speed lane, sends one bit at 200 Gb/s. It crosses "
                    "the package substrate to an optical engine that NVIDIA "
                    "says is under half an inch away, at about 4 dB of "
                    "electrical loss. In a pluggable switch the lane runs "
                    "14 to 16 inches over circuit board and connectors to "
                    "the faceplate, at up to 22 dB. The difference, 18 dB, "
                    "is a power ratio of 10 to the 1.8, which is 63: "
                    "NVIDIA's 63-times signal-integrity claim is this "
                    "subtraction. The ghost trace lights on this step to "
                    "show the copper that is absent."
                ),
                technical=(
                    "200G PAM4 SerDes to engine across the package: <0.5 "
                    "in, ~4 dB (NVIDIA). CF: 14-16 in of PCB plus the cage "
                    "connector, up to 22 dB (NVIDIA). Delta 18 dB = "
                    "10^1.8 = 63.1x, matching NVIDIA's 63x. The channel is "
                    "short enough to drop the module DSP."
                ),
                expert="SerDes to engine: ~4 dB vs ~22 dB. 18 dB = 63x.",
            ),
            active_regions=["asic", *OSAS, GHOST_TRACE],
            elapsed_seconds=181,
            **_build(lit=True, driven=True, up=0),
        ),
        LightState(
            step=4,
            phase="modulate",
            label="A micro-ring puts the bit on the light, with no DSP",
            description=L(
                novice=(
                    "The bit reaches the optical engine, where electricity "
                    "becomes light. The engine does not make light. It "
                    "takes the steady laser beam that arrived from the "
                    "front of the switch and switches it brighter and "
                    "dimmer in step with the data, using a silicon ring "
                    "smaller than a grain of dust. In an ordinary "
                    "transceiver a signal-cleaning chip, called a DSP, has "
                    "to repair the electrical signal first, and that chip "
                    "uses more than half the transceiver's power. Here the "
                    "signal arrived clean, so that chip is not needed."
                ),
                plain=(
                    "The optical engine puts the bit onto the laser light. "
                    "It uses a micro-ring modulator: a tiny silicon ring "
                    "that lets light through or holds it back as the "
                    "voltage on it changes. Because the electrical signal "
                    "only travelled across the package, it needs no DSP to "
                    "rebuild it. NVIDIA says the DSP takes more than half "
                    "of a 30 W pluggable module's power."
                ),
                standard=(
                    "The engine modulates the bit onto the light with a "
                    "micro-ring modulator: a ring of silicon waveguide, "
                    "tuned so that a small voltage moves it on or off the "
                    "laser's wavelength. Each engine has eight, one per "
                    "200 Gb/s lane, built by TSMC with the driver "
                    "electronics stacked on the photonic chip. No DSP "
                    "(digital signal processor) sits in this path. A "
                    "pluggable module needs one to rebuild a signal that "
                    "has lost 22 dB, and NVIDIA says it accounts for more "
                    "than half of a 1.6 Tb/s module's roughly 30 W."
                ),
                technical=(
                    "MRM, 200G PAM4 per wavelength, 8 per engine; TSMC "
                    "COUPE with the electronic IC stacked on the photonic "
                    "IC. No retimer or DSP in the lane. CF: DSP-retimed "
                    "module, DSP >50% of ~30 W (NVIDIA). MRMs are compact "
                    "and low-power and need thermal tuning."
                ),
                expert="MRM, 200G PAM4, no DSP. CF: DSP is >50% of ~30 W.",
            ),
            active_regions=[*OSAS, "laser-fiber", "els-bank"],
            elapsed_seconds=182,
            **_build(lit=True, driven=True, up=0),
        ),
        LightState(
            step=5,
            phase="faceplate",
            label="Out through the faceplate: 0 transceivers, not 72",
            description=L(
                novice=(
                    "The bit is light now, and it leaves the switch along a "
                    "glass fibre that runs to a connector on the front. "
                    "That connector is only a precise holder for fibre "
                    "ends. It has no chip, no laser and no power. The cable "
                    "plugs straight in. This is the moment the whole design "
                    "is for. On an ordinary switch, a transceiver would "
                    "stand here, and the bit would only become light inside "
                    "it. The dashed box on the map shows those 72 "
                    "transceivers. This switch has none, and the counter "
                    "says so: 0 against 72."
                ),
                plain=(
                    "The light leaves the engine on its own fibre and "
                    "reaches an MPO connector at the faceplate. Four lanes "
                    "out and four in share one connector, making one "
                    "800 Gb/s port; 576 lanes make 144 ports. The connector "
                    "is passive. A pluggable switch has a transceiver cage "
                    "here: 72 twin-port modules for the same ports. The "
                    "ghost cages light to show them. Transceivers in this "
                    "switch: 0."
                ),
                standard=(
                    "The modulated light leaves the engine on its own fibre "
                    "and runs inside the chassis to an MPO connector, a "
                    "passive push-on connector for a ribbon of fibres. Four "
                    "lanes each way make one 800 Gb/s port, and 576 lanes "
                    "make 144. Nothing at the faceplate converts anything. "
                    "On the Q3400-RA the same ports are 72 OSFP cages with "
                    "a twin-port 1.6 Tb/s module in each, and the "
                    "conversion happens there. The count here is 0, taken "
                    "from the path model: this path has no cage in it. The "
                    "ghost cages light to mark where 72 modules would "
                    "stand. Lambda puts it at scale: about 655,000 "
                    "transceivers in a 128,000-GPU data center."
                ),
                technical=(
                    "Engine: 8 Tx + 8 Rx fibres; 4 fibre pairs per MPO; "
                    "576 / 4 = 144 ports; 324 fibres per package including "
                    "36 laser inputs. transceivers_in(CPO_PATH, 144) = 0; "
                    "transceivers_in(PLUGGABLE_PATH, 144) = 72 (Q3400-RA: "
                    "144 ports over 72 OSFP). Lambda: ~655,000 modules at "
                    "128,000 GPUs."
                ),
                expert="576 fibres out to 144 MPO. Pluggables 0 vs 72.",
            ),
            active_regions=[*OSAS, "data-fiber", "mpo", GHOST_CAGES],
            elapsed_seconds=183,
            **_build(lit=True, driven=True, up=0),
        ),
        LightState(
            step=6,
            phase="link",
            label="The far end answers: 144 ports up",
            description=L(
                novice=(
                    "The light reaches whatever is at the other end of the "
                    "cable, and light comes back the same way. Returning "
                    "light enters through the same connector, runs along "
                    "its own fibre to the optical engine, and is turned "
                    "back into electricity right beside the switch chip. "
                    "All 144 ports are now working. One honest note: if "
                    "the other end is a server, its network card still "
                    "uses a plug-in transceiver. The transceiver has been "
                    "removed from the switch, not from the whole building."
                ),
                plain=(
                    "The far end of each link answers and all 144 ports "
                    "come up. Light arriving at an MPO connector runs to a "
                    "photodetector on the optical engine and crosses the "
                    "same short electrical hop into the ASIC. If the far "
                    "end is another switch like this one, the whole link "
                    "has no transceiver. If it is a server, the network "
                    "card still has a pluggable one."
                ),
                standard=(
                    "The far end answers and the links train: 144 ports up. "
                    "The receive direction mirrors the transmit one. Light "
                    "arrives at the MPO connector, runs on its own fibre to "
                    "a photodetector on the engine, and the recovered "
                    "signal crosses the package to the ASIC at the same "
                    "low loss. Between two of these switches neither end "
                    "has a transceiver. At a server the far end is still a "
                    "pluggable module in the network card; The Register "
                    "notes NVIDIA keeps pluggables on its ConnectX-9 "
                    "adapters. The deletion is at the switch."
                ),
                technical=(
                    "Rx: MPO to engine photodetector, ~4 dB electrical to "
                    "the ASIC. Links train, 144 x 800G XDR up. Switch to "
                    "switch: CPO both ends. Switch to host: pluggable "
                    "retained at the NIC (ConnectX-9, per The Register)."
                ),
                expert="Rx mirrors Tx. 144 up. NIC end still pluggable.",
            ),
            active_regions=[
                "asic", *OSAS, "data-fiber", "mpo", "far-end", "other-packages",
            ],
            elapsed_seconds=240,
            cycle_cost=2,
            **_build(lit=True, driven=True, up=PORTS),
        ),
        LightState(
            step=7,
            phase="ledger",
            label=f"The ledger: {w} W of optics, not {cf_w:,} W",
            description=L(
                novice=(
                    "Now add it up. NVIDIA says a transceiver of this kind "
                    "often uses 30 watts, and that its design does the same "
                    "job for as little as 9. This switch has 72 such "
                    "connections. Seventy-two times 30 is 2,160 watts; "
                    "seventy-two times 9 is 648. That multiplication is "
                    "this twin's, not NVIDIA's, and it comes to 1,512 "
                    "watts saved in one switch. A company called Lambda "
                    "measured a bigger gap for the whole box, 3,050 watts. "
                    "Nobody has published where the other 1,538 watts "
                    "go, so the twin does not pretend to know."
                ),
                plain=(
                    "The ledger. NVIDIA gives power per interface as often "
                    "30 W for a pluggable and as low as 9 W co-packaged. "
                    "The twin multiplies both by the switch's 72 interfaces "
                    "of 1.6 Tb/s: 2,160 W against 648 W, a saving of "
                    "1,512 W. That ratio is 3.3; NVIDIA's own claim is 3.5 "
                    "times. Lambda reports the whole switch at 3.95 kW "
                    "against 7.0 kW. The optics ledger covers 1,512 W of "
                    "that 3,050 W; the remaining 1,538 W is not itemised "
                    "in any source."
                ),
                standard=(
                    "The ledger, with each number's owner. NVIDIA: a "
                    "pluggable interface often draws 30 W, a co-packaged "
                    "one as low as 9 W. The twin reads an interface as "
                    "1.6 Tb/s, the size of module NVIDIA's other post "
                    "prices at about 30 W, and multiplies by 72: 2,160 W "
                    "of pluggable optics against 648 W, 1,512 W saved. The "
                    "ratio of the two figures is 3.3; NVIDIA claims 3.5 "
                    "times the power efficiency and does not publish the "
                    "baseline. Lambda: 3.95 kW for this switch against "
                    "7.0 kW for a standard one, 3,050 W apart. NVIDIA's "
                    "hardware manual lists the pluggable Q3400-RA at a "
                    "maximum of 7,000 W with active cables, the same number "
                    "as Lambda's standard switch, and the Q3450-LD at a "
                    "maximum of 4.3 kW. The twin's "
                    "optics ledger explains 1,512 W of that. The other "
                    "1,538 W is not itemised by any source and is carried "
                    "here as exactly that. Loss: 4 dB against 22 dB."
                ),
                technical=(
                    "Optics: 72 x 9 W = 648 W vs 72 x 30 W = 2,160 W; delta "
                    "1,512 W (twin's multiplication of NVIDIA's "
                    "per-interface figures, interface read as 1.6T). 30/9 = "
                    "3.33x vs NVIDIA's claimed 3.5x. Switch: 3,950 W vs "
                    "7,000 W (Lambda), delta 3,050 W, of which 1,538 W is "
                    "not itemised. NVIDIA manual v1.6 maxima: Q3450-LD "
                    "4.3 kW; Q3400-RA 7,000 W with active cables (2,900 W "
                    "typical with passive cables). Lasers 144 vs 576. Loss "
                    "4 vs 22 dB."
                ),
                expert=(
                    "648 W vs 2,160 W optics (twin, on NVIDIA's 9/30 W). "
                    "Lambda: 3.95 vs 7.0 kW."
                ),
            ),
            active_regions=[
                "cooling", "busbar", "asic", *OSAS, "els-bank",
                "other-packages", GHOST_CAGES,
            ],
            elapsed_seconds=300,
            cycle_cost=3,
            **_build(lit=True, driven=True, up=PORTS),
        ),
        LightState(
            step=8,
            phase="laserswap",
            label="A laser module fails: 8 ports dark, swapped at the faceplate",
            description=L(
                novice=(
                    "Now the cost of the design. Months later, one of the "
                    "eighteen laser modules fails. In an ordinary switch a "
                    "dead laser is inside one transceiver, and it takes "
                    "down that transceiver's two ports. Here each laser in "
                    "a module lights one port and a module holds eight, so "
                    "eight ports go dark at once. The repair is still done "
                    "at the front, with the switch left running. It is not "
                    "as casual as swapping a transceiver, though. NVIDIA's "
                    "manual describes a special pulling tool, a microscope "
                    "check and a cleaning of the fibre ends, and a limit of "
                    "thirty minutes with the slot empty, and it tells "
                    "owners to have NVIDIA's service people do the job. "
                    "Fewer, shared parts mean fewer failures, and each "
                    "failure reaches further."
                ),
                plain=(
                    "A laser module fails. NVIDIA's hardware manual maps "
                    "each of a module's eight lasers to one MPO connector, "
                    "so eight ports go dark, against two for a failed "
                    "pluggable module. The module is replaced at the "
                    "faceplate and the switch may stay powered. The "
                    "manual's procedure uses an extraction tool, inspects "
                    "and cleans the fibre connector, allows 30 minutes "
                    "without the module, and directs owners to NVIDIA "
                    "service for the swap. It describes no way for the "
                    "other lasers to cover for a failed one."
                ),
                standard=(
                    "An external laser source fails. NVIDIA's hardware "
                    "manual says each of the eight lasers in an ELS is "
                    "mapped one-to-one to an MPO connector and lights that "
                    "port's four lanes, so a failed module is eight ports "
                    "dark at once; a failed pluggable module takes its own "
                    "two. This is the blast radius the sharing buys. The "
                    "repair stays at the faceplate. NVIDIA calls the ELS a "
                    "field-replaceable unit, and the manual's procedure "
                    "lets the system stay powered: an extraction tool "
                    "releases the module, the fibre connector on the "
                    "module and in its cage is inspected with a scope and "
                    "cleaned, and the slot may not stay empty for more "
                    "than 30 minutes. The same manual tells owners not to "
                    "replace an ELS themselves and to go through NVIDIA "
                    "service, so this is a service call and not a "
                    "transceiver swap. The Register reports that external "
                    "lasers in designs like this can raise their output to "
                    "cover a failure; the manual describes nothing of the "
                    "kind for the Q3450-LD, so the twin counts all eight "
                    "ports."
                ),
                technical=(
                    "ELS fault: 8 emitters, each mapped 1:1 to one MPO "
                    "(4 x 200G lanes), so 32 lanes = 8 ports (NVIDIA "
                    "manual v1.6; no sparing or power sharing documented). "
                    "CF: one twin-port module, 2 ports. ELS is a faceplate "
                    "FRU: extraction jig, ELSFP connector inspection and "
                    "cleaning, system may stay powered, at most 30 min "
                    "with the slot empty; the manual routes replacement "
                    "through NVIDIA service. Lasers are Class 4. Repair "
                    "time illustrative. 136 of 144 ports up until the swap."
                ),
                expert="ELS fault: 8 ports (CF 2). Faceplate FRU, NVIDIA-serviced.",
            ),
            active_regions=["els-bank", "laser-fiber", "mpo"],
            elapsed_seconds=7_776_000,
            cycle_cost=4,
            **_build(lit=True, driven=True, up=PORTS, fault="els"),
        ),
        LightState(
            step=9,
            phase="enginefault",
            label="An optical sub-assembly fails: 6 ports dark, no faceplate swap",
            description=L(
                novice=(
                    "This is the hard one. The part that turns electricity "
                    "into light fails. In an ordinary switch that part is "
                    "inside a transceiver, so someone pulls the transceiver "
                    "out of the front and pushes in a new one. Two ports "
                    "are down for a few minutes. Here that part is mounted "
                    "next to the switch chip, deep inside a sealed, "
                    "liquid-cooled box, with its fibres attached. Six "
                    "ports go dark, and no published procedure lets a "
                    "technician fix it from the front. This twin assumes "
                    "the switch has to be taken out of service to repair "
                    "it. That is an assumption, and it is the price of "
                    "deleting the transceiver. It stays on screen longest."
                ),
                plain=(
                    "An optical sub-assembly fails. It carries three "
                    "engines, 24 lanes, so six ports go dark. In a "
                    "pluggable switch the same fault is one module pulled "
                    "from the faceplate. Here the part sits on the ASIC "
                    "package inside a sealed, liquid-cooled chassis. NVIDIA "
                    "says the sub-assembly is socketed, and other "
                    "reporting says faulty ones are replaced during "
                    "manufacturing test, but no source describes a field "
                    "swap. NVIDIA's hardware manual covers replacing laser "
                    "modules and fans on this switch, and nothing on the "
                    "package. The twin models it as a chassis repair, which "
                    "is its own reading. On the Ethernet switches the "
                    "engines are soldered down."
                ),
                standard=(
                    "An optical sub-assembly (OSA) fails: three engines, 24 "
                    "lanes, six ports dark. In the pluggable build the "
                    "optical engine lives in the module, so the same fault "
                    "is two ports and a faceplate swap. Here it is on the "
                    "ASIC package, behind the faceplate, in a liquid-cooled "
                    "chassis, with a sealed fibre interface. NVIDIA says "
                    "the Quantum-X sub-assemblies mate through a socket, "
                    "and APNIC's review says a module found faulty in "
                    "manufacturing test can be replaced; no source "
                    "describes replacing one in the field, and Lambda "
                    "describes everything but the lasers as inside the "
                    "sealed package. NVIDIA's hardware manual (v1.6, "
                    "November 2026) has replacement sections for this "
                    "switch's laser modules and fans and none for anything "
                    "on the package; what it does describe is draining the "
                    "switch's coolant to ship it back. The twin therefore "
                    "models this as a "
                    "chassis repair: the six ports stay down until the "
                    "switch is drained and serviced. That is the twin's "
                    "reading, not a documented procedure. On Spectrum-X "
                    "Photonics the engines are solder-reflowed to the "
                    "module, so there is no socket at all. This is the "
                    "longest stage."
                ),
                technical=(
                    "OSA fault: 3 engines x 8 lanes = 24 lanes = 6 ports. "
                    "CF: 2 ports, faceplate swap. Quantum-X OSA: "
                    "socket-based electrical interface, hermetically sealed "
                    "fibre interface (NVIDIA); replaceable at manufacturing "
                    "test (APNIC); no published field procedure (NVIDIA "
                    "manual v1.6 FRUs for the Q3450: ELS and fans; RMA "
                    "drain procedure for the switch). Modelled "
                    "as chassis service (twin's reading): "
                    "repairAtFaceplate = false, max dwell. Spectrum-X "
                    "Photonics engines are solder-reflowed."
                ),
                expert=(
                    "OSA fault: 6 ports (CF 2). Not a documented FRU; "
                    "chassis service assumed."
                ),
            ),
            active_regions=[FAILED_OSA, "data-fiber", "mpo"],
            elapsed_seconds=15_552_000,
            cycle_cost=6,
            **_build(lit=True, driven=True, up=PORTS, fault="osa"),
        ),
        LightState(
            step=10,
            phase="steady",
            label=f"Steady: 144 ports, 0 transceivers, {n_cf} never bought",
            description=L(
                novice=(
                    "Repaired and running. All 144 ports carry data, on "
                    "144 lasers where an ordinary switch would use 576, "
                    "and with no transceivers where it would use 72. The "
                    "electrical signal travels under half an inch. The "
                    "optics use about 648 watts by this twin's arithmetic, "
                    "against 2,160. In exchange, the part that makes the "
                    "light carry data can no longer be changed from the "
                    "front. NVIDIA's bet is that taking out the 72 "
                    "plug-in modules removes more failures than that "
                    "costs. It claims ten times better resilience, and "
                    "that figure is NVIDIA's own."
                ),
                plain=(
                    "Steady state: 144 ports up, no pluggable transceivers, "
                    "144 lasers in 18 replaceable modules, about 4 dB of "
                    "electrical loss per lane. The trade is fewer parts "
                    "and less power against a larger blast radius and one "
                    "repair that is no longer a faceplate job. NVIDIA "
                    "claims ten times the network resiliency from the "
                    "lower part count; that is a vendor claim with no "
                    "published baseline."
                ),
                standard=(
                    "Steady state. 144 ports of 800 Gb/s, 576 lanes, 72 "
                    "optical engines on four packages, 144 lasers in 18 "
                    "field-replaceable modules, and no pluggable "
                    "transceiver anywhere in the switch, where the "
                    "pluggable build has 72. The design trades "
                    "serviceability for part count and power: the most "
                    "failure-prone part stays replaceable at the "
                    "faceplate, and the optical engine moves out of reach. "
                    "NVIDIA claims ten times better network resiliency and "
                    "1.3 times faster deployment as a result; both are "
                    "NVIDIA's claims, without a published baseline. The "
                    "Ethernet versions, Spectrum-X Photonics SN6810 and "
                    "SN6800, apply the same idea with soldered engines."
                ),
                technical=(
                    "144 up. 0 pluggables, 144 lasers / 18 ELS (FRU), 72 "
                    "engines / 24 OSAs (no documented field swap). ~4 dB, "
                    "648 W optics (twin). NVIDIA claims: 3.5x power "
                    "efficiency, 63x signal integrity, 10x resiliency, "
                    "1.3x deployment, 4x fewer lasers. Spectrum-X "
                    "Photonics: SN6810 128 x 800G, SN6800 512 x 800G."
                ),
                expert="144 up, 0 pluggables, 144 lasers. ELS FRU; OSA not.",
            ),
            active_regions=list(REAL_REGIONS),
            elapsed_seconds=15_638_400,
            **_build(lit=True, driven=True, up=PORTS),
        ),
    ]
