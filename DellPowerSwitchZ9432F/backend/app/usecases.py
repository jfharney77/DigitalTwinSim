"""Use-case build sheets for the Z9432F-ON twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Watts come from the twin's own arithmetic
(budget.py) on Dell's quoted ceilings; deployments are illustrative, not
named customers."""

from __future__ import annotations

from .budget import (
    ALL_PORT_WATTS,
    BUILD_BY_ID,
    HIGH_POWER_PORTS,
    HIGH_POWER_WATTS,
    accepted,
    check_ports,
    over_budget,
)
from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _sum(build_id: str) -> tuple[int, int, int]:
    b = BUILD_BY_ID[build_id]
    checks = check_ports(b.port_watts, b.airflow)
    return sum(c.watts for c in checks if accepted(c)), over_budget(checks), sum(b.port_watts)


_W, _OVER, _ASKED = _sum("normal-airflow")
_RW, _ROVER, _RASKED = _sum("reverse-airflow")

USE_CASES: list[UseCase] = [
    UseCase(
        id="lakehouse-spine",
        title="A spine over the lakehouse's leaves",
        summary="Ports to the cold aisle, a few long links out of the hall, and every cage full.",
        narrative=[
            L(
                novice=(
                    "A data platform fills several racks, and each rack "
                    "has its own switch at the top. This switch sits "
                    "above them and ties the racks together. Most of its "
                    "cables are short and stay in the room, and their "
                    f"optics want {ALL_PORT_WATTS} watts. Four cables go "
                    "to another building, and the optics that can reach "
                    f"that far want {HIGH_POWER_WATTS}. Because the switch "
                    "was ordered with air coming in at the sockets, Dell's "
                    "rule accepts all of them."
                ),
                standard=(
                    "A spine for the leaf switches the DellDataLakehouse "
                    "twin names (S5248F-ON leaves, Z9432F-ON spines). "
                    f"Twenty-eight in-hall links on {ALL_PORT_WATTS} W "
                    f"optics and {HIGH_POWER_PORTS} longer links on "
                    f"{HIGH_POWER_WATTS} W optics (illustrative classes). "
                    "With the ports facing the cold aisle the switch is "
                    "ordered I/O to PSU, and Dell's two sentences (quoted) "
                    f"accept the whole faceplate: {_W} W of optics, "
                    f"{_OVER} refused."
                ),
                expert=(
                    f"Spine, I/O-to-PSU: {HIGH_POWER_PORTS} x "
                    f"{HIGH_POWER_WATTS} W + 28 x {ALL_PORT_WATTS} W = {_W} W, "
                    f"{_OVER} refused."
                ),
            ),
            (
                "This is the default trace. The step to read is the optics "
                "check; the fan and supply faults after it show that on a "
                "200 to 240 V feed neither one costs a link."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="z9432f-on", qty=1,
                        rationale="One spine; a real fabric has at least two."),
            UseCaseItem(category_id="airflow", option_id="airflow-io-to-psu", qty=1,
                        rationale="Ports face the cold aisle, so the optics sit at the intake."),
            UseCaseItem(category_id="optics", option_id="optic-15w", qty=28,
                        rationale="In-hall links (illustrative class)."),
            UseCaseItem(category_id="optics", option_id="optic-20w", qty=4,
                        rationale="Links leaving the hall; Dell allows four on this airflow."),
            UseCaseItem(category_id="power-feed", option_id="feed-high-line", qty=1,
                        rationale="The two supplies are 1+1 on 200 to 240 V."),
            UseCaseItem(category_id="nos", option_id="sonic", qty=1,
                        rationale="Either listed OS; the trace does not depend on it."),
            UseCaseItem(category_id="role", option_id="spine-over-leaves", qty=1,
                        rationale="The role the lakehouse twin names."),
        ],
        outcomes=[
            Stat(label="Optics powered", value=f"{_W} W of {_ASKED} W plugged in (computed from quoted ceilings)"),
            Stat(label="Optics refused", value=f"{_OVER}"),
            Stat(label="Links", value="32 x 400 GbE"),
            Stat(label="One supply pulled", value="No link drops (1+1, quoted)"),
        ],
    ),
    UseCase(
        id="ports-to-the-hot-aisle",
        title="A row where the ports face the hot aisle",
        summary="The same switch ordered with reverse airflow, and the optics list that has to change with it.",
        narrative=[
            L(
                novice=(
                    "In some rows the network cables run down the back of "
                    "the racks, beside the servers' own sockets. A switch "
                    "there is turned round so its sockets face the back, "
                    "which is the warm side, and it is ordered with fans "
                    "that pull air in at the power-supply end. The switch "
                    "works. What changes is the shopping list for optics: "
                    f"the four {HIGH_POWER_WATTS}-watt ones that reach "
                    "furthest are refused, so those long links need a "
                    "different plan before anything is bought."
                ),
                standard=(
                    "A row cabled at the rear of the racks, so the switch "
                    "is mounted ports-to-hot-aisle and ordered PSU to I/O. "
                    "Dell's installation guide (quoted) says reverse "
                    "airflow switches do not support high-power optics. "
                    f"The default faceplate loses its {_ROVER} optics at "
                    f"{HIGH_POWER_WATTS} W: {_RW} W powered of {_RASKED} W "
                    "plugged in, 28 links. The long links need another "
                    "switch, another route or a lower-power module, and "
                    "the 28 others need checking against a threshold this "
                    "project could not read."
                ),
                expert=(
                    f"PSU-to-I/O: {_ROVER} x {HIGH_POWER_WATTS} W refused, "
                    f"{_RW} W, 28 links; remaining optics to confirm."
                ),
            ),
            (
                "Open the reverse-airflow build on the first page. Optics "
                "refused reads 4 from the check onward, and the four cages "
                "stay dark."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="z9432f-on", qty=1,
                        rationale="The same switch."),
            UseCaseItem(category_id="airflow", option_id="airflow-psu-to-io", qty=1,
                        rationale="Ports face the hot aisle (illustrative)."),
            UseCaseItem(category_id="optics", option_id="optic-15w", qty=28,
                        rationale="Powered, and marked to confirm on this airflow."),
            UseCaseItem(category_id="power-feed", option_id="feed-high-line", qty=1,
                        rationale="The two supplies are 1+1 on 200 to 240 V."),
            UseCaseItem(category_id="nos", option_id="os10", qty=1,
                        rationale="Either listed OS."),
            UseCaseItem(category_id="role", option_id="spine-over-leaves", qty=1,
                        rationale="Still a spine; four of its links are missing."),
        ],
        outcomes=[
            Stat(label="Optics powered", value=f"{_RW} W of {_RASKED} W plugged in"),
            Stat(label="Optics refused", value=f"{_ROVER}, every one over {ALL_PORT_WATTS} W"),
            Stat(label="Links", value="28 x 400 GbE"),
            Stat(label="To confirm", value="28 optics, against a threshold Dell's quoted documents do not give"),
        ],
    ),
    UseCase(
        id="low-line-room",
        title="A network room on 120 V",
        summary="Two supplies fitted, and by Dell's own statement no redundancy between them.",
        narrative=[
            L(
                novice=(
                    "A small network room has ordinary 120-volt outlets. "
                    "The switch runs there, and it has two power supplies "
                    "on two outlets, so it looks protected. Dell says it "
                    "is not: at this voltage the two supplies are not a "
                    "spare for each other. When one is pulled for "
                    "replacement, the switch turns off and every link "
                    "through it drops until it has started again."
                ),
                standard=(
                    "A room fed at 100 to 127 V. Dell's sheet (quoted, not "
                    "re-read) says the low-line arrangement is "
                    "non-redundant. The optics check is unchanged. The "
                    "twin plays the supply fault at a full faceplate as a "
                    "power-off: 32 links down until the supply is back and "
                    "the switch has booted. Dell does not publish one "
                    "supply's wattage, so the twin cannot show the load at "
                    "which one supply would be enough."
                ),
                expert="100 to 127 V: non-redundant (quoted); PSU pull = 32 links down.",
            ),
            (
                "Open the low-line build on the first page and step to the "
                "supply fault. The fix is electrical, not a setting: a 200 "
                "to 240 V circuit."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="z9432f-on", qty=1,
                        rationale="The same switch."),
            UseCaseItem(category_id="airflow", option_id="airflow-io-to-psu", qty=1,
                        rationale="Ports face the cold aisle."),
            UseCaseItem(category_id="optics", option_id="optic-15w", qty=28,
                        rationale="In-room links (illustrative class)."),
            UseCaseItem(category_id="optics", option_id="optic-20w", qty=4,
                        rationale="Allowed on this airflow."),
            UseCaseItem(category_id="power-feed", option_id="feed-low-line", qty=1,
                        rationale="What the room has."),
            UseCaseItem(category_id="nos", option_id="sonic", qty=1,
                        rationale="Either listed OS."),
        ],
        outcomes=[
            Stat(label="Optics refused", value="0"),
            Stat(label="Supply redundancy", value="None on 100 to 127 V (quoted)"),
            Stat(label="Links after one supply is pulled", value="0 of 32, in the twin's reading of non-redundant"),
        ],
    ),
]
