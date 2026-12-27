"""Check the numbers an "Ask the twin" answer quotes (DCI-060).

:mod:`twinkit.ask` checks that an answer's citations exist. This module
checks that the figures are right: it reads each quantity an answer quotes,
finds the steps or sources its sentence cites, converts units, and decides
whether the number is there, is a simple derivation of numbers that are
there, sits in a different step or source than the one cited, or appears
nowhere.

Everything here is deterministic and offline: no model, no network, no
clock. It imports nothing from the rest of twinkit, so :mod:`twinkit.ask`
can import it freely.

What the reader does not read, on purpose: numbers spelled as words ("two",
"ninety-one percent"), ratios written ``5:1`` or ``3/4``, and a number glued
to letters that are not a unit (``R760``, ``5200T``, ``2U``, ``DDR5``). A
quantity whose unit is not in the table (``40 Gbps``) is read as a bare
number and compared by value alone.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

__all__ = [
    "Figure",
    "Quantity",
    "STEP_CITE",
    "SOURCE_CITE",
    "FLAGGED",
    "unit_for_key",
    "read_quantities",
    "figures_from_value",
    "figures_from_text",
    "split_sentences",
    "matches",
    "ground_answer",
    "grounding_flags",
    "summarise",
]

STEP_CITE = re.compile(r"\[\s*steps?\s+([^\]]+)\]", re.IGNORECASE)
SOURCE_CITE = re.compile(r"\[\s*source\s*:\s*([^\]]+)\]", re.IGNORECASE)

#: The statuses that become flags in ``check_answer``. The rest are
#: ``grounded``, ``derived`` (information, never proof) and ``unchecked``.
FLAGGED = ("figure_in_other_step", "figure_in_other_source", "figure_not_in_cited_step")


@dataclass(frozen=True)
class Figure:
    """One number the twin content holds."""

    key: str  # "itLoadWatts", or "description" for prose numbers
    value: float  # in the base unit of `unit`
    unit: str | None  # "W", "s", "L/min", "%", "°C", "V", "A", "GB", ... or None


@dataclass(frozen=True)
class Quantity:
    """One number as an answer (or a description) wrote it."""

    text: str
    start: int
    end: int
    value: float  # as written, in the written unit
    decimals: int
    unit: str | None  # base unit of the written unit
    factor: float  # written unit -> base unit
    hedged: bool


# ---- units ----------------------------------------------------------------

#: Written unit -> (base unit, factor to the base). Symbols are matched in
#: the case given; the words further down are matched in any case. Data sizes
#: are decimal (1 TB = 1000 GB), which is how the twins' prose uses them.
_SYMBOLS: dict[str, tuple[str, float]] = {
    "mW": ("W", 1e-3), "W": ("W", 1.0), "kW": ("W", 1e3), "MW": ("W", 1e6),
    "kw": ("W", 1e3), "KW": ("W", 1e3), "Kw": ("W", 1e3),
    "%": ("%", 1.0),
    "ms": ("s", 1e-3), "s": ("s", 1.0), "sec": ("s", 1.0), "secs": ("s", 1.0),
    "min": ("s", 60.0), "mins": ("s", 60.0),
    "h": ("s", 3600.0), "hr": ("s", 3600.0), "hrs": ("s", 3600.0),
    "L/min": ("L/min", 1.0), "l/min": ("L/min", 1.0),
    "lpm": ("L/min", 1.0), "LPM": ("L/min", 1.0), "Lpm": ("L/min", 1.0),
    "°C": ("°C", 1.0), "℃": ("°C", 1.0), "°F": ("°F", 1.0),
    "mV": ("V", 1e-3), "V": ("V", 1.0), "kV": ("V", 1e3),
    "mA": ("A", 1e-3), "A": ("A", 1.0), "kA": ("A", 1e3),
    "MB": ("GB", 1e-3), "GB": ("GB", 1.0), "TB": ("GB", 1e3), "PB": ("GB", 1e6),
    "rpm": ("rpm", 1.0), "RPM": ("rpm", 1.0),
}
_WORDS: dict[str, tuple[str, float]] = {
    "milliwatt": ("W", 1e-3), "milliwatts": ("W", 1e-3),
    "watt": ("W", 1.0), "watts": ("W", 1.0),
    "kilowatt": ("W", 1e3), "kilowatts": ("W", 1e3),
    "megawatt": ("W", 1e6), "megawatts": ("W", 1e6),
    "percent": ("%", 1.0), "per cent": ("%", 1.0),
    "millisecond": ("s", 1e-3), "milliseconds": ("s", 1e-3),
    "second": ("s", 1.0), "seconds": ("s", 1.0),
    "minute": ("s", 60.0), "minutes": ("s", 60.0),
    "hour": ("s", 3600.0), "hours": ("s", 3600.0),
    "litres per minute": ("L/min", 1.0), "liters per minute": ("L/min", 1.0),
    "degrees celsius": ("°C", 1.0), "degrees c": ("°C", 1.0),
    "volt": ("V", 1.0), "volts": ("V", 1.0),
    "amp": ("A", 1.0), "amps": ("A", 1.0), "ampere": ("A", 1.0), "amperes": ("A", 1.0),
    "gigabyte": ("GB", 1.0), "gigabytes": ("GB", 1.0),
    "terabyte": ("GB", 1e3), "terabytes": ("GB", 1e3),
}

#: Every scaling of a base unit, for a bare number set against a figure that
#: has a unit ("264" against 264,000 W reads as 264 kW).
_FAMILY: dict[str, tuple[float, ...]] = {}
for _base, _factor in list(_SYMBOLS.values()) + list(_WORDS.values()):
    _FAMILY[_base] = tuple(sorted(set(_FAMILY.get(_base, ())) | {_factor}))

#: Last camelCase word of a trace key -> (base unit, factor).
_SUFFIXES: dict[str, tuple[str, float]] = {
    "watts": ("W", 1.0), "watt": ("W", 1.0), "w": ("W", 1.0),
    "kw": ("W", 1e3), "kilowatts": ("W", 1e3), "mw": ("W", 1e6),
    "seconds": ("s", 1.0), "second": ("s", 1.0), "secs": ("s", 1.0), "sec": ("s", 1.0), "s": ("s", 1.0),
    "ms": ("s", 1e-3), "millis": ("s", 1e-3), "milliseconds": ("s", 1e-3),
    "minutes": ("s", 60.0), "mins": ("s", 60.0),
    "hours": ("s", 3600.0), "hour": ("s", 3600.0), "hrs": ("s", 3600.0), "h": ("s", 3600.0),
    "lpm": ("L/min", 1.0),
    "pct": ("%", 1.0), "percent": ("%", 1.0), "percentage": ("%", 1.0),
    "c": ("°C", 1.0), "celsius": ("°C", 1.0),
    "mb": ("GB", 1e-3), "gb": ("GB", 1.0), "tb": ("GB", 1e3), "pb": ("GB", 1e6),
    "volts": ("V", 1.0), "v": ("V", 1.0),
    "amps": ("A", 1.0), "a": ("A", 1.0),
    "rpm": ("rpm", 1.0),
}
#: A one-letter suffix after one of these is a name, not a unit: ``phaseA``,
#: ``nodeB``, ``sideC``.
_LETTER_NAMES = {
    "phase", "node", "side", "psu", "feed", "path", "plan", "port", "rail", "zone", "loop",
    "pump", "bank", "group", "type", "class", "site", "fabric", "leaf", "spine", "sled",
}
_KEY_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def unit_for_key(key: str) -> tuple[str, float] | None:
    """The unit a trace key's suffix names, or ``None``. The suffix is a
    convention, not a contract: a key that breaks it is matched on value
    alone, which is looser but never compares across units."""
    words = _KEY_WORD.findall(key.rsplit(".", 1)[-1])
    if not words:
        return None
    last = words[-1].lower()
    if len(last) == 1 and (len(words) < 2 or words[-2].lower() in _LETTER_NAMES):
        return None
    return _SUFFIXES.get(last)


# ---- reading quantities out of prose --------------------------------------

_NUMBER = re.compile(r"(?<![\w.])(?:\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?:\.\d+)?")
_UNIT = re.compile(
    r"(?:[    ]|-)?("
    + "|".join(
        sorted((re.escape(s) for s in _SYMBOLS), key=len, reverse=True)
        + [r"°\s?[CF]"]
    )
    + r"|(?i:"
    + "|".join(sorted((re.escape(w).replace(r"\ ", r"\s+") for w in _WORDS), key=len, reverse=True))
    + r"))(?![A-Za-z0-9/])"
)
_HEDGE = re.compile(r"(?:\b(?:about|roughly|around|nearly|approximately|approx\.?|almost)\s+|[~≈]\s*)$", re.IGNORECASE)
_RANGE_JOIN = re.compile(r"\s*(?:to|and|or|through|[-–—])\s*", re.IGNORECASE)
_STEP_MENTION = re.compile(
    r"\bsteps?\s+\d+(?:\s*(?:,|and|to|through|or|[-–—])\s*\d+)*", re.IGNORECASE
)
_URL = re.compile(r"https?://\S+")


def _blank(text: str, spans: Iterable[tuple[int, int]]) -> str:
    chars = list(text)
    for start, end in spans:
        for i in range(start, min(end, len(chars))):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def _lookup_unit(raw: str) -> tuple[str, float]:
    raw = raw.strip()
    if raw in _SYMBOLS:
        return _SYMBOLS[raw]
    squeezed = re.sub(r"\s+", "", raw)
    if squeezed in _SYMBOLS:  # "° C"
        return _SYMBOLS[squeezed]
    return _WORDS[re.sub(r"\s+", " ", raw).lower()]


def read_quantities(text: str, *, skip_labels: Iterable[str] = ()) -> list[Quantity]:
    """Every quantity in ``text``: a number and, where one follows, a unit.

    Skipped: numbers inside citation brackets and URLs, a step label quoted
    verbatim (``skip_labels``), "step 7" written outside brackets, a year
    from 1900 to 2099 with no unit, a list marker at the start of a line,
    and a number that is part of a name, a ratio or a fraction.

    Both ends of a range are read, and the first takes the second's unit:
    "30 to 40 °C" is 30 °C and 40 °C.
    """
    spans = [m.span() for m in STEP_CITE.finditer(text)]
    spans += [m.span() for m in SOURCE_CITE.finditer(text)]
    spans += [m.span() for m in _URL.finditer(text)]
    spans += [m.span() for m in _STEP_MENTION.finditer(text)]
    for label in skip_labels:
        if label and any(ch.isdigit() for ch in label):
            spans += [m.span() for m in re.finditer(re.escape(label), text)]
    masked = _blank(text, spans)

    found: list[Quantity] = []
    for match in _NUMBER.finditer(masked):
        start, end = match.span()
        before = masked[start - 1] if start else ""
        before2 = masked[start - 2] if start > 1 else ""
        after = masked[end] if end < len(masked) else ""
        after2 = masked[end + 1] if end + 1 < len(masked) else ""

        negative = False
        if before in "-−" and before:
            if before2.isalpha():
                continue  # src-2, PG-25: part of a name
            if not before2 or before2.isspace() or before2 == "(":
                negative = True
        if before in ":/" and before and before2.isdigit():
            continue  # the tail of 5:1 or 3/4
        if after in ":/" and after and after2.isdigit():
            continue  # the head of 5:1 or 3/4
        if after == "." and after2.isdigit():
            continue  # 1.2.3

        raw = match.group(0)
        unit_match = _UNIT.match(masked, end)
        if unit_match is None and after.isalpha():
            continue  # 5200T, 2U, 1st: glued to letters that are not a unit

        unit: str | None = None
        factor = 1.0
        stop = end
        if unit_match is not None:
            unit, factor = _lookup_unit(unit_match.group(1))
            stop = unit_match.end()

        line_start = masked.rfind("\n", 0, start) + 1
        if unit is None and not masked[line_start:start].strip() and after in ".)" and after:
            if after2 == "" or after2.isspace():
                continue  # "1. " or "2) " opening a line: a list marker

        decimals = len(raw.split(".", 1)[1]) if "." in raw else 0
        value = float(raw.replace(",", ""))
        if unit is None and decimals == 0 and "," not in raw and 1900 <= value <= 2099:
            continue  # a year
        if negative:
            value = -value
            start -= 1

        found.append(
            Quantity(
                text=text[start:stop],
                start=start,
                end=stop,
                value=value,
                decimals=decimals,
                unit=unit,
                factor=factor,
                hedged=bool(_HEDGE.search(masked[max(0, start - 24):start])),
            )
        )

    # A range: the first end takes the unit (and the hedge reaches the second).
    for i in range(len(found) - 2, -1, -1):
        first, second = found[i], found[i + 1]
        if _RANGE_JOIN.fullmatch(masked[first.end:second.start]):
            if first.unit is None and second.unit is not None:
                found[i] = first = Quantity(
                    first.text, first.start, first.end, first.value, first.decimals,
                    second.unit, second.factor, first.hedged,
                )
            if first.hedged and not second.hedged:
                found[i + 1] = Quantity(
                    second.text, second.start, second.end, second.value, second.decimals,
                    second.unit, second.factor, True,
                )
    return found


# ---- figures the content holds --------------------------------------------

#: A bound on what one step or section contributes, so a pathological trace
#: cannot make the check slow.
MAX_FIGURES = 2000
_MAX_DEPTH = 5


def figures_from_text(key: str, text: Any) -> tuple[Figure, ...]:
    """The numbers in a piece of prose, as figures under ``key``."""
    if not isinstance(text, str) or not text:
        return ()
    return tuple(Figure(key, q.value * q.factor, q.unit) for q in read_quantities(text))


def figures_from_value(key: str, value: Any, _depth: int = 0) -> tuple[Figure, ...]:
    """Figures in one field of a step or a catalog entry. A number takes its
    unit from the key's suffix; a string is read as prose (and a bare number
    in it takes the key's unit); lists and objects are walked."""
    if value is None or isinstance(value, bool) or _depth > _MAX_DEPTH:
        return ()
    if isinstance(value, (int, float)):
        if value != value or value in (float("inf"), float("-inf")):
            return ()
        unit = unit_for_key(key)
        if unit is None:
            return (Figure(key, float(value), None),)
        return (Figure(key, float(value) * unit[1], unit[0]),)
    if isinstance(value, str):
        unit = unit_for_key(key)
        out = []
        for q in read_quantities(value):
            if q.unit is None and unit is not None:
                out.append(Figure(key, q.value * unit[1], unit[0]))
            else:
                out.append(Figure(key, q.value * q.factor, q.unit))
        return tuple(out)
    if isinstance(value, Mapping):
        out2: list[Figure] = []
        for child, inner in value.items():
            out2.extend(figures_from_value(str(child), inner, _depth + 1))
        return tuple(out2[:MAX_FIGURES])
    if isinstance(value, (list, tuple)):
        out3: list[Figure] = []
        for inner in value:
            out3.extend(figures_from_value(key, inner, _depth + 1))
        return tuple(out3[:MAX_FIGURES])
    return ()


