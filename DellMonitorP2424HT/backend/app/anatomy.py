"""The monitor taken apart into the sheet that shows and the sheet that feels, between two computers."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("nobody", "count", "Felt by nobody", (2, 2, 17, 11), dict(
        novice="Not a thing on the desk. Here the taps are counted that no computer noticed.", standard="A counter drawn here, for taps that reach no computer.", expert="Taps with no host. A count."), grid=[10, 2]),
    _r("pc", "computer", "Desktop PC", (2, 17.2, 17, 35.9), dict(
        novice="A desktop computer that always stays at this desk. Each small square is one tap. Green squares are taps that it felt while you were looking at it.", standard="The PC that stays at the desk. Its cells are the taps it has felt. A yellow border means that you see it on the screen, and a green one that it also feels you.",
        expert="Fixed host. Cells: taps received. Yellow border: video source. Green: video and touch."), grid=[4, 5]),
    _r("monitor", "case", "The monitor, taken apart", (24, 2, 52, 37), dict(
        novice="The touch monitor. In reality the two sheets lie on top of each other, and here they are side by side so that you can see both. The sockets are under it.",
        standard="The P2424HT, a 24-inch touch monitor. Its two layers are drawn side by side, and the sockets below them as they sit under the real one.", expert="P2424HT, 23.8-inch, exploded view.")),
    _r("panel", "sheet", "The sheet that shows", (27, 6, 22, 15), dict(
        novice="The back sheet, which makes the picture. It only takes in what a computer sends. It has never heard of a finger.", standard="The panel, 1920 x 1080 at 60 Hz. It receives a picture and sends nothing back.", expert="FHD 60 Hz IPS panel, video sink only."), parent="monitor"),
    _r("glass", "sheet", "The sheet that feels", (56, 6, 17, 15), dict(
        novice="The front sheet, which feels where you touch. It reports the place, like a mouse that says where the pointer is.", standard="The touch layer. It reports the position of up to ten fingers as USB data, like a mouse, and it can't see the picture.", expert="10-point digitiser, USB HID."), parent="monitor"),
    _r("hdmi", "socket", "HDMI", (27, 26, 8.5, 9.5), dict(
        novice="A socket for a picture, as on a television. It lets a picture in and nothing out.", standard="A picture comes in here. HDMI carries no touch.", expert="HDMI 1.4, video in."), parent="monitor"),
    _r("displayport", "socket", "DisplayPort", (37.5, 26, 11.5, 9.5), dict(
        novice="Another socket for a picture, common on office computers. For the finger it is as useless as HDMI.", standard="A picture comes in here as well, and no touch goes out. The cable for it is in the box.", expert="DP 1.2, video in."), parent="monitor"),
    _r("usb-c", "socket", "USB-C, to a computer", (58, 26, 15, 9.5), dict(
        novice="The only socket through which your finger can leave the monitor. It can also take in a picture and charge a laptop, all at the same time. Only one computer can be plugged into it.",
        standard="The one upstream port. It takes a picture in, sends touch, the USB sockets and the network out, and charges with up to 90 W. There is no second one.", expert="Sole upstream: DP Alt Mode, USB 5 Gb/s, 90 W PD."), parent="monitor"),
    _r("cable", "wire", "The second cable, for the finger", (27, 44, 33, 9), dict(
        novice="A USB cable that comes in the box. People who use HDMI often leave it there, because the picture works without it.", standard="A USB cable from the monitor's USB-C port to a computer. It is needed with HDMI and DisplayPort. Dell puts one with a USB-C end and one with an old, flat USB end in the box.",
        expert="C-to-C or C-to-A upstream cable, both supplied.")),
    _r("hub", "socket", "Its USB and network", (64, 44, 12, 9), dict(
        novice="The monitor has sockets of its own for a keyboard, a stick and the network. They use the same road as your finger, so they work for the same computer.", standard="The monitor's USB sockets and its network socket. They hang on the same port and always follow the finger.", expert="Downstream hub and GbE, same upstream.")),
    _r("finger", "hand", "Your finger", (81, 2, 17, 11), dict(
        novice="You, tapping on a button that you see on the screen, twenty times in each step.", standard="Twenty taps on the glass in each step.", expert="Input: 20 taps a step.")),
    _r("right", "computer", "Laptop or tablet", (81, 17.2, 17, 35.9), dict(
        novice="The place for a machine that comes and goes. Each small square is a tap that it felt. Orange squares are taps that were meant for the other computer.", standard="A visitor's laptop or tablet. Its cells are the taps it has felt, orange if you were looking at the PC while you tapped.",
        expert="Roaming host. Orange: taps meant for the other host."), grid=[4, 5]),
]

ANATOMY = IdeaAnatomy(
    id="p2424ht", name="Dell Pro 24 Plus Touch Monitor (P2424HT)", tagline="A 24-inch monitor that you can use with your fingers",
    height=55, left_caption="The computer that stays", right_caption="The computer that comes and goes",
    kind_labels={"count": "a count, not a part", "computer": "computers", "case": "the monitor", "sheet": "its two sheets", "socket": "sockets", "wire": "a cable", "hand": "you"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a monitor that you can touch. It looks as if you were touching the computer itself, but two different things are at work. A picture comes in from a computer, and the place of your finger goes out to a computer. If you use one USB-C cable, both go the same way. If you use HDMI, the finger needs a cable of its own. "
               "That cable can end at a different computer from the one you are looking at, and then you press a button here and the other computer feels it.",
        plain="A monitor you can touch. The picture comes in by one road and your finger goes out by another. With one USB-C cable they stay together. With HDMI the finger needs a second cable, and if that one leads to another computer, the other computer feels your taps.",
        standard="The P2424HT is a 23.8-inch touch monitor with three ways in for a picture and one way out for touch. One USB-C cable does everything. HDMI and DisplayPort need a USB cable beside them. Touch goes to whatever computer is on the USB-C port, also when the screen shows a different one.",
        technical="FHD 60 Hz, 10-point touch as USB data. Video in: HDMI 1.4, DP 1.2, USB-C Alt Mode. One upstream port (USB-C, 90 W PD) for touch, hub and network. No sign of a second upstream port or a KVM switch in the guide.",
        expert="Video source and USB host are selected independently, with a single upstream port. HID follows USB-C, not the OSD input."),
    stats=[Stat(label="Screen", value="23.8 inches, 1920 x 1080 at 60 Hz"), Stat(label="Ways in for a picture", value="HDMI, DisplayPort, USB-C"), Stat(label="Ways out for touch", value="One, the USB-C port"), Stat(label="Charging", value="Up to 90 W"),
           Stat(label="Touch works with", value="Windows and macOS (10 fingers), Linux (3)"), Stat(label="Touch doesn't work with", value="Android, iOS, iPadOS"), Stat(label="Price", value="$449.99, unavailable in the US in December 2026")],
)
