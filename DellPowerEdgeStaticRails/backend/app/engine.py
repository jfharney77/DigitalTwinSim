"""Twelve servers in three racks, three kinds of rail, and which servers can be opened where they lie.

A rail fits when the distance between the posts lies within its range, and on
two posts only the static one does. Whether a server can be opened in place
follows from the rail alone.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLES, COMBO, DEEP_MM, RACKS, SERVERS, SHALLOW_MM, SLIDING, SLIDING_DEEP, STATIC
from .leveling import L

ACT_PHASE = "mount"
ACT_TITLE = "One order of rails for three racks"
INTRO = L(
    novice="Servers lie in a rack on rails. There are rails that work like a drawer, and one can pull the server out and open it. And there are rails that work like a shelf, and the server just lies there. Watch twelve servers in three "
           "different racks: which rails fit, and what happens when a fan breaks.",
    standard="Sliding rails let a server come out of the rack for repairs. Static rails only hold it. The static ones fit where the others don't, above all in racks with two posts, and every repair under the lid then means taking the server out.",
    expert="Static against sliding rails: wider fit, including two-post, at the cost of in-rack service.")

RANGES = {"sliding": SLIDING, "combo": COMBO, "static": STATIC}


def fits(rail: str, posts_mm: int | None) -> bool:
    """``posts_mm`` is the distance between front and rear posts, or None for a rack with two posts."""
    if posts_mm is None:
        return rail == "static"
    low, high = RANGES[rail]
    return low <= posts_mm <= high


def opens_in_place(rail: str) -> bool:
    return rail != "static"


def tally(rails: dict[str, str], shallow_mm: int = SHALLOW_MM) -> tuple[int, int, int]:
    """Servers that can be opened in the rack, that have to come out first, and that find no place.
    ``shallow_mm`` is the distance between the posts of the shallow rack."""
    opened = lifted = homeless = 0
    for rack, posts, n in RACKS:
        if not fits(rails[rack], shallow_mm if rack == "shallow" else posts):
            homeless += n
        elif opens_in_place(rails[rack]):
            opened += n
        else:
            lifted += n
    return opened, lifted, homeless


def book(opened: int, lifted: int, homeless: int, broken: str = "a fan"):
    return ledger(f"The twelve servers, if {broken} fails", "servers", [("Can be repaired in the rack", opened), ("Have to come out first", lifted), ("Find no place", homeless)], "Servers to be mounted", "illustrative")


def _step(label: str, when: str, rails: dict[str, str], prose: dict[str, str], *, fan: bool = False, hold: int = 3) -> dict:
    looks, lines = [], []
    slides = opens_in_place(rails["deep"])
    for rack, posts, n in RACKS:
        ok = fits(rails[rack], posts)
        tone = "warn" if not ok else "good" if opens_in_place(rails[rack]) else "second"
        out = 1 if fan and rack == "deep" else 0
        text = "doesn't fit" if not ok else "slides out" if opens_in_place(rails[rack]) else "lies fixed"
        looks.append(look(f"rack-{rack}", text, tone=tone, cells=[("off", out), (tone, n - out)] if ok else [("warn", n)]))
        if posts:
            looks.append(look(f"mark-{rack}", tone=tone))
            lines.append(line(f"rack-{rack}", f"mark-{rack}", tone=tone, weight=0.1, moving=False))
    if fan:
        spot = "pulled-out" if slides else "table"
        looks.append(look(spot, "open, running" if slides else "open, and off", tone="good" if slides else "warn"))
        lines.append(line("rack-deep", spot, tone="good" if slides else "warn", weight=0.5))
    used = set(rails.values())
    looks += [look(f"rail-{r}", "", tone={"sliding": "good", "combo": "good", "static": "second"}[r] if r in used else "off") for r in RANGES]
    running = SERVERS - tally(rails)[2] - (1 if fan and not slides else 0)
    pulled = CABLES if fan and not slides else 0
    looks += [look("running", f"{running} of {SERVERS}", tone="good" if running == SERVERS else "warn"), look("cables", str(pulled), tone="warn" if pulled else "good")]
    lit = [*[f"rack-{r}" for r, *_ in RACKS], "mark-shallow", "mark-deep", *[f"rail-{r}" for r in RANGES if r in used], "running", "cables", *(["pulled-out" if slides else "table"] if fan else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*tally(rails)),
                readouts=[readout("servers running", f"{running} of {SERVERS}"), readout("cables pulled for the repair", str(pulled))])


def _all(rail: str) -> dict[str, str]:
    return {rack: rail for rack, *_ in RACKS}


#: What the story orders in April, and in May.
MIXED = {"deep": "sliding", "shallow": "static", "two-post": "static"}
THREE_KINDS = {**MIXED, "shallow": "combo"}


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Three racks that are not alike", dict(
            novice=f"A rack is a frame of steel posts that servers are fixed to. You see three from the side. The first two have posts at the front and at the back. In the first they stand only {SHALLOW_MM} millimetres apart, in the second {DEEP_MM}. "
                   "The third has just two posts in the middle, as in many a telephone room.",
            standard=f"Three racks from the side: a shallow one with {SHALLOW_MM} mm between front and rear posts and 2 servers, a deep one with {DEEP_MM} mm and 8, and one with only two posts and 2 more.",
            expert=f"Racks: 4-post at {DEEP_MM} mm (8 hosts), 4-post at {SHALLOW_MM} mm (2), 2-post (2)."),
             when="before the order", lit=["rack-deep", "rack-shallow", "rack-two-post"],
             looks=[look("rack-deep", f"{DEEP_MM} mm apart", tone="on", cells=[("on", 8)]), look("rack-shallow", f"{SHALLOW_MM} mm apart", tone="on", cells=[("on", 2)]), look("rack-two-post", "two posts", tone="on", cells=[("on", 2)])]),
        step(L, SETUP, "Each rail has its own range", dict(
            novice="A rail can be made longer and shorter, but only so far. The bars at the bottom show for each kind which distances between the posts it can bridge. The two yellow marks above them are our two racks with four posts.",
            standard="The bars are Dell's ranges for an R760, drawn to scale: how far apart the front and rear posts may stand. The yellow marks are the two racks with four posts. The short bar is the sliding rail, and the shallow rack lies outside it.",
            expert="Adjustability ranges for an R760, square holes, to scale, against the two 4-post racks."),
             when="before the order", lit=["mark-shallow", "mark-deep", "rail-sliding", "rail-combo", "rail-static"],
             looks=[look("mark-shallow", tone="on"), look("mark-deep", tone="on"), look("rail-static", tone="second"), look("rail-sliding", tone="good"), look("rail-combo", tone="good")],
             lines=[line("rack-shallow", "mark-shallow", weight=0.1, moving=False), line("rack-deep", "mark-deep", weight=0.1, moving=False)]),
        _step("Sliding rails for all twelve", "Monday", _all("sliding"), dict(
            novice="Sliding rails sound better, so they are ordered for all. In the deep rack they fit, and eight servers go in like drawers. In the shallow rack the rail can't be pushed together far enough. And on two posts it has nothing to "
                   "hold on to at the back. Four servers stay on the floor.",
            standard=f"Sliding rails need {SLIDING[0]} to {SLIDING[1]} mm between the posts. The deep rack has {DEEP_MM}, so eight servers go in. The shallow one has {SHALLOW_MM}, and the third has no rear posts at all. Four servers find no place.",
            expert=f"B21 sliding: {SLIDING[0]} to {SLIDING[1]} mm, no 2-post. 8 in, 4 out.")),
        _step("Static rails for all twelve", "a week later", _all("static"), dict(
            novice="The rails go back, and static ones come in their place. They fit in every one of the three racks, even on two posts. All twelve servers have a place and are running. But not one of them can be pulled out any more. The "
                   "servers lie on a shelf, and the lid of each is under the next one.",
            standard=f"Static rails take {STATIC[0]} to {STATIC[1]} mm and also hold on two posts. All twelve servers are in. None can be drawn out, so for a repair under the lid each has to be taken out of its rack.",
            expert=f"Static: {STATIC[0]} to {STATIC[1]} mm plus 2-post. 12 of 12 mounted, 0 serviceable in rack."), hold=5),
        _step("In the deep rack a fan fails", "in March", _all("static"), dict(
            novice=f"One fan has stopped in a server in the deep rack. The fan is under the lid, and another server lies right on top of it. So the server is switched off, all {CABLES} cables are pulled, and it is carried to a table. There a "
                   "new fan goes in.",
            standard=f"A fan sits under the lid, and with another server directly above, Dell says the server has to be unmounted. It is shut down, {CABLES} cables come off, and it goes to a table. Changing "
                     "the fan is the smallest part of the work.",
            expert=f"Fan FRU under the lid: shutdown, {CABLES} cables off, unmount, bench."), fan=True, hold=4),
        _step("Sliding rails go back into the deep rack", "in April", MIXED, dict(
            novice="The deep rack gets sliding rails after all. When the next fan fails there, the server is pulled out like a drawer. With a cable arm behind it, all its cables stay on. On models that allow it, the fan is changed while the server runs.",
            standard="The eight servers in the deep rack get sliding rails. The next one with a broken fan comes out on them. With a cable arm the cables stay on, and on models where Dell allows it the server keeps running.",
            expert="Deep rack to B21 with CMA: in-rack service, live where the model permits."), fan=True),
        _step("A third kind for the shallow rack", "in May", THREE_KINDS, dict(
            novice=f"There is a third kind that nobody had asked about, the combo rail. It slides too, and it fits between posts that are only {SHALLOW_MM} millimetres apart, if there is room behind the rack. Now ten servers can be opened where they "
                   "are. The two on two posts stay on their shelf, because nothing else holds there.",
            standard=f"Combo rails take {COMBO[0]} to {COMBO[1]} mm and slide out as well. They reach {SLIDING_DEEP - SHALLOW_MM} mm past the rear posts of the shallow rack, so there has to be room. Ten servers can now be opened in place. On two posts the static rail is the only one.",
            expert=f"B22 combo at {SHALLOW_MM} mm, {SLIDING_DEEP - SHALLOW_MM} mm of overhang. 10 serviceable; 2-post stays static."), hold=4),
    ])


#: What can be ordered for the three racks.
ORDERS = [("sliding for all", _all("sliding")), ("static for all", _all("static")), ("combo for all", _all("combo")),
          ("sliding in the deep rack, static in the others", MIXED), ("sliding, combo, and static on two posts", THREE_KINDS)]


def _answer(rails: dict[str, str], shallow_mm: int, job: str):
    opened, lifted, homeless = tally(rails, shallow_mm)
    if job == "outside":
        opened, lifted = opened + lifted, 0
    parts = [(opened, "can be repaired in the rack"), (lifted, "have to come out first"), (homeless, "find no place")]
    parts = [(n, what) for n, what in parts if n]
    if len(parts) == 1:
        said = f"All {SERVERS} servers {parts[0][1]}."
    else:
        said = f"Of the {SERVERS} servers " + ", ".join(f"{n} {what}" for n, what in parts[:-1]) + f", and {parts[-1][0]} {parts[-1][1]}."
    if job == "outside":
        said += " A drive or a power supply comes out without opening the lid."
    tone = "warn" if homeless else "on" if lifted else "good"
    return book(opened, lifted, homeless, "a drive" if job == "outside" else "a fan"), said, tone


WHAT_IF = what_if(
    "Order the rails yourself",
    L(novice="Choose the rails for the twelve servers. Then change the shallow rack: how far is it from its front posts to its back posts? Last, choose what has to be repaired. Look for the order that gives every server a place and "
             "leaves the fewest to be carried out, and for a repair at which the rail doesn't matter.",
      standard="Choose the rails, the distance between the posts of the shallow rack and the repair. The deep rack stays at 740 mm, and on two posts only the static rail fits. For a drive at the front the kind of rail makes no difference, as long as it fits.",
      expert="Rail mix against the shallow rack's post distance and FRU location. R760, square holes."),
    [("rail", "Rails", ORDERS, 1),
     ("posts", "Posts of the shallow rack", [(f"{mm} mm apart", mm) for mm in (600, SHALLOW_MM, DEEP_MM, 870, 900)], 1),
     ("job", "What is repaired", [("a fan under the lid", "lid"), ("a drive or a power supply", "outside")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The racks, and how far apart their posts are",
    second="Lies fixed on static rails",
    good="Slides out, or keeps running",
    warn="Doesn't fit, or has to be switched off",
    ledger={"Can be repaired in the rack": "good", "Have to come out first": "second", "Find no place": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert SERVERS == 12