# ---- sentences and their evidence -----------------------------------------

_ABBREVIATION = re.compile(r"(?:\b(?:e\.g|i\.e|vs|approx|etc|cf|fig|no)\.)$", re.IGNORECASE)
_SENTENCE_END = re.compile(r"[.!?][\"'”’)]*\s+(?!\[\s*(?:steps?\s|source\s*:))")
_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")


def split_sentences(text: str) -> list[list[tuple[int, int]]]:
    """Sentence spans, grouped by paragraph. A sentence ends at ``.``, ``!``
    or ``?`` followed by whitespace; "19.2" is not an end, nor is "e.g.". A
    citation written after the full stop stays with the sentence before it.
    """
    paragraphs: list[list[tuple[int, int]]] = []
    cursor = 0
    bounds: list[tuple[int, int]] = []
    for brk in _PARAGRAPH_BREAK.finditer(text):
        bounds.append((cursor, brk.start()))
        cursor = brk.end()
    bounds.append((cursor, len(text)))

    for p_start, p_end in bounds:
        sentences: list[tuple[int, int]] = []
        start = p_start
        for end in _SENTENCE_END.finditer(text, p_start, p_end):
            stop = end.start() + 1
            if _ABBREVIATION.search(text[start:stop]):
                continue
            if text[start:stop].strip():
                sentences.append((start, end.end() - (len(end.group(0)) - len(end.group(0).rstrip()))))
            start = end.end()
        if text[start:p_end].strip():
            sentences.append((start, p_end))
        if sentences:
            paragraphs.append(sentences)
    return paragraphs


