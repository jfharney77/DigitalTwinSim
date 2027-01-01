"""A cable from the left, a radio on the right, and between them the rule in the laptop. Below, the day."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import DAY, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("company", "net", "The company's network", (2, 2, 13, 34), dict(
        novice="What the cable is meant to lead to: the company's servers, printers and files. Not everybody should get in here.",
        standard="The network behind the wall socket. The company decides who and what may join it.",
        expert="Corporate wired LAN.")),
    _r("socket", "way", "The cable's other end", (19, 2, 11, 34), dict(
        novice="Where the network cable ends. Usually it is a socket in the wall with the company's network behind it. It can also be a small box that nobody has joined to anything. From the laptop's side both look alike.",
        standard="What the cable is plugged into at the far end: normally the company's network, in the last step a small switch that isn't joined to it. The laptop can't see the difference by the cable.",
        expert="Far end of the patch cable. Link doesn't imply reachability.")),
    _r("dock", "way", "The dock", (34, 2, 9, 34), dict(
        novice="A box on the desk into which the screen, the keyboard and the network cable are plugged. One cable goes on from it to the laptop. The rule also counts a cable that is plugged in here.",
        standard="The dock on the desk. The network cable is plugged into it, and the laptop sees it from there.",
        expert="Dock with RJ45. The policy covers LAN through the dock.")),
    _r("laptop", "case", "The laptop", (47, 2, 37, 34), dict(
        novice="A laptop for work. It has a way in by cable and one by radio, and a rule in its BIOS that can allow the radio only when there is no cable.",
        standard="A Dell laptop with a wired way in, one or two radios, and the setting in its BIOS that ties them together.",
        expert="Latitude, Dell Pro or Dell Pro Max class client.")),
    _r("lan", "part", "Cable side", (49, 6, 10, 28), dict(
        novice="The laptop's end of the cable. It notices when a cable is in. It doesn't know what is at the other end.",
        standard="The wired network port, here through the dock. It reports that a cable is connected.",
        expert="Wired NIC, link state."), parent="laptop"),
    _r("rule", "part", "Rule in the BIOS", (63, 6, 7, 28), dict(
        novice="The setting this twin is about. Dell calls it Wireless Radio Control, or Control WLAN Radio. Green means that it sees the cable and keeps the radio off. It asks one question only: is a cable in?",
        standard="Wireless Radio Control, in the BIOS setup under Power Management. Green means that it is on and obeyed. It goes by the cable alone.",
        expert="Wireless Radio Control, also Control WLAN/WWAN Radio. Triggered by wired connection."), parent="laptop"),
    _r("radio", "part", "Wi-Fi", (74, 6, 8, 12.5), dict(
        novice="The laptop's radio for Wi-Fi. Blue means that it is on.",
        standard="The Wi-Fi radio. Blue means that it is on.",
        expert="WLAN radio."), parent="laptop"),
    _r("mobile", "part", "Mobile radio", (74, 21.5, 8, 12.5), dict(
        novice="A radio like the one in a phone, for laptops that have one. The rule can turn it off together with the Wi-Fi.",
        standard="The mobile radio, where a laptop has one. It follows the same rule and has a switch of its own in the setting.",
        expert="WWAN modem, if fitted. Selectable separately."), parent="laptop"),
    _r("airwaves", "net", "Any Wi-Fi in reach", (88, 2, 10, 34), dict(
        novice="The wireless networks around the laptop: the company's own, and that of the café downstairs, which anybody can join.",
        standard="Whatever Wi-Fi the laptop can join where it stands. Some of it belongs to the company and some doesn't.",
        expert="WLANs in range, trusted or not.")),
    _r("day", "strip", "The day from 9:00 to 18:00 without the lunch hour, one cell for ten minutes", (2, 40, 96, 13), dict(
        novice="The 480 minutes of the day from left to right: three hours at the desk, two hours of meetings, three hours at the desk. Yellow is on the cable, blue on the radio, orange in both networks, and dashed in none.",
        standard="Drawn here, not a part: 480 minutes, one cell for ten. Yellow is the cable alone, blue the radio alone, orange both, grey neither.",
        expert="Connectivity timeline, 48 cells of 10 minutes."), grid=[DAY // 10, 1]),
]

ANATOMY = IdeaAnatomy(
    id="wireless-radio-control", name="Dell Wireless Radio Control", tagline="A BIOS setting that turns off a laptop's radio while a cable is in",
    height=55, left_caption="By cable", right_caption="By radio",
    kind_labels={"net": "networks", "way": "on the way", "case": "laptop", "part": "inside the laptop", "strip": "the day, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Most laptops keep their Wi-Fi on even when a network cable is plugged in. Then they are in two networks at once, and that is a path by which something could get from one into the other. Many Dell laptops have a setting for this, "
               "beneath Windows, in the BIOS. If a cable is in, the radio is off. If the cable comes out, the radio comes back. Nobody has to do anything. The rule looks only at the cable, though. If the cable leads nowhere, the radio is off "
               "all the same, and the laptop has no network at all.",
        plain="A setting in Dell laptops turns the Wi-Fi off while a network cable is in, and on again when it is pulled out. So the laptop is never in two networks. It doesn't check whether the cable leads anywhere.",
        standard="Wireless Radio Control is a BIOS setting of Dell laptops for companies. While a network cable is connected, also through a dock, Wi-Fi and mobile radio are off, and they return when it is pulled out. It is on from the factory on "
                 "Latitudes and off on the Dell Pro Max 16. It goes by the cable and not by the network behind it, and on two models it has missed a cable after a sleep.",
        technical="BIOS setup, Power Management. Radios selected there are disabled on a wired connection. Known faults: PB14255 before BIOS 1.4.0 after hibernation or shutdown, and MC16250 with the WD24TB4 dock when the cable is moved during Modern "
                  "Standby. Behavior on a link without a network is inferred.",
        expert="LAN/WLAN auto-switch in firmware. Prevents dual-homing without an agent. No reachability check, and two documented wake-up faults."),
    stats=[Stat(label="Where", value="BIOS setup, Power Management"), Stat(label="Turns off", value="Wi-Fi and mobile radio, as selected"), Stat(label="Also through a dock", value="yes"),
           Stat(label="From the factory", value="on for Latitude, off on Dell Pro Max 16"), Stat(label="Corrected for the Dell Pro 14 Plus", value="BIOS 1.4.0"), Stat(label="Looks at", value="the cable, not the network behind it")],
)
