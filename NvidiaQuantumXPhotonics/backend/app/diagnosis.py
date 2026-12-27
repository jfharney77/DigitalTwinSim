"""Fault finding from the pattern of dark ports (TI-067). Pure data.

With no transceiver to move from port to port, the first clue to which part
failed is how many ports stopped together. ``candidates(n)`` is the twin's
decision table: each count is the blast radius of one part, derived from the
engine's published counts. It is this twin's reasoning, not an NVIDIA
troubleshooting chart.

The five fault branches themselves are traces in ``scenarios.py``; this module
holds the table, the list of causes, the pluggable build's sequence beside
each, and what was read about the switch's own diagnostics.

Which ports sit behind which part is not published. The drawn port is this
twin's choice, inside the block of the laser module the other scenarios fail.
"""

from __future__ import annotations

from .engine import (
    FAILED_ELS,
    LANES_PER_ENGINE,
    lanes_per_port,
    ports_of,
    ports_per_els,
    ports_per_osa,
)
from .leveling import L
from .models import DecisionRow, DiagnosisCause, DiagnosisResponse, SourceLink

#: The port that goes dark (0 to 143), the second in laser module
#: ``FAILED_ELS``'s block, and the working neighbour its fibre is traded with.
NEIGHBOUR_PORT, FAULTY_PORT = ports_of("els", FAILED_ELS - 1)[:2]


def ports_per_engine() -> int:
    """Ports one optical engine's lanes make up."""
    return LANES_PER_ENGINE // lanes_per_port()


def decision_table() -> list[DecisionRow]:
    """One row for each count that one part (or one port's path) explains."""
    loopback = "Loopback test on the dark ports"
    return [
        DecisionRow(
            ports_down=1,
            candidates=[
                "the connector at the faceplate",
                "the fibre",
                "the far end",
                "one laser",
                "one lane inside an engine or the switch chip",
            ],
            first_action="Clean and reseat at the faceplate",
            field_repair=(
                "Yes for the connector, fibre and far end. A laser goes to "
                "NVIDIA service with its module. A lane inside has none "
                "documented."
            ),
        ),
        DecisionRow(
            ports_down=ports_per_engine(),
            candidates=["one optical engine", "two one-port faults at once"],
            first_action=loopback,
            field_repair="None documented",
        ),
        DecisionRow(
            ports_down=ports_per_osa(),
            candidates=["one optical sub-assembly"],
            first_action=loopback,
            field_repair="None documented",
        ),
        DecisionRow(
            ports_down=ports_per_els(),
            candidates=["one laser module"],
            first_action="Replace the module",
            field_repair="Yes, by NVIDIA service",
        ),
    ]


def candidates(ports_down: int) -> list[str]:
    """The parts whose failure takes exactly ``ports_down`` ports together.
    Empty when no single part has that count."""
    for row in decision_table():
        if row.ports_down == ports_down:
            return row.candidates
    return []


# --- the causes a reader can pick ---------------------------------------------

CONNECTOR, FIBRE, FAR_END, LASER, ENGINE = (
    "connector", "fibre", "far-end", "laser", "engine",
)
CAUSE_IDS = [CONNECTOR, FIBRE, FAR_END, LASER, ENGINE]
DEFAULT_CAUSE = CONNECTOR

_READ = "Read which port is down"
_CLEAN = "Clean and reseat the connector"
_SWAP = "Swap the transceiver"
_MOVE = "Trade fibres with a working port"
_LOOP = "Loopback test"
_MODULE = "NVIDIA service replaces the laser module"
_VERDICT = "Verdict"

#: The pluggable build's sequence for each cause. A transceiver swap clears
#: (or repairs) the whole switch side in one move.
PLUGGABLE_STEPS = {
    CONNECTOR: [_READ, _CLEAN, _VERDICT],
    FIBRE: [_READ, _CLEAN, _SWAP, _LOOP, _VERDICT],
    FAR_END: [_READ, _CLEAN, _SWAP, _LOOP, _VERDICT],
    LASER: [_READ, _CLEAN, _SWAP, _VERDICT],
    ENGINE: [_READ, _CLEAN, _SWAP, _VERDICT],
}

