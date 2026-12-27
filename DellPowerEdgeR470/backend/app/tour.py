"""The narrated tour of the Dell PowerEdge R470: pure data.

Nine beats over the block map, pinned to the rule-check trace. The frontend
player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``).

The signature beat is ``the-front-chooses-the-fan``: the 250 W 6730P on
standard fans, supported behind eight E3.S drives, is not supported behind
ten 2.5-inch drives. The beat before it asks the reader to predict that.

Layers: 0 the chassis (supplies, cards, fans, front cage); 1 the processor,
its heat sink and the DIMMs.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ServerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-front-chooses-the-fan"

_CHASSIS = 0
_BOARD = 1


def layer_map(anatomy: ServerAnatomy) -> dict[str, int]:
    return {r.id: _BOARD if r.kind in {"cpu", "cooling", "dimm"} else _CHASSIS for r in anatomy.regions}


def build_tour(anatomy: ServerAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    path = frame("front-cage", "fans", "heatsink", "cpu")

    def step(id, title, novice, standard, expert, regions, layer, cursor, ms, camera=None, question=None):
        return TourStep(
            id=id, title=title, script=L(novice=novice, standard=standard, expert=expert),
            camera=camera or whole_map(anatomy), region_ids=list(regions), layer_reveal=layer,
            trace_cursor=cursor, duration_ms=ms, question=question,
        )

    steps = [
        step("one-socket-one-unit", "One processor in one rack unit",
             "This is the Dell PowerEdge R470, a server about 4.3 centimetres tall, seen from above as a map with the back at the top and the front at the bottom. It has one Intel Xeon 6 processor in the middle. This tour is about a rule Dell's own tables make: what you put at the front decides what you may put in the middle.",
             "The PowerEdge R470, a 1U one-socket Xeon 6 server, drawn as a block map with the rear at the top. The tour checks builds against Dell's thermal tables and names the rule that decides each.",
             "R470 block map, 1S Xeon 6. Thermal rule checks.",
             [], _CHASSIS, 0, 24_000),
        step("air-goes-front-to-back", "The air's path",
             "Air comes in at the front, must squeeze through the drives first, is pushed on by the fans, flows over the processor's heat sink and leaves at the back. In a box this thin, a front crowded with drives leaves less air for the processor.",
             "Air enters through the front cage, passes the fan wall and the heat sink, and leaves at the rear. In 1U the cage's resistance sets how much air the fans can push past the processor.",
             "Front cage -> fans -> heat sink -> rear. Cage impedance sets airflow.",
             ["front-cage", "fans", "heatsink"], _CHASSIS, 0, 26_000, camera=path),
        step("the-default-build", "Dell's default build",
             "Dell's shop starts you with a 150-watt processor, eight slim E3.S drives, standard fans and the standard heat sink. Dell's tables allow it with 100 watts to spare.",
             "The default: 6505P (150 W), 8 x E3.S, standard fans, extended heat sink. Supported, 100 W under the 250 W limits for this heat sink and these fans.",
             "6505P default: supported, 100 W spare.",
             ["cpu", "heatsink"], _BOARD, 0, 24_000, camera=path),
        step("250w-behind-e3s", "250 W behind eight E3.S drives",
             "Now a 250-watt processor, the 6730P, still on standard fans behind eight E3.S drives. Dell's table says yes, and a Dell note says 250 watts is exactly the limit here.",
             "The 6730P (250 W), standard fans, 8 x E3.S: Table 3 says STD, and Dell's note sets 250 W for standard fans behind this cage. Supported, 0 W spare.",
             "6730P, 8 x E3.S, STD: supported, 0 W spare.",
             ["front-cage", "cpu", "fans"], _BOARD, 1, 28_000, camera=path,
             question=TourQuestion(
                 prompt=L(
                     novice="Next, keep the same 250-watt processor and the same standard fans, and change only the front, to ten ordinary 2.5-inch drives. What does Dell's table say?",
                     standard="Same 6730P, same standard fans; the front changes to 10 x 2.5-inch. Dell's verdict?",
                     expert="6730P, STD, 10 x 2.5-inch: verdict?",
                 ),
                 choices=[
                     TourChoice(text=L(novice="Still supported: the processor and the fans have not changed", standard="Supported: nothing behind the cage changed", expert="Supported")),
                     TourChoice(correct=True, text=L(novice="Not supported: Dell asks for the silver fans behind this front", standard="Not supported: Table 3 asks for HPR SLVR fans", expert="Not supported (HPR SLVR)")),
                     TourChoice(text=L(novice="Unknown: Dell's tables do not cover that front", standard="Unknown: no Table 3 column for that cage", expert="Unknown")),
                 ],
                 explanation=L(
                     novice="Not supported. Behind ten 2.5-inch drives Dell's table asks for the silver fans for this processor, and Dell's note puts the limit on standard fans there at 225 watts, 25 below it.",
                     standard="Not supported: Table 3 asks for HPR SLVR, and the note caps standard fans behind 10 x 2.5-inch at 225 W, 25 W under the 6730P.",
                     expert="Not supported; note cap 225 W, -25 W.",
                 ),
             )),
        step(SIGNATURE_STEP_ID, "The front chooses the fan",
             "Only the front changed, and the same processor on the same fans is now not supported. Behind ten 2.5-inch drives Dell's table asks for the high-performance silver fans, and Dell's note puts the limit for standard fans there at 225 watts, 25 below this processor. The drives in front decide the fans behind them.",
             "Only the cage changed, to 10 x 2.5-inch, and the 6730P on standard fans is not supported: Table 3 asks for HPR SLVR, and Dell's note caps standard fans behind this cage at 225 W, 25 W over. The front cage chose the fan.",
             "6730P, 10 x 2.5-inch, STD: not supported (Table 3; note 225 W, -25 W).",
             ["front-cage", "fans", "cpu"], _BOARD, 2, 34_000, camera=path),
        step("350w-needs-both", "350 W needs both",
             "The biggest processor, the 6787P at 350 watts, is refused on the standard heat sink because anything over 250 watts needs the remote one. With the remote heat sink it is still refused on standard fans. With both the remote heat sink and the silver fans it is supported.",
             "6787P (350 W): extended heat sink refused by Table 2; remote with standard fans refused by Table 3 and the 350 W note; remote with HPR SLVR supported at A2.",
             "6787P: extended -> no (T2); remote+STD -> no (T3); remote+HPR -> yes.",
             ["cpu", "heatsink", "fans"], _BOARD, 6, 30_000, camera=path),
        step("a-warmer-room", "A warmer room",
             "Dell sells this server for rooms up to 40 degrees. In a room that warm, Dell refuses any processor above 225 watts behind eight E3.S drives, whatever the fans. A 225-watt part fits with nothing to spare.",
             "At A3 (40 °C) Dell's air-restriction page refuses processors above 225 W behind 8 x E3.S: the 6730P is refused even on HPR fans, the 6521P (225 W) fits with 0 W spare.",
             "A3, 8 x E3.S: cap 225 W. 6730P no; 6521P yes, 0 W.",
             ["front-cage", "cpu"], _BOARD, 8, 28_000),
        step("where-the-tables-stop", "Where the tables stop",
             "Dell's own documents do not always agree. For the 245-watt 6731P behind ten 2.5-inch drives, the table says standard fans are fine and a note says they stop at 225 watts. The twin answers unknown and shows both, rather than choosing. And one processor Dell sells has no row at all.",
             "Two unknowns: the 6731P (245 W) behind 10 x 2.5-inch, where Table 3 says STD and a note caps STD at 225 W; and the 6503P, which has no Table 3 row. The twin names the gap instead of guessing.",
             "6731P: Table 3 vs note -> unknown. 6503P: no row -> unknown.",
             ["cpu", "front-cage"], _BOARD, 9, 26_000),
        step("the-front-chooses-the-back", "The front chooses the back",
             "So in a server this thin, choosing the drives also chooses the fans, the heat sink and how hot the room may get. Every verdict here is read from Dell's tables. The airflow drawing on the main page is the twin's illustration of why, fitted to Dell's two numbers, not a measurement.",
             "In 1U the front cage chooses the fan, the heat sink and the room. Every verdict is read from Dell's tables; the airflow drawing is fitted to Dell's 250 W and 225 W notes and illustrates only.",
             "Verdicts: Dell's tables. Airflow chart: fitted, illustrative.",
             [], _CHASSIS, 10, 22_000),
    ]

    return Tour(
        id="poweredge-r470-tour",
        title="An R470's front chooses its back",
        intro=L(
            novice="A guided walk through a series of builds of this server, each checked against Dell's thermal tables. Sit back and watch, or pause and click anything to look closer.",
            standard="A narrated walk through eleven configurations and Dell's verdicts. Watch it play, or pause and explore; Resume tour brings the camera back.",
            expert="Narrated rule-check walk-through. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ServerAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