def _citations(text: str, start: int, end: int, steps: Mapping[str, Any], sources: Mapping[str, str]):
    """Citation brackets in ``text[start:end]`` in order: a list of
    ``(position, [("step", id) | ("source", id), ...])`` holding only ids
    that exist. A bracket that names nothing real is kept with an empty list,
    so the sentence still counts as having cited something."""
    out: list[tuple[int, list[tuple[str, Any]]]] = []
    for match in STEP_CITE.finditer(text, start, end):
        ids = []
        for raw in re.split(r"[,;&]|\band\b", match.group(1)):
            token = raw.strip().strip("\"'")
            if token in steps:
                ids.append(("step", steps[token]))
        out.append((match.start(), ids))
    for match in SOURCE_CITE.finditer(text, start, end):
        ids = []
        for raw in re.split(r"[,;]", match.group(1)):
            token = raw.strip().strip("\"'").lower()
            if token in sources:
                ids.append(("source", sources[token]))
        out.append((match.start(), ids))
    return sorted(out, key=lambda item: item[0])


# ---- deciding -------------------------------------------------------------


def _tolerance(q: Quantity) -> float:
    """In the quote's own unit: half a unit in the last written place, and
    with a hedge word also 2 % of the value."""
    tol = 0.5 * 10.0 ** (-q.decimals)
    if q.hedged:
        tol = max(tol, 0.02 * abs(q.value))
    return tol


