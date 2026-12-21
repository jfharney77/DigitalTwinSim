"""A schematic of the Dell 15 (DC15250) with its base cover off, as data.

The blocks are the parts Dell's product page and Owner's Manual name. Where
they sit is the twin's drawing, not the board's layout: nothing here was
taken from a teardown. It is drawn to say one thing: there are two memory
slots beside the processor's graphics, and the laptop is sold with one of
them empty.
"""

from __future__ import annotations

from .leveling import L
from .models import BoardRegion, LaptopAnatomy, SourceLink, Stat
from .profiles import DELL, INTEL, SOURCES


def source(key: str) -> SourceLink:
    label, url = SOURCES[key]
    return SourceLink(label=label, url=url)


def _region(id, kind, label, x, y, w, h, description):
    return BoardRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h,
                       description=description)


ANATOMY = LaptopAnatomy(
    id="dell15-dc15250",
    name="Dell 15 (DC15250), schematic",
    vendor="Dell Technologies",
    form_factor="15.6-inch clamshell, plastic or aluminum chassis (Dell)",
    generation="13th Gen Intel Core i7-1355U in the build read; Core i5-1334U and Core 3 100U also listed",
    year=2026,  # the manual revision read (May 2026); the launch year was not read and the page does not show this field
    width=100,
    height=64,
    overview=L(
        standard=(
            "Dell's mainstream 15.6-inch laptop. The build on dell.com has a "
            "Core i7-1355U and one 16 GB DDR5 module, and the manual gives "
            "the laptop two SODIMM slots. One module is one 64-bit memory "
            "channel. Intel lets the graphics in this processor be called "
            "Iris Xe only on 128-bit, dual-channel memory, so this build's "
            "specification list says Intel UHD Graphics under a title that "
            "says Iris Xe. The graphics are the same 96 units either way; "
            "the second module doubles the memory bandwidth behind them. "
            "The drawing is a schematic, not the board's layout."
        ),
        novice=(
            "This is Dell's ordinary 15.6-inch laptop. The one Dell's shop "
            "lists has an Intel Core i7 processor and a single stick of "
            "memory, and the manual says there are two sockets for sticks. "
            "The graphics are part of the processor and have no memory of "
            "their own, so they share the laptop's memory. Each stick gives "
            "the processor one lane to fetch data through. Intel allows the "
            "better-known name, Iris Xe, only when both lanes are in use. "
            "With one stick the same graphics are called Intel UHD, which is "
            "why the shop page shows both names. A second stick doubles how "
            "fast the graphics can be fed. The drawing shows the main parts "
            "and is not an exact picture of the inside."
        ),
        plain=(
            "Dell's standard 15.6-inch laptop. The listed build has a Core "
            "i7-1355U and one 16 GB memory module in a machine with two "
            "slots. The graphics live in the processor and use the laptop's "
            "memory. One module gives one memory channel. Intel's rule is "
            "that the graphics are named Iris Xe only with two channels in "
            "use, and Intel UHD otherwise, so the page shows both names. A "
            "second module doubles the memory bandwidth the graphics get. "
            "The drawing is a simplified map."
        ),
        technical=(
            "DC15250, i7-1355U, 1 x 16 GB DDR5 SODIMM in two slots as "
            "listed. The integrated graphics (96 EU, up to 1.3 GHz) use "
            "shared system memory. Single-channel operation is 64-bit; "
            "Intel's specification footnote reserves the Iris Xe brand for "
            "128-bit (dual-channel) population and assigns UHD otherwise, "
            "which is why the page title and its specification list "
            "disagree. A second module doubles peak bandwidth and halves "
            "the roofline's ridge point. Schematic, not a board layout."
        ),
        expert=(
            "DC15250: i7-1355U, 1 of 2 SODIMM slots filled. 64-bit memory "
            "means the UHD brand, 128-bit means Iris Xe; same 96 EU. "
            "Schematic."
        ),
    ),
    regions=[
        _region("panel", "display", "Panel: 15.6-inch FHD, 120 Hz", 14, 2, 72, 9, L(
            standard=(
                "1920 x 1080 at 120 Hz on the build read; the manual also "
                "lists two 60 Hz panels. The graphics read every pixel from "
                "shared memory once a refresh: about 1.0 GB/s at 4 bytes a "
                "pixel, by the twin's arithmetic."
            ),
            novice=(
                "The screen. It shows 1920 by 1080 dots and redraws them "
                "120 times a second on this build. Every redraw is read out "
                "of the laptop's memory, which takes about one gigabyte a "
                "second by this twin's sums."
            ),
            expert="FHD 120 Hz; scan-out about 1.0 GB/s at 32 bpp (derived).",
        )),
        _region("usb-c", "io", "USB-C", 2, 14, 8, 14, L(
            standard=(
                "One USB 3.2 Gen 1 Type-C port. Dell sells two versions: "
                "data only, or with DisplayPort and Power Delivery. The "
                "manual's memory speeds follow that choice: DDR5 at 4400 "
                "MT/s on the first and 5200 MT/s on the second."
            ),
            novice=(
                "A small oval USB socket. Dell makes two versions of this "
                "laptop: on one the socket only moves data, and on the "
                "other it can also drive a monitor and charge the laptop. "
                "Oddly, the manual also gives the two versions different "
                "memory speeds."
            ),
            expert="USB-C: data-only (DDR5-4400) or DP/PD (DDR5-5200) chassis.",
        )),
        _region("fan", "cooling", "Fan", 12, 14, 12, 14, L(
            standard=(
                "Cooling for a 15 W processor. The manual's fan count was "
                "not read, so one block is drawn."
            ),
            novice=(
                "A fan that carries heat away from the processor. How many "
                "fans there are was not read, so one is drawn."
            ),
            expert="Fan; count unread.",
        )),
        _region("soc", "soc", "Core i7-1355U", 26, 14, 15, 14, L(
            standard=(
                "A 15 W processor with 10 cores, 2 performance and 8 "
                "efficient (Dell's manual). Intel gives it two memory "
                "channels and DDR5 up to 5200 MT/s. The memory controller "
                "is in here, and the graphics are on the same chip."
            ),
            novice=(
                "The processor, the part that does the computing. It has "
                "ten cores. It also contains the part that talks to the "
                "memory, and it has two lanes for doing so."
            ),
            expert="i7-1355U, 15 W, 2P+8E; 2 channels, DDR5-5200 max (Intel).",
        )),
        _region("gpu", "gpu", "Graphics: 96 units", 42, 14, 15, 14, L(
            standard=(
                "The graphics inside the processor: 96 execution units at "
                "up to 1.3 GHz (Intel). They have no memory of their own; "
                "Dell's manual says shared system memory. Intel's name for "
                "them is Iris Xe on dual-channel memory and UHD otherwise. "
                "The unit count is the same under both names."
            ),
            novice=(
                "The graphics, which draw everything on the screen. They "
                "are part of the processor and borrow the laptop's memory "
                "instead of having their own. Intel calls them Iris Xe "
                "when both memory lanes are in use and UHD when only one "
                "is. It is the same part with the same 96 working units "
                "either way."
            ),
            expert="96 EU, 1.3 GHz, shared memory; Iris Xe on 128-bit, UHD on 64-bit.",
        )),
        _region("dimm-a", "memory", "SODIMM slot 1", 69, 14, 22, 6, L(
            standard=(
                "One of two SODIMM slots (Dell's manual). The build on "
                "dell.com fills one slot with a 16 GB DDR5 module; which of "
                "the two was not read, and this one is drawn filled. One "
                "module is one 64-bit channel."
            ),
            novice=(
                "A socket for a memory stick. The laptop has two, and the "
                "one Dell's shop lists comes with a single 16-gigabyte "
                "stick. Which socket it sits in was not read; it is drawn "
                "here. One stick gives the processor one lane to memory."
            ),
            expert="Slot 1 of 2; 1 x 16 GB DDR5 as listed (slot assignment unread).",
        )),
        _region("dimm-b", "memory", "SODIMM slot 2", 69, 22, 22, 6, L(
            standard=(
                "The second SODIMM slot, empty in every DDR5 build the "
                "manual lists. The manual allows 8 GB or 16 GB a slot and "
                "16 GB in total. Filling it is what makes the memory 128 "
                "bits wide."
            ),
            novice=(
                "The second socket for a memory stick. It is empty on the "
                "laptop as sold. The manual says the laptop takes at most "
                "16 gigabytes in all. Putting a stick here opens the second "
                "lane to memory."
            ),
            expert="Slot 2: empty as listed; 8 or 16 GB a slot, 16 GB total (manual).",
        )),
        _region("dc-in", "power", "DC in", 93, 14, 5, 14, L(
            standard=(
                "The 4.5 mm power-adapter port. Dell's manual lists a 65 W "
                "adapter at 19.5 V."
            ),
            novice=(
                "The round socket for the charger. Dell's manual says the "
                "charger supplies 65 watts."
            ),
            expert="4.5 mm DC-in; 65 W, 19.5 V (manual).",
        )),
        _region("ssd", "storage", "M.2 SSD", 12, 31, 22, 7, L(
            standard=(
                "One M.2 slot for a 2230 or 2280 solid-state drive (manual); "
                "512 GB in the build read."
            ),
            novice=(
                "The storage drive, where files are kept when the laptop is "
                "off. The listed laptop has 512 gigabytes."
            ),
            expert="M.2 Key-M 2230/2280; 512 GB as listed.",
        )),
        _region("wifi", "wireless", "Wi-Fi", 37, 31, 14, 7, L(
            standard="An M.2 2230 card: Realtek RTL8852BE Wi-Fi 6 in the build read.",
            novice=(
                "The card that connects to wireless networks and Bluetooth "
                "devices."
            ),
            expert="M.2 Key-E; RTL8852BE, Wi-Fi 6.",
        )),
        _region("ports", "io", "HDMI, USB, SD", 55, 31, 24, 7, L(
            standard=(
                "HDMI 1.4 (1920 x 1080 at 60 Hz at most, per the manual), "
                "one USB 3.2 Gen 1 port, one USB 2.0 port, an SD-card slot "
                "and a headset jack."
            ),
            novice=(
                "Sockets for a monitor or television, two ordinary USB "
                "devices, a camera memory card and a headset."
            ),
            expert="HDMI 1.4, USB 3.2 Gen 1, USB 2.0, SD, audio.",
        )),
        _region("battery", "battery", "Battery: 54 Wh", 16, 42, 68, 19, L(
            standard=(
                "A 4-cell 54 Wh pack in the build read. The manual also "
                "lists a 3-cell 41 Wh pack. Dell gives no battery-life "
                "figure in either document, and the twin models none."
            ),
            novice=(
                "The battery. This build's holds 54 watt-hours, and Dell "
                "also lists a smaller one of 41. Dell's manual gives no "
                "battery time, so this twin gives none either."
            ),
            expert="4-cell 54 Wh as listed; 3-cell 41 Wh also (manual). No runtime modelled.",
        )),
    ],
    stats=[
        Stat(label="Build read (Dell)", value=f"Core i7-1355U, {DELL['page_memory']}, {DELL['price']}"),
        Stat(label="Graphics name (Dell)", value="Title: Iris XE. Specification list: Intel UHD Graphics"),
        Stat(label="Memory slots (Dell's manual)", value="Two SODIMM slots; 8 GB or 16 GB a slot; 16 GB maximum"),
        Stat(label="Memory speed (Dell's manual)", value="DDR5 4400 or 5200 MT/s, by chassis"),
        Stat(
            label="Graphics (Intel)",
            value=(
                f"{INTEL['execution_units']} execution units, up to "
                f"{INTEL['graphics_max_ghz']} GHz, {INTEL['max_channels']} memory channels"
            ),
        ),
        Stat(label="Naming rule (Intel)", value="Iris Xe needs 128-bit (dual channel) memory; otherwise UHD"),
        Stat(label="Battery and adapter (Dell's manual)", value="41 Wh or 54 Wh; 65 W adapter"),
    ],
    sources=[
        source("dell-product"), source("dell-manual"), source("intel-spec"),
        source("intel-article"), source("dell-kb"),
    ],
)

