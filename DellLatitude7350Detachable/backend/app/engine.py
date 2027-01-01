"""Three hundred photos, one tablet, and an hour in somebody's hands.

The ledger is the job: done on the table, done in the hands, and left. The speed depends on where the tablet is, and
on nothing else.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FACTOR, FIRST_MIN, HAND_AN_HOUR, HAND_MIN, PHOTOS, TABLE_AN_HOUR
from .leveling import L

ACT_PHASE = "develop"
ACT_TITLE = "Start a long job, and carry the tablet to the sofa"
INTRO = L(
    novice="This is a computer without a keyboard: a sheet of glass with everything else behind it. It can stand on a table or lie in your hands. Give it a job that takes two hours, pick it up in the middle, and watch the bar. "
           "The computer is the same all the time. The place isn't.",
    standard="The Latitude 7350 Detachable is a tablet with a laptop's processor. Dell gives it a mode for the table and a mode for the hands, and says that the first is up to 51% faster and the second 37% quieter. Follow one long job through both.",
    expert="Posture-dependent thermal modes: up to 51% more throughput propped up, 37% quieter and 5 K cooler handheld. One 300-image batch across both.")

Plan = list[tuple[str, float]]
STORY: Plan = [("table", FIRST_MIN), ("hands", HAND_MIN), ("table", 1000)]


def speed(place: str, factor: float = FACTOR) -> float:
    """Photos an hour. Only the place counts."""
    return TABLE_AN_HOUR if place == "table" else TABLE_AN_HOUR / factor


def parts(minutes: float, plan: Plan = STORY, factor: float = FACTOR, photos: float = PHOTOS) -> list[tuple[str, float]]:
    """What each stretch of the plan has finished by ``minutes``."""
    out, left_min, left = [], minutes, photos
    for place, length in plan:
        made = min(speed(place, factor) * min(length, left_min) / 60, left)
        out.append((place, made))
        left_min, left = max(0.0, left_min - length), left - made
    return out


def done(minutes: float, plan: Plan = STORY, factor: float = FACTOR, photos: float = PHOTOS) -> float:
    return sum(n for _, n in parts(minutes, plan, factor, photos))


def place_at(minutes: float, plan: Plan = STORY) -> str:
    for place, length in plan:
        if minutes < length:
            return place
        minutes -= length
    return plan[-1][0]


def book(made: list[tuple[str, float]], photos: float = PHOTOS):
    table, hands = (round(sum(n for p, n in made if p == place), 1) for place in ("table", "hands"))
    return ledger("The job, in photos", "photos", [("Done on the table", table), ("Done in your hands", hands), ("Left", round(photos - table - hands, 1))],
                  "All that have to be worked out", "illustrative")


def _clock(minutes: float) -> str:
    h, m = divmod(round(minutes), 60)
    return f"{h}:{m:02d}"


def _tone(place: str) -> str:
    return "on" if place == "table" else "second"


COLUMNS, COLUMN_MIN = 18, 10


def _chart(minutes: float) -> list[tuple[str, int]]:
    """One column for ten minutes, one row for fifty photos an hour, highest row first."""
    cells = []
    for row in range(3):
        for c in range(COLUMNS):
            place = place_at(c * COLUMN_MIN)
            tall = speed(place) / 50 > 2 - row + 1e-9
            cells.append((_tone(place) if c * COLUMN_MIN < minutes and tall else "off", 1))
    return cells


def _photos(minutes: float) -> list[tuple[str, int]]:
    return [(_tone(p), round(n)) for p, n in parts(minutes)]


def _scene(place: str | None) -> tuple[list, list, list[str]]:
    """The looks, lines and lit blocks of the half of the map where the tablet is."""
    looks, lines, lit = [], [], []
    for side, here in (("table", place == "table"), ("hands", place == "hands")):
        tone = _tone(side) if here else "off"
        words = {"table": ("full speed", "turn fast", "may get warm", "air on both sides"), "hands": ("held back", "turn slowly", "kept cooler", "touch the back")}[side]
        ids = (f"{side}-chip", f"{side}-fans", f"{side}-back", "open-air" if side == "table" else "two-hands")
        looks += [look(i, w if here else "", tone=tone) for i, w in zip(ids, words)]
        if here:
            weight = 0.9 if side == "table" else 0.35
            lines += [line("mode", ids[0], tone=tone, weight=0.2), line(ids[0], ids[2], tone=tone, weight=weight), line(ids[2], ids[3], tone=tone, weight=weight)]
            looks.append(look(f"{side}-tablet", tone=tone))
            lit += [f"{side}-tablet", *ids]
    return looks, lines, lit


def _step(label: str, minutes: float, place: str | None, prose: dict[str, str], *, hold: int = 3) -> dict:
    finished = done(minutes)
    looks, lines, lit = _scene(place)
    rate = speed(place) if place else 0
    looks += [
        look("mode", {"table": "for the table", "hands": "for the hands", None: "resting"}[place], tone=_tone(place) if place else "off"),
        look("noise", {"table": "you can hear it", "hands": "37% quieter", None: "silent"}[place], tone=_tone(place) if place else "off", fill={"table": 1.0, "hands": 0.63, None: 0}[place]),
        look("keyboard", "no effect", tone="off"),
        look("speed", f"{rate:.0f} an hour now" if place else "finished", tone=_tone(place) if place else "good", cells=_chart(minutes)),
        look("photos", f"{finished:.0f} done, {PHOTOS - finished:.0f} left", tone="good" if finished >= PHOTOS else _tone(place or "table"), cells=_photos(minutes)),
    ]
    return step(L, ACT_PHASE, label, prose, when=f"{_clock(minutes)} hours in" if minutes else "start", lit=[*lit, "mode", "noise", "speed", "photos"], looks=looks, lines=lines, hold=hold, book=book(parts(minutes)),
                readouts=[readout("speed", f"{rate:.0f} photos an hour" if place else "finished"), readout("time so far", _clock(minutes)), readout("photos done", f"{finished:.0f} of {PHOTOS}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A computer behind a sheet of glass", dict(
            novice="Most laptops keep their processor under the keyboard. This one has no lower half. Processor, battery and two small fans all sit behind the glass, in something that weighs less than a bag of sugar. The heat they make has to leave through the back.",
            standard="The Latitude 7350 Detachable starts at 0.79 kg. Processor, battery and two fans sit behind the screen, and their heat leaves through the back. The keyboard is a separate cover with no part in this.",
            expert="Tablet form factor, 0.79 kg, 46.5 Wh, dual fans, rear exhaust. Keyboard is a passive accessory."),
             when="before the job", lit=["table-tablet", "table-chip", "table-fans", "table-back", "keyboard"], looks=[look("table-chip", "makes heat"), look("table-fans", "move air"), look("table-back", "lets heat out"), look("keyboard", "sold apart", tone="second")]),
        step(L, SETUP, "The same tablet, in two places", dict(
            novice="It is drawn twice here, and there is only one of it. On the left it stands on a table, held up by a fold-out leg, with air all round. On the right somebody is holding it. Under the map is a job of three hundred photos, one small square for each.",
            standard="One tablet, drawn in two places: on its leg on the left, in somebody's hands on the right. Below them is the job, 300 photos to be developed, and a chart of how fast it goes.",
            expert="One device, two postures: kickstand left, handheld right. Workload: 300 raw images."),
             when="before the job", lit=["table-tablet", "open-air", "hands-tablet", "two-hands", "photos"], looks=[look("table-tablet"), look("hands-tablet", tone="second"), look("open-air", "all round"), look("two-hands", "hold it", tone="second"), look("photos", f"{PHOTOS} to do", tone="on")]),
        _step("The job begins on the table", 0, "table", dict(
            novice="The tablet stands on its leg and begins with the first photo. Nobody touches the back, and cool air comes in through extra openings under the leg. The processor may work as hard as it likes.",
            standard="On its leg the tablet takes air in through extra openings that the leg uncovers. Nobody touches the back, so it may get warm, and the job starts at 150 photos an hour.",
            expert="Kickstand out, extra intakes open, relaxed skin limit: 150 images/h.")),
        _step("Forty minutes on the table", 40, "table", dict(
            novice="A hundred photos are done, a third of the job. The yellow columns are all the same height, which means that the speed never changed. At this pace the whole job takes two hours. Now somebody would like to sit on the sofa.",
            standard="100 photos in 40 minutes, at a steady 150 an hour. If nothing changed, the job would be finished after 2 hours.", expert="100 of 300 after 40 min. On track for 2:00.")),
        _step("An hour in two hands", 100, "hands", dict(
            novice="The tablet has been on somebody's lap for an hour, held in both hands, and the blue columns are lower. In this hour it finished a hundred photos and not a hundred and fifty. Its processor, its battery and its work are the same. But a back that is fine for a table is too warm "
                   "for a palm, so the tablet does less, and it is very quiet.",
            standard="Another 100 photos, and this time they took an hour. A third of the speed is gone, and all that changed is two hands on the back. The tablet keeps itself cooler and quieter when it is held, and it pays for that with speed. The 1.5 is Dell's best case. Dell doesn't say "
                     "exactly what it compared.",
            expert="100 images/h handheld, minus 33%. Tighter skin limit, 37% quieter. Ratio taken from Dell's 'up to 51%', baseline undisclosed."), hold=5),
        _step("Back on its leg", 120, "table", dict(
            novice="The tablet stands on the table again, and the columns are tall. That has a price too: the fans can be heard, and the back is warmer than you would like to hold. A quick tablet and a pleasant one are the same tablet at different times.",
            standard="Back on the table it does 150 an hour again, 50 photos in 20 minutes. The price is on this side now: the fans can be heard, and the back is too warm to hold with pleasure.",
            expert="Back to 150/h: more noise, warmer skin."), hold=4),
        _step("Finished after two hours and twenty minutes", 140, None, dict(
            novice="All three hundred are done. The hour on the sofa cost twenty minutes, because on the table the job would have taken two hours, and on the sofa three. Somebody who only reads and writes would never have noticed. The difference shows only when the processor is busy for a long time.",
            standard="300 photos in 2:20. It would have been 2:00 on the table and 3:00 in the hands. The hour on the sofa cost 20 minutes. Short work never shows this, because the difference is in how much heat may leave for hours on end.",
            expert="2:20 total against 2:00 docked and 3:00 handheld. Bursty loads will not show it."), hold=4),
    ])


LOOK_AFTER = 120


def _answer(hand: int, factor: float, photos: int):
    plan: Plan = [("hands", hand), ("table", LOOK_AFTER - hand)]
    finished = done(LOOK_AFTER, plan, factor, photos)
    left = photos - finished
    if left > 0.5:
        said = f"After two hours {finished:.0f} of {photos} photos are done, and the table needs another {left / TABLE_AN_HOUR * 60:.0f} minutes for the rest."
        tone = "warn" if left > 60 else "second"
    else:
        said, tone = f"All {photos} photos are done within two hours, and the time in your hands cost nothing that matters.", "good"
    return book(parts(LOOK_AFTER, plan, factor, photos), photos), said, tone


WHAT_IF = what_if(
    "Carry it round for two hours",
    L(novice="Choose how long you hold it, how strict it is with itself when you do, and how big the job is. We look after two hours. Find out when holding it doesn't matter at all.",
      standard="Choose the minutes in your hands, the gap between the two modes and the size of the job. The panel shows the job after two hours. Dell promises a gap of up to 51%; with other work it is smaller.",
      expert="Handheld minutes, mode ratio, batch size. State at t = 2 h."),
    [("hand", "In your hands", [("not at all", 0), ("15 minutes", 15), ("30 minutes", 30), ("1 hour", 60), ("90 minutes", 90), ("2 hours", 120)], 3),
     ("factor", "The table is faster by", [("50%, near Dell's best case", FACTOR), ("25%", 1.25), ("10%", 1.1)], 0),
     ("photos", "Photos in the job", [("100", 100), ("200", 200), ("300", 300)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="On the table",
    second="In your hands, or the keyboard cover",
    good="The job is finished",
    off="Not in this place now, or no effect",
    ledger={"Done on the table": "on", "Done in your hands": "second", "Left": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert HAND_AN_HOUR == speed("hands")
