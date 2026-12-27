"""Component catalog for the PowerSwitch S3248T-ON twin — backend data.
Categories map onto the map's regions via ``region_ids`` so the UI can light
where an option lives. Port counts, watts, supply ratings, airflow and the
network OS choices come from Dell's pages read 2026-12-19; how a row's
management ports are cabled is a design choice with the twin's arithmetic,
computed from ``app.budget``."""

from __future__ import annotations

from .budget import (
    BUFFER_MB,
    BUILD_BY_ID,
    FABRIC_GBPS,
    LATENCY_US,
    MAX_BTU_PER_HOUR,
    MAX_WATTS,
    PSU_WATTS,
    btu_from_watts,
    downlink_gbps,
    endpoints,
    port_sum_gbps,
    ports_spare,
    ports_used,
    psu_load,
    racks_per_switch,
    uplink_gbps,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_RACKS = ["rack-1", "rack-2", "rack-3"]
_PSUS = ["psu-1", "psu-2"]
_ONE = BUILD_BY_ID["one-port-per-server"].rack
_TWO = BUILD_BY_ID["second-bmc-port"].rack
_LOAD1 = f"{100 * psu_load(1):.1f}"
_LOAD2 = f"{100 * psu_load(2):.1f}"

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Switch platform",
        blurb=(
            "One 1U switch that Dell sells as a '1G switch for data center "
            "management'. Dell lists it as Contact Sales, with no price."
        ),
        limits="One model: 48 x 1 GbE RJ45 + 4 x 10G SFP+ + 2 x 100GbE QSFP28. Ports are fixed",
        region_ids=["switch", "uplinks"],
        options=[
            CatalogOption(
                id="s3248t-on",
                name="PowerSwitch S3248T-ON",
                summary=(
                    f"{downlink_gbps()} Gb/s of copper ports under "
                    f"{uplink_gbps()} Gb/s of uplink: the ports run out long before the speed."
                ),
                details=L(
                    novice=(
                        "The switch itself. It has 48 ordinary network "
                        "sockets, each one gigabit per second, which is "
                        "plenty for looking after a piece of equipment "
                        "from a distance. It has two much faster sockets "
                        "leading up, 100 gigabits each. Add up every "
                        f"socket and you get {port_sum_gbps()}; Dell's "
                        f"own figure for the switch is {FABRIC_GBPS}, "
                        "which is the same sum counted in both "
                        "directions. So it can never be too slow for "
                        "this job. It can only be too small: 48 sockets "
                        "is the limit."
                    ),
                    standard=(
                        "48 x RJ45 at 10M/100M/1G, 4 x SFP+ at 10G and 2 "
                        "x rear QSFP28 at 100GbE in 1U (Dell). The port "
                        f"sum is 48 + 40 + 200 = {port_sum_gbps()} Gb/s "
                        f"and Dell's fabric capacity is {FABRIC_GBPS} "
                        "Gb/s full duplex, exactly twice it, so every "
                        "port can run at line rate at once. Dell's "
                        "comparison page lists a Broadcom Trident3-X3, "
                        f"a {BUFFER_MB} MB buffer and {LATENCY_US} µs "
                        "latency. As a management switch it is bound by "
                        "its 48 copper ports."
                    ),
                    expert=(
                        f"48 x 1G + 4 x 10G + 2 x 100G = {port_sum_gbps()}G "
                        f"(x2 = {FABRIC_GBPS}G FD), TD3-X3, {BUFFER_MB} MB, "
                        f"{LATENCY_US} us. Port-bound."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-supply",
        name="Power supplies",
        blurb=(
            f"A {PSU_WATTS} W AC hot-swappable supply. Dell's product page lists "
            "it under optional power supplies as one that 'adds redundancy'."
        ),
        limits=f"Up to two. The switch's maximum draw is {MAX_WATTS} W (Dell)",
        region_ids=_PSUS,
        options=[
            CatalogOption(
                id="psu-two",
                name="Two supplies (1+1)",
                summary=f"Each at {_LOAD2}% at most; either carries the switch at {_LOAD1}%.",
                details=L(
                    novice=(
                        "Two power supplies on two different power "
                        "cords. Either one could run the switch with "
                        "more than half its strength unused, so losing a "
                        "supply or a cord changes nothing. For the "
                        "switch people depend on when other things are "
                        "broken, this is the build the twin uses."
                    ),
                    standard=(
                        f"Two {PSU_WATTS} W supplies on separate feeds. "
                        f"At Dell's {MAX_WATTS} W maximum each carries "
                        f"{_LOAD2}% when sharing evenly and {_LOAD1}% "
                        "alone, at any input from 100 to 240 VAC. The "
                        "trace fits two and pulls one."
                    ),
                    expert=f"1+1 x {PSU_WATTS} W: {_LOAD2}% shared, {_LOAD1}% single at {MAX_WATTS} W.",
                ),
            ),
            CatalogOption(
                id="psu-one",
                name="One supply",
                summary="Enough watts, and nothing behind it.",
                details=(
                    f"One {PSU_WATTS} W supply carries the {MAX_WATTS} W maximum at "
                    f"{_LOAD1}%, so a single supply is not short of power. It is short of "
                    "a second: if it or its feed fails, the management network for the "
                    "row is dark at the moment it is most likely to be needed. Whether "
                    "the switch ships with one supply or two is an open question on the "
                    "map page: Dell's product page and Dell's blog read differently."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="airflow",
        name="Airflow direction",
        blurb="Dell sells the supplies, and the switch, with either airflow direction.",
        limits="Chosen at order: IO to PSU, or PSU to IO (Dell product page and blog)",
        region_ids=["switch", *_PSUS],
        options=[
            CatalogOption(
                id="airflow-io-to-psu",
                name="IO to PSU airflow",
                summary="Cool air in at the port side, out at the supply side.",
                details=(
                    "For a switch mounted with its ports facing the cold aisle. Dell's "
                    f"page lists the switch's maximum thermal output as {MAX_BTU_PER_HOUR} "
                    f"BTU/hr and its maximum power as {MAX_WATTS} W, which is "
                    f"{btu_from_watts():.1f} BTU/hr; the two do not agree and the map page "
                    "shows both."
                ),
            ),
            CatalogOption(
                id="airflow-psu-to-io",
                name="PSU to IO airflow",
                summary="Cool air in at the supply side, out at the port side.",
                details=(
                    "For a switch mounted with its ports facing the hot aisle, at the "
                    "back of the rack where servers' management ports are. Which way the "
                    "switch faces is the site's choice; Dell's pages read for this twin "
                    "do not recommend one."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network-os",
        name="Network operating system",
        blurb="Dell lists two operating systems for the switch and calls it open networking.",
        limits="Enterprise SONiC Distribution by Dell Technologies, or Dell SmartFabric OS10 (Dell product page)",
        region_ids=["switch"],
        options=[
            CatalogOption(
                id="enterprise-sonic",
                name="Enterprise SONiC Distribution by Dell Technologies",
                summary="The OS Dell's blog names for the out-of-band role.",
                details=(
                    "Dell's blog describes the switch 'running on Enterprise SONiC "
                    "Distribution by Dell Technologies 4.4' as a management switch for "
                    "data centres and GenAI fabrics. The twin's trace does not depend on "
                    "which OS is installed."
                ),
            ),
            CatalogOption(
                id="smartfabric-os10",
                name="Dell SmartFabric OS10",
                summary="Dell's own network OS, also listed for the switch.",
                details=(
                    "Listed beside Enterprise SONiC on Dell's product page. The twin "
                    "models neither OS's features; the boot step says only that a "
                    "network OS starts."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management-design",
        name="How the row's management ports are cabled",
        blurb=(
            "A design choice, not a Dell option. The rack contents are this "
            "twin's illustration; the arithmetic is 48 ports over the ports a rack needs."
        ),
        limits="48 copper ports. A rack that does not fit whole goes to another switch",
        region_ids=_RACKS,
        options=[
            CatalogOption(
                id="one-port-per-server",
                name="One iDRAC port per server",
                summary=(
                    f"{endpoints(_ONE)} ports a rack: {racks_per_switch(_ONE)} racks per switch, "
                    f"{ports_spare(_ONE)} spare."
                ),
                details=L(
                    novice=(
                        "Each server's always-on helper computer gets "
                        "one cable to the management switch. Add the "
                        "rack's two data switches, two power strips and "
                        f"its controller and a rack needs "
                        f"{endpoints(_ONE)} sockets. Three racks use "
                        f"{ports_used(_ONE)} of the 48, with "
                        f"{ports_spare(_ONE)} left for repairs. This is "
                        "the build the main story plays."
                    ),
                    standard=(
                        f"8 iDRAC + 2 fabric switches + 2 PDUs + 1 "
                        f"controller = {endpoints(_ONE)} endpoints a "
                        f"rack; 48 / {endpoints(_ONE)} is "
                        f"{racks_per_switch(_ONE)} whole racks, "
                        f"{ports_used(_ONE)} ports used, "
                        f"{ports_spare(_ONE)} spare. The default trace."
                    ),
                    expert=(
                        f"{endpoints(_ONE)}/rack, {racks_per_switch(_ONE)} racks, "
                        f"{ports_spare(_ONE)} spare."
                    ),
                ),
            ),
            CatalogOption(
                id="second-bmc-port",
                name="A second management port per server",
                summary=(
                    f"{endpoints(_TWO)} ports a rack: {racks_per_switch(_TWO)} racks per switch, "
                    f"{ports_spare(_TWO)} spare."
                ),
                details=(
                    f"Servers with a DPU that has its own BMC, or a second port kept as a "
                    f"fallback, take two ports each: 8 x 2 + 5 = {endpoints(_TWO)} a rack, "
                    f"48 / {endpoints(_TWO)} is {racks_per_switch(_TWO)} whole racks, and "
                    f"{ports_spare(_TWO)} spare. It plays as the second-bmc-port scenario."
                ),
            ),
            CatalogOption(
                id="in-band",
                name="In-band management (the comparison, not a build)",
                summary="No management switch: iDRACs share the servers' data ports.",
                details=(
                    "An iDRAC can be reached through a server's own network port instead "
                    "of a dedicated one. That saves the management switch and its cables, "
                    "and it makes the management path depend on the data fabric. The "
                    "trace's comparison column is this design: when the fabric stops in "
                    "one rack, that rack's eight iDRACs are cut off with it."
                ),
            ),
        ],
    ),
]
