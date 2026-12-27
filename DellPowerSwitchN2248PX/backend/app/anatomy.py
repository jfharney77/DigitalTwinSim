"""The closet map for the PowerSwitch N2248PX-ON twin: one switch, the
circuit it is plugged into, and the devices on the far end of its cables.

Geometry is a 100 x 64 viewBox, four rows top to bottom in the order power
flows: the closet's AC circuit, the two supply bays, the connector for an
external power shelf and the fans; the PoE system that holds the budget; the
two halves of the faceplate and the uplinks; and the cameras and access
points the ports feed. The frontend draws the 48 ports and the budget bar
inside these regions from the trace.

Which figures were read today and which are quoted is recorded in
``app/budget.py`` and repeated in every source label below.
"""

from __future__ import annotations

from .budget import (
    AP_ASK_W,
    AP_DRAW_W,
    BTU_PER_HOUR_PER_WATT,
    CAMERA_ASK_W,
    CAMERA_DRAW_W,
    MAX_BTU_PER_HOUR,
    MAX_DRAW_W,
    N2224PX_BUDGET_W,
    N2224PX_OWN_DRAW_W,
    OWN_DRAW_W,
    PSU_OUTPUT_W,
    QUOTED_PRICE_CAD,
    REPRODUCING_FACTOR_TWO_INTERNAL,
    STATED_FACTOR_TWO_INTERNAL,
    THERMAL_NO_POE_BTU,
    THERMAL_NO_POE_W,
    TOTAL_POE_BUDGET_W,
    TYPE2_PORTS,
    TYPE2_W,
    TYPE3_PORTS,
    TYPE3_W,
    budget_w,
    buys,
    derive_w,
    guard_band_range,
    port_sum_w,
)
from .leveling import L
from .models import OpenQuestion, Photo, SourceLink, Stat, SwitchAnatomy, SwitchRegion

_ONE_LOW = budget_w(1, "low")
_TWO_LOW = budget_w(2, "low")
_ONE_HIGH = budget_w(1, "high")
_TWO_HIGH = budget_w(2, "high")
_LOW = PSU_OUTPUT_W["low"]
_HIGH = PSU_OUTPUT_W["high"]
_B1 = buys(1, "low")
_GUARD = guard_band_range()

FACEPLATE_ILLO = Photo(
    url="/n2248px-budget.svg",
    caption=(
        "One N2248PX-ON and its four PoE budgets: 624 W and 1,479 W on a 100 "
        "to 120 V circuit, 1,274 W and 2,160 W on 200 to 240 V, for one and "
        "two supplies."
    ),
    credit="Schematic illustration by this project — not a Dell product image",
)

#: What this project read on 2026-12-18, and what refused it.
WARNINGS_SPECS = "https://dl.dell.com/manuals/all-products/esuprt_networking_int/esuprt_networking_switches_series/networking-n2200-on_Install-Guide3_en-us.pdf"  # noqa: E501
GETTING_STARTED = "https://dl.dell.com/manuals/all-products/esuprt_networking_int/esuprt_networking_switches_series/networking-n2200-on_Setup-Guide5_en-us.pdf"  # noqa: E501
SPEC_SHEET_COPY = "https://cdn.blueally.com/netsolutionworks/datasheets/dell-networking-n2200-powerswitch-specsheet.pdf"
SUPPORT_DOCS = "https://www.dell.com/support/home/en-us/product-support/product/networking-n2200-on/docs"
PRODUCT_PAGE_AU = "https://www.dell.com/en-au/shop/network-hardware-devices/dell-emc-powerswitch-n2248px-on/spd/networking-n2200-series/n2248pxn0302auoo"  # noqa: E501

