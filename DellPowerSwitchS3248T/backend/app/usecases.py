"""Use-case build sheets for the S3248T-ON twin — backend data. Every
``category_id``/``option_id`` resolves against catalog.py (enforced in
tests/test_catalog.py). Counts come from the twin's own arithmetic
(budget.py); deployments are illustrative, not named customers."""

from __future__ import annotations

from .budget import (
    BUILD_BY_ID,
    MAX_WATTS,
    endpoints,
    ports_spare,
    ports_used,
    psu_load,
    racks_per_switch,
)
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_ONE = BUILD_BY_ID["one-port-per-server"].rack
_TWO = BUILD_BY_ID["second-bmc-port"].rack
_LOAD1 = f"{100 * psu_load(1):.1f}"

USE_CASES: list[UseCase] = [
    UseCase(
        id="row-oob",
        title="Out-of-band management for a row of three racks",
        summary="Every iDRAC, data-switch management port and PDU in three racks on one switch that shares nothing with the data fabric.",
        narrative=[
            L(
                novice=(
                    "Three racks of servers, and one small switch whose "
                    "only job is to keep every piece of equipment "
                    "reachable for repair. Each server's always-on "
                    "helper computer, each data switch and each power "
                    "strip gets one thin cable to it. The switch is kept "
                    "apart from the main network on purpose, so that a "
                    "fault in the main network cannot take away the tool "
                    "used to fix it."
                ),
                standard=(
                    f"Three racks at {endpoints(_ONE)} management "
                    f"endpoints each land on one S3248T-ON: "
                    f"{ports_used(_ONE)} of 48 copper ports, "
                    f"{ports_spare(_ONE)} spare. Two 100 GbE uplinks "
                    "reach the management core, and two supplies on "
                    "separate feeds each carry the switch alone at "
                    f"{_LOAD1}% of rating at Dell's {MAX_WATTS} W "
                    "maximum. The data fabric's own switches are managed "
                    "through this switch, so a fabric fault is repaired "
                    "from here."
                ),
                expert=(
                    f"3 racks x {endpoints(_ONE)} = {ports_used(_ONE)}/48, "
                    f"2 x 100G up, 1+1 PSU ({_LOAD1}% single)."
                ),
            ),
            (
                "The design point the trace walks is the fabric fault: both data "
                "switches in one rack stop forwarding, endpoints reachable does not "
                "move, and the repair goes in through the failed switches' own "
                "management ports."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s3248t-on", qty=1,
                        rationale="48 copper ports cover three racks at 13 ports each."),
            UseCaseItem(category_id="power-supply", option_id="psu-two", qty=1,
                        rationale="The switch used during an outage should not share the outage's cause."),
            UseCaseItem(category_id="airflow", option_id="airflow-psu-to-io", qty=1,
                        rationale="Ports at the back of the rack, where the management ports are (site choice)."),
            UseCaseItem(category_id="network-os", option_id="enterprise-sonic", qty=1,
                        rationale="The OS Dell's blog names for this role."),
            UseCaseItem(category_id="management-design", option_id="one-port-per-server", qty=3,
                        rationale="One dedicated iDRAC port per server, three racks."),
        ],
        outcomes=[
            Stat(label="Copper ports used", value=f"{ports_used(_ONE)} of 48"),
            Stat(label="Spare ports", value=str(ports_spare(_ONE))),
            Stat(label="iDRACs cut off when the fabric stops", value="0 (8 if managed in-band)"),
        ],
    ),
    UseCase(
        id="dpu-servers",
        title="Servers with a second management port",
        summary="The same row when every server has a DPU with its own BMC: the count changes and nothing else does.",
        narrative=[
            L(
                novice=(
                    "Some servers carry an add-in card that is a small "
                    "computer in its own right, with its own management "
                    "socket. Those servers need two cables to the "
                    "management switch, not one. Nothing gets busier. "
                    "The switch just fills up sooner, and covers two "
                    "racks instead of three."
                ),
                standard=(
                    f"With two management ports per server a rack "
                    f"presents {endpoints(_TWO)} endpoints. One "
                    f"S3248T-ON covers {racks_per_switch(_TWO)} racks "
                    f"({ports_used(_TWO)} of 48, {ports_spare(_TWO)} "
                    "spare), so a three-rack row needs a second "
                    "management switch. Bandwidth and supply load are "
                    "unchanged."
                ),
                expert=(
                    f"{endpoints(_TWO)}/rack: {racks_per_switch(_TWO)} racks/switch, "
                    f"{ports_spare(_TWO)} spare."
                ),
            ),
            (
                "Planning a management network starts from a count of sockets per rack. "
                "The page's ports card lets you change that count and see how many racks "
                "one switch covers."
            ),
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="s3248t-on", qty=2,
                        rationale="Two switches for three racks at 21 ports each."),
            UseCaseItem(category_id="power-supply", option_id="psu-two", qty=2,
                        rationale="Two supplies per switch."),
            UseCaseItem(category_id="network-os", option_id="enterprise-sonic", qty=2,
                        rationale="The OS Dell's blog names for this role."),
            UseCaseItem(category_id="management-design", option_id="second-bmc-port", qty=3,
                        rationale="Two management ports per server."),
        ],
        outcomes=[
            Stat(label="Ports a rack", value=str(endpoints(_TWO))),
            Stat(label="Racks per switch", value=str(racks_per_switch(_TWO))),
            Stat(label="Spare ports on a full switch", value=str(ports_spare(_TWO))),
        ],
    ),
]
