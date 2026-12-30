"""A classroom from above, to scale from left to right, with the worksheet and one letter under it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, ROWS_M, SEATS_PER_ROW
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: The screen's face is at x = 9, and nine units of the map are one metre of the room.
FACE, UNITS_PER_M = 9.0, 9.0


def _row(i: int, d: float) -> IdeaRegion:
    return _r(f"row-{i + 1}", "seats", f"{d:g} m", (FACE + UNITS_PER_M * d - 4, 2, 8, 21), dict(
        novice=f"Row {i + 1}, with five seats {d:g} metres from the screen. Green seats read easily, yellow ones with effort, and orange ones can't read at all.",
        standard=f"Five seats {d:g} m from the screen. Green reads easily, yellow with effort, orange not.", expert=f"Row {i + 1}, {d:g} m."), grid=[1, SEATS_PER_ROW])


REGIONS = [
    _r("wall-screen", "screen", "Screen", (2, 2, 7, 21), dict(
        novice="The large touch screen, seen from above as it hangs on the wall. The picture faces the seats.",
        standard="The P8624QT on the wall: 85.6 inches, 1,895 by 1,066 mm of picture, 3840 x 2160 dots.", expert="P8624QT, 85.6-inch UHD, 0.4935 mm pitch.")),
    *[_row(i, d) for i, d in enumerate(ROWS_M)],
    _r("reach-easy", "reach", "Easy reading reaches", (9, 25, 89, 5.5), dict(
        novice="A bar, not a thing in the room. It starts at the screen and ends where the letters stop being easy to read. The seats above it are on the same scale.",
        standard="Drawn here, to the scale of the room: the distance at which a capital still fills 15 minutes of arc.", expert="15 arcmin range, room scale."), gauge="right"),
    _r("reach-limit", "reach", "Reading with effort reaches", (9, 32, 89, 5.5), dict(
        novice="The second bar ends where nobody can read the letters any more, even with good eyes and some effort.",
        standard="Drawn here as well: the distance at which a capital fills 10 minutes of arc, the limit.", expert="10 arcmin range, room scale."), gauge="right"),
    _r("worksheet", "page", "The worksheet", (2, 41, 32, 17), dict(
        novice="One sheet of paper, cut into a hundred little cells. Blue cells are on the wall at the moment, and dark ones have been pushed off the edge.",
        standard="An A4 page in a hundred cells. The blue ones are on the wall, the dark ones are out of view. They show how much, and not which part.", expert="A4 page, 100 cells; blue is the visible share."), grid=[20, 5]),
    _r("letter", "page", "One capital letter", (37, 41, 14, 17), dict(
        novice="How high one capital letter is on the screen. It is drawn much larger here than it would be in this room.",
        standard="The height of a capital on the wall. It started as 11-point type, 2.8 mm on paper.", expert="Cap height on the panel."), gauge="up"),
    _r("dots", "page", "Dots in that letter", (54, 41, 14, 17), dict(
        novice="The number of dots from the top to the bottom of the letter. Twenty are already enough for a clean edge.",
        standard="How many dots high the capital is. Twenty draw it cleanly.", expert="Cap height in pixels.")),
    _r("touch", "screen", "Touch and pens", (71, 41, 13, 8), dict(
        novice="Pupils can write on the screen. It follows twenty fingers or four pens at once.", standard="Up to 20 touches and up to 4 pens at once.", expert="20-point touch, 4 pens.")),
    _r("speakers", "screen", "Speakers", (86, 41, 12, 8), dict(
        novice="Two loudspeakers under the picture. Sound reaches the last row more easily than letters do.", standard="Two speakers of 20 W along the bottom.", expert="2 × 20 W, bottom firing.")),
    _r("buttons", "screen", "Front buttons", (71, 50, 13, 8), dict(
        novice="The power button and two touch keys, one of which pulls the picture down to where a child can reach it.", standard="Power, a menu key, and a key that pulls the picture down within reach.",
        expert="Power, OSD launcher, screen drop-down.")),
    _r("small-computer", "screen", "Holder for a PC", (86, 50, 12, 8), dict(
        novice="A place on the back for a small desktop computer, so that no computer stands in the room.", standard="A holder for a Dell Micro desktop. The computer is bought separately.", expert="OptiPlex Micro bracket, PC optional.")),
]

ANATOMY = IdeaAnatomy(
    id="p8624qt", name="Dell 86 4K Interactive Touch Monitor (P8624QT)", tagline="A touch screen for a whole classroom, 1.9 metres wide",
    height=60, left_caption="The wall with the screen", right_caption="The back of the room",
    kind_labels={"screen": "the screen", "seats": "rows of seats", "reach": "how far letters reach", "page": "what is on the wall"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a very large touch screen for a classroom, drawn from above together with thirty seats. When a whole worksheet is shown on it, only the first row can read the words. That is not because the picture is coarse. It is because the letters are a centimetre high and the last row "
               "sits nine and a half metres away. Larger letters solve it, and then only a small piece of the page fits on the wall.",
        plain="A classroom touch screen, 1.9 metres wide, and thirty seats. A whole worksheet on it can be read from five of them. The letters are sharp but too small for the distance. Making them larger reaches everyone and leaves a tenth of the page.",
        standard="The P8624QT is an 86-inch 4K touch monitor. With a whole A4 page on it a capital is 10 mm high, which reads easily from 2.3 m. Five of thirty seats are that close. At five times the size every seat reads, and a tenth of the page is on the wall. More dots would "
                 "change neither figure.",
        technical="85.6 inches, UHD, 0.4935 mm pitch. A4 at full height gives 10 mm caps, 15 arcmin at 2.3 m and 10 arcmin at 3.45 m. 5× zoom covers 9.5 m at 10% of the page. Resolution is not the constraint.",
        expert="Cap height over distance. 10 mm covers 2.3 m at 15 arcmin; 9.5 m needs 41 mm. Pixel count is irrelevant."),
    stats=[Stat(label="Picture", value="85.6 inches, 1,895 by 1,066 mm"), Stat(label="Dots", value="3840 x 2160, 0.4935 mm each"), Stat(label="Brightness", value="350 cd/m2"),
           Stat(label="Touch", value="20 fingers or 4 pens"), Stat(label="Weight", value="87 kg"), Stat(label="Price in the US", value="$6,399.99, out of stock when read")],
)
