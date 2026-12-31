"""What every one-idea twin shares: models, small helpers and nothing about any product.

``twinkit/poweredge.py`` did this for servers that differ in the machine and not
in the pattern. This module does it for products that are not servers: a switch,
a monitor, a backup tool, a warranty rule. Each has **one idea**, and four things
carry it:

* a **map**: blocks in the order the idea needs them (:class:`IdeaRegion`). A
  block may hold smaller blocks (``parent``);
* a **trace**: a short ``setup`` phase, then the *act*, the steps that carry the
  idea (:class:`IdeaState`). A step says what each block reads now
  (:class:`Look`) and what runs between blocks (:class:`Line`);
* a **ledger** (:class:`~twinkit.poweredge.Ledger`): the same rows on every step
  of the act, adding to a total that is computed and never typed;
* a **what-if** table (:class:`WhatIf`): the same arithmetic with the reader's
  numbers. Every answer is worked out at import, so the hosted site needs no
  backend for it.

``FACTS`` says where each number came from (:class:`Fact`), in the twin's own
page and not only in its README.

The frontend half is ``IdeaTwin`` in ``packages/twin-ui``; it draws whatever this
module describes, so a new product is data and no component. Checks:
``twinkit/oneidea_checks.py``. Pure: no clock, no IO, no web framework. The
component's own ``L`` is passed in, so prose registers with the twin that shows it.
"""

from __future__ import annotations

from itertools import product as _product
from typing import Any, Callable, Iterable, Literal, Sequence

from pydantic import Field

from .models import CamelModel
from .poweredge import (  # noqa: F401  (re-exported for a twin's models.py)
    CatalogCategory,
    CatalogOption,
    Ledger,
    LedgerRow,
    LivePicture,
    LiveSpot,
    SourceLink,
    Stat,
    UseCase,
    UseCaseItem,
    ledger,
)
from .tour import Tour, TourChoice, TourQuestion, TourResponse, TourSource, TourStep, camera_around, whole_map

#: The phase every trace opens with. The act's own phase follows it.
SETUP = "setup"

#: How a block or a line reads on a step. ``on`` does the work the step is about,
#: ``second`` is the other party, ``good`` is safe or finished, ``warn`` is in
#: trouble, ``off`` is dark, empty or gone.
Tone = Literal["on", "second", "good", "warn", "off"]

#: Where a number came from.
Known = Literal["dell", "other", "arithmetic", "illustrative"]


class IdeaRegion(CamelModel):
    id: str
    kind: str
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    #: The block this one is drawn inside, if any.
    parent: str | None = None
    #: Which way a :class:`Look`'s ``fill`` grows in this block.
    gauge: Literal["none", "up", "right"] = "none"
    #: ``[columns, rows]`` of small equal cells drawn in the block: the disks of a
    #: shelf, the seats of a room, the cages of a switch. A :class:`Look` colours them.
    grid: list[int] = Field(default_factory=list)


class Fact(CamelModel):
    """One thing the twin rests on, and how it is known."""

    text: str
    known: Known
    #: The page it was read on; required for ``dell`` and ``other``.
    source: SourceLink | None = None
    #: ISO date the page was read, for ``dell`` and ``other``.
    read_on: str = ""


class IdeaAnatomy(CamelModel):
    id: str
    name: str
    vendor: str = "Dell Technologies"
    #: One line under the name: what kind of product this is.
    tagline: str
    width: float = 100
    height: float = 54
    #: What the left and right ends of the map are, printed under it.
    left_caption: str = ""
    right_caption: str = ""
    #: A name for each kind used on the map, for the legend and the panel.
    kind_labels: dict[str, str]
    regions: list[IdeaRegion]
    stats: list[Stat]
    facts: list[Fact]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    live_pictures: list[LivePicture] = Field(default_factory=list)


class CellRun(CamelModel):
    """The next ``count`` cells of a block's grid, in reading order."""

    tone: Tone
    count: int = Field(ge=0)