_SUPPLY_DESC = L(
    novice=(
        "A slot at the back of the switch that holds one power supply. The "
        "switch has two of these slots and came with one supply, rated "
        "1,600 watts. That rating only holds on a 200 to 240 volt circuit. "
        f"On an ordinary 100 to 120 volt outlet the same supply gives "
        f"{_LOW} watts. The switch itself can use {OWN_DRAW_W} watts, so "
        f"one supply leaves {_ONE_LOW} watts for devices on the lower "
        f"voltage and {_ONE_HIGH:,} on the higher. A supply can be pulled "
        "out and replaced while the switch runs."
    ),
    standard=(
        f"One of two hot-swap supply bays. The switch ships with one 1,600 "
        f"W AC supply (Dell spec sheet, read today). Dell's Installation "
        f"Guide gives its output as {_LOW} W on the low line and {_HIGH:,} "
        f"W on the high line (quoted, not re-read). Less the switch's own "
        f"{OWN_DRAW_W} W, one supply leaves {_ONE_LOW} W or {_ONE_HIGH:,} W "
        f"for PoE; two leave {_TWO_LOW:,} W or {_TWO_HIGH:,} W."
    ),
    expert=(
        f"PSU bay, DPS-1600: {_LOW} W low line / {_HIGH:,} W high line "
        f"(quoted). PoE {_ONE_LOW}/{_ONE_HIGH:,} W single, "
        f"{_TWO_LOW:,}/{_TWO_HIGH:,} W dual."
    ),
)