def _close(x: float, q: float, tol: float) -> bool:
    return abs(x - q) <= tol + 1e-9 * max(1.0, abs(q))


def matches(q: Quantity, figure: Figure) -> bool:
    """Whether a figure is the number a quote wrote, within rounding.

    A quote and a figure with units compare in the quote's unit, and never
    across kinds of unit. A figure with no unit is compared by value alone
    (and, for a percentage, a fraction between 0 and 1 is read as its
    hundredfold). A quote with no unit is compared with the figure in each
    scaling of the figure's unit.
    """
    tol = _tolerance(q)
    if q.unit is not None and figure.unit is not None:
        return q.unit == figure.unit and _close(figure.value / q.factor, q.value, tol)
    if q.unit is not None:
        if _close(figure.value, q.value, tol):
            return True
        return q.unit == "%" and 0.0 < figure.value < 1.0 and _close(100.0 * figure.value, q.value, tol)
    if figure.unit is not None:
        return any(_close(figure.value / f, q.value, tol) for f in _FAMILY.get(figure.unit, (1.0,)))
    return _close(figure.value, q.value, tol)


def _same_kind(q: Quantity, figure: Figure) -> bool:
    return q.unit == figure.unit


#: Past this many distinct figures in the cited evidence, pairs are not
#: tried: the chance of a coincidence grows with the square.
MAX_DERIVATION_POOL = 200