INTRO_TITLE = L(
    standard="One memory module is one channel",
    novice="One memory stick is one lane, and the graphics are fed through it",
    plain="One module, one channel",
    technical="Single-channel memory and the integrated graphics' roofline",
    expert="1 SODIMM = 64-bit = UHD",
)

INTRO = L(
    standard=(
        "The Dell 15 is listed with one 16 GB module in a laptop with two "
        "slots. Step through the boot, the name the driver gives the "
        "graphics, and one pass run on one channel and then on two. Dell's "
        "and Intel's figures are marked; the workload and the graphics' "
        "ceiling are the twin's estimates. Bandwidth in use plus bandwidth "
        "left on the table is the two-channel figure on every step."
    ),
    novice=(
        "This laptop is sold with one stick of memory and has room for two. "
        "Follow it as it starts up, see what name Windows gives the "
        "graphics, and watch the same job run with one stick and then with "
        "two. Some numbers are Dell's or Intel's and some are this twin's "
        "guesses, and each step says which. The memory supply in use and "
        "the supply left unused always add up to the same total."
    ),
    plain=(
        "The Dell 15 is listed with one memory module and has two slots. "
        "Step through start-up, the graphics name, and one job run on one "
        "module and then on two. Sourced figures and estimates are "
        "labelled. Bandwidth used plus bandwidth unused is constant."
    ),
    technical=(
        "DC15250 as listed: 1 x 16 GB DDR5 in two SODIMM slots. The trace "
        "covers POST, enumeration, the brand rule, and one illustrative "
        "pass on 64-bit and 128-bit memory. Sourced and estimated inputs "
        "are labelled. Populated plus unpopulated bandwidth equals the "
        "dual-channel peak on every step."
    ),
    expert="1 of 2 slots filled. Trace: enumerate, brand, pass on 1 and 2 channels. Ledger closes.",
)
