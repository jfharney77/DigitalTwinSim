"""Component catalog for the Connectrix DS-7710B twin — backend data.
Every product figure comes from Dell's DS-7710B product page (read
2026-12-10) and says so; the build designs are the twin's own arithmetic
(engine.py). No prices: Dell publishes none for the switch, the kits or the
optics."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

_SWITCHES = ["switch-a", "switch-b"]
_POD = ["pod-a", "pod-b"]
_UNITS = ["unit-a", "unit-b"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="ports",
        name="Port count",
        blurb="One 1U switch with 24 ports, of which the licence decides how many work.",
        limits="8 enabled in the base configuration; Ports on Demand kits add 8 each, to 24 (Dell product page)",
        region_ids=[*_SWITCHES, *_POD],
        options=[
            CatalogOption(
                id="ports-8",
                name="8 ports (base)",
                summary="Eight ports enabled out of the box: six hosts and two array ports per fabric.",
                details=L(
                    novice=(
                        "The switch as it comes: eight working sockets. On "
                        "each of the two networks that is room for, say, "
                        "six servers and two array connections. The other "
                        "sixteen sockets are there but switched off."
                    ),
                    standard=(
                        "Base configuration, 8 ports enabled (Dell). On a "
                        "two-fabric SAN every device takes one port on each "
                        "switch, so 8 ports per switch serve 8 devices: for "
                        "example six hosts and two array ports. The ninth "
                        "device needs a kit."
                    ),
                    expert="8 ports; pod_needed(8) = 0.",
                ),
            ),
            CatalogOption(
                id="ports-16",
                name="16 ports (one Ports on Demand kit)",
                summary="One kit enables ports 9-16.",
                details=L(
                    novice=(
                        "One licence kit switches on eight more sockets, 9 "
                        "to 16. Nothing is unplugged and nothing restarts: "
                        "the cables already in those sockets simply come to "
                        "life."
                    ),
                    standard=(
                        "One Ports on Demand kit per switch: ports 9-16, at "
                        "32G or 64G as ordered (Dell). pod_needed(9..16) = 1. "
                        "In the trace, the seventh host's port comes online "
                        "the moment the kit is applied."
                    ),
                    expert="+1 POD: 16 ports; pod_needed(9..16) = 1.",
                ),
            ),
            CatalogOption(
                id="ports-24",
                name="24 ports (two kits)",
                summary="Two kits: every port enabled.",
                details=L(
                    novice=(
                        "Two licence kits switch on all 24 sockets. That is "
                        "the most this switch can do; a bigger site needs a "
                        "bigger switch, such as the DS-7720B."
                    ),
                    standard=(
                        "Two kits per switch reach the maximum of 24 ports "
                        "(Dell). pod_needed caps at 2: a 25th device does "
                        "not fit, and the next step up is a larger B-Series "
                        "switch."
                    ),
                    expert="+2 POD: 24 (max). pod_needed(>16) = 2, capped.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="speed",
        name="Port speed",
        blurb="Each port auto-senses four Fibre Channel speeds.",
        limits="8, 16, 32 and 64 Gb/s; line rates 8.5, 14.025, 28.05 and 57.8 Gb/s full duplex (Dell). Kits enable ports at 32G or 64G. Whether 64G optics are bought separately is not on the page",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="speed-64",
                name="64G (Gen 7)",
                summary="The fastest the switch runs: 57.8 Gb/s line rate per port.",
                details=L(
                    novice=(
                        "The top speed, 64 gigabits per second. The number "
                        "on the label and the number on the wire differ: "
                        "Dell lists the actual signalling rate as 57.8 for "
                        "this speed. The servers' cards and the arrays must "
                        "support it too."
                    ),
                    standard=(
                        "64GFC: 57.8 Gb/s line rate full duplex (Dell). Both "
                        "ends must support it; ports auto-negotiate down to "
                        "32, 16 or 8 for older HBAs and arrays."
                    ),
                    expert="64GFC, 57.8 Gb/s line rate; autoneg to 32/16/8.",
                ),
            ),
            CatalogOption(
                id="speed-32",
                name="32G (Gen 6)",
                summary="Line rate 28.05 Gb/s; the speed most existing HBAs run.",
                details=L(
                    novice=(
                        "The previous generation's speed, which most "
                        "servers' storage cards in service today run at. "
                        "The switch talks to them at this speed "
                        "automatically."
                    ),
                    standard=(
                        "32GFC, 28.05 Gb/s line rate (Dell). A Ports on "
                        "Demand kit can be ordered at 32G or 64G."
                    ),
                    expert="32GFC, 28.05 Gb/s.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="san-design",
        name="SAN design",
        blurb="How many switches, and whether they are one fabric or two. The twin's three builds.",
        limits="The twin's arithmetic (engine.py: outage, fabric_event_outage), not a Dell figure",
        region_ids=[*_SWITCHES, "no-isl"],
        options=[
            CatalogOption(
                id="one-switch",
                name="One switch, every host dual-cabled to it",
                summary="Two cables per host, one switch: a switch failure leaves every host with no path.",
                details=L(
                    novice=(
                        "The common mistake. Each server has two cables, "
                        "which feels safe, but both go into the same "
                        "switch. When that switch stops, both cables go "
                        "dead together and every server loses its storage."
                    ),
                    standard=(
                        "Both HBA ports of every host into one DS-7710B. "
                        "It protects against a cable or an HBA port, not the "
                        "switch: outage(one-switch, switch-a) = every host. "
                        "With one power-and-fan unit per switch (Dell's "
                        "page), that is a single point of failure."
                    ),
                    expert="Single switch: outage = all hosts on switch loss.",
                ),
            ),
            CatalogOption(
                id="two-fabric",
                name="Two switches, two fabrics (the twin's build)",
                summary="One switch per fabric, no link between: a switch failure costs each host one path.",
                details=L(
                    novice=(
                        "Two switches kept entirely apart. Each server has "
                        "one cable to each. Whatever happens to one switch, "
                        "a breakdown or a configuration mistake, the other "
                        "network is untouched."
                    ),
                    standard=(
                        "Fabric A and fabric B, no ISL. Each host keeps one "
                        "path through a switch failure (outage = 0) and "
                        "through a fabric-wide event such as a zoning "
                        "mistake (fabric_event_outage = 0). The cost is two "
                        "zone sets to maintain."
                    ),
                    expert="Dual fabric: 0 pathless on switch loss and on fabric event.",
                ),
            ),
            CatalogOption(
                id="isl",
                name="Two switches joined by an ISL into one fabric",
                summary="Survives a switch failure, but one fabric event reaches both of every host's paths.",
                details=L(
                    novice=(
                        "Two switches connected by a cable so they act as "
                        "one network. A broken switch is survived, as with "
                        "two networks. But a single mistake in the shared "
                        "settings now reaches every route at once."
                    ),
                    standard=(
                        "An inter-switch link merges the two into one "
                        "fabric with one zone database. outage(isl, "
                        "switch-a) = 0, the same as two fabrics, but "
                        "fabric_event_outage(isl) = every host: one zoning "
                        "mistake or fabric-service event reaches both paths."
                    ),
                    expert="ISL'd pair: 0 on switch loss; all hosts on a fabric event.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-cooling",
        name="Power and cooling",
        blurb="One integrated power and fan unit per switch, by Dell's page.",
        limits="Dell's page says \"a single integrated power and fan unit\" but heads the section \"Three integrated fans\"; redundancy is not stated. 100-240 VAC. No maximum wattage on the page",
        region_ids=_UNITS,
        options=[
            CatalogOption(
                id="unit-rear-to-front",
                name="Integrated power and fan unit, rear-to-front airflow",
                summary="Hot-swappable, rear-to-front airflow, 100-240 VAC (Dell).",
                details=L(
                    novice=(
                        "The switch's power supply and fans in one block "
                        "that can be swapped while installed. Air flows "
                        "from the back of the switch to the front. Dell's "
                        "page lists this one direction."
                    ),
                    standard=(
                        "One hot-swappable integrated unit, rear-to-front "
                        "airflow, 100-240 VAC 50-60 Hz (Dell). The page "
                        "lists no other airflow direction and no wattage. "
                        "The twin reads one unit as a single point of "
                        "failure for the switch, which is why it builds two "
                        "fabrics."
                    ),
                    expert="1 x integrated PSU/fan, hot-swap, R-to-F; W not published.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management and zoning",
        blurb="How the fabrics are configured and who may change them.",
        limits="SANnav; hardware zoning with ACLs; user-defined RBAC (Dell product page)",
        region_ids=_SWITCHES,
        options=[
            CatalogOption(
                id="sannav",
                name="SANnav",
                summary="Dell's named fabric management tool for the DS-7710B.",
                details=L(
                    novice=(
                        "Software for looking after the storage networks: "
                        "seeing what is plugged in where and writing the "
                        "lists of who may talk to whom. One tool can look "
                        "after both networks, even though they never touch."
                    ),
                    standard=(
                        "Fabric management \"performed using SANnav\" "
                        "(Dell). One management tool can manage both "
                        "fabrics; the fabrics themselves stay separate, "
                        "each with its own zone set."
                    ),
                    expert="SANnav manages both fabrics; zone DBs remain per fabric.",
                ),
            ),
            CatalogOption(
                id="zoning-single-initiator",
                name="Single-initiator zoning",
                summary="One host port and its array port per zone, on each fabric (the twin's choice).",
                details=L(
                    novice=(
                        "Each server is allowed to see only the storage it "
                        "uses, and nothing else, not even the other "
                        "servers. The list is kept separately on each "
                        "switch."
                    ),
                    standard=(
                        "A zone per host port with its array's port, "
                        "enforced in hardware with ACLs (Dell). The twin "
                        "zones seven hosts, so seven zones per fabric once "
                        "the kit is applied. The DCX7 twin shows a frame "
                        "aimed outside its zone being discarded."
                    ),
                    expert="SIZ, hardware-enforced; 7 zones per fabric.",
                ),
            ),
        ],
    ),
]