class Look(CamelModel):
    """What a block reads on this step."""

    region_id: str
    tone: Tone = "on"
    #: The reading, printed large in the block. Keep it to a few words.
    text: str = ""
    #: How full the block's gauge is, 0 to 1.
    fill: float | None = Field(default=None, ge=0, le=1)
    #: The block's grid, coloured from its first cell on. Cells no run reaches stay at rest.
    cells: list[CellRun] = Field(default_factory=list)


class BarPart(CamelModel):
    """One piece of a :class:`Bar`, stacked on the piece before it."""

    tone: Tone
    #: Its length, as a share of the whole bar.
    share: float = Field(ge=0, le=1)
    label: str = ""


class BarMark(CamelModel):
    """A limit: a line across the bar, with its name beside it."""

    at: float = Field(ge=0, le=1)
    label: str


class BarOutline(CamelModel):
    """Something that wants a place on the bar and does not get it."""

    start: float = Field(ge=0, le=1)
    share: float = Field(gt=0, le=1)
    label: str


class Bar(CamelModel):
    """A block drawn as one upright bar: what is stacked in it, against its limits."""

    region_id: str
    parts: list[BarPart]
    marks: list[BarMark] = Field(default_factory=list)
    outlines: list[BarOutline] = Field(default_factory=list)


class Line(CamelModel):
    """Something running from one block to another on this step."""

    source: str
    target: str
    tone: Tone = "on"
    #: Thickness, 0 to 1: this line's share of whatever the lines carry.
    weight: float = Field(default=0.4, ge=0, le=1)
    label: str = ""
    #: False for a connection that is there and carries nothing.
    moving: bool = True


class IdeaState(CamelModel):
    step: int
    phase: str
    label: str
    description: str
    #: When this is, in the story's own words: "Tuesday, 02:00", "day 4".
    when: str = ""
    active_regions: list[str]
    looks: list[Look] = Field(default_factory=list)
    lines: list[Line] = Field(default_factory=list)
    readouts: list[Stat] = Field(default_factory=list)
    #: Blocks drawn as a stacked bar on this step.
    bars: list[Bar] = Field(default_factory=list)
    ledger: Ledger | None = None
    #: How long the page holds the step while it plays.
    cycle_cost: int = 3


class Knob(CamelModel):
    id: str
    label: str
    options: list[str]
    #: Index of the option the page opens with.
    default: int = 0


class WhatIfCell(CamelModel):
    #: The chosen option of each knob, as indices joined by "-".
    key: str
    ledger: Ledger
    #: The answer in one sentence.
    headline: str
    tone: Tone


class WhatIf(CamelModel):
    title: str
    intro: str
    knobs: list[Knob]
    cells: list[WhatIfCell]


class ColourKey(CamelModel):
    """What the map's colours stand for in this twin, and the colour of each ledger row.

    The legend prints ``meanings``; the ledger, its step bars and the what-if
    table are painted from ``ledger``. ``rest`` is an empty place, drawn hollow."""

    meanings: dict[Tone, str]
    ledger: dict[str, Literal["on", "second", "good", "warn", "off", "rest"]]


class IdeaResponse(CamelModel):
    intro: str = ""
    act_phase: str = ""
    act_title: str = ""
    trace: list[IdeaState]
    what_if: WhatIf | None = None
    colours: ColourKey | None = None


# ---------------------------------------------------------------------------
# building a trace
# ---------------------------------------------------------------------------

def look(region_id: str, text: str = "", tone: Tone = "on", fill: float | None = None,
         cells: Iterable[tuple[Tone, int]] = ()) -> Look:
    """``cells`` are runs in reading order: ``[("on", 40), ("off", 24)]``. Empty runs are dropped."""
    return Look(region_id=region_id, text=text, tone=tone, fill=None if fill is None else round(fill, 4),
                cells=[CellRun(tone=t, count=n) for t, n in cells if n])


