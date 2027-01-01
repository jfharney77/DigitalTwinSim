"""A desk with two computers, the network between them, and ten minutes counted above."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("ten-minutes", "clock", "Does a key press reach the second computer? This program above, a switch box below", (2, 2, 96, 10), dict(
        novice="Ten minutes, with ten seconds to a square. The upper row is this program and the lower row is a switch box, for comparison. Green means a key press gets to the second "
               "computer. Orange means it is lost.",
        standard="Drawn here, not a part. Each square is ten seconds. Upper row: Network KVM. Lower row: a hardware switch box. Green reaches the second computer, orange doesn't.",
        expert="Reachability over 600 s, software KVM over hardware KVM."), grid=[60, 2]),
    _r("first-pc", "pc", "The computer you sit at", (2, 17, 29, 21), dict(
        novice="Your own computer. The keyboard and mouse are plugged into it.",
        standard="The first computer. The shared keyboard and mouse belong to it.",
        expert="Source PC.")),
    _r("sender", "copy", "The program", (4, 20.6, 25, 7.4), dict(
        novice="One copy of Dell's program. It notices when your mouse has gone over to the other computer, and from then on it sends your key presses away.",
        standard="Display and Peripheral Manager on the first computer. Its service reads the keys and the mouse and sends them out.",
        expert="DDPM service, source side."), parent="first-pc"),
    _r("first-system", "system", "What is running", (4, 29.6, 25, 7), dict(
        novice="Windows, the system that all other programs need before they can start.",
        standard="The operating system. The program can only run on top of it.",
        expert="OS state of the source."), parent="first-pc"),
    _r("network", "lan", "The office network", (41, 17, 18, 21), dict(
        novice="The wires and radio waves that connect the computers of the office. The key presses travel here like small letters, and nobody else can read them.",
        standard="Both computers have to be on the same network. Traffic is encrypted. Dell also lists a USB connection as another way.",
        expert="Same LAN required. SSH on 5566 and 5567, SFTP on 5568.")),
    _r("second-pc", "pc", "The second computer", (69, 17, 29, 21), dict(
        novice="The other computer on the desk. It has no keyboard of its own today. You still need a way to see its picture, because the program doesn't send that.",
        standard="A second computer in the group; there can be up to four in all. Its picture needs its own way to a screen, since only keys, mouse and files are passed on.",
        expert="Target PC. Input and files only, no video.")),
    _r("receiver", "copy", "The program's copy", (71, 20.6, 25, 7.4), dict(
        novice="The other copy. It takes the letters from the network and types them, as if somebody sat there. It has to be running to do that.",
        standard="The same program on the second computer. It receives the keys and enters them. It runs only after the system has loaded.",
        expert="DDPM service, target side. Absent before the OS is up."), parent="second-pc"),
    _r("second-system", "system", "What is running", (71, 29.6, 25, 7), dict(
        novice="Usually Windows. Right after a restart there is only a small built-in program that can show text on a black screen and wait for a key.",
        standard="Windows, or during a restart the computer's own firmware, which can stop and ask for a key before anything else has loaded.",
        expert="OS, or firmware at POST."), parent="second-pc"),
    _r("shared-keys", "keys", "Shared keyboard and mouse", (2, 43, 29, 11), dict(
        novice="The one keyboard and mouse on the desk. They are plugged into the first computer only.",
        standard="One keyboard and one mouse, connected to the first computer.",
        expert="Local HID devices of the source.")),
    _r("switch-box", "box", "Switch box, to compare", (41, 43, 18, 11), dict(
        novice="A small box with a button, which isn't part of this product. Cables run from it to both computers. Each of them thinks that a keyboard has been plugged in, so it works "
               "even on a black screen.",
        standard="A hardware switch for keyboard and mouse, here for comparison. To the computer it looks like a plugged-in keyboard, so it works before the system has loaded.",
        expert="Hardware KVM: USB HID, works at POST.")),
    _r("old-keys", "keys", "An old keyboard with a cable", (69, 43, 29, 11), dict(
        novice="A spare keyboard. When it is plugged into the second computer it always works, whatever that computer is doing.",
        standard="A spare for the second computer. A keyboard on a cable works at the black screen and at the sign-in.",
        expert="Local fallback HID.")),
]

ANATOMY = IdeaAnatomy(
    id="display-peripheral-manager", name="Display and Peripheral Manager", tagline="A free program that passes one keyboard to a second computer over the network",
    height=56, left_caption="Where you type", right_caption="Where it should arrive",
    kind_labels={"clock": "ten minutes, not a part", "pc": "the two computers", "copy": "Dell's program, once on each", "system": "what the computer runs", "lan": "the network",
                 "keys": "keyboards", "box": "not part of the product"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a free program for people with two computers and one keyboard. You move your mouse over the side of the screen, and from then on your typing appears on the other "
               "computer. The program sends the key presses through the office network, and a copy of it at the other end types them. No box and no cable is needed. But the copy has "
               "to be running. While that computer restarts, there is nobody at the other end, and you need a keyboard of the ordinary kind.",
        plain="A free program that lets one keyboard work on two computers through the network. It needs a running copy at the other end. While that computer restarts, the keyboard "
              "doesn't reach it.",
        standard="Dell Display and Peripheral Manager can share a keyboard, a mouse and files among up to four computers on one network. It replaces a switch box with a program at each "
                 "end. The price is that the program has to be running: before Windows has loaded, the second computer can't be reached. In this twin that costs 180 of "
                 "600 seconds.",
        technical="Network KVM is an optional part of DDPM: a service on each PC, paired by PIN, SSH on ports 5566 and 5567 and SFTP on 5568. Target input needs the service, so POST "
                  "prompts are out of reach. Logon-screen support is undocumented.",
        expert="Software KVM over SSH on the LAN. No agent before the OS, hence no POST access; pairing expires yearly."),
    stats=[Stat(label="Price", value="free"), Stat(label="Computers in a group", value="up to 4"), Stat(label="Shared", value="keyboard, mouse and files"), Stat(label="Not shared", value="the picture"),
           Stat(label="Needs", value="the program on every computer, one network, a supported Dell monitor"), Stat(label="Permission", value="runs out after a year")],
)
