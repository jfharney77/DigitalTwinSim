"""The map: one laptop, one cable, two monitors in a chain, and what hangs
off the first monitor's hub. A functional block diagram, not a board layout;
Dell does not publish the monitor's internal design."""

from __future__ import annotations

from .catalog import GUIDE_URL, PAGE_URL
from .chain import TUNNEL_URL
from .leveling import L
from .models import LinkAnatomy, LinkRegion, SourceLink, Stat, Wire

#: Where the cable's rate and the DisplayPort link rates were read.
TB_WIKI_URL = "https://en.wikipedia.org/wiki/Thunderbolt_%28interface%29"
DP_WIKI_URL = "https://en.wikipedia.org/wiki/DisplayPort"


def _r(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       standard: str, novice: str, expert: str, zone: str) -> LinkRegion:
    return LinkRegion(
        id=rid, kind=kind, label=label, zone=zone, x=x, y=y, w=w, h=h,
        description=L(standard=standard, novice=novice, expert=expert),
    )


INTRO_TITLE = L(
    standard="Two monitors, one cable",
    novice="Can one cable run two screens?",
    plain="One cable, two screens and a hub",
    technical="Two DisplayPort tunnels and a hub on 40 Gb/s",
    expert="2 x 17.28 of 40 Gb/s",
)

INTRO = L(
    standard=(
        "A laptop, one Thunderbolt 4 cable, and two 34-inch monitors, the "
        "second plugged into the first. Both pictures, the hub's USB and the "
        "network port share the cable's 40 Gb/s. Play the desk being built. "
        "What works is from Dell's user's guide; the rates are this twin's "
        "arithmetic on Dell's pixel clocks."
    ),
    novice=(
        "A laptop with a single cable plugged into it. That cable goes to a "
        "wide screen, and a second screen is plugged into the first. The "
        "pictures for both screens, the USB sockets and the network socket "
        "all travel down that one cable, and it has room for only so much. "
        "Press Run to watch the desk being put together and see what has to "
        "give. Dell's guide says which set-ups work. The sums of what each "
        "thing needs are worked out on this page."
    ),
    plain=(
        "A laptop, one cable and two screens, the second plugged into the "
        "first. Both pictures and the hub share the one cable. Press Run to "
        "build the desk. Dell's guide says what works; the sums are worked "
        "out here."
    ),
    technical=(
        "Thunderbolt 4 host, U3425WE, second U3425WE on its downstream port. "
        "Each 3440 x 1440 at 120 Hz, 8 bpc stream is 15.99 Gb/s (666.1 MHz "
        "pixel clock) and reserves a 4-lane HBR2 tunnel, 17.28 Gb/s. Two "
        "reserve 34.56 of 40; the hub's USB and 2.5GbE get the rest. The "
        "supported combinations are transcribed from Dell's user's guide."
    ),
    expert="2 x 15.99 Gb/s on HBR2 x4 tunnels: 34.56 of 40. 5.44 left for USB and 2.5GbE.",
)

