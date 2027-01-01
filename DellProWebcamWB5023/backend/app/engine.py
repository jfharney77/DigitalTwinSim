"""How many of the pixels a call sends still come from the lens.

Following a face and zooming both cut a smaller piece out of the same picture.
As long as the cut has at least as many points as the frame that is sent, all of
the frame is real. After that the rest is filled in.
"""

from __future__ import annotations

from fractions import Fraction

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALL, FREE_ZOOM, MAX_ZOOM, PICTURE, PICTURE_4K, SQUARE, Size
from .leveling import L

ACT_PHASE = "follow"
ACT_TITLE = "Cut closer, and count the real pixels"
INTRO = L(
    novice="This webcam can keep your face in the middle while you move about, and yet nothing in it moves. It takes one large picture and cuts out the part with you in "
           "it. For a while that costs nothing, because the picture is larger than a video call needs. Then the cut gets too small, and the missing pixels have to be made up.",
    standard="The WB5023 follows a face by cutting a smaller rectangle out of its 2,560 × 1,440 picture. A call at 1,920 × 1,080 leaves room to spare up to 1.33 times zoom. Past "
             "that, part of every frame is filled in.",
    expert="Digital PTZ by crop from 1440p. 1:1 at 1.33× on a 1080p call, upscaled beyond.")

COLS, ROWS = PICTURE[0] // SQUARE[0], PICTURE[1] // SQUARE[1]
CALL_COLS, CALL_ROWS = CALL[0] // SQUARE[0], CALL[1] // SQUARE[1]


def pixels(size: Size) -> int:
    return size[0] * size[1]


def cut(zoom: Fraction, picture: Size = PICTURE) -> Size:
    """The rectangle that is cut out at this zoom, in points."""
    return int(picture[0] / zoom), int(picture[1] / zoom)


def split(zoom: Fraction, frame: Size = CALL, picture: Size = PICTURE) -> tuple[int, int]:
    """Pixels of one sent frame that come from the lens, and pixels that are made up."""
    real = min(pixels(frame), int(pixels(picture) / zoom**2))
    return real, pixels(frame) - real


def place(size: int, room: int, lean: Fraction) -> int:
    """Where a cut of ``size`` squares starts when it follows a face at ``lean`` (0 is one edge, 1 the other)."""
    return max(0, min(room - size, round(lean * room - Fraction(size, 2))))


def book(zoom: Fraction, frame: Size = CALL, picture: Size = PICTURE):
    real, made = split(zoom, frame, picture)
    return ledger("The pixels in every frame that is sent", "pixels", [("From the lens", real), ("Made up", made)], "One frame of the call", "arithmetic")


