"""What the board can get over USB-C once the cable is counted (DCI-249).

Pure arithmetic. :func:`app.engine.source_table` puts the day against a
source's rating at the source; this module adds the cable between that source
and the board. Two things happen on the way:

* the cable sets the current. A USB-C source offers more than 3 A only over a
  cable that identifies itself as a 5 A cable, so on an ordinary cable a 20 V
  supply stops at 60 W whatever its label says;
* the cable drops voltage. The board receives ``V * I - I**2 * R``.

Cable resistance is the worst case a compliant cable is allowed, not a typical
value: the USB Type-C specification caps the drop at 500 mV on VBUS and 250 mV
on ground at the cable's rated current, so the allowed round trip is 0.15 ohm
for a 5 A cable and 0.25 ohm for a 3 A cable. Source:
https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf
(section 4.4.1). Dell's own USB-C adapter for this model is listed at 20 V and
5.00 A, so it needs the 5 A cable to give its 100 W.

Nothing here says what the Pro 5 Micro does when the supply is short. That is
not published; the result is a number of watts.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

from .engine import ADAPTER_RATING_W, USB_C_ADAPTER_RATING_W, _steps, power_ledger
from .leveling import L
from .models import CableFigure, SuppliesResponse, Supply, SupplyStep

#: spec: the fixed voltage a 60 to 100 W USB Power Delivery contract uses.
PD_VOLTS = 20.0
#: spec: an ordinary cable, and an electronically marked 5 A cable.
ORDINARY_CABLE_A = 3.0
MARKED_CABLE_A = 5.0
#: spec: allowed drop at the cable's rated current, VBUS plus ground.
VBUS_DROP_V = 0.500
GROUND_DROP_V = 0.250
#: estimate: a fixed supply may sit 5% under its nominal voltage. From memory
#: of the USB Power Delivery specification; no source opened confirms it.
SOURCE_TOLERANCE = 0.05
LOW_VOLTS = PD_VOLTS * (1 - SOURCE_TOLERANCE)


@dataclass(frozen=True)
class PdContract:
    volts: float
    max_amps: float


def contract(source_w: float, cable_amps: float) -> PdContract:
    """The 20 V contract: the source's current or the cable's, if smaller."""
    return PdContract(PD_VOLTS, min(source_w / PD_VOLTS, cable_amps))


def cable_ohms(cable_amps: float) -> float:
    """The highest round-trip resistance a compliant cable may have."""
    return (VBUS_DROP_V + GROUND_DROP_V) / cable_amps


def board_max_w(c: PdContract, r_ohm: float, volts: float) -> float:
    """Most the board can receive at the contract's current limit."""
    return volts * c.max_amps - c.max_amps**2 * r_ohm


def source_power_for(board_w: float, volts: float, r_ohm: float) -> float:
    """Watts leaving the source when the board receives ``board_w``.

    The smaller root of ``I**2 * R - V * I + P = 0``, times the voltage.
    """
    if r_ohm == 0:
        return board_w
    disc = volts**2 - 4 * r_ohm * board_w
    if disc < 0:
        raise ValueError("no current delivers that much through this cable")
    return volts * (volts - sqrt(disc)) / (2 * r_ohm)


def usbc_ledger(
    loads: dict[str, float], c: PdContract, r_ohm: float, volts: float
) -> dict[str, float | None]:
    """:func:`app.engine.power_ledger` against what reaches the board.

    Same fields, to 0.01 W, plus ``source`` and ``cable`` (the watts leaving
    the source and the part that heats the cable). Those two, and the wall
    figures, are None when the step asks more than the board can get, because
    what would flow then is not known.
    """
    limit = board_max_w(c, r_ohm, volts)
    base = power_ledger(loads, limit)
    total = sum(loads.values())
    over = round(max(0.0, total - limit), 2)
    out: dict[str, float | None] = {
        **base,
        "headroom": round(limit - total, 2),
        "over": over,
        "source": None,
        "cable": None,
        "wall": None,
        "loss": None,
    }
    if over == 0:
        source = source_power_for(total, volts, r_ohm)
        wall = power_ledger({"source": source}, limit)
        out.update(
            source=round(source, 2),
            cable=round(source - total, 2),
            wall=wall["wall"],
            loss=wall["loss"],
        )
    return out


#: id, name, source watts, cable amps. The monitors' ratings are inputs chosen
#: for the picker, not figures Dell states for this machine.
USB_C_SUPPLIES = (
    ("usbc-100-5a", "100 W USB-C adapter, 5 A cable", USB_C_ADAPTER_RATING_W, MARKED_CABLE_A),
    ("usbc-100-3a", "100 W USB-C adapter, ordinary 3 A cable", USB_C_ADAPTER_RATING_W, ORDINARY_CABLE_A),
    ("monitor-90-5a", "90 W USB-C monitor, 5 A cable", 90.0, MARKED_CABLE_A),
    ("monitor-90-3a", "90 W USB-C monitor, ordinary 3 A cable", 90.0, ORDINARY_CABLE_A),
    ("monitor-65-5a", "65 W USB-C monitor, 5 A cable", 65.0, MARKED_CABLE_A),
    ("monitor-65-3a", "65 W USB-C monitor, ordinary 3 A cable", 65.0, ORDINARY_CABLE_A),
)