ANATOMY = LinkAnatomy(
    id="u3425we",
    name="Dell UltraSharp 34 Curved Thunderbolt Hub Monitor · U3425WE",
    vendor="Dell Technologies",
    form_factor="34.1-inch curved 21:9 monitor with a Thunderbolt hub (Dell)",
    generation="IPS Black, 3440 x 1440 at 120 Hz; Thunderbolt 4 in and out, 2.5GbE",
    year=2024,
    width=116,
    height=70,
    overview=L(
        standard=(
            "Two of the same monitor in a chain. The laptop on the left has "
            "one cable. It reaches the first monitor's Thunderbolt port, "
            "which feeds that monitor's panel, its USB hub and network port, "
            "and a second Thunderbolt port that carries on to the second "
            "monitor. The bar under the map shows how the cable's 40 Gb/s is "
            "shared."
        ),
        novice=(
            "A map of a desk. On the left is a laptop with one cable coming "
            "out of it. The cable goes into the first screen. Inside that "
            "screen the cable's traffic is sorted: some becomes the picture, "
            "some goes to the USB sockets and the network socket, and the "
            "rest carries on through a second cable to the second screen. "
            "The bar under the map shows how much of the cable each of those "
            "is using."
        ),
        plain=(
            "A laptop with one cable, a first screen with a hub, and a second "
            "screen plugged into the first. The bar under the map shows how "
            "the cable is shared."
        ),
        technical=(
            "Host, Thunderbolt 4 link, first monitor (upstream port, "
            "DisplayPort sink and scaler, USB hub with 2.5GbE, downstream "
            "Thunderbolt port), second Thunderbolt 4 link, second monitor. "
            "Each monitor has its own mains supply. A block diagram; the "
            "layout is not Dell's."
        ),
        expert="Host, TB4, monitor A (sink, hub, TB4 out), TB4, monitor B.",
    ),
    regions=[
        _r("laptop", "client", "Laptop", 2, 18, 11, 12,
           "A laptop with a Thunderbolt 4 port. It makes both pictures and is charged by the first monitor.",
           "The laptop. It draws the picture for both screens and is charged through the same cable.",
           "TB4 host, two DP sources.", "desk"),
        _r("cable-1", "thunderbolt", "Cable 1", 16, 21, 10, 5,
           "The only cable on the laptop: a Thunderbolt 4 cable, 40 Gb/s each way, and up to 90 W back to the laptop.",
           "The one cable plugged into the laptop. Everything on the desk reaches the laptop through it, and it charges the laptop too.",
           "TB4, 40 Gb/s, 90 W PD.", "cable"),
        _r("usb-drive", "drive", "USB drive", 15, 31, 11, 5,
           "A USB drive on the hub, copying files to the laptop at up to 10 Gb/s. An example device, not Dell's.",
           "A USB drive plugged into the screen, copying files to the laptop.",
           "USB 10 Gb/s device, illustrative.", "desk"),
        _r("lan", "network", "Network", 15, 40, 11, 6,
           "The office network on the monitor's 2.5GbE port.",
           "The office network, plugged into the screen instead of the laptop.",
           "2.5GBASE-T.", "desk"),
        _r("tb-in-a", "thunderbolt", "TB4 in", 31, 20, 10, 7,
           "The first monitor's Thunderbolt 4 upstream port. Dell lists 40 Gbps and up to 90 W to the laptop.",
           "The socket where the laptop's cable arrives. The screen sorts what comes in: picture, USB, network, and whatever is meant for the second screen.",
           "TB4 upstream, 40 Gb/s, PD 90 W.", "monitor-a"),
        _r("rj45", "network", "2.5GbE", 31, 40, 10, 6,
           "The monitor's 2.5GbE network port (Dell).",
           "The screen's network socket.",
           "RJ45, 2.5GbE.", "monitor-a"),
        _r("scaler-a", "scaler", "Scaler", 44, 6, 6, 12,
           "Receives the first monitor's picture and drives its panel. In the split mode it presents the panel as two displays.",
           "The part that turns the picture arriving on the cable into instructions for the screen surface.",
           "DP sink, scaler, iMST.", "monitor-a"),
        _r("hub-a", "hub", "USB hub", 44, 29, 7, 9,
           "The USB hub: five USB-A and two USB-C ports at 10 Gb/s (Dell). Its traffic shares the cable with the pictures.",
           "The USB sockets on the screen. What is plugged in here talks to the laptop over the same cable as the picture.",
           "USB 3.2 Gen 2 hub, 5 A + 2 C.", "monitor-a"),
        _r("panel-a", "panel", "Panel A", 53, 6, 13, 12,
           "The first monitor's panel: 3440 x 1440 at 120 Hz, IPS Black, curved.",
           "The first screen's surface: 3,440 dots across and 1,440 down, redrawn 120 times a second.",
           "3440 x 1440, 120 Hz.", "monitor-a"),
        _r("tb-out-a", "thunderbolt", "TB4 out", 53, 21, 13, 6,
           "The Thunderbolt 4 downstream port, 15 W, which Dell lists 'for daisy chaining (Video + Data)'.",
           "A second Thunderbolt socket on the first screen. The second screen plugs in here.",
           "TB4 downstream, 15 W.", "monitor-a"),
        _r("psu-a", "power", "Power", 53, 38, 13, 8,
           "The first monitor's own mains supply. 31.5 W on mode, up to 90 W more to the laptop, 250 W at most (Dell).",
           "Where the first screen's electricity comes in. It also supplies the power that charges the laptop.",
           "31.5 W on, 250 W max.", "monitor-a"),
        _r("cable-2", "thunderbolt", "Cable 2", 69, 21, 8, 5,
           "The cable between the monitors. Dell's guide lists the second monitor only over a Thunderbolt 4 cable, not a USB-C one.",
           "The cable from the first screen to the second. Dell says it has to be a Thunderbolt cable; an ordinary USB-C cable will not do.",
           "TB4 passive or active.", "cable"),
        _r("tb-in-b", "thunderbolt", "TB4 in", 80, 20, 9, 7,
           "The second monitor's Thunderbolt 4 upstream port.",
           "The socket on the second screen where the cable from the first one arrives.",
           "TB4 upstream.", "monitor-b"),
        _r("scaler-b", "scaler", "Scaler", 92, 6, 6, 12,
           "Receives the second monitor's picture and drives its panel.",
           "The part of the second screen that turns the incoming picture into instructions for its surface.",
           "DP sink, scaler.", "monitor-b"),
        _r("panel-b", "panel", "Panel B", 101, 6, 13, 12,
           "The second monitor's panel: 3440 x 1440 at 120 Hz when the chain supports it.",
           "The second screen's surface, the same as the first.",
           "3440 x 1440, 120 Hz.", "monitor-b"),
        _r("psu-b", "power", "Power", 101, 38, 13, 8,
           "The second monitor's own mains supply. Its panel is not powered through the chain.",
           "The second screen has its own power cable to the wall.",
           "Own mains supply.", "monitor-b"),
    ],
    wires=[
        Wire(a="laptop", b="cable-1", path="all"),
        Wire(a="cable-1", b="tb-in-a", path="all"),
        Wire(a="tb-in-a", b="scaler-a", path="video"),
        Wire(a="scaler-a", b="panel-a", path="video"),
        Wire(a="tb-in-a", b="hub-a", path="usb"),
        Wire(a="usb-drive", b="hub-a", path="usb"),
        Wire(a="rj45", b="hub-a", path="usb"),
        Wire(a="lan", b="rj45", path="usb"),
        Wire(a="tb-in-a", b="tb-out-a", path="all"),
        Wire(a="tb-out-a", b="cable-2", path="all"),
        Wire(a="cable-2", b="tb-in-b", path="all"),
        Wire(a="tb-in-b", b="scaler-b", path="video"),
        Wire(a="scaler-b", b="panel-b", path="video"),
    ],
    stats=[
        Stat(label="Panel", value="34.1-inch curved IPS Black, 3440 x 1440, 120 Hz"),
        Stat(label="Chain", value="Thunderbolt 4 in, Thunderbolt 4 out (15 W)"),
        Stat(label="Hub", value="5 USB-A, 2 USB-C, 2.5GbE"),
        Stat(label="To the laptop", value="up to 90 W"),
        Stat(label="On mode / maximum / standby", value="31.5 / 250 / 0.5 W"),
        Stat(label="Price", value="$984.99 (read 2026-12-19)"),
    ],
    sources=[
        SourceLink(label="Dell US product page, U3425WE (panel, ports, power, price; read 2026-12-19)", url=PAGE_URL),
        SourceLink(label="Dell U3425WE User's Guide, Rev. A01, a distributor's copy (daisy-chain table, pixel clocks, 8-bit rows, port counts)", url=GUIDE_URL),
        SourceLink(label="Linux kernel, drivers/thunderbolt/tunnel.c (what a DisplayPort tunnel reserves)", url=TUNNEL_URL),
        SourceLink(label="Wikipedia, Thunderbolt (40 Gbit/s for Thunderbolt 3 and 4)", url=TB_WIKI_URL),
        SourceLink(label="Wikipedia, DisplayPort (HBR2 and HBR3 payloads)", url=DP_WIKI_URL),
    ],
)
