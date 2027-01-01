"""The adapter as a tank with a line at 240 watts, its plug, and the queue in front of it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("adapter", "source-box", "Dell's adapter, 280 W", (2, 2, 22, 50), dict(
        novice="The box between the wall socket and the laptop. It is about 16 cm long and 9 cm wide, and it is drawn here as a tank so that you can see how much of it is used.",
        standard="Dell's 280 W USB-C adapter, about 162 x 89 x 23 mm, drawn as a tank. It costs about 185 dollars at one American shop.",
        expert="280 W GaN brick, 5.83 A at 48 V.")),
    _r("beyond", "private", "Beyond the rules", (4, 5.6, 18, 6.6), dict(
        novice="The last forty watts. No rulebook mentions them, so only machines that Dell has told about them can ask.",
        standard="40 W above the USB limit, by an agreement between Dell's adapter and Dell's own large machines.", expert="+40 W, vendor-private."), parent="adapter", gauge="right"),
    _r("inside", "rules", "Inside the rules", (4, 13, 18, 37.4), dict(
        novice="The first 240 watts. Every device with this plug may ask for as much of them as it knows how to use, whoever made it.",
        standard="240 W that follow the USB rules, open to every maker's devices, at 5, 9, 15, 20, 28, 36 or 48 volts.", expert="SPR and EPR range up to 240 W."), parent="adapter", gauge="up"),
    _r("cable", "plug", "Cable and USB-C plug", (30, 2, 14, 27), dict(
        novice="The small plug that fits both ways round and is the same on nearly everything. It doesn't say how many watts stand behind it.",
        standard="An ordinary USB-C plug. Nothing on it says whether 65, 240 or 280 W stand behind it. Whether the cable can be taken off the adapter was not found.",
        expert="USB-C. Captive or detachable: not found.")),
    _r("stranger", "plug", "Colleague's charger", (30, 36, 14, 16), dict(
        novice="A charger from another maker, as strong as the rules allow. It is only used at the end of the story.",
        standard="Another maker's charger at the end of the rules, 240 W. It is used in the last two steps.", expert="Third-party 240 W EPR charger.")),
    _r("older", "device", "An older laptop", (52, 2, 22, 8), dict(
        novice="A laptop from some years ago. The highest thing it knows how to ask for is 100 watts.",
        standard="Knows the rules from before 2021: 20 volts, 5 amperes, 100 W.", expert="100 W SPR sink.")),
    _r("newer", "device", "A newer laptop", (52, 12, 22, 8), dict(
        novice="A more recent laptop that has learned one more word, 28 volts. It asks for 140 watts.",
        standard="Knows the first of the newer steps, 28 volts, and asks for 140 W.", expert="140 W EPR sink.")),
    _r("strong", "device", "A strong laptop", (52, 22, 22, 8), dict(
        novice="A strong laptop from another maker. It asks for the most that the rulebook has, 240 watts.",
        standard="A laptop that uses the rules to their end: 48 volts, 240 W.", expert="240 W EPR sink.")),
    _r("dell", "device", "Dell Pro Max at full load", (52, 36, 22, 16), dict(
        novice="A large Dell laptop for engineers and film makers. When its processor and graphics chip both work flat out, it wants 280 watts. When you write a letter on it, it needs only a fraction of that.",
        standard="The Pro Max 16 Plus or 18 Plus with everything working. It knows the rules and Dell's own addition to them. In ordinary office work it takes far less.",
        expert="Pro Max 16/18 Plus, worst-case load 280 W.")),
    _r("agreed", "bargain", "What was agreed", (80, 2, 18, 28), dict(
        novice="Not a part. It shows the bargain between adapter and device. Multiply the two numbers and you have the watts.",
        standard="Drawn here, not a part: the voltage and current that adapter and device have settled on. Their product is the power.", expert="Active contract: V and I.")),
    _r("volts", "bargain", "Volts", (82, 5.8, 14, 10.6), dict(
        novice="How hard the electricity is pushed. The rules have fixed steps, and 48 is the highest.",
        standard="The voltage step that was picked. The rules allow up to 48.", expert="Voltage, up to 48 V."), parent="agreed"),
    _r("amps", "bargain", "Amperes", (82, 17.8, 14, 10.6), dict(
        novice="How much electricity flows. The rules stop at 5. Dell's own pair goes to 5.83.",
        standard="The current. The rules stop at 5 amperes, and Dell's adapter goes to 5.83 with Dell's machines.", expert="Current, 5 A by spec, 5.83 A Dell to Dell."), parent="agreed"),
    _r("battery", "reserve", "The Dell laptop's battery", (80, 36, 18, 16), dict(
        novice="The battery inside the Dell laptop. It fills up when the charger has something to spare. It empties when the charger gives too little, even while it is plugged in.",
        standard="96 Wh. It fills when the charger gives more than the laptop uses, and it makes up the difference when the charger gives less.", expert="96 Wh, supplements an undersized source."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="usbc-280", name="Dell 280W USB-C GaN Adapter", tagline="A laptop charger with more power than its plug's rules allow",
    height=54, left_caption="The adapter", right_caption="What it feeds",
    kind_labels={"source-box": "Dell's adapter", "private": "Dell's own addition", "rules": "open to everyone", "plug": "plug and other charger", "device": "devices",
                 "bargain": "a bargain, not a part", "reserve": "battery"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a charger for laptops. Its plug is USB-C, the small one that nearly everything has now. A common rulebook says that at most 240 watts may flow through that plug. Dell's largest laptops need "
               "more when they work hard, so this adapter has 280. Any other device can use it and gets what the rules allow. Only Dell's own machines get the last forty. The other way round there is a "
               "catch: a charger from another maker fits into the Dell laptop, and at full load it isn't enough.",
        plain="A charger with the usual small plug and 280 watts. The rules for that plug end at 240. Any device can use it, but only Dell's big laptops get the last 40, and other makers' chargers are too weak "
              "for those laptops at full load.",
        standard="Dell's 280 W adapter has an ordinary USB-C plug. Up to 240 W it follows the USB rules, so it charges anybody's laptop. The last 40 W are agreed only between Dell's adapter and Dell's large "
                 "machines. No charger that keeps to the rules can feed those machines at full load.",
        technical="USB-C, 5 to 48 V, 5.83 A at the top. EPR-compliant sinks get up to 240 W; the Pro Max Plus laptops negotiate 280 W privately. Third-party EPR chargers are at least 40 W short at full load, and "
                  "Dell caps non-Dell adapters on many models.",
        expert="280 W = 240 W EPR + 40 W proprietary. Interoperable as a source, under-supplied as a sink on third-party bricks."),
    stats=[Stat(label="Power", value="280 W, 5.83 A at 48 V"), Stat(label="The rules end at", value="240 W, 5 A at 48 V"), Stat(label="Plug", value="USB-C"), Stat(label="Size", value="about 162 x 89 x 23 mm"),
           Stat(label="Listed for", value="Pro Max 16 Plus, 18 Plus, GB10"), Stat(label="Price", value="about 185 dollars at one shop"), Stat(label="Part", value="492-BFCX")],
)