ANATOMY = SwitchAnatomy(
    id="n2248px",
    name="PowerSwitch N2248PX-ON · one switch in a wiring closet",
    vendor="Dell Technologies",
    form_factor="1U campus access switch, 48 multigigabit PoE ports",
    generation="24 x 802.3at (30 W) + 24 x 802.3bt Type 3 (60 W) · N2200-ON series",
    year=2019,
    width=100,
    height=64,
    photo=FACEPLATE_ILLO,
    overview=L(
        novice=(
            "This is a network switch for an office or school: the box in a "
            "wiring closet that every camera, phone and Wi-Fi access point "
            "on a floor plugs into. It does more than carry data. It also "
            "sends electrical power down the same cable, so those devices "
            "need no power socket of their own. It has 48 sockets. Half can "
            f"give a device up to {TYPE2_W} watts and half up to {TYPE3_W}, "
            f"which adds up to {port_sum_w():,} watts. Whether the switch "
            "really has that much to give depends on something outside the "
            "box: the wall outlet. Its power supply is rated at 1,600 watts, "
            "but only on a 200 to 240 volt circuit. On an ordinary 100 to "
            f"120 volt outlet it gives {_LOW}, and after the switch takes "
            f"what it needs for itself there are {_ONE_LOW} watts left for "
            f"devices, enough for {_B1.type3_alone} of the 24 bigger "
            "sockets by a round sum. A second supply and a higher-voltage "
            "circuit bring the full amount. And if one supply fails while "
            "everything is running, the switch has to choose which devices "
            "go dark."
        ),
        plain=(
            "The PowerSwitch N2248PX-ON is a 1U switch for a wiring closet "
            "with 48 ports that carry data and power. Half give up to "
            f"{TYPE2_W} watts and half up to {TYPE3_W}: {port_sum_w():,} "
            "watts if every port is at full power. What the switch can "
            "really give depends on its supplies and the outlet. One supply "
            f"on 100 to 120 volts leaves {_ONE_LOW} watts for devices; two "
            f"on 200 to 240 volts leave {_TWO_HIGH:,}. When a supply is "
            "lost under load, ports are turned off by priority."
        ),
        standard=(
            "The PowerSwitch N2248PX-ON is a 1U campus access switch: 48 "
            f"multigigabit ports, {TYPE2_PORTS} of 802.3at ({TYPE2_W} W) and "
            f"{TYPE3_PORTS} of 802.3bt Type 3 ({TYPE3_W} W), four 25G SFP28 "
            "uplinks and two 40G QSFP+ stacking ports. Its PoE budget is "
            "not one number. Dell gives it per supply count and per line "
            f"voltage: {_ONE_LOW} W and {_TWO_LOW:,} W on 100 to 120 V, "
            f"{_ONE_HIGH:,} W and {_TWO_HIGH:,} W on 200 to 240 V, for one "
            "and two supplies. The single-supply rows are the supply's "
            f"output less the switch's own {OWN_DRAW_W} W: {_LOW} - "
            f"{OWN_DRAW_W} and {_HIGH:,} - {OWN_DRAW_W}. So the outlet in "
            "the closet decides how many cameras and access points the "
            "switch can power, and losing a supply is a choice of which "
            "ports go dark. The low-line rows were read from Dell today; "
            "the high-line rows are quoted from Dell's Installation Guide, "
            "which could not be re-read."
        ),
        technical=(
            f"N2248PX-ON: {TYPE2_PORTS} x 802.3at + {TYPE3_PORTS} x 802.3bt "
            f"Type 3, 4 x SFP28, 2 x QSFP+ stacking, two PSU bays, MPS "
            f"shelf input. PoE budget by feed: {_ONE_LOW}/{_TWO_LOW:,} W "
            f"low line, {_ONE_HIGH:,}/{_TWO_HIGH:,} W high line (1/2 PSU). "
            f"Single-PSU rows = PSU output - {OWN_DRAW_W} W system; dual "
            f"high-line row capped at the port sum {port_sum_w():,} W. "
            "Low-line rows read today; high-line rows quoted."
        ),
        expert=(
            f"N2248PX-ON PoE budget: {_ONE_LOW}/{_TWO_LOW:,} W low line, "
            f"{_ONE_HIGH:,}/{_TWO_HIGH:,} W high line (1/2 PSU); port sum "
            f"{port_sum_w():,} W."
        ),
    ),
    regions=[
        SwitchRegion(
            id="outlet", kind="outlet", label="Closet circuit",
            x=4, y=3, w=26, h=9,
            description=L(
                novice=(
                    "The wall outlet the switch is plugged into. In North "
                    "America an ordinary outlet is about 120 volts; a "
                    "closet can also be wired with a 208 or 240 volt "
                    "circuit, which is normal elsewhere in the world. The "
                    "switch works on either. What changes is how much "
                    "power its supplies can deliver, and so how many "
                    "devices it can run. On this page the outlet starts at "
                    "120 volts and is later moved to 240."
                ),
                standard=(
                    "The closet's AC branch circuit. The switch accepts 100 "
                    "to 240 VAC (Dell, read today). Dell's budget table "
                    "treats 100 to 120 V as the low line and 200 to 240 V "
                    "as the high line, and the PoE budget is different on "
                    "each. The trace shows the nominal 120 V or 240 V."
                ),
                expert="AC feed, 100 to 240 VAC. Low line / high line select the budget row.",
            ),
        ),
        SwitchRegion(
            id="supply-1", kind="supply", label="Supply 1",
            x=34, y=3, w=14, h=9, description=_SUPPLY_DESC,
        ),
        SwitchRegion(
            id="supply-2", kind="supply", label="Supply 2",
            x=50, y=3, w=14, h=9, description=_SUPPLY_DESC,
        ),
        SwitchRegion(
            id="shelf-connector", kind="dcin", label="Shelf input",
            x=68, y=3, w=13, h=9,
            description=L(
                novice=(
                    "A socket on the back for a separate box of extra power "
                    "supplies, called a power shelf. Dell's notes say to "
                    "use one when the switch must keep every device "
                    "powered even with a supply missing. Nothing is "
                    "plugged in here on this page; the figures for the "
                    "shelf are in the budget table."
                ),
                standard=(
                    "The DC input for an external power supply (Dell, read "
                    "today: one EPS connection; \"use the EPS for full-load "
                    "PoE redundancy\"). Dell's spec sheet names the MPS-1S "
                    "and MPS-3S shelves. The shelf budget rows (2,096 W and "
                    "2,160 W on the low line) are quoted from the "
                    "Installation Guide, not re-read, and are not traced."
                ),
                expert="EPS input for an MPS-1S / MPS-3S shelf. Shelf rows quoted; not traced.",
            ),
        ),
        SwitchRegion(
            id="fans", kind="cooling", label="3 fans",
            x=84, y=3, w=12, h=9,
            description=L(
                novice=(
                    "Three fan modules that pull air through the switch "
                    "from the front to the back. The power sent to cameras "
                    "and access points leaves down the cables and warms "
                    "the rooms those devices are in. The heat the fans "
                    f"have to remove is the switch's own: Dell gives "
                    f"{THERMAL_NO_POE_W} watts with no devices powered."
                ),
                standard=(
                    f"Three fan modules (Dell, read today). Maximum thermal "
                    f"output without PoE is {THERMAL_NO_POE_W} W = "
                    f"{THERMAL_NO_POE_BTU} BTU/h; operating range 0 to 45 "
                    f"°C, less 1 °C per 125 m above 950 m. Airflow on the "
                    f"PoE models is I/O side to power-supply side (spec "
                    f"sheet). Most PoE power is dissipated at the devices, "
                    f"not in the closet."
                ),
                expert=f"3 fan modules, I/O to PSU. {THERMAL_NO_POE_W} W thermal without PoE.",
            ),
        ),
        SwitchRegion(
            id="poe-system", kind="poe", label="PoE budget",
            x=4, y=17, w=92, h=9,
            description=L(
                novice=(
                    "The part of the switch that decides which sockets get "
                    "power. It knows how many watts the supplies can spare, "
                    "which is the budget, and it keeps a running total of "
                    "what it has promised to devices. A new device is "
                    "powered only if its share still fits. The bar drawn "
                    "here shows the budget, how much of it is promised, and "
                    "how much the plugged-in devices asked for in all. When "
                    "the budget drops, this is what turns sockets off, "
                    "least important first."
                ),
                standard=(
                    "The PoE system: it holds the budget for the present "
                    "feed and a reservation for every powered port. In the "
                    f"default run a port reserves by class, {TYPE2_W} W or "
                    f"{TYPE3_W} W; in the LLDP run it reserves what the "
                    "device asked for. Ports are offered power by priority "
                    "and then lowest port number, and shed in the reverse "
                    "order. That order is the twin's assumption: Dell's OS6 "
                    "guide was not read. Reserved never exceeds the budget "
                    "on any step."
                ),
                expert="PSE controller: budget per feed, per-port reservation, priority shed (order assumed).",
            ),
        ),
        SwitchRegion(
            id="ports-type2", kind="ports", label="Ports 1 to 24 · 30 W",
            x=4, y=31, w=37, h=13,
            description=L(
                novice=(
                    f"Half of the front of the switch: 24 sockets that can "
                    f"each give a device up to {TYPE2_W} watts, enough for "
                    f"a camera or a desk phone. All 24 at full power is "
                    f"{TYPE2_PORTS * TYPE2_W} watts. Each socket is drawn "
                    f"as a small square, lit when its device has power. "
                    f"Dell's papers do not say which 24 sockets are the "
                    f"{TYPE2_W}-watt ones; this drawing puts them on the "
                    f"left."
                ),
                standard=(
                    f"{TYPE2_PORTS} ports of 10M/100M/1G/2.5G with 802.3at "
                    f"Type 2 PoE, up to {TYPE2_W} W each (Dell, read "
                    f"today): {TYPE2_PORTS * TYPE2_W} W for the half. The "
                    f"Dell documents read do not say which port numbers are "
                    f"Type 2; the twin draws them as 1 to 24. In the trace "
                    f"they carry the cameras, at low priority."
                ),
                expert=f"{TYPE2_PORTS} x 2.5GBASE-T, 802.3at, {TYPE2_W} W. Numbering assumed.",
            ),
        ),
        SwitchRegion(
            id="ports-type3", kind="ports", label="Ports 25 to 48 · 60 W",
            x=43, y=31, w=37, h=13,
            description=L(
                novice=(
                    f"The other half of the front: 24 sockets that can each "
                    f"give up to {TYPE3_W} watts, for hungrier devices such "
                    f"as newer Wi-Fi access points. All 24 at full power is "
                    f"{TYPE3_PORTS * TYPE3_W:,} watts, which is more than "
                    f"one supply on a 120-volt outlet leaves for the whole "
                    f"switch."
                ),
                standard=(
                    f"{TYPE3_PORTS} ports of 10M/100M/1G/2.5G with 802.3bt "
                    f"Type 3 PoE, up to {TYPE3_W} W each (Dell, read "
                    f"today): {TYPE3_PORTS * TYPE3_W:,} W for the half, "
                    f"against {_ONE_LOW} W on one low-line supply. Drawn as "
                    f"ports 25 to 48 (numbering assumed). In the trace they "
                    f"carry the access points, at high priority."
                ),
                expert=f"{TYPE3_PORTS} x 2.5GBASE-T, 802.3bt Type 3, {TYPE3_W} W. Numbering assumed.",
            ),
        ),
        SwitchRegion(
            id="uplinks", kind="uplink", label="Uplinks",
            x=82, y=31, w=14, h=13,
            description=L(
                novice=(
                    "The sockets that connect this switch to the rest of "
                    "the building's network: four fast fibre ports on the "
                    "front and two on the back that join switches into one "
                    "stack. They carry data only, no power, so they play "
                    "no part in the budget."
                ),
                standard=(
                    "4 x 25G SFP28 uplinks and 2 x 40G QSFP+ stacking ports "
                    "(Dell, read today); up to 12 units in a stack (spec "
                    "sheet). No PoE. A stack's switches each keep their own "
                    "supplies and their own PoE budget in this twin; "
                    "nothing here models power shared across a stack."
                ),
                expert="4 x SFP28 + 2 x QSFP+ stacking. No PoE; not in the budget.",
            ),
        ),
        SwitchRegion(
            id="cameras", kind="pd", label="Cameras",
            x=4, y=50, w=37, h=10,
            description=L(
                novice=(
                    "The wing's security cameras, each on one cable from "
                    "the switch. That cable is the camera's only power. "
                    f"This page assumes a camera reserves {TYPE2_W} watts "
                    f"by its type, asks for {CAMERA_ASK_W:g} when asked, "
                    f"and really uses about {CAMERA_DRAW_W:g}. Those three "
                    "numbers are this project's estimates, not a camera "
                    "maker's. The school set cameras to low priority, so "
                    "they are the first to go dark."
                ),
                standard=(
                    f"Cameras on the 30 W half: class 4, {TYPE2_W} W "
                    f"reserved by class, {CAMERA_ASK_W:g} W asked over "
                    f"LLDP, {CAMERA_DRAW_W:g} W typical draw. All three are "
                    f"estimates of this project. 18 at first, 24 when the "
                    f"wing fills; priority low (illustrative)."
                ),
                expert=f"Class 4 PDs: {TYPE2_W} W class, {CAMERA_ASK_W:g} W LLDP, {CAMERA_DRAW_W:g} W draw (est.). Low priority.",
            ),
        ),
        SwitchRegion(
            id="access-points", kind="pd", label="Access points",
            x=43, y=50, w=37, h=10,
            description=L(
                novice=(
                    "The wing's Wi-Fi access points, on the 60-watt "
                    f"sockets. This page assumes each reserves {TYPE3_W} "
                    f"watts by its type, asks for {AP_ASK_W:g} when asked, "
                    f"and really uses about {AP_DRAW_W:g}. Those are this "
                    "project's estimates. The school set access points to "
                    "high priority, so they are powered first and turned "
                    "off last."
                ),
                standard=(
                    f"Access points on the 60 W half: class 6, {TYPE3_W} W "
                    f"reserved by class, {AP_ASK_W:g} W asked over LLDP, "
                    f"{AP_DRAW_W:g} W typical draw. All three are estimates "
                    f"of this project. 14 at first, 24 when the wing "
                    f"fills; priority high (illustrative)."
                ),
                expert=f"Class 6 PDs: {TYPE3_W} W class, {AP_ASK_W:g} W LLDP, {AP_DRAW_W:g} W draw (est.). High priority.",
            ),
        ),
    ],
    stats=[
        Stat(label="PoE ports", value=f"{TYPE2_PORTS} x 802.3at ({TYPE2_W} W) + {TYPE3_PORTS} x 802.3bt Type 3 ({TYPE3_W} W) (Dell, read today)"),
        Stat(label="Every port at full power", value=f"{port_sum_w():,} W, Dell's total PoE budget (read today)"),
        Stat(label="Switch without PoE", value=f"{OWN_DRAW_W} W maximum (Dell, read today)"),
        Stat(label="Maximum draw", value=f"{MAX_DRAW_W:,} W (Dell spec sheet) = {TOTAL_POE_BUDGET_W:,} + {OWN_DRAW_W}"),
        Stat(label="Budget, 100 to 120 V", value=f"{_ONE_LOW} W on one supply, {_TWO_LOW:,} W on two (Dell, read today)"),
        Stat(label="Budget, 200 to 240 V", value=f"{_ONE_HIGH:,} W on one supply, {_TWO_HIGH:,} W on two (quoted, not re-read)"),
        Stat(label="Supply in the box", value="one 1,600 W AC, two bays (Dell spec sheet)"),
        Stat(label="Uplinks", value="4 x 25G SFP28, 2 x 40G QSFP+ stacking (Dell, read today)"),
        Stat(
            label="Price",
            value=f"CAD ${QUOTED_PRICE_CAD:,.2f} on dell.com Canada, 2026-12-17 (quoted, not re-read)",
        ),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: Dell's port counts are one fewer than the round sum",
            detail=(
                f"At {TYPE2_W} W and {TYPE3_W} W a port, {_ONE_LOW} W covers "
                f"{_B1.type2_alone} ports at {TYPE2_W} W or {_B1.type3_alone} at "
                f"{TYPE3_W} W. Dell's Getting Started Guide says the same budget \"can "
                f"power 19x30W or 9x60W ports\", and that {_TWO_LOW:,} W powers \"32x30W "
                f"and 7x60W ports\" where the round sum allows an eighth 60 W port. A "
                f"reserve of more than {_GUARD[0]} W and at most {_GUARD[1]} W held back "
                f"from the budget would give all three of Dell's counts, but no Dell "
                f"document read names one. The twin uses the round sum and shows Dell's "
                f"counts beside it."
            ),
        ),
        OpenQuestion(
            title="Open question: the two-supply sharing factor",
            detail=(
                f"Dell's Installation Guide, as quoted, states a factor of "
                f"{STATED_FACTOR_TWO_INTERNAL:g} for two internal supplies. Dell's row "
                f"for two supplies on the low line is {_TWO_LOW:,} W, which is 2 x {_LOW} "
                f"x {REPRODUCING_FACTOR_TWO_INTERNAL:g} - {OWN_DRAW_W}; {STATED_FACTOR_TWO_INTERNAL:g} "
                f"gives {derive_w(2, 'low', 0, STATED_FACTOR_TWO_INTERNAL):,.0f} W. The "
                f"N2224PX-ON's row read today agrees with {REPRODUCING_FACTOR_TWO_INTERNAL:g}: "
                f"2 x {_LOW} x {REPRODUCING_FACTOR_TWO_INTERNAL:g} - {N2224PX_OWN_DRAW_W} = "
                f"{N2224PX_BUDGET_W[2]:,} W. The twin pins Dell's rows and labels "
                f"{REPRODUCING_FACTOR_TWO_INTERNAL:g} as its own reading."
            ),
        ),
        OpenQuestion(
            title="Open question: which supply the Getting Started Guide means",
            detail=(
                f"The guide's budget table heads its second column \"Two PSUs (2x1050W)\" "
                f"and its text gives the N2248PX-ON a 1,050 W supply, while its own "
                f"weight table and Dell's spec sheet give it a 1,600 W supply. It names "
                f"no line voltage. {_ONE_LOW} W is {_LOW} - {OWN_DRAW_W}, and {_LOW} W "
                f"is what the Installation Guide (as quoted) gives for either supply on "
                f"the low line, so the twin reads the guide's two rows as low-line rows."
            ),
        ),
        OpenQuestion(
            title="Open question: the maximum heat and the maximum watts",
            detail=(
                f"Dell's spec sheet lists {MAX_DRAW_W:,} W and {MAX_BTU_PER_HOUR:,} "
                f"BTU/h. {MAX_DRAW_W:,} W x 3.412 is "
                f"{MAX_DRAW_W * BTU_PER_HOUR_PER_WATT:,.0f} BTU/h, about 5 more. Up to "
                f"{TOTAL_POE_BUDGET_W:,} W of that leaves the closet in the cables and "
                f"is dissipated at the devices; Dell's figure for the switch without "
                f"PoE is {THERMAL_NO_POE_W} W = {THERMAL_NO_POE_BTU} BTU/h."
            ),
        ),
        OpenQuestion(
            title="To confirm: allocation mode and shed order in OS6",
            detail=(
                "Whether the N2200 reserves by class or by LLDP by default, which "
                "priority levels it offers, and the order it sheds ports in when the "
                "budget falls are in Dell's OS6 CLI guide on the support site, which "
                "refused this project's request (HTTP 403, 2026-12-18). The trace's "
                "priority-then-port-number order is the twin's assumption."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell — PowerSwitch N2200-ON Series Warnings and Specifications, rev A01 (read 2026-12-18): 24 x 30 W + 24 x 60 W ports, 326 W without PoE, total PoE budget 2,160 W, two PSU bays, EPS input, three fans, 170 W thermal",  # noqa: E501
            url=WARNINGS_SPECS,
        ),
        SourceLink(
            label="Dell — N-Series N2200 Getting Started Guide, version 6.6.1 (read 2026-12-18): PoE Power Budget Limit table, 624 W and 1,479 W, \"19x30W or 9x60W\", boot about 60 seconds",  # noqa: E501
            url=GETTING_STARTED,
        ),
        SourceLink(
            label="Dell — N2200 PowerSwitch Spec Sheet, a reseller's copy of Dell's PDF (read 2026-12-18): 2,486 W maximum, 8,478 BTU/h, one 1,600 W supply included, MPS shelves, 12-unit stack",  # noqa: E501
            url=SPEC_SHEET_COPY,
        ),
        SourceLink(
            label="Dell — N2200-ON support documents, where the Installation Guide and OS6 CLI guide live (refused 403 on 2026-12-18; the high-line rows, shelf rows, supply outputs and sharing factors are quoted from DCI-382, not re-read)",  # noqa: E501
            url=SUPPORT_DOCS,
        ),
        SourceLink(
            label="Dell — PowerSwitch N2248PX-ON store page, Australia (redirected to the store home page on 2026-12-18; no price read. The CAD $7,959.00 figure is quoted from DCI-382, not re-read)",  # noqa: E501
            url=PRODUCT_PAGE_AU,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
OUTLET_INTRO_TITLE = L(
    novice="A switch that powers the devices plugged into it, and the wall outlet that decides how many",
    plain="The wall outlet sets how much power this switch can give its devices",
    standard="The wall outlet sets the PoE budget",
    technical="N2248PX-ON PoE budget by feed: 624 W to 2,160 W, set by line voltage and PSU count",
    expert="N2248PX-ON: PoE budget 624 to 2,160 W by line and PSU count",
)

OUTLET_INTRO = L(
    novice=(
        "Watch one switch in a school's wiring closet. It starts on an "
        f"ordinary 120-volt outlet with one power supply, which leaves "
        f"{_ONE_LOW} watts for the devices plugged into it. Then 18 cameras "
        "and 14 access points are connected, and most of them stay dark. A "
        "second supply brings them all on. Moving the cords to a 240-volt "
        f"circuit raises the budget to {_TWO_HIGH:,} watts, the most the "
        "switch can use. Last, a supply is pulled out while every socket "
        "is busy, and the switch turns devices off in order of importance. "
        "The counter to watch is watts promised above the budget. It stays "
        "at zero."
    ),
    plain=(
        "The trace follows one N2248PX-ON in a school wing. One supply on "
        f"120 volts gives {_ONE_LOW} watts for devices; two give "
        f"{_TWO_LOW:,}; two on 240 volts give {_TWO_HIGH:,}. Then a supply "
        f"is pulled with every port loaded, {_ONE_HIGH:,} watts are left, "
        "and ports are turned off by priority. Other runs are under Other "
        "runs."
    ),
    standard=(
        "The trace follows one N2248PX-ON in a school wing's closet. On one "
        f"supply at 120 V Dell's PoE budget is {_ONE_LOW} W, and of 18 "
        "cameras and 14 access points only ten access points power. A "
        f"second supply gives {_TWO_LOW:,} W and all 32 power. Moving both "
        f"cords to 240 V gives {_TWO_HIGH:,} W, the sum of the ports. Then "
        f"a supply is pulled with all 48 ports loaded: {_ONE_HIGH:,} W is "
        f"left, {TOTAL_POE_BUDGET_W - _ONE_HIGH} W must go, and 27 ports "
        "are shed by priority. Reserved power never exceeds the budget on "
        "any step. Two other runs reserve by LLDP request, or leave the "
        "closet on 120 V."
    ),
    technical=(
        f"One N2248PX-ON, class-based reservation, static priority. "
        f"1 PSU low line {_ONE_LOW} W: 10/32 PDs. 2 PSU low line "
        f"{_TWO_LOW:,} W: 32/32. High line {_TWO_HIGH:,} W. PSU loss at "
        f"48/48: {_ONE_HIGH:,} W, shed {TOTAL_POE_BUDGET_W - _ONE_HIGH} W "
        f"(27 ports). Scenarios: LLDP reservation; low line throughout."
    ),
    expert=(
        f"PoE {_ONE_LOW} -> {_TWO_LOW:,} -> {_TWO_HIGH:,} W by PSU count and "
        f"line; PSU loss sheds 27 ports to fit {_ONE_HIGH:,} W."
    ),
)
