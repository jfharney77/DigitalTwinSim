"""The tour of the switch under the lid: how it knows, and when it stops knowing."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-plug-was-out"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about a small switch that notices when somebody opens a server, and about a battery that nobody thinks of.",
            standard="Seven stops: a switch under the lid, a plug on the floor and ten years of coin cells.", expert="Intrusion latch, AC-off events and a CR2032."),
    beats=[
        beat("under-the-lid", "A switch under the lid", "A switch under the lid", ["lid", "switch", "supply", "plug"], dict(
            novice="This is a server from the side. Electricity comes in on the left. Under the lid is a small switch that springs up when the lid comes off. The server then writes a line in its log.",
            standard="A server from the side, with mains on the left. The switch under the lid springs up when the lid comes off, and the server notes it.", expert="Lid switch, AC present, logged at once."), ms=20_000),
        beat("ten-years", "Ten years on one line", "Twenty openings in ten years", ["log", "years"], dict(
            novice="The two strips at the bottom show ten years. In the upper one, each square is one time somebody opened a lid. Yellow means that the plug was in. Blue means that it had been pulled out first. That happened six times.",
            standard="The upper strip has 20 openings in ten years, 14 with the plug in and six with it out. The lower one shows the coin cells at the time.", expert="20 events, 6 with AC off."), whole=True, ms=22_000,
             question=question(L, dict(novice="Somebody pulls the plug, opens the lid, closes it and plugs the server in again. Can the server know?",
                                       standard="The plug is pulled, the lid opened and closed, and the plug put back. Can the server know?", expert="AC off, open, close, AC on: detected?"),
                               [(dict(novice="No, it was switched off the whole time", standard="No, it was off", expert="No, unpowered"), False),
                                (dict(novice="Yes, a small battery kept the switch awake", standard="Yes, a coin cell kept the switch awake", expert="Yes, latched on the coin cell"), True),
                                (dict(novice="Yes, it sees from the parts inside that they were touched", standard="Yes, it compares its parts at the next start", expert="Yes, via an inventory check"), False)],
                               dict(novice="The server was off, but the switch was not. It has a coin cell of its own to live on.",
                                    standard="A coin cell keeps the switch going while mains is away, and the entry is written when power returns.", expert="VBAT holds the latch; SEC0033 follows at power-up."))),
        beat(SIGNATURE_STEP_ID, "The plug was out, and it is in the log", "The plug was out, and it is in the log", ["plug", "switch", "cell", "log"], dict(
            novice="Look at the left. The plug is out, and the power supply is dark. The switch is still yellow. A line comes to it from the right, from a coin cell like the one in a kitchen scale. It keeps the switch awake. When the plug goes back in, "
                   "the server writes that its lid was open while the power was off. All six blue squares are in the log. Whoever pulled the plug to be on the safe side has only made sure of a special line.",
            standard="Mains is gone and the supply is dark, but the switch is awake on its coin cell. When power returns, the log says that the chassis was open while the power was off. With good cells all six such openings are noted.",
            expert="AC off, latch alive on VBAT, SEC0033 at power-up. 6 of 6."), whole=True, ms=38_000),
        beat("no-switch", "What it is worth", "The same in servers without a switch", ["switch", "log"], dict(
            novice="Without the switch, all twenty squares are orange. Nothing was noted at all. So the small part does a good deal, while it works.",
            standard="Without a switch none of the 20 openings would be noted.", expert="Baseline: 0 of 20."), whole=True, ms=16_000),
        beat("gone-flat", "The cell is flat", "The cells go flat, and the log looks fine", ["cell", "notice", "log", "years"], dict(
            novice="Now follow the lower strip. After five years the squares go dark: the cells are flat. Above them the yellow squares go on as if nothing were wrong. Only the six openings with the plug out are orange. The server does say that the watch may "
                   "not work. But it calls that information, and nobody is woken up by information.",
            standard="From the sixth year on the cells are flat. Ordinary openings are still noted, so the log looks healthy, and the six with the plug out are missing. The server says so in a line marked as information.",
            expert="Dead cell: SEC0031 continues, SEC0033 lost, BAT0022 informational."), whole=True, ms=30_000),
        beat("too-late", "A new cell doesn't look back", "Changed when somebody noticed", ["cell", "log", "years"], dict(
            novice="Somebody reads that line and changes the cells a year later. One opening happened in between. It stays orange. The new cell knows nothing of it.",
            standard="The cells are changed a year after they failed. The one opening in between is lost for good.", expert="One event lost in the gap."), whole=True, ms=18_000),
        beat("on-a-date", "A date in the calendar", "Changed on a date, before they go flat", ["cell", "log", "years", "who"], dict(
            novice="If the cells are changed every fourth year, nothing is missing. Each server has to be switched off for it, and that is the price. And one thing is never in the log, even then: who it was. Change the dates under the map on the first page.",
            standard="Changed every fourth year, the cells never fail and all 20 openings are noted. Each change means switching a server off. Who opened the lid the log never says.", expert="Scheduled swap: 20 of 20, one outage each, no attribution."),
             whole=True, ms=26_000),
    ],
)
