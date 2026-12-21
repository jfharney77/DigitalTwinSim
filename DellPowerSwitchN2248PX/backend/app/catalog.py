"""What can be ordered or chosen around an N2248PX-ON, and what each choice
does to the PoE budget. Static data, pure.

Option names for supplies, shelves, cords and optics are from Dell's N2200
spec sheet (a reseller's copy of Dell's PDF, read 2026-12-18). Budget
figures come from ``app.budget`` and carry the provenance recorded there."""

from __future__ import annotations

from .budget import (
    AP_ASK_W,
    AP_DRAW_W,
    CAMERA_ASK_W,
    CAMERA_DRAW_W,
    OWN_DRAW_W,
    PSU_OUTPUT_W,
    TYPE2_W,
    TYPE3_W,
    budget_w,
    buys,
    port_sum_w,
)
from .leveling import L
from .models import CatalogCategory, CatalogOption

_ONE_LOW, _TWO_LOW = budget_w(1, "low"), budget_w(2, "low")
_ONE_HIGH, _TWO_HIGH = budget_w(1, "high"), budget_w(2, "high")
_B1L, _B1H = buys(1, "low"), buys(1, "high")

CATALOG = [
    CatalogCategory(
        id="circuit",
        name="Closet circuit",
        blurb=L(
            novice=(
                "The voltage of the outlet the switch is plugged into. It "
                "is the one choice on this page that is made by an "
                "electrician and not on an order form, and it moves the "
                "switch's power budget more than anything else here."
            ),
            standard=(
                "The line voltage of the closet's branch circuit. Dell's "
                "PoE budget table has a low-line and a high-line row for "
                "every supply count."
            ),
            expert="Line voltage: selects the low-line or high-line budget row.",
        ),
        limits="The switch accepts 100 to 240 VAC, 50/60 Hz (Dell, read 2026-12-18).",
        region_ids=["outlet"],
        options=[
            CatalogOption(
                id="low-line",
                name="100 to 120 V circuit",
                summary=f"{_ONE_LOW} W on one supply, {_TWO_LOW:,} W on two (Dell, read today)",
                details=(
                    f"A 1,600 W supply delivers {PSU_OUTPUT_W['low']} W on the low line "
                    f"(Installation Guide as quoted). Less the switch's own {OWN_DRAW_W} W, "
                    f"one supply leaves {_ONE_LOW} W: {_B1L.type3_alone} ports at {TYPE3_W} W "
                    f"or {_B1L.type2_alone} at {TYPE2_W} W by the round sum. Dell's guide "
                    f"prints {_B1L.dell_turn_on}. Two supplies leave {_TWO_LOW:,} W, "
                    f"{port_sum_w() - _TWO_LOW} W short of every port at full power. Dell's "
                    f"spec sheet lists a C13 to NEMA 5-15 cord for this kind of outlet."
                ),
            ),
            CatalogOption(
                id="high-line",
                name="200 to 240 V circuit",
                summary=f"{_ONE_HIGH:,} W on one supply, {_TWO_HIGH:,} W on two (quoted, not re-read)",
                details=(
                    f"The same supply delivers {PSU_OUTPUT_W['high']:,} W on the high line "
                    f"(Installation Guide as quoted). One supply leaves {_ONE_HIGH:,} W: "
                    f"{_B1H.type3_alone} ports at {TYPE3_W} W. Two cover the full "
                    f"{_TWO_HIGH:,} W, which is the sum of the ports and Dell's total PoE "
                    f"budget (read today). Dell's spec sheet lists a C13 to C14 cord, the "
                    f"kind a rack power strip takes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="supplies",
        name="Power supplies",
        blurb=L(
            novice=(
                "The switch has two slots for power supplies and comes with "
                "one. A second one does two jobs at once: it raises the "
                "power budget, and it keeps the switch running if the "
                "first fails."
            ),
            standard=(
                "Two hot-swap bays; one 1,600 W AC supply ships in the box. "
                "A second adds budget and keeps the switch up through a "
                "supply fault, with a smaller budget while it is out."
            ),
            expert="Two bays, one DPS-1600 included. Second PSU: budget and redundancy.",
        ),
        limits="Two internal bays. Supply names are from Dell's spec sheet (read 2026-12-18).",
        region_ids=["supply-1", "supply-2"],
        options=[
            CatalogOption(
                id="psu-1600-ac",
                name="1,600 W AC supply",
                summary="Ships with the switch; a second adds redundancy and budget",
                details=(
                    "Dell's sheet: \"1600W AC hot swappable with IO/PS airflow, adds "
                    "redundancy and/or extends PoE budget for N2248PX-ON. Also used with "
                    f"MPS-1S shelf, MPS-3S Shelf\". One gives {_ONE_LOW} W or {_ONE_HIGH:,} W "
                    f"of PoE by line; two give {_TWO_LOW:,} W or {_TWO_HIGH:,} W."
                ),
            ),
            CatalogOption(
                id="psu-2000-ac",
                name="2,000 W AC supply",
                summary="For the external shelves; marked as planned on Dell's sheet",
                details=(
                    "Dell's sheet: \"2000W-AC hot swappable with IO/PS airflow, extends PoE "
                    "budget, used with MPS1S Shelf, MPS-3S Shelf\", with a footnote "
                    "\"Planned in Roadmap\" on the 2021 copy read. The twin has no budget "
                    "row for it."
                ),
            ),
            CatalogOption(
                id="psu-1300-dc",
                name="1,300 W DC supply",
                summary="For -48 V plants; marked as planned on Dell's sheet",
                details=(
                    "Dell's sheet lists a 1,300 W DC supply for the N2224PX-ON and "
                    "N2248PX-ON, footnoted \"Planned in Roadmap\" on the copy read. Input "
                    "range -40 to -60 VDC (Dell, read today). The twin has no budget row "
                    "for it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-shelf",
        name="External power shelf",
        blurb=L(
            novice=(
                "A separate box of extra power supplies that plugs into the "
                "back of the switch. It is how a closet keeps every device "
                "powered even when one supply fails."
            ),
            standard=(
                "An MPS shelf on the switch's external supply input. Dell's "
                "specifications say to use it for full-load PoE redundancy "
                "on the N2248PX-ON."
            ),
            expert="MPS-1S / MPS-3S on the EPS input: full-load PoE with a PSU out.",
        ),
        limits=(
            "Shelf budget rows are quoted from Dell's Installation Guide and were not "
            "re-read; the trace does not use them."
        ),
        region_ids=["shelf-connector"],
        options=[
            CatalogOption(
                id="mps-1s",
                name="MPS-1S shelf",
                summary="2,096 W on the low line with two internal supplies (quoted, not re-read)",
                details=(
                    "Two internal supplies plus one shelf supply on 100 to 120 V: 3 x "
                    f"{PSU_OUTPUT_W['low']} x 0.85 - {OWN_DRAW_W} = 2,096.5 W; Dell's row is "
                    "2,096 W. The 0.85 factor is the one the Installation Guide states for "
                    "sharing with a shelf, as quoted."
                ),
            ),
            CatalogOption(
                id="mps-3s",
                name="MPS-3S shelf",
                summary="2,160 W on the low line with one or two internal supplies (quoted, not re-read)",
                details=(
                    "One internal supply plus three shelf supplies, or two plus two: 4 x "
                    f"{PSU_OUTPUT_W['low']} x 0.85 - {OWN_DRAW_W} = 2,904 W, capped at the "
                    f"ports' sum of {port_sum_w():,} W. The guide, as quoted, says the "
                    "budget falls if one MPS-3S feeds more than one switch."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="poe-mode",
        name="How power is reserved",
        blurb=L(
            novice=(
                "A setting, not a part. The switch can set aside a round "
                "amount for each device by its type, or the amount the "
                "device asks for. The second fits more devices into the "
                "same budget."
            ),
            standard=(
                "Class-based or LLDP-negotiated reservation, and a priority "
                "per port. Which is the default on OS6, and the exact shed "
                "order, were not read from Dell."
            ),
            expert="Reservation mode and port priority. OS6 defaults not read.",
        ),
        limits="Both modes and the priority order are the twin's model; Dell's OS6 guide was not read.",
        region_ids=["poe-system"],
        options=[
            CatalogOption(
                id="class-based",
                name="Reserve by class",
                summary=f"{TYPE2_W} W for a class 4 port, {TYPE3_W} W for a class 6 port",
                details=(
                    f"The default trace. A port holds its class figure whatever the device "
                    f"draws, so 48 loaded ports reserve {port_sum_w():,} W while the "
                    f"devices in the trace draw an estimated "
                    f"{24 * CAMERA_DRAW_W + 24 * AP_DRAW_W:,.0f} W."
                ),
            ),
            CatalogOption(
                id="lldp",
                name="Reserve what the device asks for",
                summary=f"{CAMERA_ASK_W:g} W a camera, {AP_ASK_W:g} W an access point (estimates)",
                details=(
                    f"The lldp-negotiated run. {_ONE_LOW} W covers "
                    f"{int(_ONE_LOW // AP_ASK_W)} access points at {AP_ASK_W:g} W where it "
                    f"covers {_B1L.type3_alone} at {TYPE3_W} W. The two request figures are "
                    f"estimates of this project."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="uplinks",
        name="Uplinks and stacking",
        blurb=L(
            novice=(
                "The fast ports that join this switch to the rest of the "
                "network and to other switches in the same closet. They "
                "carry no power and do not touch the budget."
            ),
            standard="4 x 25G SFP28 uplinks and 2 x 40G QSFP+ stacking ports. No PoE.",
            expert="4 x SFP28, 2 x QSFP+ stacking.",
        ),
        limits="Up to 12 units in a stack (Dell spec sheet, read 2026-12-18).",
        region_ids=["uplinks"],
        options=[
            CatalogOption(
                id="sfp28-uplinks",
                name="SFP28 uplink optics and cables",
                summary="25GbE SR, LR and ESR optics; passive and active cables",
                details=(
                    "Dell's sheet lists SFP28 25GbE LR, SR-NOF and ESR transceivers and "
                    "SFP28 passive cables of 1 to 5 m. 10G optics need manual "
                    "configuration and all four ports at the same speed (sheet footnote)."
                ),
            ),
            CatalogOption(
                id="qsfp-stacking",
                name="QSFP+ stacking cables",
                summary="Two rear 40GbE ports join up to 12 switches",
                details=(
                    "Dell's sheet lists QSFP+ passive cables of 0.5 to 7 m and 40GbE SR4 "
                    "and LR4 optics. Each switch in a stack keeps its own supplies and its "
                    "own PoE budget in this twin."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="devices",
        name="Powered devices",
        blurb=L(
            novice=(
                "What is plugged into the 48 sockets. These are not Dell "
                "parts, and every watt figure for them on this page is an "
                "estimate made for the example."
            ),
            standard=(
                "The cameras and access points in the trace. Their class is "
                "what a device of that kind commonly presents; their "
                "request and draw are estimates of this project."
            ),
            expert="Trace PDs: class 4 cameras, class 6 APs. Watts estimated.",
        ),
        limits="Not Dell products. Every device figure is an estimate of this project.",
        region_ids=["cameras", "access-points"],
        options=[
            CatalogOption(
                id="camera",
                name="Camera, class 4",
                summary=f"{TYPE2_W} W by class, {CAMERA_ASK_W:g} W asked, {CAMERA_DRAW_W:g} W drawn (estimates)",
                details=(
                    "On the 30 W half, low priority in the trace. 18 at first, 24 when "
                    "the wing fills."
                ),
            ),
            CatalogOption(
                id="access-point",
                name="Access point, class 6",
                summary=f"{TYPE3_W} W by class, {AP_ASK_W:g} W asked, {AP_DRAW_W:g} W drawn (estimates)",
                details=(
                    "On the 60 W half, high priority in the trace. 14 at first, 24 when "
                    "the wing fills."
                ),
            ),
        ],
    ),
]