def _derived(q: Quantity, pool: list[tuple[Figure, str]]) -> str | None:
    """A difference, sum, ratio or percentage of two cited figures of the
    same kind that gives the quote. Returns a description, or ``None``."""
    distinct: dict[tuple[str | None, float], tuple[Figure, str]] = {}
    for figure, where in pool:
        distinct.setdefault((figure.unit, figure.value), (figure, where))
    if len(distinct) > MAX_DERIVATION_POOL:
        return None
    groups: dict[str | None, list[tuple[Figure, str]]] = {}
    for (unit, _), item in distinct.items():
        groups.setdefault(unit, []).append(item)
    tol = _tolerance(q)

    for unit, items in groups.items():
        # a - b and a + b, in the quote's unit.
        if unit == q.unit:
            scalings: tuple[float, ...] = (q.factor,)
        elif q.unit is None:
            scalings = _FAMILY.get(unit, (1.0,))
        else:
            scalings = ()
        for i, (a, a_where) in enumerate(items):
            for j, (b, b_where) in enumerate(items):
                if i == j or a.value == 0 or b.value == 0:
                    continue
                for f in scalings:
                    if _close((a.value - b.value) / f, q.value, tol):
                        return f"{a.key} ({a_where}) − {b.key} ({b_where})"
                    if i < j and _close((a.value + b.value) / f, q.value, tol):
                        return f"{a.key} ({a_where}) + {b.key} ({b_where})"
                ratio = a.value / b.value
                if q.unit is None and _close(ratio, q.value, tol):
                    return f"{a.key} ({a_where}) / {b.key} ({b_where})"
                if q.unit == "%" and _close(100.0 * ratio, q.value, tol):
                    return f"100 × {a.key} ({a_where}) / {b.key} ({b_where})"
    return None


