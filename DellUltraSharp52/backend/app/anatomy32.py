"""Desk map for the UltraSharp 32 4K Thunderbolt Hub Monitor (U3225QE).

A functional block diagram in the same idiom as ``anatomy.py``: two computers
and a second screen on the left, one flat monitor on the right, nothing between
them but cables. The panel is drawn as two halves in its true 16 : 9 shape, and
the ambient light sensor is its own block. Dell does not publish the monitor's
internal design; the blocks are the functions its port list requires.
"""

from __future__ import annotations

from .leveling import L
from .models import DeskAnatomy, DeskRegion, SourceLink, Stat, Wire
from .monitors import MANUAL, U3225QE


def _r(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       standard: str, novice: str, expert: str, zone: str = "monitor") -> DeskRegion:
    return DeskRegion(
        id=rid, kind=kind, label=label, zone=zone, x=x, y=y, w=w, h=h,
        description=L(standard=standard, novice=novice, expert=expert),
    )


DESK_INTRO_TITLE_32 = L(
    standard="The same idea on a 32-inch screen",
    novice="The same idea on a smaller screen",
    expert="U3225QE: 31.5-inch hub",
)

DESK_INTRO_32 = L(
    standard=(
        "The UltraSharp 32 has a 30.5 W screen, a 140 W charging port and a "
        "335 W rated maximum. Play the desk filling up and watch where the "
        "watts go: most of the maximum is power passed on to other devices."
    ),
    novice=(
        "This smaller screen uses about 30.5 watts to show a picture, yet its "
        "label allows up to 335 watts. Press Run to fill the desk one step at "
        "a time and see why: most of the big number is power the screen hands "
        "on to the laptop and other things plugged into it."
    ),
    expert="30.5 W typical, 140 W PD, 335 W max (11x). Play the ledger.",
)

