"""Use-case build sheets for the N2248PX-ON twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Budgets come from the twin's own table (budget.py);
deployments are illustrative, not named customers."""

from __future__ import annotations

from .budget import TYPE3_W, budget_w, buys, port_sum_w
from .engine import simulate
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_ONE_LOW, _TWO_LOW = budget_w(1, "low"), budget_w(2, "low")
_ONE_HIGH, _TWO_HIGH = budget_w(1, "high"), budget_w(2, "high")
_B1L = buys(1, "low")
_T = {s.phase: s for s in simulate()}
_LOW = {s.phase: s for s in simulate("stays-on-120v")}

USE_CASES: list[UseCase] = [
    UseCase(
        id="school-wing-120v",
        title="A school wing whose closet has a 120 V outlet",
        summary="Cameras and access points for one wing, on the outlet that was already in the closet.",
        narrative=[
            L(
                novice=(
                    "A school adds cameras and Wi-Fi to one wing. The "
                    "wiring closet has an ordinary 120-volt outlet and the "
                    "switch arrives with one power supply. On paper the "
                    "switch can power 48 devices. On that outlet it has "
                    f"{_ONE_LOW} watts to give, and of the first 32 devices "
                    f"only {_T['plug'].ports_powered} come on. Nobody "
                    "ordered the wrong switch. The question that was not "
                    "asked at the site survey was what the outlet is."
                ),
                standard=(
                    "A wing gets 18 cameras and 14 access points on one "
                    "N2248PX-ON, in a closet with a 120 V circuit and the "
                    f"one supply the switch ships with. The budget is "
                    f"{_ONE_LOW} W against {_T['plug'].poe_demand_w:,.0f} W "
                    f"of class reservations: {_T['plug'].ports_powered} "
                    f"ports power. A second supply brings {_TWO_LOW:,} W "
                    f"and all 32, which is where a low-line closet tops "
                    f"out: a full faceplate needs {port_sum_w():,} W."
                ),
                expert=(
                    f"32 PDs, 1 PSU, low line: {_ONE_LOW} W, "
                    f"{_T['plug'].ports_powered}/32. 2 PSU: {_TWO_LOW:,} W, 32/32."
                ),
            ),
            (
                f"If the wing later fills all 48 ports and the circuit is still 120 V, "
                f"two supplies are {_LOW['fill'].shortfall_w:,.0f} W short and "
                f"{_LOW['fill'].ports_denied + _LOW['fill'].ports_shed} ports are dark. The "
                f"stays-on-120v run plays that out."
            ),
        ],
        config=[
            UseCaseItem(category_id="circuit", option_id="low-line", qty=1,
                        rationale="The outlet the closet already has."),
            UseCaseItem(category_id="supplies", option_id="psu-1600-ac", qty=2,
                        rationale=f"The second supply takes the budget from {_ONE_LOW} W to {_TWO_LOW:,} W."),
            UseCaseItem(category_id="poe-mode", option_id="class-based", qty=1,
                        rationale="The default trace's reservation; access points set to high priority."),
            UseCaseItem(category_id="devices", option_id="camera", qty=18,
                        rationale="On the 30 W half."),
            UseCaseItem(category_id="devices", option_id="access-point", qty=14,
                        rationale="On the 60 W half."),
        ],
        outcomes=[
            Stat(label="Budget, one supply", value=f"{_ONE_LOW} W (Dell, read 2026-12-18)"),
            Stat(label="Devices powered on one supply", value=f"{_T['plug'].ports_powered} of 32 (computed)"),
            Stat(label="Budget, two supplies", value=f"{_TWO_LOW:,} W (Dell, read 2026-12-18)"),
            Stat(label="Devices powered on two", value=f"{_T['second-supply'].ports_powered} of 32 (computed)"),
            Stat(label="60 W ports on one supply", value=f"{_B1L.type3_alone} by the round sum; Dell's guide prints 9"),
        ],
    ),
    UseCase(
        id="new-closet-240v",
        title="A new building whose closets are wired at 208 or 240 V",
        summary="Every port loaded, and a plan for the day a supply fails.",
        narrative=[
            L(
                novice=(
                    "A new building is wired with higher-voltage circuits "
                    "in its closets from the start. Here two supplies give "
                    f"the switch its full {_TWO_HIGH:,} watts, enough for a "
                    "device at full strength on every one of the 48 "
                    "sockets. The thing left to plan is a bad day. If one "
                    f"supply fails, {_ONE_HIGH:,} watts are left, and the "
                    "switch turns off the devices marked least important "
                    "until the rest fit. Someone has to decide in advance "
                    "which devices those are."
                ),
                standard=(
                    f"On 200 to 240 V two supplies give {_TWO_HIGH:,} W, "
                    f"the ports' own sum, so 24 cameras and 24 access "
                    f"points all power. A supply fault leaves "
                    f"{_ONE_HIGH:,} W: {_T['supply-lost'].ports_shed} ports "
                    f"are shed by priority and "
                    f"{_T['supply-lost'].ports_powered} stay up. The "
                    f"priorities are the design decision. Dell's "
                    f"specifications point to an external power shelf for "
                    f"full-load PoE redundancy."
                ),
                expert=(
                    f"High line, 2 PSU: {_TWO_HIGH:,} W, 48/48. PSU loss: "
                    f"{_ONE_HIGH:,} W, {_T['supply-lost'].ports_powered}/48."
                ),
            ),
            (
                f"One supply on the high line covers "
                f"{_T['supply-lost'].aps_powered} access points at {TYPE3_W} W and no "
                f"cameras, because access points were set to high priority. Reserving by "
                f"LLDP request sheds 9 ports in the same fault, not "
                f"{_T['supply-lost'].ports_shed} (the lldp-negotiated run; its request "
                f"figures are estimates)."
            ),
        ],
        config=[
            UseCaseItem(category_id="circuit", option_id="high-line", qty=1,
                        rationale=f"The full {_TWO_HIGH:,} W needs the high line."),
            UseCaseItem(category_id="supplies", option_id="psu-1600-ac", qty=2,
                        rationale="Both bays filled."),
            UseCaseItem(category_id="power-shelf", option_id="mps-1s", qty=1,
                        rationale="Dell's route to full-load PoE with a supply out; its budget rows were not re-read."),
            UseCaseItem(category_id="poe-mode", option_id="class-based", qty=1,
                        rationale="Priorities decide which ports a supply fault turns off."),
            UseCaseItem(category_id="devices", option_id="camera", qty=24,
                        rationale="Low priority in the trace."),
            UseCaseItem(category_id="devices", option_id="access-point", qty=24,
                        rationale="High priority in the trace."),
            UseCaseItem(category_id="uplinks", option_id="sfp28-uplinks", qty=2,
                        rationale="Two 25GbE uplinks to the building's distribution switches (illustrative)."),
        ],
        outcomes=[
            Stat(label="Budget, two supplies", value=f"{_TWO_HIGH:,} W (quoted, not re-read)"),
            Stat(label="Ports powered", value="48 of 48 (computed)"),
            Stat(label="Budget with one supply out", value=f"{_ONE_HIGH:,} W (quoted, not re-read)"),
            Stat(label="Ports shed in that fault", value=f"{_T['supply-lost'].ports_shed}, {_T['supply-lost'].shed_w:,.0f} W (computed)"),
        ],
    ),
]