def _step_delta(q: Quantity, cited_steps: list[Any], context: Any) -> str | None:
    """The change in one field across a cited step: its value there less its
    value in the step before. A trace's clock is cumulative, so "the leak
    check takes 25 minutes" is this difference and nothing else."""
    order = list(context.step_ids)
    tol = _tolerance(q)
    for sid in cited_steps:
        position = order.index(sid) if sid in order else 0
        if position == 0:
            continue
        previous = order[position - 1]
        earlier: dict[str, Figure] = {}
        for figure in context.step_figures.get(previous, ()):
            if figure.key not in ("description", "label"):
                earlier.setdefault(figure.key, figure)
        seen: set[str] = set()
        for figure in context.step_figures.get(sid, ()):
            if figure.key in ("description", "label") or figure.key in seen:
                continue
            seen.add(figure.key)
            before = earlier.get(figure.key)
            if before is None or before.unit != figure.unit or before.value == figure.value:
                continue
            change = Figure(figure.key, abs(figure.value - before.value), figure.unit)
            if (q.unit is None or figure.unit is None or q.unit == figure.unit) and matches(q, change):
                return f"{figure.key} (step {sid}) − {figure.key} (step {previous})"
    return None


def _where(kind: str, ident: Any) -> str:
    return f"step {ident}" if kind == "step" else f"source: {ident}"