def _runs(tones: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for t in tones:
        if out and out[-1][0] == t:
            out[-1] = (t, out[-1][1] + 1)
        else:
            out.append((t, 1))
    return out


def sensor_cells(zoom: Fraction, lean: Fraction) -> list[tuple[str, int]]:
    w, h = (int(v / zoom) for v in (COLS, ROWS))
    left, top = place(w, COLS, lean), place(h, ROWS, Fraction(1, 2))
    return _runs(["on" if left <= c < left + w and top <= r < top + h else "off" for r in range(ROWS) for c in range(COLS)])


def frame_cells(zoom: Fraction) -> list[tuple[str, int]]:
    """The sent frame, a square for as many pixels as a square of the picture has points; real ones spread evenly."""
    w, h = min(CALL_COLS, int(COLS / zoom)), min(CALL_ROWS, int(ROWS / zoom))

    def hit(i: int, have: int, of: int) -> bool:
        return (i + 1) * have // of > i * have // of
    return _runs(["on" if hit(c, w, CALL_COLS) and hit(r, h, CALL_ROWS) else "warn" for r in range(CALL_ROWS) for c in range(CALL_COLS)])


def show(zoom: Fraction) -> str:
    return f"{float(zoom):.2f}".rstrip("0").rstrip(".") + "×"


def size(s: Size) -> str:
    return f"{s[0]:,} × {s[1]:,}"


def _share(zoom: Fraction) -> str:
    real, made = split(zoom)
    return "all real" if not made else f"{100 * real / pixels(CALL):.0f}% real"


def _step(label: str, when: str, zoom: Fraction, lean: Fraction, prose: dict[str, str], you: str, resize: str, hold: int = 3) -> dict:
    real, made = split(zoom)
    ok = made == 0
    big = split(zoom, PICTURE)[1]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["you", "sensor", "zoom", "cut", "resizer", "frame"], hold=hold, book=book(zoom),
                looks=[look("you", you, tone="second"),
                       look("sensor", "all of it" if zoom == 1 else "the yellow part", tone="on", cells=sensor_cells(zoom, lean)),
                       look("zoom", show(zoom), tone="on" if ok else "warn", fill=float(zoom) / MAX_ZOOM),
                       look("cut", size(cut(zoom)), tone="on"),
                       look("resizer", resize, tone="good" if ok else "warn"),
                       look("frame", _share(zoom), tone="good" if ok else "warn", cells=frame_cells(zoom))],
                lines=[line("sensor", "cut", tone="on", weight=0.5), line("cut", "resizer", tone="on", weight=0.5),
                       line("resizer", "frame", tone="on" if ok else "warn", weight=0.5)],
                readouts=[readout("the cut", f"{size(cut(zoom))} points"), readout("made up", f"{made:,} of {pixels(CALL):,}"),
                          readout("made up if the call were 2,560 × 1,440", f"{big:,}")])


def simulate() -> list[IdeaState]:
    half = Fraction(1, 2)
    return number([
        step(L, SETUP, "A camera with nothing in it that turns", dict(
            novice="A webcam on top of a screen. A lens throws the picture onto a chip called a sensor. The clip can be tilted by hand, and that is all that moves. Whatever the "
                   "camera does to keep you in view, it has to do inside the picture.",
            standard="Lens, sensor, microphone and a clip that tilts by hand. The zoom is digital, so following a face and coming closer both happen inside the picture.",
            expert="Fixed lens, digital zoom, manual tilt. All framing is in the image."),
             when="Monday, 08:55", lit=["you", "lens", "clip"], looks=[look("you", "sitting down", tone="second")],
             lines=[line("you", "lens", tone="second", weight=0.5)]),
        step(L, SETUP, "The picture is bigger than the call", dict(
            novice="Count the squares. Each one stands for 9,216 points of light. The camera's picture on the left has 400 squares. The frame your colleagues get, on the right, "
                   "has 225. So there is more picture than the call can use.",
            standard="The camera gives 2,560 × 1,440 points, 3.7 million. A Full HD call sends frames of 1,920 × 1,080, 2.1 million. A square stands for the same "
                     "9,216 on both sides: 400 against 225.",
            expert="3.69 MP in, 2.07 MP out. 128 × 72 points to a square."),
             when="Monday, 08:58", lit=["lens", "sensor", "frame"],
             looks=[look("sensor", "400 squares", tone="second", cells=[("second", COLS * ROWS)]), look("frame", "225 squares", tone="second", cells=[("second", CALL_COLS * CALL_ROWS)])],
             lines=[line("lens", "sensor", tone="second", weight=0.5)]),
        _step("The whole view, shrunk to fit", "09:00", Fraction(1), half, dict(
            novice="The call begins. The whole picture goes out, made a little smaller so that it fits. You are in it, along with the shelf and the door. The camera can't follow you "
                   "now, because there is nothing left outside the picture to move to.",
            standard="No zoom. All 3.7 million points are shrunk into a frame of 2.1 million. Every pixel sent is backed by the lens. The cut is as large as the picture, so it "
                     "has nowhere to move.",
            expert="1×: downscaled 1440p to 1080p. No pan range."), "in the middle", "shrinks"),
        _step("You lean aside, and the cut goes with you", "09:12", Fraction(5, 4), Fraction(3, 10), dict(
            novice="You reach for your coffee. After a few seconds the camera cuts a smaller piece out of the picture, with you in the middle of it. The dark squares are thrown away. "
                   "There are still more points in the cut than the call needs, so nobody sees a difference.",
            standard="The cut closes in to 1.25 times, 2,048 × 1,152 points, and slides over to your side. That is still more than the 1,920 × 1,080 that are sent.",
            expert="1.25×: 2,048 × 1,152 crop, panned. Still oversampled."), "to one side", "shrinks a bit"),
        _step("1.33 times: exactly enough", "09:20", FREE_ZOOM, Fraction(9, 20), dict(
            novice="A little closer. Now the cut has 225 squares and so has the frame. Every point goes straight into its own pixel, nothing left over and nothing missing. This is the "
                   "last step that costs nothing.",
            standard="At 1.33 times the cut is 1,920 × 1,080, the very size of the frame. Each point becomes one pixel. This is the last zoom with nothing made up.",
            expert="1.33×: 1:1 crop. End of the lossless range."), "a bit left", "copies", hold=5),
        _step("Twice, by hand", "09:31", Fraction(2), half, dict(
            novice="Someone asks to see you better, and you push the zoom to 2. The cut is down to 100 squares and the frame still wants 225. So the camera's software fills in the other "
                   "125, in orange, by looking at their neighbors. It looks soft, like a photo that was blown up.",
            standard="At 2 times the cut is 1,280 × 720, 921,600 points for 2,073,600 pixels. The other 1,152,000 are worked out from their neighbors. The picture gets larger "
                     "and holds no more detail.",
            expert="2×: 720p crop upscaled, 44% native."), "in the middle", "fills in 56%"),
        _step("Four times, as far as it goes", "09:33", Fraction(MAX_ZOOM), half, dict(
            novice="This is the end of the zoom. Of every nine pixels your colleagues see, one came through the lens. The other eight are guesses. Moving the chair closer would have "
                   "given them a real picture.",
            standard="At 4 times the cut is 640 × 360. Of 2,073,600 pixels 230,400 come from the lens, one in nine, and 1,843,200 are filled in. Moving closer to the camera costs "
                     "nothing and gives nine times as much.",
            expert="4×: 360p crop, 11% native."), "in the middle", "fills in 89%", hold=4),
    ])