ANATOMY_32 = DeskAnatomy(
    id="u3225qe",
    name=U3225QE.name,
    vendor="Dell Technologies",
    form_factor="31.5-inch flat 16:9 monitor (Dell)",
    generation="IPS Black LCD, 3840 x 2160 at 120 Hz; Thunderbolt 4 hub with 140 W power delivery",
    year=2025,
    width=100,
    height=60,
    overview=L(
        standard=(
            "The single-desk version of the hub monitor. Two computers can "
            "share its panel and its keyboard, a second screen can chain off "
            "its Thunderbolt downstream port, and its rated maximum is eleven "
            "times what the screen typically draws."
        ),
        novice=(
            "This is the more ordinary-sized relative of the very wide screen. "
            "Two computers can share it and its keyboard, a second screen can "
            "be plugged into it, and the biggest power figure on its label is "
            "eleven times what showing a picture normally takes, because it "
            "also charges other devices."
        ),
        expert="31.5-inch 4K120 TB4 hub monitor; 2-upstream KVM; MST/TB daisy chain; max/typical 11x.",
    ),
    regions=[
        _r("pc-a", "source", "Laptop A", 2, 4, 14, 10,
           "A laptop on the one Thunderbolt cable.",
           "A laptop that uses a single cable for picture, power and devices.",
           "Laptop A on TB4.", zone="desk"),
        _r("pc-b", "source", "Desktop B", 2, 22, 14, 10,
           "A desktop with an HDMI cable and a USB-C cable.",
           "A desktop computer that needs one cable for its picture and one for the keyboard.",
           "Desktop B: HDMI + USB-C.", zone="desk"),
        _r("screen-2", "source", "Second screen", 2, 42, 14, 10,
           "A second screen, fed from the monitor by daisy chain. It has its own mains lead.",
           "A second screen that gets its picture through the first one. It plugs into the wall too.",
           "Daisy-chained display, own PSU.", zone="desk"),
        _r("cable-a", "cable", "Thunderbolt cable", 18, 8, 10, 2,
           "One cable carrying the laptop's picture, its USB devices and up to 140 W of charge.",
           "The single cable that carries the laptop's picture, its keyboard signals and its power.",
           "TB4: video, USB, PD to 140 W.", zone="cable"),
        _r("video-b", "videolink", "HDMI cable", 18, 23, 10, 2,
           "Desktop B's picture.",
           "The cable that carries the desktop's picture to the screen.",
           "pc-b video.", zone="cable"),
        _r("usb-b", "usblink", "USB-C cable", 18, 29, 10, 2,
           "Desktop B's path to the keyboard and mouse.",
           "The cable that lets the screen lend its keyboard to the desktop.",
           "pc-b USB upstream.", zone="cable"),
        _r("cable-chain", "cable", "Thunderbolt chain", 18, 46, 10, 2,
           "Picture out to the second screen from the Thunderbolt downstream port.",
           "The cable that passes a picture on from the first screen to the second.",
           "TB4 downstream to screen 2.", zone="cable"),
        _r("tb-in", "thunderbolt", "TB4 · 140 W", 30, 4, 9, 10,
           "Thunderbolt 4 upstream: DisplayPort 1.4 with compression, USB, and power delivery up to 140 W (Dell).",
           "The socket for the laptop's single cable. It can charge the laptop with up to 140 watts.",
           "TB4 up, DP 1.4 + DSC, PD 140 W."),
        _r("hdmi-1", "videoin", "HDMI 2.1", 30, 22, 9, 4.5,
           "The HDMI 2.1 input, up to 4K at 120 Hz (Dell).",
           "A socket that takes in a computer's picture.",
           "HDMI 2.1 in."),
        _r("usbc-up-1", "usbup", "USB-C up", 30, 28, 9, 4.5,
           "The one USB-C upstream port, 10 Gb/s, for the KVM switch (Dell).",
           "A socket that connects the second computer to the screen's keyboard switch.",
           "USB-C upstream (KVM)."),
        _r("dp-1", "videoin", "DP 1.4 in", 30, 35, 9, 4.5,
           "A DisplayPort 1.4 input with compression (Dell). Not used on this desk.",
           "Another socket for a computer's picture, left empty here.",
           "DP 1.4 in, unused."),
        _r("tb-out", "thunderbolt", "TB4 · 15 W", 30, 43, 9, 8,
           "Thunderbolt 4 downstream for daisy chaining, delivering up to 15 W (Dell). The monitor also has a DisplayPort 1.4 output.",
           "A socket that passes the picture on to another screen. It can give at most 15 watts of power.",
           "TB4 down, 15 W; DP 1.4 out also present."),
        _r("scaler", "scaler", "Scaler", 42, 4, 8, 28,
           "Chooses inputs, unpacks compressed streams and lays the two pictures side by side.",
           "The part that takes the incoming pictures and places them on the screen.",
           "Input select, DSC, PBP."),
        _r("kvm", "kvm", "KVM switch", 42, 36, 8, 12,
           "Gives the keyboard, mouse and network to one computer at a time. Dell's guide says it works only in picture-by-picture or picture-in-picture.",
           "A switch that hands the one keyboard and mouse to whichever computer you choose, while both are on screen.",
           "2-upstream KVM, PBP/PIP only."),
        _r("panel-left", "panel", "Left half", 54, 4, 20, 22.5,
           "One half of the 3840 x 2160 panel.",
           "The left half of the screen.",
           "1920 x 2160."),
        _r("panel-right", "panel", "Right half", 74, 4, 20, 22.5,
           "The other half of the 3840 x 2160 panel.",
           "The right half of the screen.",
           "1920 x 2160."),
        _r("backlight", "backlight", "Backlight", 54, 27.5, 40, 3,
           "One light behind the whole panel; its draw does not depend on how the panel is cut.",
           "The lamp behind the screen. Splitting the picture does not change what it uses.",
           "Single backlight."),
        _r("light-sensor", "sensor", "Ambient light sensor", 62, 32, 24, 3.6,
           "Reads the room's light and sets the screen's brightness to suit (Dell).",
           "A small eye that notices how bright the room is and dims or brightens the screen.",
           "Ambient light sensor."),
        _r("usb-hub", "hub", "USB hub", 54, 38, 20, 8,
           "The downstream USB ports. No wattage limit per port was found in what was read.",
           "The sockets where the keyboard, mouse, camera and a phone plug in.",
           "Downstream USB; per-port power not published in the sources read."),
        _r("ethernet", "network", "2.5 GbE", 76, 38, 18, 6,
           "The wired network port, passed to whichever computer has the keyboard.",
           "The socket for the network cable.",
           "2.5 GbE."),
        _r("peripherals", "peripheral", "Keyboard + mouse", 76, 46, 18, 6,
           "One keyboard and one mouse for the desk.",
           "The one keyboard and mouse that both computers share.",
           "1 KB + 1 mouse."),
        _r("psu", "power", "Power supply", 54, 52, 40, 6,
           "Mains in. 30.5 W typical, 335 W maximum, 0.5 W standby (Dell). The maximum is measured at full brightness with the most load on every USB port.",
           "Where the electricity comes in. The screen normally uses 30.5 watts, can be asked for up to 335, and sleeps on half a watt.",
           "30.5 / 335 / 0.5 W."),
    ],
    wires=[
        Wire(a="pc-a", b="cable-a", path="all"),
        Wire(a="cable-a", b="tb-in", path="all"),
        Wire(a="pc-b", b="video-b", path="video"),
        Wire(a="video-b", b="hdmi-1", path="video"),
        Wire(a="pc-b", b="usb-b", path="usb"),
        Wire(a="usb-b", b="usbc-up-1", path="usb"),
        Wire(a="screen-2", b="cable-chain", path="video"),
        Wire(a="cable-chain", b="tb-out", path="video"),
        Wire(a="tb-in", b="scaler", path="video"),
        Wire(a="hdmi-1", b="scaler", path="video"),
        Wire(a="dp-1", b="scaler", path="video"),
        Wire(a="tb-out", b="scaler", path="video"),
        Wire(a="tb-in", b="kvm", path="usb"),
        Wire(a="usbc-up-1", b="kvm", path="usb"),
        Wire(a="scaler", b="panel-left", path="video"),
        Wire(a="kvm", b="usb-hub", path="usb"),
        Wire(a="usb-hub", b="ethernet", path="usb"),
        Wire(a="usb-hub", b="peripherals", path="usb"),
    ],
    stats=[
        Stat(label="Panel", value="31.5-inch, 3840 x 2160, 120 Hz (Dell)"),
        Stat(label="Power to the laptop", value="up to 140 W (Dell)"),
        Stat(label="Downstream Thunderbolt", value="up to 15 W (Dell)"),
        Stat(label="Typical / maximum / standby", value="30.5 / 335 / 0.5 W (Dell)"),
        Stat(label="Watts per megapixel", value=f"{U3225QE.watts_per_megapixel} (arithmetic)"),
        Stat(label="Maximum over typical", value=f"{U3225QE.max_over_typical} (arithmetic)"),
    ],
    sources=[
        SourceLink(label="Dell U2725QE / U3225QE user's guide, ManualsLib copy (ports, power table p. 22)", url=MANUAL),
    ],
)