def line(source: str, target: str, label: str = "", tone: Tone = "on", weight: float = 0.4, moving: bool = True) -> Line:
    return Line(source=source, target=target, label=label, tone=tone, weight=round(weight, 4), moving=moving)


def colour_key(*, ledger: dict[str, str], off: str = "Not in use, or not there", **meanings: str) -> ColourKey:
    """``colour_key(on="...", warn="...", ledger={"Free": "rest"})``; ``ledger`` is by row label."""
    return ColourKey(meanings={**meanings, "off": off}, ledger=ledger)


def readout(label: str, value: str) -> Stat:
    return Stat(label=label, value=value)


def step(L: Callable[..., str], phase: str, label: str, prose: dict[str, str], *, lit: Iterable[str], when: str = "",
         looks: Iterable[Look] = (), lines: Iterable[Line] = (), readouts: Iterable[Stat] = (), book: Ledger | None = None,
         hold: int = 3, bars: Iterable[Bar] = ()) -> dict[str, Any]:
    """One step, not yet numbered. ``prose`` carries at least novice, standard and expert."""
    return dict(phase=phase, label=label, description=L(**prose), when=when, active_regions=list(lit), looks=list(looks),
                lines=list(lines), readouts=list(readouts), bars=list(bars), ledger=book, cycle_cost=hold)


def bar(region_id: str, axis: float, parts: Iterable[tuple[Tone, float, str]], *, marks: Iterable[tuple[float, str]] = (),
        outlines: Iterable[tuple[float, float, str]] = ()) -> Bar:
    """A stacked bar in the act's own unit; ``axis`` is the amount at its top.
    A part is ``(tone, amount, label)``, a mark ``(amount, label)``, an outline ``(from, amount, label)``."""
    return Bar(region_id=region_id, parts=[BarPart(tone=t, share=v / axis, label=s) for t, v, s in parts if v > 0],
               marks=[BarMark(at=v / axis, label=s) for v, s in marks],
               outlines=[BarOutline(start=a / axis, share=v / axis, label=s) for a, v, s in outlines])


def number(steps: Iterable[dict[str, Any]]) -> list[IdeaState]:
    return [IdeaState(step=i, **fields) for i, fields in enumerate(steps)]


def what_if(title: str, intro: str, knobs: Sequence[tuple[str, str, Sequence[tuple[str, Any]], int]],
            answer: Callable[..., tuple[Ledger, str, Tone]]) -> WhatIf:
    """Work out every combination of the knobs' options.

    A knob is ``(id, label, [(option label, value), ...], default index)``;
    ``answer`` takes one value per knob and returns the ledger, one sentence and
    a tone.
    """
    cells = []
    for picks in _product(*(range(len(options)) for _, _, options, _ in knobs)):
        values = [options[i][1] for i, (_, _, options, _) in zip(picks, knobs)]
        book, headline, tone = answer(*values)
        cells.append(WhatIfCell(key="-".join(map(str, picks)), ledger=book, headline=headline, tone=tone))
    return WhatIf(title=title, intro=intro, cells=cells,
                  knobs=[Knob(id=i, label=lab, options=[o[0] for o in options], default=d) for i, lab, options, d in knobs])


def outline(region_id: str, box: tuple[float, float, float, float], frame: tuple[float, float, float, float],
            callout: int | None = None, vendor: str | None = None, note: str | None = None) -> LiveSpot:
    """A block's outline on a vendor's picture. ``box`` and ``frame`` (the picture's
    edges) are in the pixels it was traced in, as ``(x0, y0, x1, y1)``."""
    x0, y0, x1, y1 = frame
    a, b, c, d = box
    u = [round((v - x0) / (x1 - x0), 4) for v in (a, c)]
    w = [round((v - y0) / (y1 - y0), 4) for v in (b, d)]
    return LiveSpot(region_id=region_id, callout=callout, vendor_name=vendor, note=note,
                    points=[(u[0], w[0]), (u[1], w[0]), (u[1], w[1]), (u[0], w[1])])


