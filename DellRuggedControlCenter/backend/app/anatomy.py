"""One rugged laptop at night, with the list on it, and the three who might notice it.

The list's nine boxes stand straight above the nine functions they belong to, so
a ticked box has a yellow wire down to its function and an empty one a grey wire
that carries nothing.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, FUNCTIONS
from .leveling import L

_LIST_X, _LIST_W = 20.0, 76.6
_CELL = (_LIST_W - 1.2) / 9


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=round(x, 3), y=y, w=round(w, 3), h=h, description=L(**desc), **kw)


def _col(first: int, last: int) -> tuple[float, float]:
    """Left edge and width of the blocks that stand under columns ``first`` to ``last`` of the list."""
    return _LIST_X + 0.6 + _CELL * first + 0.35, _CELL * (last - first + 1) - 0.7


_PARTS = {
    "screen": ("screen", "Screen", dict(
        novice="The laptop's screen. At night it is the brightest thing for a long way around. The list can turn it off, or set it to a very dim level.",
        standard="The screen. The list can turn it off or set it to a dim level of the owner's choice.",
        expert="LCD: off, or a custom brightness level.")),
    "lamps": ("led", "Lamps", dict(
        novice="The small lights that show power, battery and drive activity. Easy to forget, and easy to see in the dark.",
        standard="The status lamps for power, battery and activity.", expert="System LEDs.")),
    "speaker": ("audio", "Speaker", dict(
        novice="The built-in speaker. One message sound is enough to give a place away.",
        standard="The internal speaker, muted while the mode is on.", expert="Internal speakers.")),
    "fans": ("fan", "Fans", dict(
        novice="The fan that cools the laptop. It can be heard in a quiet night. Dell's pages don't say what the laptop does if it gets hot while the fan is off.",
        standard="The cooling fan. What the laptop does when it gets hot with the fan off is not said on the pages read.",
        expert="Fan off. Thermal behaviour isn't documented on the pages read.")),
    "mobile": ("radio", "Mobile network", dict(
        novice="The same kind of radio as in a phone. It keeps talking to the nearest mast even if nobody is using it, and shows no light when it does.",
        standard="The mobile network card. It stays in touch with the masts for as long as it is on.", expert="WWAN.")),
    "wifi": ("radio", "Wi-Fi", dict(
        novice="The radio for wireless networks. It calls out now and then to ask which networks are near.",
        standard="The Wi-Fi radio, which sends whenever it looks for networks.", expert="WLAN.")),
    "bluetooth": ("radio", "Bluetooth", dict(
        novice="The short-range radio for headsets and mice. Short range still means that someone nearby with a receiver can find it.",
        standard="The Bluetooth radio, for headsets and other things nearby.", expert="Bluetooth.")),
    "gps": ("radio", "GPS", dict(
        novice="It listens to satellites to work out where the laptop is. It sends nothing, so it gives nobody away. It is on Dell's list all the same.",
        standard="The satellite receiver. It only listens, so a radio receiver finds nothing of it.", expert="GPS, receive-only.")),
    "wigig": ("radio", "WiGig", dict(
        novice="A very fast radio for docking stations in the same room. Few laptops still have it.",
        standard="A short-range radio for wireless docks, rare today. It is one of the nine in the older guide.", expert="WiGig, legacy docks.")),
}


def _parts() -> list[IdeaRegion]:
    out = []
    for i, f in enumerate(FUNCTIONS):
        kind, label, desc = _PARTS[f]
        x, w = _col(i, i)
        out.append(_r(f, kind, label, (x, 23.5, w, 13), desc, parent="laptop"))
    return out


def _observer(id: str, label: str, first: int, last: int, desc: dict[str, str]) -> IdeaRegion:
    x, w = _col(first, last)
    return _r(id, "observer", label, (x, 45, w, 9), desc)


REGIONS = [
    _r("laptop", "laptop", "The laptop, and Dell's program on it", (1, 1, 97.6, 37.6), dict(
        novice="A laptop built to survive rain, dust and falls, used by people who work outdoors. Dell's program, called Rugged Control Center, runs on it. The laptop "
               "goes on working while everything around it is dark.",
        standard="A rugged Dell laptop with the Rugged Control Center program. In Stealth Mode it stays in full use and gives off no light and no sound.",
        expert="Rugged Latitude or Pro Rugged running DRCC.")),
    _r("button", "key", "The button", (3, 5, 11.5, 12.5), dict(
        novice="One button on the laptop that has been given this job. Pressing it once makes the laptop dark. Pressing it again brings everything back.",
        standard="A programmable button that has to be given this job first. The same button ends the mode. Which one it is differs between laptops.",
        expert="Programmable button; F9 on many rugged Latitudes."), parent="laptop"),
    _r("list", "settings", "The list: one box for each function", (_LIST_X, 5, _LIST_W, 12.5), dict(
        novice="Nine boxes, one above each thing it can turn off. A yellow box is ticked. The button does whatever the boxes say, and nothing else.",
        standard="The settings of Stealth Mode: nine boxes, each above the function it belongs to. Yellow is ticked, dark is not. The button reaches only what is ticked.",
        expert="Stealth Mode selection. Yellow: selected."), parent="laptop", grid=[9, 1]),
    _r("restart-switch", "settings", "Stay dark after a restart", (3, 23.5, 11.5, 13), dict(
        novice="A small switch in the program. If it is on, the laptop stays dark after a restart. If it is off, a restart brings back every light and radio.",
        standard="The setting Persist Stealth Mode on reboot. Dell recommends turning it on, together with Launch at Startup.",
        expert="Persist Stealth Mode on reboot."), parent="laptop"),
    *_parts(),
    _r("finder", "person", "A colleague", (1, 45, 15.5, 9), dict(
        novice="Someone who picks up the laptop the next morning and doesn't know about the button. They are not a part of the laptop.",
        standard="Drawn here, not a part: whoever finds the laptop next and doesn't know that the mode is on.",
        expert="The next user. Not a component.")),
    _observer("eye", "An eye", 0, 1, dict(
        novice="Anyone who is looking. They notice the screen and the lamps, and never a radio. Drawn here, and not a part of the laptop.",
        standard="Drawn here, not a part: anyone who might see light. It depends on the screen and the lamps alone.",
        expert="Visual detection: screen and LEDs only.")),
    _observer("ear", "An ear", 2, 3, dict(
        novice="Anyone who is listening. They notice the speaker and the fan. Drawn here, and not a part of the laptop.",
        standard="Drawn here, not a part: anyone near enough to hear the fan or the speaker.", expert="Audible detection: fan and speaker.")),
    _observer("receiver", "A radio receiver", 4, 8, dict(
        novice="A device in someone else's hands that picks up radio signals and can show that a sender is near. Drawn here, and not a part of the laptop.",
        standard="Drawn here, not a part: equipment that can tell that a radio is sending nearby. GPS sends nothing, so four of the five radios count.",
        expert="RF detection: WWAN, WLAN, Bluetooth, WiGig.")),
]

ANATOMY = IdeaAnatomy(
    id="rugged-control-center", name="Rugged Control Center", tagline="Dell's program for rugged laptops, and its button that makes one go dark",
    height=55, left_caption="Set beforehand, at a desk", right_caption="Bottom row: who might notice the laptop",
    kind_labels={"laptop": "the laptop", "key": "button", "settings": "settings in the program", "screen": "screen", "led": "lamps", "audio": "speaker", "fan": "fans",
                 "radio": "radios", "observer": "who might notice", "person": "the next person to use it"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Some people work at night where a lit laptop would give them away. Dell's rugged laptops have a button for them. Press it, and the screen, the lamps, the "
               "sound, the fan and the radios go off while the laptop goes on working. The catch is that the button only turns off what somebody ticked in a list "
               "beforehand. If a radio was forgotten, it stays on. The laptop is just as dark, so nobody notices the mistake by looking.",
        plain="A button that makes a rugged laptop dark and quiet while it keeps working. It turns off only what was ticked in a list. A radio that was forgotten stays on, "
              "and you can't see that on a dark laptop.",
        standard="Rugged Control Center is Dell's program for its rugged laptops. Its Stealth Mode turns off the screen, lamps, sound, fan and radios with one button. The "
                 "button follows a list of nine functions that was filled in beforehand. What was not ticked goes on, and on a dark laptop a radio that goes on looks "
                 "the same as one that is off.",
        technical="Stealth Mode disables a preselected set out of nine functions: LCD, LEDs, speaker, fan, WWAN, WLAN, Bluetooth, GPS and WiGig. Unselected radios keep "
                  "transmitting with no visible sign. Surviving a reboot takes a second setting.",
        expert="DRCC Stealth Mode: the preset is the control and the button only triggers it. Missed radios are invisible; persistence is a separate toggle."),
    stats=[Stat(label="Functions on the list", value="9"), Stat(label="Seen or heard", value="4"), Stat(label="Radios", value="5, of which 4 send"),
           Stat(label="After a restart", value="stays dark only if a switch is on"), Stat(label="Out of the box", value="the mode is off, in version 4.5")],
)