_CALLS = [("1,280 × 720", (1280, 720)), ("1,920 × 1,080", CALL), ("2,560 × 1,440", PICTURE)]
_ZOOMS = [Fraction(1), Fraction(11, 10), Fraction(5, 4), FREE_ZOOM, Fraction(3, 2), Fraction(2), Fraction(3), Fraction(4)]


def _answer(zoom: Fraction, frame: Size, picture: Size):
    real, made = split(zoom, frame, picture)
    free = Fraction(picture[1], frame[1])
    if made:
        said = (f"{100 * made / pixels(frame):.0f}% of every frame is made up. The cut is {size(cut(zoom, picture))}, and this call "
                + ("has no room to spare at any zoom." if free == 1 else f"is free of that only up to {show(free)}."))
        return book(zoom, frame, picture), said, "warn"
    rest = "This is exactly the limit." if zoom == free else f"Nothing is made up until {show(free)}."
    return book(zoom, frame, picture), f"Every pixel comes from the lens. The cut is {size(cut(zoom, picture))}. {rest}", "good"


WHAT_IF = what_if(
    "Zoom it your way",
    L(novice="Choose how far to zoom, how large the picture of the call is, and which camera takes it. Find the last zoom at which nothing is made up.",
      standard="Choose zoom, call size and the camera's own picture. The free part ends where the cut is as large as the frame: 1.33 times here, twice for a 4K camera.",
      expert="Zoom, output and capture resolution. 1:1 at capture height over output height."),
    [("zoom", "Zoom", [(show(z), z) for z in _ZOOMS], 3),
     ("call", "Size of the call", _CALLS, 1),
     ("camera", "The camera's picture", [("this one, 2,560 × 1,440", PICTURE), ("a 4K camera, 3,840 × 2,160", PICTURE_4K)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The piece that is cut out and sent",
    second="You, and the whole picture",
    good="Every pixel is from the lens",
    warn="Made up",
    ledger={"From the lens": "on", "Made up": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
