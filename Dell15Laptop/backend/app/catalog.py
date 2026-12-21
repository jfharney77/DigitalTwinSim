"""Configuration catalog: what Dell's product page and Owner's Manual list
for the DC15250, with the memory layouts run through ``app/memory.py``."""

from __future__ import annotations

from .layouts import rows
from .leveling import L
from .models import CatalogCategory, CatalogOption
from .profiles import CONFLICTS, DELL

_ROWS = {r.id: r for r in rows()}


def _option(id, name, summary, details):
    return CatalogOption(id=id, name=name, summary=summary, details=details)


def _bandwidth(row_id: str) -> str:
    r = _ROWS[row_id]
    return f"{r.peak_gbps:g} GB/s peak, {r.graphics_brand}"


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="memory",
        name="Memory layout",
        blurb="Two SODIMM slots. How many are filled sets the memory's width.",
        limits=(
            "Dell's manual: 8 GB or 16 GB a slot, 16 GB maximum. " + CONFLICTS[1]
        ),
        region_ids=["dimm-a", "dimm-b"],
        options=[
            _option(
                "one-16-ddr5", "1 x 16 GB DDR5 (the build on dell.com)",
                _bandwidth("ddr5-5200-1x16") + " at 5200 MT/s.",
                L(
                    standard=(
                        "One module, one 64-bit channel. The manual lists it "
                        "at 5200 MT/s on the chassis with the DisplayPort "
                        "and Power Delivery USB-C port and at 4400 MT/s on "
                        "the data-only chassis, where it is "
                        f"{_ROWS['ddr5-4400-1x16'].peak_gbps:g} GB/s."
                    ),
                    novice=(
                        "A single stick holding 16 gigabytes. It uses one of "
                        "the processor's two lanes to memory, so the "
                        "graphics are named Intel UHD. Dell's manual gives "
                        "it one of two speeds depending on which version of "
                        "the laptop it is in."
                    ),
                    expert="1 channel. 41.6 GB/s at 5200; 35.2 GB/s at 4400 (data-only chassis).",
                ),
            ),
            _option(
                "one-8-ddr5", "1 x 8 GB DDR5",
                _bandwidth("ddr5-5200-1x8") + " at 5200 MT/s.",
                L(
                    standard=(
                        "Listed in the manual. The same single channel as "
                        "the 16 GB module with half the capacity: the "
                        "bandwidth depends on the channel count, not the "
                        "gigabytes."
                    ),
                    novice=(
                        "A single stick holding 8 gigabytes, which the "
                        "manual lists. It is one lane to memory, just like "
                        "the 16-gigabyte stick. How fast memory can be read "
                        "depends on the number of lanes, not on how much the "
                        "stick holds."
                    ),
                    expert="1 channel; capacity does not change bandwidth.",
                ),
            ),
            _option(
                "two-8-ddr5", "2 x 8 GB DDR5 (the twin's what-if)",
                _bandwidth("ddr5-5200-2x8") + " at 5200 MT/s.",
                L(
                    standard=(
                        "Not in any list Dell publishes for this laptop. It "
                        "is inside the manual's limits: two slots, 8 GB a "
                        "slot, 16 GB in total. Two modules are 128 bits "
                        "wide, which is Intel's condition for the Iris Xe "
                        "name."
                    ),
                    novice=(
                        "Two sticks of 8 gigabytes each, one in each socket. "
                        "Dell does not list this for the laptop, so treat it "
                        "as a what-if. It stays within what the manual "
                        "allows: two sockets, 8 gigabytes in each, 16 in "
                        "all. Both lanes to memory are in use, so Intel's "
                        "rule gives the graphics the Iris Xe name."
                    ),
                    expert="Unlisted; within slot and 16 GB limits. 128-bit: Iris Xe.",
                ),
            ),
            _option(
                "two-8-ddr4", "2 x 8 GB DDR4 (Dell lists it only for Brazil)",
                _bandwidth("ddr4-3200-2x8") + " at 3200 MT/s.",
                L(
                    standard=(
                        "The only two-module build in the manual, in DDR4 at "
                        "2666 or 3200 MT/s. At 3200 its two channels peak "
                        "above the single DDR5 module's 41.6 GB/s."
                    ),
                    novice=(
                        "Two sticks of the older DDR4 kind of memory. It is "
                        "the only pair of sticks in Dell's manual, and it is "
                        "marked for Brazil only. Because it uses both lanes, "
                        "it can deliver more data a second than the single "
                        "newer stick."
                    ),
                    expert="Only listed dual-channel build. 51.2 GB/s at 3200 > 41.6.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb="Three 15 W processors in Dell's manual.",
        limits=(
            "Only the Core i7-1355U's Intel page was read. The other two "
            "rows carry Dell's figures and no graphics arithmetic."
        ),
        region_ids=["soc", "gpu"],
        options=[
            _option(
                "i7-1355u", "13th Gen Intel Core i7-1355U",
                "10 cores, up to 5 GHz; graphics with 96 execution units (Intel).",
                L(
                    standard=(
                        "The processor in the build read. Intel lists two "
                        "memory channels, DDR5 up to 5200 MT/s and Iris Xe "
                        "Graphics, eligible, with the dual-channel footnote."
                    ),
                    novice=(
                        "The processor in the laptop Dell's shop lists. "
                        "Intel says it has two lanes to memory, and that "
                        "its graphics may be called Iris Xe only when both "
                        "are in use."
                    ),
                    expert="2 channels, DDR5-5200, 96 EU, Iris Xe eligible.",
                ),
            ),
            _option(
                "i5-1334u", "13th Gen Intel Core i5-1334U",
                "10 cores, up to 4.6 GHz (Dell's manual).",
                "Dell's manual gives it Iris Xe Graphics under the same "
                "dual-channel wording. Its execution-unit count was not "
                "read, so the twin runs no pass on it.",
            ),
            _option(
                "core3-100u", "Intel Core 3 100U",
                "6 cores, up to 4.7 GHz (Dell's manual).",
                "Dell's manual names its graphics Intel Graphics. The Iris "
                "Xe rule in this twin does not apply to it.",
            ),
        ],
    ),
    CatalogCategory(
        id="chassis",
        name="Chassis and USB-C port",
        blurb="Two versions, and the manual ties the memory speed to them.",
        limits=(
            "dell.com does not say which chassis the listed build has. The "
            "manual gives no reason for the difference in memory speed."
        ),
        region_ids=["usb-c"],
        options=[
            _option(
                "dp-pd", "USB-C with DisplayPort and Power Delivery",
                "Aluminum chassis per dell.com. DDR5 at 5200 MT/s, DDR4 at 3200 (manual).",
                "The default scenario runs at this chassis's 5200 MT/s, "
                "which is also Intel's DDR5 limit for the processor.",
            ),
            _option(
                "data-only", "Data-only USB-C",
                "Plastic chassis with 13th Gen processors per dell.com. DDR5 at 4400 MT/s, DDR4 at 2666 (manual).",
                "One DDR5 module is 35.2 GB/s here and two would be 70.4. "
                "The scenario named for this chassis runs the same steps.",
            ),
        ],
    ),
    CatalogCategory(
        id="battery",
        name="Battery",
        blurb="Two packs in Dell's manual.",
        limits="Dell gives no battery-life figure in the documents read, and the twin models none.",
        region_ids=["battery", "dc-in"],
        options=[
            _option(
                "54wh", "4-cell, 54 Wh",
                "The pack in the build on dell.com.",
                "15.00 V, ExpressCharge, up to 65 W from a USB-C charger on "
                "the Power Delivery chassis (manual). The adapter in the "
                f"manual is {DELL['adapter_w']} W.",
            ),
            _option(
                "41wh", "3-cell, 41 Wh",
                "The smaller pack the manual lists.",
                "11.25 V, ExpressCharge, up to 57 W from a USB-C charger on "
                "the Power Delivery chassis (manual).",
            ),
        ],
    ),
    CatalogCategory(
        id="panel",
        name="Panel",
        blurb="Three 15.6-inch FHD panels in Dell's manual.",
        limits="The scan-out figure in the trace is for the 120 Hz panel.",
        region_ids=["panel"],
        options=[
            _option(
                "fhd-120", "FHD, 120 Hz, non-touch",
                "250 nits, 45% NTSC (manual). The panel in the build read.",
                "At 4 bytes a pixel it is read at about 1.0 GB/s, by the "
                "twin's arithmetic: 2.4% of one DDR5 channel at 5200 MT/s.",
            ),
            _option(
                "fhd-60-touch", "FHD, 60 Hz, touch",
                "220 nits, 45% NTSC (manual).",
                "Half the refresh rate, so half the scan-out bytes.",
            ),
            _option(
                "fhd-60-ips", "FHD, 60 Hz, IPS, non-touch",
                "300 nits, 45% NTSC (manual).",
                "Half the refresh rate, so half the scan-out bytes.",
            ),
        ],
    ),
]