# ---------------------------------------------------------------------------
# facts, options, build sheets
# ---------------------------------------------------------------------------

def from_dell(text: str, label: str, url: str, read_on: str) -> Fact:
    return Fact(text=text, known="dell", source=SourceLink(label=label, url=url), read_on=read_on)


def from_other(text: str, label: str, url: str, read_on: str) -> Fact:
    return Fact(text=text, known="other", source=SourceLink(label=label, url=url), read_on=read_on)


def worked_out(text: str) -> Fact:
    return Fact(text=text, known="arithmetic")


def illustrative(text: str) -> Fact:
    return Fact(text=text, known="illustrative")


def sources_of(facts: Iterable[Fact]) -> list[SourceLink]:
    """Each page once, in the order the facts cite them."""
    out: dict[str, SourceLink] = {}
    for f in facts:
        if f.source is not None:
            out.setdefault(f.source.url, f.source)
    return list(out.values())


def option(id: str, name: str, summary: str, details: str) -> CatalogOption:
    return CatalogOption(id=id, name=name, summary=summary, details=details)


def category(id: str, name: str, blurb: str, limits: str, region_ids: list[str], *options: CatalogOption) -> CatalogCategory:
    return CatalogCategory(id=id, name=name, blurb=blurb, limits=limits, region_ids=region_ids, options=list(options))


def item(category_id: str, option_id: str, qty: int, rationale: str) -> UseCaseItem:
    return UseCaseItem(category_id=category_id, option_id=option_id, qty=qty, rationale=rationale)


def case(id: str, title: str, summary: str, narrative: list[str], config: list[UseCaseItem],
         outcomes: list[tuple[str, str]]) -> UseCase:
    return UseCase(id=id, title=title, summary=summary, narrative=narrative, config=config,
                   outcomes=[Stat(label=a, value=b) for a, b in outcomes])


# ---------------------------------------------------------------------------
# the tour
# ---------------------------------------------------------------------------

def step_at(trace: Iterable[IdeaState], label: str) -> int:
    """The trace step with this label: a beat pins a step by what it is, not by number."""
    return next(s.step for s in trace if s.label == label)


def question(L: Callable[..., str], prompt: dict[str, str], choices: list[tuple[dict[str, str], bool]],
             explanation: dict[str, str]) -> TourQuestion:
    return TourQuestion(prompt=L(**prompt), explanation=L(**explanation),
                        choices=[TourChoice(text=L(**text), correct=ok) for text, ok in choices])


def beat(id: str, title: str, at: str, regions: list[str], script: dict[str, str], *, ms: int = 22_000,
         question: TourQuestion | None = None, whole: bool = False) -> dict[str, Any]:
    """One beat. ``at`` is the label of the trace step it pins; ``whole`` keeps the
    whole map in view, which any beat about two far ends of it needs."""
    return dict(id=id, title=title, at=at, regions=regions, script=script, ms=ms, question=question, whole=whole)


def build_tour(L: Callable[..., str], anatomy: IdeaAnatomy, trace: list[IdeaState], *, intro: str,
               beats: list[dict[str, Any]]) -> TourResponse:
    """The narrated tour. The first and last beats show the whole map."""
    steps = []
    for i, b in enumerate(beats):
        whole = b["whole"] or not b["regions"] or i in (0, len(beats) - 1)
        steps.append(TourStep(
            id=b["id"], title=b["title"], script=L(**b["script"]),
            camera=whole_map(anatomy) if whole else camera_around(anatomy, b["regions"], pad=3.0),
            region_ids=b["regions"], layer_reveal=0, trace_cursor=step_at(trace, b["at"]), duration_ms=b["ms"],
            question=b["question"]))
    return TourResponse(
        tour=Tour(id=anatomy.id, title=f"{anatomy.name}, step by step", intro=intro, steps=steps,
                  sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources]),
        layers={r.id: 0 for r in anatomy.regions}, map_width=anatomy.width, map_height=anatomy.height)
