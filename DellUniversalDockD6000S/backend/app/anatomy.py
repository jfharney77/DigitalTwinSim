"""A laptop, the dock and three screens, drawn as blocks around two copies of the same picture."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_SCREEN = dict(novice="A screen on the desk. It shows what the dock's memory holds and knows nothing about the laptop.",
               standard="A monitor on one of the dock's three sockets, two DisplayPort and one HDMI. Over USB-A the dock drives two and not three.",
               expert="Display on DP 1.2 or HDMI 2.0. The third head runs 4K at 30 Hz.")

REGIONS = [
    _r("laptop", "client", "Laptop", (2, 2, 34, 52), dict(
        novice="The computer you bring to the desk. It can be of any make, as long as the driver can be installed on it.",
        standard="Any laptop with a USB socket and a DisplayLink driver, whichever company made it.",
        expert="Host with the DisplayLink driver.")),
    _r("picture", "display", "The new picture", (4, 6, 30, 19), dict(
        novice="What should be on the first screen now, in small squares. Blue ones are as they were a moment ago. Yellow ones have changed.",
        standard="The picture for the first screen, as the laptop wants it now. Yellow cells hold something that has changed since the last picture, blue ones do not.",
        expert="Current frame, head 1. Yellow: dirty tiles."), parent="laptop", grid=[24, 8]),
    _r("driver", "software", "Driver", (4, 29, 13, 9), dict(
        novice="A small program that pretends to be a graphics card. It is the one that finds out what has moved. Without it the dock shows nothing.",
        standard="The DisplayLink driver. It poses as a graphics card, compares each picture with the last and picks out the patches.",
        expert="DisplayLink driver: virtual adapter, dirty-region tracking."), parent="laptop"),
    _r("cpu", "cpu", "Processor", (21, 29, 13, 9), dict(
        novice="The laptop's main chip. It squeezes the patches so that they fit through the cable, beside everything else it has to do.",
        standard="The laptop's processor does the squeezing. Dell says so of the D6000, the model before; newer docks by other makers hand much of it to the graphics chip.",
        expert="Encodes on the CPU, per Dell on the D6000."), parent="laptop"),
    _r("gpu", "gpu", "Graphics chip", (4, 42, 13, 10), dict(
        novice="The chip that makes the picture for the laptop's own screen. It has no line to the outside here, which is why any USB socket will do.",
        standard="It drives the laptop's own screen. Nothing on this dock is connected to it.",
        expert="No display output to the dock."), parent="laptop"),
    _r("usb", "usb", "USB socket", (21, 42, 13, 10), dict(
        novice="An ordinary USB socket, new or old. The patches leave through here like files going to a memory stick.",
        standard="USB-C, or USB-A with the adapter on the cable. Dell puts the way to the dock at 5 Gb/s.",
        expert="USB 3.x at 5 Gb/s, C or A."), parent="laptop"),
    _r("need", "ledger", "Needed, of 5 Gb/s", (38.5, 6, 9.5, 31), dict(
        novice="Not a part. It shows how much of the cable the changes would fill if nobody squeezed them. When it is full, squeezing is no longer a kindness but a must.",
        standard="Drawn here, not a part: what the changed points would need as they are, against the 5 Gb/s of the cable. Full means 5 or more.",
        expert="Raw update rate against 5 Gb/s. A meter, not hardware."), gauge="up"),
    _r("dock", "enclosure", "D6000S dock", (50, 2, 26, 52), dict(
        novice="The box on the desk. It is a small computer that does one thing: it keeps pictures and shows them.",
        standard="The dock, with a chip of its own, a memory for the pictures and sockets for screens, network and USB devices.",
        expert="D6000S enclosure: DisplayLink SoC, framebuffer, DP, HDMI, GbE, USB.")),
    _r("copy", "framebuffer", "The copy in the dock", (52, 6, 22, 25), dict(
        novice="The whole picture as the dock remembers it. New patches are set in, in yellow, and the rest stays as it was. The screens are painted from here.",
        standard="The dock's own memory of the picture. Patches are set into it, and the screens are fed from it, so a quiet page needs nothing from the laptop.",
        expert="Dock-side framebuffer; scan-out source."), parent="dock", grid=[24, 8]),
    _r("chip", "asic", "Dock's chip", (52, 35, 12, 17), dict(
        novice="It unpacks the patches that come through the cable and sets each one in its place.",
        standard="A DisplayLink chip. It unpacks what arrives and sets it into the copy.",
        expert="DisplayLink SoC: decode and blit."), parent="dock"),
    _r("jobs", "peripheral", "Network, USB, 65 W", (66, 35, 8, 17), dict(
        novice="The dock's other work: a network cable, a mouse and a keyboard, and electricity for the laptop. The electricity comes only over the newer USB-C plug.",
        standard="Gigabit network, USB devices and up to 65 W for the laptop. The power goes over USB-C only.",
        expert="GbE, USB 3.2 Gen 1 hub, 65 W PD on USB-C."), parent="dock"),
    *[_r(f"screen-{i + 1}", "display", f"Screen {i + 1}", (83, 3 + 17.5 * i, 15, 15), _SCREEN) for i in range(3)],
]

ANATOMY = IdeaAnatomy(
    id="d6000s", name="Dell Universal Dock D6000S", tagline="Three screens for any laptop, through a plain USB socket",
    height=56, left_caption="The laptop", right_caption="The desk",
    kind_labels={"client": "the laptop", "display": "pictures and screens", "software": "a program", "cpu": "the processor", "gpu": "the graphics chip", "usb": "the socket",
                 "ledger": "a meter, not a part", "enclosure": "the dock", "framebuffer": "the dock's memory", "asic": "the dock's chip", "peripheral": "other jobs of the dock"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A dock is a box on the desk: one plug, and the laptop has large screens, a network and a mouse. Most docks need a laptop with a special socket that lets pictures out. This one takes "
               "any USB socket. A small program on the laptop looks at what has changed on the screen and sends only that, squeezed, like a file. The dock remembers the rest. For writing and reading "
               "that is close to nothing. When everything on the screen moves, it is hard work for the laptop, and when the program isn't running, the screens are black.",
        plain="A dock that brings three screens to any laptop through a normal USB socket. A driver sends only the parts of the picture that changed. That is easy for office work and hard for fast "
              "moving pictures.",
        standard="The D6000S drives up to three screens over USB without the graphics chip. A DisplayLink driver finds what changed since the last picture, the processor squeezes it, and the dock sets "
                 "it into a copy it keeps. Typing changes about one point in a thousand. Scrolling a full 4K page changes all of them, 11.9 Gb/s before squeezing, and the cable carries 5.",
        technical="DisplayLink over USB 3.x at 5 Gb/s, 2 × DP 1.2 and 1 × HDMI 2.0, two heads at 4K60 and a third at 30 Hz over USB-C, two over USB-A. Encoded on the CPU, no pre-boot video, 65 W PD.",
        expert="DisplayLink dock, 3 heads, 5 Gb/s, CPU-encoded, no pre-boot. Great for office, wrong for motion."),
    stats=[Stat(label="Screens", value="3 over USB-C, 2 over USB-A"), Stat(label="Sockets for screens", value="2 DisplayPort, 1 HDMI"), Stat(label="Largest set", value="4K at 60, 4K at 60, 4K at 30"),
           Stat(label="Way to the dock", value="5 Gb/s"), Stat(label="Needs", value="The DisplayLink driver"), Stat(label="Power for the laptop", value="up to 65 W, USB-C only"),
           Stat(label="Before Windows starts", value="no picture")],
)