#: This switch's sequence for each cause; ``tests`` pin it to the trace.
CPO_STEPS = {
    CONNECTOR: [_READ, _CLEAN, _VERDICT],
    FIBRE: [_READ, _CLEAN, _MOVE, _LOOP, _VERDICT],
    FAR_END: [_READ, _CLEAN, _MOVE, _LOOP, _VERDICT],
    LASER: [_READ, _CLEAN, _MOVE, _LOOP, _MODULE, _VERDICT],
    ENGINE: [_READ, _CLEAN, _MOVE, _LOOP, _MODULE, _VERDICT],
}


def _cause(cause_id: str, label: str, verdict: str, replaced: str) -> DiagnosisCause:
    return DiagnosisCause(
        id=cause_id,
        label=label,
        verdict=verdict,
        part_replaced=replaced,
        steps=CPO_STEPS[cause_id],
        pluggable_steps=PLUGGABLE_STEPS[cause_id],
    )


CAUSES = [
    _cause(CONNECTOR, "Dirt on the connector at the faceplate",
           "Named: the connector. Cleaned, port up.", "nothing"),
    _cause(FIBRE, "A damaged fibre",
           "Named: the fibre. Replaced, port up.", "the fibre"),
    _cause(FAR_END, "The transceiver at the far end",
           "Named: the far end. Its transceiver is swapped, port up.",
           "the far transceiver"),
    _cause(LASER, "One laser in a laser module",
           "Named only by a service swap: the laser. Port up.",
           "the laser module"),
    _cause(ENGINE, "One lane inside the optical engine or switch chip",
           "Not separable further: inside the chassis. Port stays down.",
           "a laser module that was not at fault"),
]

SOURCES = [
    SourceLink(
        label="NVIDIA XDR switch manual v1.6, LED Notifications (port LEDs)",
        url="https://networking-docs.nvidia.com/xdrswitcheshw/1.6/led-notifications",
    ),
    SourceLink(
        label=(
            "NVIDIA NVOS user manual for InfiniBand switches, Link "
            "Diagnostic Commands (a status code per interface)"
        ),
        url="https://networking-docs.nvidia.com/nvosinfinibandum/25.03.1014/link-diagnostic-commands",
    ),
    SourceLink(
        label="NVIDIA Firmware Tools, mlxlink (counters, BER, loopback modes)",
        url="https://networking-docs.nvidia.com/mftswum/4.37.0/mlxlink-utility",
    ),
    SourceLink(
        label=(
            "NVIDIA XDR switch manual v1.6, Cable Installation (the Q3450's "
            "144 MPO connectors and 144 ports)"
        ),
        url="https://networking-docs.nvidia.com/xdrswitcheshw/1.6/cable-installation",
    ),
    SourceLink(
        label=(
            "VIAVI, a maker of fibre inspection tools, on connector "
            "contamination"
        ),
        url="https://blog.viavisolutions.com/?p=1466",
    ),
    SourceLink(
        label="Cisco, inspection and cleaning of fibre-optic connections",
        url="https://www.cisco.com/c/en/us/support/docs/optical/synchronous-digital-hierarchy-sdh/51834-cleanfiber2.html",
    ),
]