def ground_answer(answer: str, context: Any) -> list[dict[str, Any]]:
    """Classify every quantity an answer quotes against the twin content.

    ``context`` is an :class:`twinkit.ask.AskContext` (anything with
    ``step_ids``, ``step_labels``, ``source_ids``, ``step_figures`` and
    ``source_figures``). Each quantity becomes
    ``{"text", "start", "end", "status", ...}`` with the first status that
    holds:

    * ``grounded`` — a figure of a cited step or source matches (``step`` or
      ``source``, and ``key``, say which);
    * ``derived`` — it is a difference, sum, ratio or percentage of two cited
      figures, or the change in one field across a cited step (``key``
      describes it). Information, not proof: a coincidence is possible;
    * ``unchecked`` — its sentence has no citation to check against, or
      cites a listed source whose text the twin does not hold;
    * ``figure_in_other_step`` — some other step has it (``step``, ``key``);
    * ``figure_in_other_source`` — no step has it, but a content section the
      sentence did not cite does, in the same kind of unit (``source``,
      ``key``);
    * ``figure_not_in_cited_step`` — nothing matches anywhere.
    """
    known_steps = {str(s): s for s in context.step_ids}
    known_sources = {s.lower(): s for s in context.source_ids}
    step_figures: Mapping[Any, tuple[Figure, ...]] = context.step_figures
    source_figures: Mapping[str, tuple[Figure, ...]] = context.source_figures

    quantities = read_quantities(answer, skip_labels=list(context.step_labels.values()))
    results: list[dict[str, Any]] = []

    for sentences in split_sentences(answer):
        cited = [_citations(answer, s, e, known_steps, known_sources) for s, e in sentences]
        for index, (s_start, s_end) in enumerate(sentences):
            mine = [q for q in quantities if s_start <= q.start < s_end]
            if not mine:
                continue
            brackets = cited[index]
            if brackets:
                evidence = [ident for _, ids in brackets for ident in ids]
            else:  # borrow the next citation in the paragraph
                evidence = next((ids for later in cited[index + 1:] for _, ids in later[:1]), [])
            evidence = list(dict.fromkeys(evidence))

            pool: list[tuple[Figure, str]] = []
            opaque = False
            for kind, ident in evidence:
                held = step_figures.get(ident, ()) if kind == "step" else source_figures.get(ident, ())
                if kind == "source" and not held:
                    opaque = True  # a listed source: a label and a URL, no text to check
                pool.extend((figure, _where(kind, ident)) for figure in held)
            cited_steps = [ident for kind, ident in evidence if kind == "step"]
            cited_sources = [ident for kind, ident in evidence if kind == "source"]

            for q in mine:
                row: dict[str, Any] = {"text": q.text, "start": q.start, "end": q.end}
                if not evidence:
                    row["status"] = "unchecked"
                    results.append(row)
                    continue

                hit = None
                for kind, ident in evidence:
                    held = step_figures.get(ident, ()) if kind == "step" else source_figures.get(ident, ())
                    hit = next((figure for figure in held if matches(q, figure)), None)
                    if hit is not None:
                        row.update(status="grounded", key=hit.key)
                        row[kind] = ident
                        break
                if hit is not None:
                    results.append(row)
                    continue

                how = _derived(q, pool) or _step_delta(q, cited_steps, context)
                if how is not None:
                    row.update(status="derived", key=how)
                    results.append(row)
                    continue

                if opaque:
                    row["status"] = "unchecked"
                    results.append(row)
                    continue

                for sid in context.step_ids:
                    if sid in cited_steps:
                        continue
                    hit = next((f for f in step_figures.get(sid, ()) if matches(q, f)), None)
                    if hit is not None:
                        row.update(status="figure_in_other_step", step=sid, key=hit.key)
                        break
                if hit is None:
                    for source in context.source_ids:
                        if source in cited_sources:
                            continue
                        hit = next(
                            (f for f in source_figures.get(source, ()) if _same_kind(q, f) and matches(q, f)),
                            None,
                        )
                        if hit is not None:
                            row.update(status="figure_in_other_source", source=source, key=hit.key)
                            break
                if hit is None:
                    row["status"] = "figure_not_in_cited_step"
                    row["cited"] = [_where(kind, ident) for kind, ident in evidence]
                else:
                    row["cited"] = [_where(kind, ident) for kind, ident in evidence]
                results.append(row)

    results.sort(key=lambda row: row["start"])
    return results


def grounding_flags(figures: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The cautions ``check_answer`` adds, one per flagged quantity."""
    flags: list[dict[str, str]] = []
    for row in figures:
        status = row["status"]
        if status not in FLAGGED:
            continue
        cited = " or ".join(row.get("cited") or []) or "what it cites"
        if status == "figure_in_other_step":
            detail = f'"{row["text"]}" is not in {cited}; step {row["step"]} has it ({row["key"]})'
        elif status == "figure_in_other_source":
            detail = (
                f'"{row["text"]}" is not in {cited}; the {row["source"]} section has it ({row["key"]})'
            )
        else:
            detail = f'"{row["text"]}" is not in {cited}, nor anywhere else in this twin\'s content'
        flag = {"code": status, "detail": detail}
        if flag not in flags:
            flags.append(flag)
    return flags


def summarise(figures: list[dict[str, Any]]) -> dict[str, int]:
    """Counts for a report: quantities read, and how each was classified."""
    count = lambda *statuses: sum(1 for row in figures if row["status"] in statuses)  # noqa: E731
    return {
        "quantities": len(figures),
        "grounded": count("grounded"),
        "derived": count("derived"),
        "unchecked": count("unchecked"),
        "flagged": count(*FLAGGED),
    }
