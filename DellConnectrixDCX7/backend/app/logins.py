"""Who knows whom, device by device (DCI-321). Pure.

The trace carries totals: five ports logged in, five names registered, three
sessions. This module says which device is where at each phase, so the map can
draw a login ladder on every device, the address fabric login gave it, and on
each host the directory the name server returned.

Everything comes from the engine's own cast and rule. ``sees`` is
``engine.visible_targets``, so a directory card cannot disagree with the
zoning rule, and ``refused`` is the engine's ``PROBE``.

**The addresses are an illustration.** A Fibre Channel address is 24 bits,
written here as domain, area, port in hex. Fabric OS's factory domain ID is 1.
The area shown is the port's index on the chassis, counting 48 ports to a
blade: the hosts on the first blade drawn, the array ports on the second. A
real ED-DCX7 numbers areas by slot and addressing mode, so these will not
match a real port's address.
"""

from __future__ import annotations

from .engine import HOSTS, PORT_BLADES, PROBE, TARGETS, visible_targets, zoned
from .leveling import L
from .models import DeviceRung, RungsResponse, RungStep

#: Trace phases in order (``models.FabricPhase``).
PHASES = [
    "off", "boot", "link", "flogi", "nameserver", "zoning", "plogi", "io",
    "probe", "slowdrain", "quarantine", "steady",
]

RUNG_NAMES = ["address", "registered", "zoned", "session"]

#: The rung every device has reached by the end of a phase.
_FIRST_PHASE_OF_RUNG = {1: "flogi", 2: "nameserver", 3: "zoning", 4: "plogi"}

#: Illustrative. Fabric OS's factory domain ID.
DOMAIN = 0x01
#: Ports on one of the director's port blades (Dell lists 48-port 64G blades).
PORTS_PER_BLADE = 48

#: Which blade each device is cabled to, and its port on that blade.
_ATTACHED = {
    **{h: (PORT_BLADES[0], i) for i, h in enumerate(HOSTS)},
    **{t: (PORT_BLADES[1], i) for i, t in enumerate(TARGETS)},
}


def area(device: str) -> int:
    blade, port = _ATTACHED[device]
    return PORT_BLADES.index(blade) * PORTS_PER_BLADE + port


def fcid(device: str) -> str:
    """The device's illustrative 24-bit address, ``DD AA PP`` in hex."""
    return f"{DOMAIN:02X} {area(device):02X} 00"


def rung_at(phase: str) -> int:
    """The highest rung a host has reached in ``phase``."""
    at = PHASES.index(phase)
    return max(
        (r for r, first in _FIRST_PHASE_OF_RUNG.items() if at >= PHASES.index(first)),
        default=0,
    )


def rungs_for(phase: str) -> list[DeviceRung]:
    """Every device's place on the ladder in ``phase``."""
    rung = rung_at(phase)
    probed = PHASES.index(phase) >= PHASES.index("probe")
    out: list[DeviceRung] = []
    for h in HOSTS:
        sees = visible_targets(h) if rung >= 3 else []
        out.append(
            DeviceRung(
                device=h,
                kind="host",
                rung=rung,
                fcid=fcid(h) if rung >= 1 else None,
                sees=sees,
                refused=[PROBE[1]] if probed and h == PROBE[0] else [],
                sessions=len(sees) if rung >= 4 else 0,
            )
        )
    for t in TARGETS:
        out.append(
            DeviceRung(
                device=t,
                kind="storage",
                # A target opens no session of its own; it receives them.
                rung=min(rung, 3),
                fcid=fcid(t) if rung >= 1 else None,
                sessions=sum(1 for h in HOSTS if zoned(h, t)) if rung >= 4 else 0,
            )
        )
    return out


ADDRESS_NOTE = L(
    standard=(
        "The addresses are an illustration. A Fibre Channel address is 24 bits, "
        "shown as domain, area and port in hex. Domain 01 is Fabric OS's factory "
        "domain ID; the area is the port's place on the chassis counting 48 ports "
        "to a blade. A real ED-DCX7 port's address depends on its slot and the "
        "addressing mode and will not match."
    ),
    novice=(
        "The three pairs of characters under each device are its address on the "
        "storage network, which the director hands out when the device logs in. "
        "The ones shown here are made up to look right: 01 is the number a new "
        "director gives itself, and the middle pair counts the sockets, 48 to a "
        "card. On a real director the numbers follow which slot the card is in "
        "and how addressing is set up, so they would be different."
    ),
    plain=(
        "The addresses shown are an illustration, not what a real director would "
        "assign. A Fibre Channel address has three parts, written in hex: domain, "
        "area and port. Domain 01 is the factory setting; the area counts ports "
        "across the chassis, 48 to a blade. On a real ED-DCX7 the area depends on "
        "the slot and the addressing mode."
    ),
    technical=(
        "Illustrative FCIDs: domain 01 (factory default), area = chassis port "
        "index at 48 ports a blade, port byte 00. Real areas depend on slot and "
        "addressing mode."
    ),
    expert="FCIDs illustrative: D=01, A=port index (48/blade), P=00. Not real PID assignment.",
)

RUNGS_RESPONSE = RungsResponse(
    rung_names=RUNG_NAMES,
    phases=[RungStep(phase=p, devices=rungs_for(p)) for p in PHASES],
    address_note=ADDRESS_NOTE,
)