DIAGNOSIS = DiagnosisResponse(
    title="How many ports went dark together",
    summary=L(
        novice=(
            "On an ordinary switch you fix a bad port by moving its plug-in "
            "transceiver somewhere else and seeing whether the fault moves "
            "with it. This switch has no transceiver to move. So the first "
            "clue is a number: how many ports stopped at the same moment. "
            "Each part inside takes a different number down with it. The "
            "table is this twin's own reasoning from the part counts."
        ),
        standard=(
            "With no transceiver to move, the count of ports that fail "
            "together is the first clue to which part failed. The table is "
            "this twin's reasoning from the published part counts, not an "
            "NVIDIA troubleshooting chart."
        ),
        expert="Triage by simultaneous port count. Twin's reasoning, not NVIDIA's.",
    ),
    table=decision_table(),
    causes=CAUSES,
    notes=[
        L(
            novice=(
                "The switch is not blind. Each port has a light, its "
                "software reports a status code for each link, and a "
                "diagnostic tool can count errors. What is gone is one "
                "test: pulling the transceiver and trying it elsewhere."
            ),
            standard=(
                "The switch still has its diagnostics: port LEDs, a link "
                "diagnostic code per interface in NVOS, and error counters "
                "and loopback modes in mlxlink. What is gone is the "
                "transceiver swap."
            ),
            expert="LEDs, NVOS link codes, mlxlink remain. Only the module swap is gone.",
        ),
        L(
            novice=(
                "Nothing this twin read says the switch reports the light "
                "level of each port or the health of each laser. If it "
                "does, the hunt would be shorter than shown here."
            ),
            standard=(
                "No page read says this switch reports optical power per "
                "port or per laser. If it does, the sequence is shorter "
                "than the one shown."
            ),
            expert="Per-port/per-laser optical telemetry: not found. Would shorten this.",
        ),
        L(
            novice=(
                "NVIDIA's manual says each laser feeds one connector. That a "
                "connector is one port is this twin's reading. The "
                "manual's cabling page says each connector carries two "
                "ports and also that there are 144 ports on 144 "
                "connectors, and both cannot be true. The twin follows the "
                "counts. If a connector did carry two ports, dirt on it "
                "would stop two."
            ),
            standard=(
                "The manual maps each laser to one MPO connector. One port "
                "per connector is the twin's reading: the manual's cabling "
                "page says each of the 144 connectors supports two ports, "
                "for a total of 144 ports, which cannot both hold. The twin "
                "follows the lane counts. With two ports a connector, a "
                "dirty one would take two."
            ),
            expert=(
                "1 port/MPO assumed. Manual cabling page is self-inconsistent "
                "(2 ports per MPO, 144 total)."
            ),
        ),
        L(
            novice=(
                "Which port is wired to which part is not published. The "
                "port drawn dark, the neighbour it trades fibres with and "
                "the laser module behind them are this twin's choice."
            ),
            standard=(
                "Port-to-part wiring is not published. The dark port, the "
                "neighbour it trades with and the module behind them are "
                "the twin's choice."
            ),
            expert="Port map unpublished; drawn ports are arbitrary.",
        ),
        L(
            novice=(
                "Trading fibres with a working port, plugging a loop into a "
                "connector so a port talks to itself, and using a laser "
                "module replacement to tell a laser from the parts behind "
                "it are tests this twin designed. NVIDIA documents none of "
                "them as a procedure for this switch."
            ),
            standard=(
                "The fibre trade, the MPO loopback plug and the use of a "
                "laser-module replacement to separate a laser from an "
                "engine lane are the twin's test design. NVIDIA documents "
                "none of them as a procedure for this switch."
            ),
            expert="Fibre trade, loopback plug, ELS-as-test: twin's design.",
        ),
        L(
            novice=(
                "Dirt is worth cleaning off first. VIAVI, which sells fibre "
                "inspection tools, calls dirty connectors the single "
                "greatest cause of fibre failures, and Cisco says any "
                "contamination can make a part or a whole system fail."
            ),
            standard=(
                "Cleaning comes first: VIAVI, a maker of inspection tools, "
                "calls connector contamination the single greatest cause of "
                "fibre-related failure, and Cisco says any contamination "
                "can fail a component or a system."
            ),
            expert="Contamination: VIAVI calls it the top fibre failure cause (vendor claim).",
        ),
    ],
    sources=SOURCES,
)
