"""The second desk: one UltraSharp 32 4K Thunderbolt Hub Monitor (U3225QE).

The same authoring rules as the 52-inch desk in ``engine.py``: a step says who
is connected, who is shown, who has the keyboard and a few watts, and the
engine computes the pixels, cables, links, lit regions and the power ledger.

The screen never draws more than Dell's typical 30.5 W here: no step claims an
HDR peak, because neither source gives a figure for one. The laptop's and the
ports' watts, and the timings, are illustrative.
"""

from __future__ import annotations

from .leveling import L
from .monitors import U3225QE

#: (id, label, input, video cable region, USB cable region, video input region,
#: USB upstream region, is it a laptop) - the shape of ``engine.SOURCES``.
SOURCES_32 = [
    ("pc-a", "Laptop A", "thunderbolt", "cable-a", None, "tb-in", None, True),
    ("pc-b", "Desktop B", "hdmi", "video-b", "usb-b", "hdmi-1", "usbc-up-1", False),
]

#: The 32-inch panel as drawn: one row of two halves.
PANEL_HALVES = [["panel-left", "panel-right"]]

#: The display's electronics awake, panel not yet lit. Illustrative.
WAKING_W = 12.0

_A = ["pc-a"]
_AB = ["pc-a", "pc-b"]


def steps_32() -> list[dict]:
    pd = U3225QE.pd_up_w
    on = U3225QE.operating_w
    return [
        dict(
            phase="standby", label="The 32-inch monitor on mains, nothing connected",
            description=L(
                standard=(
                    "A second, smaller desk with the same idea: a 31.5-inch "
                    "3840 x 2160 monitor with a Thunderbolt hub in it. With no "
                    "computer attached it draws 0.5 W in standby (Dell). One "
                    "keyboard, one mouse, a webcam and the network cable are "
                    "plugged into the monitor, not into any computer."
                ),
                novice=(
                    "This is a second desk with a more ordinary screen on it, "
                    "31.5 inches across, showing a picture 3,840 dots wide and "
                    "2,160 high. It has the same idea built in as the very wide "
                    "one: the screen is also the box that the keyboard, mouse, "
                    "camera and network cable plug into. No computer is "
                    "connected yet, and the screen is asleep, drawing half a "
                    "watt, which is Dell's figure."
                ),
                expert="U3225QE standby 0.5 W (Dell). No upstream host.",
            ),
            connected=[], shown=[], layout="none", kvm=None, eth=False, sensor=False,
            contract=0.0, display=U3225QE.standby_w, host=0.0, down=0.0,
            duration=1000, cost=1,
        ),
        dict(
            phase="attach", label="Laptop A plugs in — the same 140 W contract",
            description=L(
                standard=(
                    "Laptop A takes the Thunderbolt 4 upstream port with one "
                    "cable. The monitor offers up to 140 W of power delivery, "
                    "the same figure as the 52-inch one, although this screen "
                    "has about half the pixels. The laptop is drawing about "
                    "60 W (illustrative)."
                ),
                novice=(
                    "A laptop is plugged in with one cable. The screen wakes "
                    "and the two agree on power: the screen can supply up to "
                    "140 watts to charge the laptop. That is exactly what the "
                    "much bigger screen offers, because charging a laptop has "
                    "nothing to do with how big the screen is. So far the "
                    "laptop is taking about 60 watts, a made-up but plausible "
                    "number."
                ),
                expert="TB4 upstream, PD contract up to 140 W; ~60 W drawn (illustrative).",
            ),
            connected=_A, shown=[], layout="none", kvm=None, eth=False, sensor=False,
            contract=pd, display=WAKING_W, host=60.0, down=0.0,
            duration=2000, cost=2,
        ),
        dict(
            phase="display", label="The whole 4K panel lights, over a link that needs compression",
            description=L(
                standard=(
                    "The panel lights for laptop A at 3840 x 2160 and 120 Hz, "
                    "and draws 30.5 W, Dell's typical figure. At 10 bits per "
                    "colour the active pixels alone are 29.86 Gb/s, above the "
                    "25.92 Gb/s that DisplayPort 1.4 carries over this port, so "
                    "the stream has to be compressed. Dell lists Display Stream "
                    "Compression on the Thunderbolt and DisplayPort inputs. An "
                    "ambient light sensor on the monitor sets the brightness."
                ),
                novice=(
                    "The whole screen lights up with the laptop's picture, "
                    "redrawn 120 times a second. Lighting the screen takes 30.5 "
                    "watts in typical use, by Dell's figure. The picture is "
                    "more than the cable can carry as it is: about 29.9 "
                    "gigabits every second against room for 25.92. So the "
                    "laptop squeezes the picture before sending it and the "
                    "screen unpacks it, using a standard method called Display "
                    "Stream Compression, which Dell lists for this socket. A "
                    "small light sensor on the screen notices how bright the "
                    "room is and adjusts the screen to suit."
                ),
                expert="4K120 10 bpc: 29.86 Gb/s active > HBR3 25.92; DSC (Dell). Panel 30.5 W typical.",
            ),
            connected=_A, shown=_A, layout="1x1", kvm=None, eth=False, sensor=True,
            contract=pd, display=on, host=90.0, down=0.0,
            duration=4000, cost=3,
        ),
        dict(
            phase="hub", label="Keyboard, mouse and network arrive over the one cable",
            description=L(
                standard=(
                    "The monitor's USB ports and 2.5 Gb Ethernet now belong to "
                    "laptop A, over the same cable. The ports take a few watts "
                    "(illustrative). The guide does not state a wattage limit "
                    "for each USB port, so none is quoted here."
                ),
                novice=(
                    "The keyboard, mouse, camera and network now work on the "
                    "laptop, through the same single cable that carries the "
                    "picture and the charge. The sockets feeding them use a few "
                    "watts, a made-up figure. Dell's guide does not say how many "
                    "watts each socket can give, so this page does not say "
                    "either."
                ),
                expert="Hub and 2.5 GbE to laptop A. No per-port USB wattage published in what was read.",
            ),
            connected=_A, shown=_A, layout="1x1", kvm="pc-a", eth=True, sensor=True,
            contract=pd, display=on, host=90.0, down=6.0,
            duration=2000, cost=2,
        ),
        dict(
            phase="second", label="Desktop B: an HDMI cable and a USB-C cable",
            description=L(
                standard=(
                    "Desktop B connects with two cables: HDMI for its picture "
                    "and USB-C to the monitor's second upstream port, which is "
                    "what the KVM switch needs. This monitor has two computer-"
                    "facing USB paths, the Thunderbolt port and one USB-C port, "
                    "where the 52-inch one has four. So the desk tops out at "
                    "two computers sharing the keyboard."
                ),
                novice=(
                    "A desktop computer is added. It needs two cables: one for "
                    "its picture and one so that the keyboard and mouse can "
                    "reach it. This screen has only two sockets that can carry "
                    "a keyboard to a computer, one used by the laptop and one "
                    "by this desktop. The very wide screen has four. So two "
                    "computers is the most that can share this keyboard."
                ),
                expert="pc-b: HDMI + USB-C up. KVM upstreams: TB4 + 1 x USB-C (guide).",
            ),
            connected=_AB, shown=_A, layout="1x1", kvm="pc-a", eth=True, sensor=True,
            contract=pd, display=on, host=90.0, down=6.0,
            duration=3000, cost=2,
        ),
        dict(
            phase="split", label="Picture-by-picture: two halves of 1920 x 2160",
            description=L(
                standard=(
                    "Picture-by-picture cuts the panel into two halves of "
                    "1920 x 2160, one per computer, which together are every "
                    "one of the 8,294,400 pixels. Each half is 14.93 Gb/s of "
                    "active pixels and fits without compression. The equal "
                    "split is the twin's choice."
                ),
                novice=(
                    "The screen is cut into two equal halves, and each computer "
                    "gets one. Each half is 1,920 dots wide and 2,160 high. "
                    "Added together they are exactly the whole screen: nothing "
                    "is created and nothing is wasted. Each half is small "
                    "enough to send down its cable without squeezing."
                ),
                expert="PBP 2x1: 2 x 4,147,200 px = 8,294,400; 14.93 Gb/s each, no DSC.",
            ),
            connected=_AB, shown=_AB, layout="2x1", kvm="pc-a", eth=True, sensor=True,
            contract=pd, display=on, host=90.0, down=6.0,
            duration=6000, cost=5,
        ),
        dict(
            phase="kvm", label="The keyboard moves to desktop B",
            description=L(
                standard=(
                    "The KVM switch hands the keyboard, mouse and network to "
                    "desktop B. Dell's guide says the switch works only in "
                    "picture-by-picture or picture-in-picture, which is why the "
                    "split came first. Laptop A keeps charging: power stays on "
                    "the Thunderbolt port whoever is typing."
                ),
                novice=(
                    "One press moves the keyboard and mouse from the laptop to "
                    "the desktop. Dell's guide says this switching works only "
                    "while both pictures are on the screen, which is why the "
                    "screen was split first. The laptop goes on charging even "
                    "though nobody is typing on it, because the charge comes "
                    "down its own cable."
                ),
                expert="KVM to pc-b (PBP/PIP only, guide p. 77). PD stays on pc-a.",
            ),
            connected=_AB, shown=_AB, layout="2x1", kvm="pc-b", eth=True, sensor=True,
            contract=pd, display=on, host=90.0, down=6.0,
            duration=1500, cost=1,
        ),
        dict(
            phase="chain", label="A second screen joins on the 15 W Thunderbolt port",
            description=L(
                standard=(
                    "A second screen is daisy-chained to the monitor's "
                    "Thunderbolt downstream port, so laptop A drives it through "
                    "the one cable it already has. This desk therefore has an "
                    "extra monitor, and the counter says 1. The downstream port "
                    "delivers at most 15 W, which is for a small device: a "
                    "screen chained here still needs its own mains lead. The "
                    "second screen's own draw is not in this ledger."
                ),
                novice=(
                    "A second screen is added by running a cable from the first "
                    "screen to it. The laptop still has only its one cable, but "
                    "now fills two screens. So the count of extra screens goes "
                    "up to one, honestly. The socket used can supply at most 15 "
                    "watts, which is enough for a small gadget and not for a "
                    "screen, so the second screen is plugged into the wall as "
                    "well. What it takes from the wall is not counted here."
                ),
                expert="Daisy chain on TB4 downstream (15 W ceiling). extraMonitors 1; its mains draw excluded.",
            ),
            connected=_AB, shown=_AB, layout="2x1", kvm="pc-b", eth=True, sensor=True,
            chain=True, contract=pd, display=on, host=90.0, down=6.0,
            duration=4000, cost=3,
        ),
        dict(
            phase="steady", label="At work: most of the wall draw is other devices' power",
            description=L(
                standard=(
                    "Laptop A is busy at 130 W and the ports are feeding a "
                    "phone and the desk's devices (illustrative). Of 190.34 W "
                    "from the wall, 30.5 W is the screen. The rated maximum, "
                    "335 W, is eleven times the typical 30.5 W: 140 W of it is "
                    "the laptop's and 15 W the downstream Thunderbolt port's, "
                    "leaving 180 W for the screen at full brightness, the USB "
                    "ports and conversion loss. Neither source says how that "
                    "180 W splits."
                ),
                novice=(
                    "The desk is busy. The laptop is taking 130 watts and a "
                    "phone is charging from the screen. Of roughly 190 watts "
                    "drawn from the wall, only 30.5 are for showing the "
                    "picture. The label on a screen like this can say up to 335 "
                    "watts, eleven times what the picture normally needs. Most "
                    "of that is not the screen at all: it is room for charging "
                    "a laptop and other things plugged into it. So the biggest "
                    "number mostly describes your other devices."
                ),
                expert="190.34 = 30.5 + 130 + 18 + 11.84. Max 335 = 11 x typical; 335 - 140 - 15 = 180.",
            ),
            connected=_AB, shown=_AB, layout="2x1", kvm="pc-a", eth=True, sensor=True,
            chain=True, contract=pd, display=on, host=130.0, down=18.0,
            duration=3_600_000, cost=2,
        ),
    ]