TITLE = "Choose the supply and the cable"

INTRO = L(
    standard=(
        "On USB-C the cable is part of the budget. A source offers more than "
        "3 A only over a cable that identifies itself as a 5 A cable, so at "
        "20 V an ordinary cable stops at 60 W. The cable also drops some "
        "voltage, so the board gets less than the label says. Choose a supply "
        "and the counters follow it."
    ),
    novice=(
        "When this computer is powered through its USB-C socket, the cable "
        "matters as much as the brick. Ordinary USB-C cables carry up to 3 "
        "amps. Thicker ones carry 5 amps and have a small chip that says so. "
        "If the chip is missing, the charger holds back and gives at most 60 "
        "watts, even if 100 is printed on it. A little power is also lost as "
        "warmth along the wire. Choose a supply below and the numbers beside "
        "the picture change to match."
    ),
    expert=(
        "20 V PD: over 3 A needs an e-marked cable, else 60 W at the source. "
        "Board power = VI - I²R at the cable's allowed IR drop."
    ),
)

CAVEAT = L(
    standard=(
        "These are worst cases for cables that meet the specification; a good "
        "cable loses less. The 5% low voltage is an estimate, and the loads "
        "are illustrative. What the machine does on a supply that is too "
        "small is not published. The counter shows how short the supply is, "
        "not what happens."
    ),
    novice=(
        "We used the most power a cable that follows the rules may lose, so a "
        "good cable will do better than this. The slightly low voltage is our "
        "estimate, and so are the watts each part of the computer uses. Dell "
        "does not say what the computer does when its supply is too small. "
        "The counter tells you how many watts are missing. It does not tell "
        "you what the computer would do about it."
    ),
    expert=(
        "Worst-case compliant cable. -5% source voltage is an estimate; loads "
        "illustrative. Undersupply behaviour unpublished, not modelled."
    ),
)


def _usbc_supply(sid: str, name: str, source_w: float, cable_a: float) -> Supply:
    c = contract(source_w, cable_a)
    r = cable_ohms(cable_a)
    steps = []
    for i, s in enumerate(_steps()):
        nominal = usbc_ledger(s["loads"], c, r, PD_VOLTS)
        low = usbc_ledger(s["loads"], c, r, LOW_VOLTS)
        steps.append(
            SupplyStep(
                step=i,
                phase=s["phase"],
                headroom_watts=nominal["headroom"],
                over_watts=nominal["over"],
                headroom_low_watts=low["headroom"],
                over_low_watts=low["over"],
                source_watts=nominal["source"],
                cable_loss_watts=nominal["cable"],
                wall_watts=nominal["wall"],
                adapter_loss_watts=nominal["loss"],
            )
        )
    return Supply(
        id=sid,
        name=name,
        source_rating_watts=source_w,
        cable_amps=cable_a,
        contract_amps=c.max_amps,
        cable_ohms=r,
        board_max_watts=round(board_max_w(c, r, PD_VOLTS), 2),
        board_max_low_watts=round(board_max_w(c, r, LOW_VOLTS), 2),
        steps=steps,
    )


def _barrel_supply() -> Supply:
    """The shipped adapter exactly as the trace has it: no cable modelled."""
    steps = []
    for i, s in enumerate(_steps()):
        led = power_ledger(s["loads"], ADAPTER_RATING_W)
        steps.append(
            SupplyStep(
                step=i,
                phase=s["phase"],
                headroom_watts=led["headroom"],
                over_watts=led["over"],
                headroom_low_watts=led["headroom"],
                over_low_watts=led["over"],
                source_watts=led["system"],
                cable_loss_watts=None,
                wall_watts=led["wall"],
                adapter_loss_watts=led["loss"],
            )
        )
    return Supply(
        id="barrel",
        name="90 W barrel adapter",
        source_rating_watts=ADAPTER_RATING_W,
        board_max_watts=ADAPTER_RATING_W,
        board_max_low_watts=ADAPTER_RATING_W,
        steps=steps,
    )


def supplies_response() -> SuppliesResponse:
    """Every supply in the picker, the shipped adapter first."""
    return SuppliesResponse(
        title=TITLE,
        intro=INTRO,
        caveat=CAVEAT,
        nominal_volts=PD_VOLTS,
        low_volts=LOW_VOLTS,
        figures=[
            CableFigure(
                label="Allowed resistance, 5 A cable",
                value=f"{cable_ohms(MARKED_CABLE_A):.2f} Ω",
                basis="from the USB Type-C specification",
            ),
            CableFigure(
                label="Allowed resistance, 3 A cable",
                value=f"{cable_ohms(ORDINARY_CABLE_A):.2f} Ω",
                basis="from the USB Type-C specification",
            ),
            CableFigure(
                label="Low end of a 20 V supply",
                value=f"{LOW_VOLTS:.1f} V",
                basis="estimate",
            ),
        ],
        supplies=[_barrel_supply(), *(_usbc_supply(*s) for s in USB_C_SUPPLIES)],
    )
