"""Units that check themselves: a small dimension algebra for the physics engines.

Every physics constant in the repo carries a ``unit`` string. This module
makes those strings do work, with no new dependency:

* ``Unit`` is an exponent vector over the seven SI base dimensions plus a few
  declared non-SI bases (``bit`` for information, ``USD`` for money and
  ``CO2e`` for carbon, so carbon can be multiplied by energy but never added
  to mass), and a scale to SI.
* ``Q`` is a number tagged with a ``Unit``. ``+``, ``-`` and comparisons
  between two quantities need equal dimensions *and* an equal scale, so an
  engine that adds watts to kilowatts, or divides by a heat capacity in the
  wrong prefix and then adds the result to a temperature, raises with the
  names of the constants that fed the expression.
* ``parse("kJ/(kg·K)")`` reads the repo's canonical unit syntax, and
  ``twinkit.unit_vocab`` maps every free-text unit string in the constants
  files to that syntax.
* ``quantity_mode(...)`` and ``check_engine(...)`` run a twin's engine with
  quantities in place of floats (constants, declared scenario fields and
  declared module globals) and check every output field against the unit its
  name promises. Nothing here is imported by an engine, so production runs
  pay nothing.

**The number is the engine's number.** A ``Q`` keeps exactly the float the
engine would have computed; it never converts to SI behind the engine's back.
Engines convert units with literal factors (``/ 60.0``, ``* 3600``,
``/ 1000``, ``100.0 * fraction``), and an algebra that converted on its own
would convert twice. Instead a ``Q`` tracks its *effective scale*: the SI
value is ``number × scale``. Multiplying or dividing by a standard
conversion factor (``CONVERSION_FACTORS``) *written as a literal in the
expression being executed* changes the scale and keeps the SI value, so
``wh / w * 60.0`` comes out in minutes and ``100.0 * fraction`` in percent.
The literal is found by source position (the AST of each patched module
against the frame's current instruction), so a loop counter that happens to
equal 8, or a module-level ``WINDOW_SIGMAS = 8.0``, stays an ordinary
number. Because the arithmetic on the numbers is untouched, a quantity run
reproduces the float run bit for bit (``sum`` is shimmed to keep CPython's
compensated float summation), and the dual-run check is that equality plus
the per-field unit check.

**Plain numbers.** Scenario fields without a recognised unit, the loop
clock and literals stay plain. A plain number may multiply anything, may be
compared with anything (a literal threshold is untyped, not wrong), and may
be added only to a pure number, as an exact zero, or as a rounding guard of
at most ``EPSILON``. Anything else raises ``PlainNumberError`` until the twin
declares the literal's unit (``TwinUnits.literal_units``), which documents it
at the point of use without touching the engine. ``min``/``max`` with a
literal give the literal the unit of the quantity it competes with.

**Temperature is affine.** An absolute temperature has weight 1 and an
origin (``C`` or ``K``); a difference has weight 0. Sums keep track of the
weights, so ``a - b`` of two absolutes is a difference, ``(a + b) / 2`` is an
absolute again, and ``a + b`` left as is (weight 2) fails as soon as it is
compared, stored or multiplied. Absolute Celsius cannot enter a product (an
Arrhenius ``1/T`` needs kelvin); ``t_c + 273.15`` makes it kelvin.
"""

from __future__ import annotations

import math as _math
import re
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Iterator, Mapping

__all__ = [
    "BASES",
    "CONVERSION_FACTORS",
    "Q",
    "Unit",
    "UnitError",
    "DimensionError",
    "ScaleError",
    "PlainNumberError",
    "TemperatureError",
    "UnknownUnitError",
    "parse",
    "q",
    "quantity_mode",
    "check_engine",
    "TwinUnits",
    "OUTPUT_SUFFIXES",
    "unit_for_name",
]

# --- Dimensions ---------------------------------------------------------------

#: Base dimensions: the seven SI bases plus declared non-SI bases.
BASES = ("m", "kg", "s", "A", "K", "mol", "cd", "bit", "USD", "CO2e")
_N = len(BASES)
_ZERO = (0,) * _N
_TEMP = tuple(1 if b == "K" else 0 for b in BASES)

#: Two scales closer than this (relative) are the same scale. Loose enough
#: that a 365-day year meets a 365.25-day year; tight enough that 1000 vs
#: 1024 (2.4%) and every real prefix slip are caught.
SCALE_TOLERANCE = 5e-3

#: A plain number this small added to a quantity is a rounding guard and
#: takes the quantity's unit; anything larger must carry a unit.
EPSILON = 1e-6

_SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
_TO_SUPER = str.maketrans("0123456789-/", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻ᐟ")


class UnitError(Exception):
    """A dimensional or scale error found in quantity mode."""


class DimensionError(UnitError):
    pass


class ScaleError(UnitError):
    pass


class PlainNumberError(UnitError):
    pass


class TemperatureError(UnitError):
    pass


class UnknownUnitError(UnitError):
    pass


@dataclass(frozen=True)
class Unit:
    """Exponents over ``BASES`` and a scale to SI."""

    dims: tuple[int, ...] = _ZERO
    scale: float = 1.0

    @property
    def dimensionless(self) -> bool:
        return self.dims == _ZERO

    @property
    def is_temperature(self) -> bool:
        return self.dims == _TEMP

    def __mul__(self, other: "Unit") -> "Unit":
        return Unit(tuple(a + b for a, b in zip(self.dims, other.dims)),
                    self.scale * other.scale)

    def __truediv__(self, other: "Unit") -> "Unit":
        return Unit(tuple(a - b for a, b in zip(self.dims, other.dims)),
                    self.scale / other.scale)

    def __pow__(self, p: int) -> "Unit":
        return Unit(tuple(a * p for a in self.dims), self.scale ** p)

    def same_dims(self, other: "Unit") -> bool:
        return self.dims == other.dims

    def __str__(self) -> str:
        return render(self.dims, self.scale)


def render(dims: tuple[int, ...], scale: float = 1.0) -> str:
    parts = []
    for name, e in zip(BASES, dims):
        if e == 0:
            continue
        if e == 1:
            parts.append(name)
        else:
            parts.append(name + str(e).translate(_TO_SUPER))
    body = "·".join(parts) or "1"
    if abs(scale - 1.0) > 1e-12:
        return f"{body} ×{scale:.6g}"
    return body


def _base(name: str, scale: float = 1.0, power: int = 1) -> Unit:
    return Unit(tuple(power if b == name else 0
                      for b in BASES), scale)


_DIMLESS = Unit()

# --- Named units and the parser ----------------------------------------------

_m, _kg, _s, _A, _K = (_base(b) for b in ("m", "kg", "s", "A", "K"))
_bit, _usd, _co2 = _base("bit"), _base("USD"), _base("CO2e")
_W = _kg * _m ** 2 / _s ** 3
_J = _W * _s
_V = _W / _A

#: Units that take an SI prefix. ``g`` is here so ``kg`` parses as kilo-gram.
_PREFIXABLE: dict[str, Unit] = {
    "m": _m,
    "g": Unit(_kg.dims, 1e-3),
    "s": _s,
    "A": _A,
    "K": _K,
    "mol": _base("mol"),
    "cd": _base("cd"),
    "W": _W,
    "J": _J,
    "V": _V,
    "Wh": Unit(_J.dims, 3600.0),
    "Hz": Unit(((_s ** -1).dims), 1.0),
    "N": _kg * _m / _s ** 2,
    "Pa": _kg / _m / _s ** 2,
    "Ω": _V / _A,
    "L": Unit((_m ** 3).dims, 1e-3),
    "b": _bit,
    "bit": _bit,
    "B": Unit(_bit.dims, 8.0),
    "gCO2e": Unit(_co2.dims, 1e-3),
    "IOPS": Unit((_s ** -1).dims, 1.0),
    "FLOPS": Unit((_s ** -1).dims, 1.0),
}

#: Units that take no prefix.
_NAMED: dict[str, Unit] = {
    "1": _DIMLESS,
    "%": Unit(_ZERO, 0.01),
    "dB": _DIMLESS,
    "min": Unit(_s.dims, 60.0),
    "h": Unit(_s.dims, 3600.0),
    "day": Unit(_s.dims, 86400.0),
    "week": Unit(_s.dims, 7 * 86400.0),
    "month": Unit(_s.dims, 365.25 / 12 * 86400.0),
    "year": Unit(_s.dims, 365.25 * 86400.0),
    "CFM": Unit((_m ** 3 / _s).dims, 0.000471947443),
    "USD": _usd,
    "°C": _K,          # absolute Celsius: same dimension, origin carried by Q
    "degC": _K,
}

_PREFIXES = {
    "P": 1e15, "T": 1e12, "G": 1e9, "M": 1e6, "k": 1e3,
    "c": 1e-2, "m": 1e-3, "µ": 1e-6, "u": 1e-6, "n": 1e-9, "p": 1e-12,
    "Ki": 1024.0, "Mi": 1024.0 ** 2, "Gi": 1024.0 ** 3, "Ti": 1024.0 ** 4,
}


def _lookup(name: str) -> Unit:
    if name in _NAMED:
        return _NAMED[name]
    if name in _PREFIXABLE:
        return _PREFIXABLE[name]
    for plen in (2, 1):
        pre, rest = name[:plen], name[plen:]
        if pre in _PREFIXES and rest in _PREFIXABLE:
            if pre.endswith("i") and rest not in ("B", "b", "bit"):
                break
            base = _PREFIXABLE[rest]
            return Unit(base.dims, base.scale * _PREFIXES[pre])
    raise UnknownUnitError(f"unknown unit symbol {name!r}")


_TOKEN = re.compile(
    r"\s*(?:(?P<num>\d+(?:\.\d+)?(?:e-?\d+)?)|(?P<name>°C|[A-Za-zµΩ%$][A-Za-z0-9µΩ$]*|%)"
    r"|(?P<op>[*·/()^])|(?P<pow>[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+))"
)


def _tokens(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise UnknownUnitError(f"cannot parse unit {text!r} at {text[pos:]!r}")
        kind = m.lastgroup
        assert kind is not None
        out.append((kind, m.group(kind)))
        pos = m.end()
    return out


_PARSE_CACHE: dict[str, Unit] = {}


def parse(text: str) -> Unit:
    """Parse canonical unit syntax: names with SI prefixes, ``*`` or ``·``,
    ``/``, parentheses, ``^n`` or superscripts, and plain numbers as scale
    factors (``1000/s``). Division binds left to right, like Python."""
    if text in _PARSE_CACHE:
        return _PARSE_CACHE[text]
    toks = _tokens(text)
    pos = 0

    def peek() -> tuple[str, str] | None:
        return toks[pos] if pos < len(toks) else None

    def atom() -> Unit:
        nonlocal pos
        tok = peek()
        if tok is None:
            raise UnknownUnitError(f"unit {text!r} ends early")
        pos += 1
        kind, val = tok
        if kind == "num":
            u = Unit(_ZERO, float(val))
        elif kind == "name":
            u = _lookup(val)
        elif val == "(":
            u = expr()
            if peek() != ("op", ")"):
                raise UnknownUnitError(f"unbalanced parentheses in {text!r}")
            pos += 1
        else:
            raise UnknownUnitError(f"unexpected {val!r} in {text!r}")
        nxt = peek()
        if nxt and nxt[0] == "pow":
            pos += 1
            u = u ** int(nxt[1].translate(_SUPERSCRIPT))
        elif nxt == ("op", "^"):
            pos += 1
            sign = 1
            tok2 = peek()
            if tok2 is None:
                raise UnknownUnitError(f"dangling ^ in {text!r}")
            pos += 1
            val2 = tok2[1]
            if val2.startswith("-"):
                sign, val2 = -1, val2[1:]
            u = u ** (sign * int(val2))
        return u

    def expr() -> Unit:
        nonlocal pos
        u = atom()
        while True:
            tok = peek()
            if tok in (("op", "*"), ("op", "·")):
                pos += 1
                u = u * atom()
            elif tok == ("op", "/"):
                pos += 1
                u = u / atom()
            elif tok is not None and tok[0] in ("name", "num") or tok == ("op", "("):
                u = u * atom()      # juxtaposition: "kW h"
            else:
                return u

    result = expr()
    if pos != len(toks):
        raise UnknownUnitError(f"trailing tokens in unit {text!r}")
    _PARSE_CACHE[text] = result
    return result


def is_absolute_celsius(text: str) -> bool:
    """Canonical ``°C`` alone is an absolute temperature; ``K`` is a
    difference. A temperature *difference* written ``°C`` in a constants
    file is declared per twin (``TwinUnits.delta_constants``)."""
    return text.strip() in ("°C", "degC")


# --- Conversion factors ------------------------------------------------------

#: Plain floats an engine multiplies or divides by to change unit. Times,
#: SI and binary prefixes, percent, bits per byte, days per year.
CONVERSION_FACTORS = (
    60.0, 3600.0, 86400.0, 24.0, 1440.0, 7.0 * 86400.0,
    365.0, 365.25, 8760.0, 8766.0, 365.0 * 86400.0, 365.25 * 86400.0,
    100.0, 1e3, 1e6, 1e9, 1e12, 1e15, 1e18,
    1024.0, 1024.0 ** 2, 1024.0 ** 3, 1024.0 ** 4, 8.0,
    8e3, 8e6, 8e9, 3.6e6, 3.6e9,
)


def _is_factor(f: Any) -> bool:
    if not _is_plain(f) or f == 0 or f == 1 or not _math.isfinite(f):
        return False
    a = abs(f)
    for c in CONVERSION_FACTORS:
        if _close(a, c, 1e-12) or _close(a, 1.0 / c, 1e-12):
            return True
    return False


#: filename -> (line, end line, column, end column) of a ``*``, ``/`` or
#: ``//`` expression -> (factor in its left operand, factor in its right).
#: A factor is the product of the conversion literals written directly in
#: that operand's own chain of ``*`` and ``/`` (``x * 86400.0`` has 86400,
#: ``x / 60.0`` has 1/60, a bare name has 1). Only literals count: a loop
#: counter that happens to equal 8 or 60 is a number, and a module-level
#: name bound to a number (``WINDOW_SIGMAS = 8.0``) is a model number; a twin
#: that names a conversion declares it in ``module_units``.
_SITES: dict[str, dict[tuple[int, int, int, int], tuple[float, float]]] = {}


def _chain_factor(node: Any) -> float:
    import ast

    if isinstance(node, ast.Constant) and _is_plain(node.value):
        return float(node.value) if _is_factor(node.value) else 1.0
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return _chain_factor(node.operand)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        return _chain_factor(node.left) * _chain_factor(node.right)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _chain_factor(node.left) / _chain_factor(node.right)
    return 1.0


def register_literals(module: Any) -> None:
    """Record every ``*``, ``/`` and ``//`` in ``module`` whose operands carry
    a conversion literal, keyed by source position."""
    import ast
    import inspect

    try:
        filename = inspect.getsourcefile(module) or module.__file__
        tree = ast.parse(open(filename, encoding="utf-8").read())
    except (OSError, TypeError):  # pragma: no cover
        return
    sites: dict[tuple[int, int, int, int], tuple[float, float]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Div, ast.FloorDiv)):
            left, right = _chain_factor(node.left), _chain_factor(node.right)
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, (ast.Mult, ast.Div, ast.FloorDiv)):
            left, right = 1.0, _chain_factor(node.value)
        else:
            continue
        if left != 1.0 or right != 1.0:
            key = (node.lineno, node.end_lineno or node.lineno,
                   node.col_offset, node.end_col_offset or 0)
            sites[key] = (left, right)
    _SITES[filename] = sites


_POSITIONS: dict[int, list[Any]] = {}
_KEEP: list[Any] = []   # keeps the code objects whose ids key _POSITIONS


def _factor(plain_on_right: bool) -> float:
    """The conversion factor carried by the plain operand of the ``*`` or
    ``/`` the calling engine line is executing (1 when it carries none)."""
    import sys

    if not _SITES:
        return 1.0
    frame = sys._getframe(2)
    while frame is not None and frame.f_code.co_filename == __file__:
        frame = frame.f_back
    if frame is None:
        return 1.0
    sites = _SITES.get(frame.f_code.co_filename)
    if not sites:
        return 1.0
    code = frame.f_code
    positions = _POSITIONS.get(id(code))
    if positions is None:
        positions = _POSITIONS[id(code)] = list(code.co_positions())
        _KEEP.append(code)
    idx = frame.f_lasti // 2
    if idx >= len(positions):
        return 1.0
    pos = positions[idx]
    hit = sites.get((pos[0], pos[1], pos[2], pos[3])) if None not in pos else None
    if hit is None:
        return 1.0
    return hit[1] if plain_on_right else hit[0]


#: filename -> line -> {literal value: Q template}: plain literals a twin
#: declared a unit for (``TwinUnits.literal_units``).
_TYPED_LITERALS: dict[str, dict[tuple[int, int, int, int], dict[float, "Q"]]] = {}


def _caller_line() -> tuple[str, int] | None:
    import sys

    frame = sys._getframe(2)
    while frame is not None and frame.f_code.co_filename == __file__:
        frame = frame.f_back
    if frame is None:
        return None
    return frame.f_code.co_filename, frame.f_lineno


def _typed(other: Any, right: bool = True) -> Any:
    """The declared quantity when ``other`` is a literal the twin typed,
    written as a direct operand of the expression the engine is executing;
    otherwise ``other`` unchanged. Matching is by source position, so a
    computed value that happens to equal the literal stays plain."""
    if not (_TYPED_LITERALS or _TYPED_LINES) or not _is_plain(other):
        return other
    import sys

    frame = sys._getframe(2)
    while frame is not None and frame.f_code.co_filename == __file__:
        frame = frame.f_back
    if frame is None:
        return other
    table = _TYPED_LITERALS.get(frame.f_code.co_filename, {})
    code = frame.f_code
    positions = _POSITIONS.get(id(code))
    if positions is None:
        positions = _POSITIONS[id(code)] = list(code.co_positions())
        _KEEP.append(code)
    idx = frame.f_lasti // 2
    if idx >= len(positions) or None in positions[idx]:
        return other
    pos = positions[idx]
    key = (pos[0], pos[1], pos[2], pos[3])
    sides = _LIT_SIDES.get(code.co_filename, {}).get(key)
    if sides is not None and sides[1 if right else 0]:
        hit = table.get(key)          # the plain operand is a literal here
    else:
        hit = _TYPED_LINES.get(code.co_filename, {}).get(frame.f_lineno)
    if not hit:
        return other
    for val, tmpl in hit.items():
        if _close(float(other), val, 1e-12):
            return Q(other, tmpl.u, tmpl.w, tmpl.o, tmpl.src)
    return other


#: filename -> line -> {value: Q}: typed literals that are not a direct
#: operand, matched by line and value (the coarser fallback).
_TYPED_LINES: dict[str, dict[int, dict[float, "Q"]]] = {}

#: filename -> position -> (left operand is a literal, right operand is).
_LIT_SIDES: dict[str, dict[tuple[int, int, int, int], tuple[bool, bool]]] = {}


def _direct_literals(node: Any) -> list[float]:
    import ast

    if isinstance(node, ast.BinOp):
        operands = [node.left, node.right]
    elif isinstance(node, ast.AugAssign):
        operands = [node.value]
    elif isinstance(node, ast.Compare):
        operands = [node.left, *node.comparators]
    else:
        return []
    out = []
    for op in operands:
        sign = 1.0
        while isinstance(op, ast.UnaryOp) and isinstance(op.op, (ast.USub, ast.UAdd)):
            sign = -sign if isinstance(op.op, ast.USub) else sign
            op = op.operand
        if isinstance(op, ast.Constant) and _is_plain(op.value):
            out.append(sign * float(op.value))
    return out


def _is_lit(node: Any) -> bool:
    import ast

    while isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        node = node.operand
    return isinstance(node, ast.Constant) and _is_plain(node.value)


def register_typed_literals(module: Any, entries: Iterable[tuple[Any, ...]]) -> None:
    """Give plain numbers in ``module`` a unit. Each entry is ``(line snippet
    or None for every line, value, canonical unit)`` with an optional fourth
    element ``"value"``.

    By default the entry types the literal written as a direct operand of a
    ``+ - * /`` or comparison on the matching lines, matched by source
    position, so a computed value that happens to be equal stays plain. When
    the value never appears as such an operand (``err = -100.0`` assigned on
    the line, ``(2 if a else 7)``), or the entry says ``"value"``, it types a
    non-literal plain operand equal to the value on those lines instead:
    ``"value"`` is for a variable that holds an untyped default (``v_pct``
    is ``100.0`` when no sag is scripted)."""
    import ast
    import inspect

    filename = inspect.getsourcefile(module) or module.__file__
    source = open(filename, encoding="utf-8").read()
    lines = source.splitlines()
    nodes = [n for n in ast.walk(ast.parse(source))
             if isinstance(n, (ast.BinOp, ast.AugAssign, ast.Compare))]
    table = _TYPED_LITERALS.setdefault(filename, {})
    sides = _LIT_SIDES.setdefault(filename, {})
    for n in nodes:
        key = (n.lineno, n.end_lineno or n.lineno, n.col_offset, n.end_col_offset or 0)
        if isinstance(n, ast.BinOp):
            sides[key] = (_is_lit(n.left), _is_lit(n.right))
        elif isinstance(n, ast.AugAssign):
            sides[key] = (False, _is_lit(n.value))
        else:
            sides[key] = (_is_lit(n.left), any(_is_lit(c) for c in n.comparators))
    mod_name = module.__name__.rsplit(".", 1)[-1]
    for entry in entries:
        snippet, val, unit = entry[:3]
        value_mode = len(entry) > 3 and entry[3] == "value"
        hits = {i + 1 for i, text in enumerate(lines)
                if snippet is None or snippet in text}
        tmpl = q(val, unit, f"{mod_name} literal {val:g} {unit}")
        found = False
        for n in ([] if value_mode else nodes):
            if n.lineno in hits and any(_close(v, float(val), 1e-12)
                                        for v in _direct_literals(n)):
                key = (n.lineno, n.end_lineno or n.lineno, n.col_offset,
                       n.end_col_offset or 0)
                table.setdefault(key, {})[float(val)] = tmpl
                found = True
        if not found:
            # The literal is not a direct operand (``err = -100.0``, ``(2 if
            # a else 7)``): fall back to typing that value wherever it meets
            # a quantity on those lines.
            if not hits:
                raise LookupError(f"{mod_name}: no line contains {snippet!r}")
            lt = _TYPED_LINES.setdefault(filename, {})
            for line in hits:
                lt.setdefault(line, {})[float(val)] = tmpl


def _close(a: float, b: float, rel: float = SCALE_TOLERANCE) -> bool:
    return abs(a - b) <= rel * max(abs(a), abs(b))


# --- The quantity -------------------------------------------------------------

_SRC_CAP = 24


def _union(a: frozenset[str], b: frozenset[str]) -> frozenset[str]:
    if not b or a is b:
        return a
    if not a:
        return b
    u = a | b
    if len(u) > _SRC_CAP:
        u = frozenset(sorted(u)[:_SRC_CAP])
    return u


def _is_plain(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


class Q:
    """A number with a unit. ``v`` is the engine's own number; ``u`` its
    unit with the *effective* scale (SI value = ``v × u.scale``); ``w`` the
    temperature weight (1 absolute, 0 difference); ``o`` the origin of an
    absolute temperature (``"C"`` or ``"K"``); ``src`` the constants and
    inputs that fed it."""

    __slots__ = ("v", "u", "w", "o", "src")

    def __init__(self, v: float, u: Unit = _DIMLESS, w: float = 0.0,
                 o: str = "", src: frozenset[str] = frozenset()) -> None:
        self.v = v
        self.u = u
        self.w = w
        self.o = o if w != 0 else ""
        self.src = src

    # -- helpers --------------------------------------------------------
    def _why(self, other: Any = None) -> str:
        names = set(self.src)
        if isinstance(other, Q):
            names |= other.src
        return ("; from " + ", ".join(sorted(names))) if names else ""

    def describe(self) -> str:
        if self.w == 1:
            kind = "absolute °C" if self.o == "C" else "absolute K"
            return f"{kind} ×{self.u.scale:.6g}" if not _close(self.u.scale, 1) else kind
        if self.w != 0:
            return f"a sum of temperatures with weight {self.w:g}"
        return str(self.u)

    def _check_same(self, other: "Q", op: str) -> None:
        if not self.u.same_dims(other.u):
            raise DimensionError(
                f"{op}: {self.describe()} with {other.describe()}{self._why(other)}")
        if not _close(self.u.scale, other.u.scale):
            raise ScaleError(
                f"{op}: same dimension but scales differ by "
                f"{self.u.scale / other.u.scale:.6g} ({self.describe()} with "
                f"{other.describe()}){self._why(other)}")

    def _settled(self, op: str) -> None:
        if self.w not in (0, 1):
            raise TemperatureError(
                f"{op}: {self.describe()} is not a temperature (two absolute "
                f"temperatures were added){self._why()}")

    # -- addition ---------------------------------------------------------
    def _add(self, other: Any, sign: float, op: str, right: bool = True) -> "Q":
        other = _typed(other, right)
        if isinstance(other, Q):
            self._check_same(other, op)
            w = self.w + sign * other.w
            o = self.o or other.o
            if self.w and other.w and self.o != other.o:
                raise TemperatureError(
                    f"{op}: absolute °C with absolute K{self._why(other)}")
            v = self.v + other.v if sign > 0 else self.v - other.v
            return Q(v, self.u, w, o, _union(self.src, other.src))
        if _is_plain(other):
            if other == 0:
                return self
            if abs(other) <= EPSILON and self.w in (0, 1):
                # A rounding guard (``x - 1e-9``) is a tolerance in the unit
                # of the quantity it guards, not a number with a unit of its
                # own.
                return Q(self.v + other if sign > 0 else self.v - other, self.u, self.w, self.o, self.src)
            if self.u.dimensionless:
                return Q(self.v + other if sign > 0 else self.v - other, self.u, 0.0, "", self.src)
            if self.w == 1 and _close(sign * other, 273.15, 1e-9) and self.o == "C":
                return Q(self.v + other if sign > 0 else self.v - other, self.u, 1.0, "K", self.src)
            if self.w == 1 and _close(sign * other, -273.15, 1e-9) and self.o == "K":
                return Q(self.v + other if sign > 0 else self.v - other, self.u, 1.0, "C", self.src)
            raise PlainNumberError(
                f"{op}: {self.describe()} with the plain number {other!r} "
                f"(declare the unit of whatever produced it){self._why()}")
        return NotImplemented

    def __add__(self, other: Any) -> "Q":
        return self._add(other, 1.0, "+")

    def __radd__(self, other: Any) -> "Q":
        return self._add(other, 1.0, "+", False)

    def __sub__(self, other: Any) -> "Q":
        return self._add(other, -1.0, "-")

    def __rsub__(self, other: Any) -> "Q":
        other = _typed(other, False)
        if isinstance(other, Q):
            return other._add(self, -1.0, "-")
        if _is_plain(other) and (other == 0 or self.u.dimensionless):
            return Q(other - self.v, self.u, -self.w, self.o, self.src)
        return (-self)._add(other, 1.0, "-", False)

    def __neg__(self) -> "Q":
        return Q(-self.v, self.u, -self.w, self.o, self.src)

    def __pos__(self) -> "Q":
        return self

    def __abs__(self) -> "Q":
        self._settled("abs")
        if self.w == 1:
            raise TemperatureError(f"abs of an absolute temperature{self._why()}")
        return Q(abs(self.v), self.u, 0.0, "", self.src)

    # -- multiplication ---------------------------------------------------
    def _product_ready(self, op: str) -> None:
        if self.w == 0:
            return
        if self.w == 1 and self.o == "K":
            return
        if self.w == 1:
            raise TemperatureError(
                f"{op}: absolute °C in a product (use kelvin: + 273.15){self._why()}")
        self._settled(op)

    def __mul__(self, other: Any) -> "Q":
        other = _typed(other)
        if isinstance(other, Q):
            self._product_ready("*")
            other._product_ready("*")
            return Q(self.v * other.v, self.u * other.u, 0.0, "",
                     _union(self.src, other.src))
        if _is_plain(other):
            return self._scaled(other, _factor(True))
        return NotImplemented

    def __rmul__(self, other: Any) -> "Q":
        other = _typed(other, False)
        if isinstance(other, Q):
            return other.__mul__(self)
        if _is_plain(other):
            return self._scaled(other, _factor(False))
        return NotImplemented

    def _scaled(self, other: float, factor: float) -> Any:
        # A float 0.0 is usually an untyped placeholder (``barrier_w = 0.0``
        # meaning zero watts): its product stays untyped. An int is a count
        # (``step * DT`` at step 0 is still a time), so it keeps the unit.
        if other == 0 and isinstance(other, float):
            return self.v * other
        return Q(self.v * other, Unit(self.u.dims, self.u.scale / factor),
                 self.w * other, self.o, self.src)

    def __truediv__(self, other: Any) -> "Q":
        other = _typed(other)
        if isinstance(other, Q):
            self._product_ready("/")
            other._product_ready("/")
            return Q(self.v / other.v, self.u / other.u, 0.0, "",
                     _union(self.src, other.src))
        if _is_plain(other):
            scale = self.u.scale * _factor(True)
            return Q(self.v / other, Unit(self.u.dims, scale), self.w / other,
                     self.o, self.src)
        return NotImplemented

    def __rtruediv__(self, other: Any) -> "Q":
        other = _typed(other, False)
        if isinstance(other, Q):
            return other.__truediv__(self)
        if _is_plain(other):
            if other == 0:
                return other / self.v     # an untyped zero stays untyped
            self._product_ready("/")
            inv = Unit(tuple(-d for d in self.u.dims),
                       1.0 / self.u.scale / _factor(False))
            return Q(other / self.v, inv, 0.0, "", self.src)
        return NotImplemented

    def _divlike(self, other: Any, fn: Callable[[float, float], float], op: str) -> "Q":
        other = _typed(other)
        if isinstance(other, Q):
            self._check_same(other, op)
            r = fn(self.v, other.v)
            if op == "//":
                return Q(r, _DIMLESS, 0.0, "", _union(self.src, other.src))
            return Q(r, self.u, 0.0, "", _union(self.src, other.src))
        if _is_plain(other):
            r = fn(self.v, other)
            if op == "//":
                return Q(r, Unit(self.u.dims, self.u.scale * _factor(True)),
                         0.0, "", self.src)
            return Q(r, self.u, self.w, self.o, self.src)
        return NotImplemented

    def __floordiv__(self, other: Any) -> "Q":
        return self._divlike(other, lambda a, b: a // b, "//")

    def __mod__(self, other: Any) -> "Q":
        return self._divlike(other, lambda a, b: a % b, "%")

    def __rfloordiv__(self, other: Any) -> Any:
        if _is_plain(other):
            return Q(other, _DIMLESS).__floordiv__(self) if self.u.dimensionless \
                else _raise(PlainNumberError(f"//: plain {other!r} by {self.describe()}{self._why()}"))
        return NotImplemented

    def __pow__(self, p: Any) -> "Q":
        if isinstance(p, Q):
            p._require_pure("** exponent")
            p = p.v
        if not _is_plain(p):
            return NotImplemented
        self._product_ready("**")
        if self.u.dimensionless:
            return Q(self.v ** p, Unit(_ZERO, self.u.scale ** p), 0.0, "", self.src)
        raw = [d * p for d in self.u.dims]
        dims = tuple(round(r) for r in raw)
        if any(abs(r - d) > 1e-9 for r, d in zip(raw, dims)):
            raise DimensionError(
                f"**{p!r}: {self.describe()} has no such power{self._why()}")
        return Q(self.v ** p, Unit(dims, self.u.scale ** p), 0.0, "", self.src)

    def __rpow__(self, base: Any) -> Any:
        if _is_plain(base):
            self._require_pure("exponent")
            return base ** self.v
        return NotImplemented

    def _require_pure(self, what: str) -> None:
        if not self.u.dimensionless or self.w != 0:
            raise DimensionError(f"{what} must be dimensionless, got "
                                 f"{self.describe()}{self._why()}")
        if not _close(self.u.scale, 1.0):
            raise ScaleError(f"{what} must be a pure number, got a dimensionless "
                             f"value with scale {self.u.scale:g}{self._why()}")

    # -- comparison -------------------------------------------------------
    def _cmp(self, other: Any, op: str) -> float:
        """Return the other side's number after checking the pair."""
        other = _typed(other)
        if isinstance(other, Q):
            self._check_same(other, op)
            self._settled(op)
            other._settled(op)
            if self.w != other.w:
                raise TemperatureError(
                    f"{op}: absolute temperature with a difference{self._why(other)}")
            return other.v
        if _is_plain(other):
            # A plain literal in a comparison is untyped, not wrong: it takes
            # the unit of the quantity it is compared with.
            self._settled(op)
            return other
        raise TypeError(f"cannot compare Q with {type(other).__name__}")

    def __lt__(self, other: Any) -> bool:
        return self.v < self._cmp(other, "<")

    def __le__(self, other: Any) -> bool:
        return self.v <= self._cmp(other, "<=")

    def __gt__(self, other: Any) -> bool:
        return self.v > self._cmp(other, ">")

    def __ge__(self, other: Any) -> bool:
        return self.v >= self._cmp(other, ">=")

    def __eq__(self, other: Any) -> bool:  # type: ignore[override]
        if not isinstance(other, (Q, int, float)) or isinstance(other, bool):
            return False
        return self.v == self._cmp(other, "==")

    def __ne__(self, other: Any) -> bool:  # type: ignore[override]
        return not self.__eq__(other)

    def __hash__(self) -> int:
        # Hashes like its number, so a memo keyed on quantities behaves as it
        # does on floats.
        return hash(self.v)

    # -- conversions ------------------------------------------------------
    def __bool__(self) -> bool:
        return bool(self.v)

    def __float__(self) -> float:
        if not self.u.dimensionless or self.w != 0:
            raise DimensionError(
                f"float() of {self.describe()} would drop its unit{self._why()}")
        return float(self.v)

    def __int__(self) -> int:
        if not self.u.dimensionless or self.w != 0:
            raise DimensionError(
                f"int() of {self.describe()} would drop its unit{self._why()}")
        return int(self.v)

    def __index__(self) -> int:
        if not self.u.dimensionless or self.w != 0 or self.v != int(self.v):
            raise DimensionError(
                f"{self.describe()} {self.v!r} used as an index{self._why()}")
        return int(self.v)

    def __round__(self, n: int | None = None) -> "Q":
        return Q(round(self.v, n) if n is not None else round(self.v),
                 self.u, self.w, self.o, self.src)

    def __trunc__(self) -> "Q":
        return Q(_math.trunc(self.v), self.u, self.w, self.o, self.src)

    def __floor__(self) -> "Q":
        return Q(_math.floor(self.v), self.u, self.w, self.o, self.src)

    def __ceil__(self) -> "Q":
        return Q(_math.ceil(self.v), self.u, self.w, self.o, self.src)

    def __format__(self, spec: str) -> str:
        return format(self.v, spec)

    def __repr__(self) -> str:
        return f"Q({self.v!r}, {self.describe()})"

    __str__ = __repr__

    # -- checks -----------------------------------------------------------
    def check_unit(self, text: str, where: str, absolute: bool | None = None) -> None:
        """Raise unless this quantity is in the unit ``text`` says."""
        want = parse(text)
        if absolute is None:
            absolute = is_absolute_celsius(text)
        if not self.u.same_dims(want):
            raise DimensionError(
                f"{where}: should be {text}, is {self.describe()}{self._why()}")
        if not _close(self.u.scale, want.scale):
            raise ScaleError(
                f"{where}: should be {text}, but its scale is off by "
                f"{self.u.scale / want.scale:.6g} ({self.describe()}){self._why()}")
        if want.is_temperature:
            self._settled(where)
            if absolute and self.w != 1:
                raise TemperatureError(
                    f"{where}: should be an absolute temperature, is a "
                    f"difference{self._why()}")
            if not absolute and self.w != 0:
                raise TemperatureError(
                    f"{where}: should be a temperature difference, is an "
                    f"absolute temperature{self._why()}")
            if absolute and self.o != ("C" if text.strip() in ("°C", "degC") else "K"):
                raise TemperatureError(
                    f"{where}: should be {text}, origin is {self.o}{self._why()}")


def _raise(exc: Exception) -> Any:
    raise exc


def q(value: float, unit: str, name: str = "", absolute: bool | None = None) -> Q:
    """A quantity from a number and a canonical unit string."""
    u = parse(unit)
    if absolute is None:
        absolute = is_absolute_celsius(unit)
    w, o = 0.0, ""
    if u.is_temperature and absolute:
        w, o = 1.0, ("C" if unit.strip() in ("°C", "degC") else "K")
    return Q(value, u, w, o, frozenset({name}) if name else frozenset())


# --- Math shims ---------------------------------------------------------------


def _pure(x: Any, fname: str) -> float:
    if isinstance(x, Q):
        x._require_pure(f"math.{fname} argument")
        return x.v
    return x


def _sqrt(x: Any) -> Any:
    if isinstance(x, Q):
        r = x ** 0.5
        r.v = _math.sqrt(x.v)          # bit-identical with math.sqrt
        return r
    return _math.sqrt(x)


def _pow(x: Any, y: Any) -> Any:
    if isinstance(x, Q):
        r = x ** (y.v if isinstance(y, Q) else y)
        r.v = _math.pow(x.v, y.v if isinstance(y, Q) else y)
        return r
    return _math.pow(x, _pure(y, "pow"))


def _same_unit_fn(fn: Callable[..., Any]) -> Callable[..., Any]:
    def wrapped(x: Any, *rest: Any) -> Any:
        if isinstance(x, Q):
            return Q(fn(x.v, *rest), x.u, x.w, x.o, x.src)
        return fn(x, *rest)
    wrapped.__name__ = fn.__name__
    return wrapped


def _int_or_q(fn: Callable[[float], int]) -> Callable[[Any], Any]:
    def wrapped(x: Any) -> Any:
        if isinstance(x, Q):
            if x.u.dimensionless and x.w == 0 and _close(x.u.scale, 1.0):
                return fn(x.v)
            return Q(fn(x.v), x.u, x.w, x.o, x.src)
        return fn(x)
    wrapped.__name__ = fn.__name__
    return wrapped


def _hypot(*xs: Any) -> Any:
    qs = [x for x in xs if isinstance(x, Q)]
    if not qs:
        return _math.hypot(*xs)
    ref = qs[0]
    for x in xs:
        if isinstance(x, Q):
            ref._check_same(x, "hypot")
        elif x != 0:
            raise PlainNumberError(f"hypot: plain {x!r} with {ref.describe()}")
    return Q(_math.hypot(*[x.v if isinstance(x, Q) else x for x in xs]),
             ref.u, 0.0, "", frozenset().union(*[x.src for x in qs]))


def _fsum(xs: Any) -> Any:
    """``math.fsum`` with the units of a ``+`` chain and fsum's exact number."""
    items = list(xs)
    if not any(isinstance(x, Q) for x in items):
        return _math.fsum(items)
    acc: Any = 0
    for x in items:
        acc = acc + x
    number = _math.fsum([x.v if isinstance(x, Q) else x for x in items])
    return Q(number, acc.u, acc.w, acc.o, acc.src) if isinstance(acc, Q) else number


def _isclose(a: Any, b: Any, **kw: Any) -> bool:
    if isinstance(a, Q) and isinstance(b, Q):
        a._check_same(b, "isclose")
    av = a.v if isinstance(a, Q) else a
    bv = b.v if isinstance(b, Q) else b
    return _math.isclose(av, bv, **kw)


def _value_fn(fn: Callable[..., Any]) -> Callable[..., Any]:
    def wrapped(x: Any, *rest: Any) -> Any:
        return fn(x.v if isinstance(x, Q) else x, *rest)
    wrapped.__name__ = fn.__name__
    return wrapped


def _copysign(x: Any, y: Any) -> Any:
    if isinstance(x, Q):
        return Q(_math.copysign(x.v, y.v if isinstance(y, Q) else y), x.u, x.w, x.o, x.src)
    return _math.copysign(x, y.v if isinstance(y, Q) else y)


class _MathShim:
    """Stands in for the ``math`` module inside a patched engine.
    Transcendental functions require a pure number; ``sqrt`` halves even
    exponents; rounding keeps the unit."""

    sqrt = staticmethod(_sqrt)
    pow = staticmethod(_pow)
    hypot = staticmethod(_hypot)
    isclose = staticmethod(_isclose)
    fsum = staticmethod(lambda xs: _fsum(xs))
    copysign = staticmethod(_copysign)
    fabs = staticmethod(lambda x: abs(x) if isinstance(x, Q) else _math.fabs(x))
    ceil = staticmethod(_int_or_q(_math.ceil))
    floor = staticmethod(_int_or_q(_math.floor))
    trunc = staticmethod(_int_or_q(_math.trunc))
    isfinite = staticmethod(_value_fn(_math.isfinite))
    isinf = staticmethod(_value_fn(_math.isinf))
    isnan = staticmethod(_value_fn(_math.isnan))

    def __getattr__(self, name: str) -> Any:
        real = getattr(_math, name)
        if not callable(real):
            return real

        def guarded(*args: Any) -> Any:
            return real(*[_pure(a, name) for a in args])

        guarded.__name__ = name
        return guarded


MATH_SHIM = _MathShim()


class _CmathShim:
    def __getattr__(self, name: str) -> Any:
        import cmath as _cmath
        real = getattr(_cmath, name)
        if not callable(real):
            return real

        def guarded(*args: Any) -> Any:
            return real(*[_pure(a, "cmath." + name) for a in args])

        return guarded


CMATH_SHIM = _CmathShim()


def _adopt(args: tuple[Any, ...], result: Any) -> Any:
    """``min``/``max`` with a literal: the literal takes the unit of the
    quantity it competes with, so a clamped value stays a quantity."""
    if isinstance(result, Q) or not _is_plain(result):
        return result
    for a in args:
        if isinstance(a, Q):
            return Q(result, a.u, a.w, a.o, a.src)
    return result


def _flatten(args: tuple[Any, ...]) -> tuple[Any, ...]:
    if len(args) == 1 and not isinstance(args[0], (Q, int, float)):
        return tuple(args[0])
    return args


def _qmin(*args: Any, **kw: Any) -> Any:
    flat = _flatten(args)
    if "key" in kw or not any(isinstance(a, Q) for a in flat):
        return min(flat, **kw)
    return _adopt(flat, min(flat, **kw))


def _qmax(*args: Any, **kw: Any) -> Any:
    flat = _flatten(args)
    if "key" in kw or not any(isinstance(a, Q) for a in flat):
        return max(flat, **kw)
    return _adopt(flat, max(flat, **kw))


def _qsum(iterable: Any, /, start: Any = 0) -> Any:
    """``sum`` that checks units like a chain of ``+`` but returns exactly
    the number the builtin gives: CPython sums floats with compensation, so
    a plain left-to-right chain would differ in the last bit."""
    items = list(iterable)
    if not any(isinstance(x, Q) for x in items) and not isinstance(start, Q):
        return sum(items, start)
    acc = start
    for x in items:
        acc = acc + x
    number = sum([x.v if isinstance(x, Q) else x for x in items],
                 start.v if isinstance(start, Q) else start)
    if isinstance(acc, Q):
        return Q(number, acc.u, acc.w, acc.o, acc.src)
    return number


def _qfloat(x: Any = 0.0) -> Any:
    if isinstance(x, Q):
        return x
    return float(x)


def _qint(x: Any = 0, *rest: Any) -> Any:
    if isinstance(x, Q):
        if x.u.dimensionless and x.w == 0 and _close(x.u.scale, 1.0):
            return int(x.v)
        return Q(int(x.v), x.u, x.w, x.o, x.src)
    return int(x, *rest)


# --- Output units from field names --------------------------------------------

#: Field-name suffix -> canonical unit, longest match wins. ``_c`` is an
#: absolute Celsius temperature; ``_k`` and ``_dt`` a difference.
OUTPUT_SUFFIXES: dict[str, str] = {
    "_w": "W", "_watts": "W", "_kw": "kW", "_mw": "MW", "_gw": "GW",
    "_wh": "Wh", "_kwh": "kWh", "_mwh": "MWh", "_gwh": "GWh",
    "_j": "J", "_kj": "kJ",
    "_v": "V", "_amps": "A", "_ma": "mA",
    "_c": "°C", "_k": "K", "_dt": "K", "_dt_k": "K",
    "_s": "s", "_ms": "ms", "_us": "µs", "_ns": "ns", "_sec": "s",
    "_seconds": "s", "_min": "min", "_minutes": "min", "_h": "h",
    "_hours": "h", "_hrs": "h", "_d": "day", "_day": "day", "_days": "day",
    "_months": "month", "_years": "year", "_y": "year",
    "_pct": "%", "_percent": "%",
    "_lpm": "L/min", "_l": "L", "_m3s": "m³/s", "_cfm": "CFM",
    "_kg": "kg", "_g": "g", "_t": "1000 kg",
    "_m": "m", "_km": "km", "_mm": "mm",
    "_hz": "Hz", "_mhz": "MHz", "_ghz": "GHz", "_rpm": "1/min",
    "_bps": "b/s", "_kbps": "kb/s", "_mbps": "Mb/s", "_gbps": "Gb/s",
    "_tbps": "Tb/s",
    "_b": "B", "_kb": "kB", "_mb": "MB", "_gb": "GB", "_tb": "TB",
    "_pb": "PB", "_kib": "KiB", "_mib": "MiB", "_gib": "GiB", "_tib": "TiB",
    "_iops": "IOPS", "_kiops": "kIOPS",
    "_usd": "USD", "_dollars": "USD",
    "_kgco2e": "kgCO2e", "_tco2e": "1000 kgCO2e",
    "_db": "dB", "_dba": "dB",
    "_second": "s", "_hour": "h", "_week": "week", "_month": "month",
    "_year": "year", "_joule": "J", "_joules": "J", "_watt": "W",
}

#: Words that count things: ``tokens_per_joule`` is 1/J.
_COUNT_WORDS = {
    "token", "tokens", "gpu", "gpus", "node", "nodes", "site", "sites", "vm",
    "vms", "drive", "drives", "fan", "fans", "port", "ports", "rack", "racks",
    "user", "users", "server", "servers", "unit", "units", "op", "ops", "io",
    "ios", "packet", "packets", "flow", "flows", "cycle", "cycles", "event",
    "events", "alarm", "alarms", "step", "steps", "job", "jobs", "device",
    "devices", "asset", "assets", "chunk", "chunks", "request", "requests",
}


_NAME_CACHE: dict[tuple[str, int], str | None] = {}


def unit_for_name(name: str, table: Mapping[str, str] = OUTPUT_SUFFIXES) -> str | None:
    key = (name, id(table))
    if key in _NAME_CACHE:
        return _NAME_CACHE[key]
    _NAME_CACHE[key] = result = _unit_for_name(name, table)
    return result


def _unit_for_name(name: str, table: Mapping[str, str]) -> str | None:
    """``a_per_b`` is unit(a) / unit(b), with a count word (or nothing
    recognisable) for ``a`` meaning 1. Otherwise the longest matching
    suffix."""
    if "_per_" in name:
        left, right = name.rsplit("_per_", 1)
        den = _suffix_unit("_" + right, table)
        if den is None and right in _COUNT_WORDS:
            den = "1"
        if den is None:
            return None
        num = _suffix_unit(left, table) if "_" in left or left else None
        if num is None:
            num = _suffix_unit("_" + left, table)
        return f"({num or '1'})/({den})"
    return _suffix_unit(name, table)


def _suffix_unit(name: str, table: Mapping[str, str]) -> str | None:
    best = None
    for suf in table:
        if name.endswith(suf) and (best is None or len(suf) > len(best)):
            best = suf
    return table[best] if best is not None else None


# --- Engine harness -------------------------------------------------------------

UnitSpec = "str | Callable[[Any], str | None] | None"


@dataclass
class TwinUnits:
    """One twin's declarations for quantity mode, kept in its own tests.

    * ``scenario_units``: scenario field name (or ``Model.field`` for one
      model) -> canonical unit, or a callable ``(obj) -> unit | None`` for a
      field whose unit depends on the record (an event's ``value``), or
      ``None`` to leave a suffix-matched field plain.
    * ``field_units``: output field (``field`` or ``Model.field``) -> unit,
      overriding the suffix table.
    * ``unitless_fields``: output fields that are pure numbers.
    * ``delta_constants``: constants whose ``°C`` is a temperature
      difference, not an absolute temperature.
    * ``module_units``: ``{module: {global: unit}}`` for module-level floats
      such as ``DT``.
    * ``constant_units``: constant name -> canonical unit, overriding the
      vocabulary for one constant whose free-text unit maps ambiguously.
    * ``literal_units``: ``{module: [(line snippet, value, unit)]}`` gives a
      plain literal on the lines containing the snippet a unit (``None``
      for every line of the module). This is where an engine's untyped
      ``+ 5.0`` (kelvin) or ``/ 240.0`` (litres per minute) is documented.
    * ``strict_models``: output models whose every quantity field must have a
      known unit (others are checked only where a unit is known).
    """

    scenario_units: dict[str, Any] = field(default_factory=dict)
    field_units: dict[str, str] = field(default_factory=dict)
    unitless_fields: set[str] = field(default_factory=set)
    delta_constants: set[str] = field(default_factory=set)
    module_units: dict[str, dict[str, str]] = field(default_factory=dict)
    constant_units: dict[str, str] = field(default_factory=dict)
    literal_units: dict[str, list[tuple[str | None, float, str]]] = field(default_factory=dict)
    strict_models: tuple[str, ...] = ("SimState", "Summary")
    suffixes: dict[str, str] = field(default_factory=lambda: dict(OUTPUT_SUFFIXES))


def constant_quantity(name: str, const: Any, spec: TwinUnits,
                      vocab: Mapping[str, str] | None = None) -> Q:
    """The quantity for one ``Constant`` (anything with ``value`` and
    ``unit``)."""
    if vocab is None:
        from .unit_vocab import VOCAB as vocab  # noqa: N811
    if name in spec.constant_units:
        canon = spec.constant_units[name]
    else:
        if const.unit not in vocab:
            raise UnknownUnitError(
                f"constant {name!r}: unit string {const.unit!r} is not in "
                "twinkit/unit_vocab.py")
        canon = vocab[const.unit]
    absolute = is_absolute_celsius(canon) and name not in spec.delta_constants
    return q(const.value, canon, name, absolute=absolute)


class _Proxy:
    """Read-through view of a pydantic object whose numeric fields come back
    as quantities. Writes land on a private overlay, never on the model."""

    __slots__ = ("_obj", "_spec", "_over", "_model", "_cache")

    def __init__(self, obj: Any, spec: TwinUnits) -> None:
        object.__setattr__(self, "_obj", obj)
        object.__setattr__(self, "_spec", spec)
        object.__setattr__(self, "_over", {})
        object.__setattr__(self, "_model", type(obj).__name__)
        object.__setattr__(self, "_cache", {})

    def __getattr__(self, name: str) -> Any:
        over = object.__getattribute__(self, "_over")
        if name in over:
            return over[name]
        cache = object.__getattribute__(self, "_cache")
        if name in cache:
            hit = cache[name]
            # A list is handed out as a fresh copy: the engine may mutate it.
            return list(hit) if isinstance(hit, list) else hit
        obj = object.__getattribute__(self, "_obj")
        val = getattr(obj, name)
        if name == "model_copy":
            spec = object.__getattribute__(self, "_spec")

            def copier(*a: Any, **kw: Any) -> "_Proxy":
                p = _Proxy(val(*a, **kw), spec)
                object.__getattribute__(p, "_over").update(
                    {k: v for k, v in over.items()
                     if k not in (kw.get("update") or {})})
                return p
            return copier
        if callable(val) or name.startswith("_"):
            return val
        wrapped = _wrap(val, name, self)
        if not isinstance(val, dict):
            cache[name] = wrapped
        return list(wrapped) if isinstance(wrapped, list) else wrapped

    def __setattr__(self, name: str, value: Any) -> None:
        object.__getattribute__(self, "_over")[name] = value

    def __repr__(self) -> str:
        return f"_Proxy({object.__getattribute__(self, '_obj')!r})"

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, _Proxy):
            other = object.__getattribute__(other, "_obj")
        return object.__getattribute__(self, "_obj") == other

    def __hash__(self) -> int:
        return id(object.__getattribute__(self, "_obj"))


def _field_unit(owner: _Proxy, name: str) -> Any:
    spec: TwinUnits = object.__getattribute__(owner, "_spec")
    model = object.__getattribute__(owner, "_model")
    for key in (f"{model}.{name}", name):
        if key in spec.scenario_units:
            u = spec.scenario_units[key]
            return u(owner) if callable(u) else u
    return unit_for_name(name, spec.suffixes)


def _wrap(val: Any, name: str, owner: _Proxy) -> Any:
    spec: TwinUnits = object.__getattribute__(owner, "_spec")
    if _is_plain(val):
        unit = _field_unit(owner, name)
        if unit is None:
            return val
        model = object.__getattribute__(owner, "_model")
        return q(val, unit, f"scenario {model}.{name}")
    if hasattr(type(val), "model_fields"):
        return _Proxy(val, spec)
    if isinstance(val, (list, tuple)):
        items = [_wrap(v, name, owner) for v in val]
        return items if isinstance(val, list) else tuple(items)
    if isinstance(val, dict):
        return {k: _wrap(v, name, owner) for k, v in val.items()}
    return val


class _ModelShim:
    """Stands in for a pydantic model class inside a patched module: builds
    instances with ``model_construct`` so quantities survive, and records
    each instance for the output check."""

    def __init__(self, cls: type, made: list[Any]) -> None:
        self._cls = cls
        self._made = made

    def __call__(self, *args: Any, **kw: Any) -> Any:
        clean = {k: (object.__getattribute__(v, "_obj") if isinstance(v, _Proxy) else v)
                 for k, v in kw.items()}
        inst = self._cls.model_construct(*args, **clean)
        self._made.append(inst)
        return inst

    def __getattr__(self, name: str) -> Any:
        return getattr(self._cls, name)

    def __instancecheck__(self, obj: Any) -> bool:  # pragma: no cover
        return isinstance(obj, self._cls)


@dataclass
class Report:
    """What a check covered. ``checked`` counts quantity-valued output
    numbers whose unit was verified; ``plain`` counts output numbers that
    stayed plain (the clock, counts, literal zeros). With ``collect`` set,
    output-unit problems are gathered in ``problems`` (one per field)
    instead of raised, which is how a new twin's declarations are written."""

    checked: int = 0
    plain: int = 0
    fields: dict[str, str] = field(default_factory=dict)
    collect: bool = False
    problems: dict[str, str] = field(default_factory=dict)

    def fail(self, where: str, exc: Exception) -> None:
        if not self.collect:
            raise exc
        key = re.sub(r"\[[^\]]*\]", "", where.split(".", 1)[-1] if "." in where else where)
        self.problems.setdefault(key, f"{type(exc).__name__}: {exc}")


@contextmanager
def quantity_mode(modules: Iterable[Any], constants: Mapping[str, Any],
                  spec: TwinUnits, models_module: Any = None,
                  overrides: Mapping[str, tuple[float, str]] | None = None,
                  made: list[Any] | None = None) -> Iterator[list[Any]]:
    """Patch each module so ``C(name)`` returns a ``Q``, ``math``, ``float``,
    ``int``, ``min`` and ``max`` are unit-aware, declared module globals are
    quantities, and the models' constructors keep quantities. Restores
    everything on exit. Yields the list of model instances built."""
    from .unit_vocab import VOCAB

    made = [] if made is None else made
    overrides = dict(overrides or {})

    def qC(name: str) -> Q:
        if name in overrides:
            val, unit = overrides[name]
            absolute = is_absolute_celsius(unit) and name not in spec.delta_constants
            return q(val, unit, name, absolute=absolute)
        return constant_quantity(name, constants[name], spec, VOCAB)

    model_classes: dict[str, type] = {}
    if models_module is not None:
        for k, v in vars(models_module).items():
            if isinstance(v, type) and hasattr(v, "model_construct") and \
                    getattr(v, "__module__", "") == models_module.__name__:
                model_classes[k] = v

    saved: list[tuple[Any, str, Any, bool]] = []

    def patch(mod: Any, name: str, value: Any) -> None:
        had = name in vars(mod)
        saved.append((mod, name, vars(mod).get(name), had))
        setattr(mod, name, value)

    try:
        _TYPED_LITERALS.clear()
        _TYPED_LINES.clear()
        _LIT_SIDES.clear()
        for mod in modules:
            register_literals(mod)
            register_typed_literals(mod, spec.literal_units.get(
                mod.__name__.rsplit(".", 1)[-1], ()))
            g = vars(mod)
            mod_name = mod.__name__.rsplit(".", 1)[-1]
            for name, val in list(g.items()):
                if callable(val) and getattr(val, "__name__", "") == "value" and \
                        getattr(val, "__module__", "").endswith(".constants"):
                    patch(mod, name, qC)
                elif val is _math:
                    patch(mod, name, MATH_SHIM)
                elif getattr(val, "__name__", None) == "cmath" and val.__class__.__name__ == "module":
                    patch(mod, name, CMATH_SHIM)
                elif callable(val) and getattr(val, "__module__", None) == "math" \
                        and hasattr(MATH_SHIM, getattr(val, "__name__", "")):
                    patch(mod, name, getattr(MATH_SHIM, val.__name__))
                elif isinstance(val, type) and val in model_classes.values():
                    patch(mod, name, _ModelShim(val, made))
            for name, unit in spec.module_units.get(mod_name, {}).items():
                patch(mod, name, q(g[name], unit, f"{mod_name}.{name}"))
            patch(mod, "float", _qfloat)
            patch(mod, "int", _qint)
            patch(mod, "min", _qmin)
            patch(mod, "sum", _qsum)
            patch(mod, "max", _qmax)
        yield made
    finally:
        _TYPED_LITERALS.clear()
        _TYPED_LINES.clear()
        _LIT_SIDES.clear()
        for mod, name, old, had in reversed(saved):
            if had:
                setattr(mod, name, old)
            else:
                delattr(mod, name)


def _output_unit(model: str, fname: str, spec: TwinUnits) -> tuple[str | None, bool]:
    """(unit, declared) for one output field."""
    for key in (f"{model}.{fname}", fname):
        if key in spec.field_units:
            return spec.field_units[key], True
        if key in spec.unitless_fields:
            return "1", True
    u = unit_for_name(fname, spec.suffixes)
    return u, u is not None


def _check_value(qv: Any, fv: Any, where: str, unit: str | None, strict: bool,
                 report: Report) -> None:
    if isinstance(qv, Q):
        if qv.v != fv:
            raise AssertionError(
                f"{where}: quantity mode changed the number ({qv.v!r} vs {fv!r})")
        if unit is None:
            if strict:
                report.fail(where, UnitError(
                    f"{where}: carries {qv.describe()} but its name declares no "
                    "unit; add it to field_units or unitless_fields"
                    f"{qv._why()}"))
            return
        try:
            qv.check_unit(unit, where)
        except UnitError as exc:
            report.fail(where, exc)
            return
        report.checked += 1
        report.fields.setdefault(
            re.sub(r"\[[^\]]*\]", "", where).rsplit(".", 1)[-1], unit)
    elif isinstance(qv, tuple) and hasattr(qv, "_fields"):
        spec = _SPEC_STACK[-1]
        model = type(qv).__name__
        for fname in qv._fields:
            funit, _ = _output_unit(model, fname, spec)
            _check_value(getattr(qv, fname), getattr(fv, fname),
                         f"{where}.{fname}", funit, model in spec.strict_models, report)
    elif isinstance(qv, (list, tuple)):
        if len(qv) != len(fv):
            raise AssertionError(f"{where}: length changed in quantity mode")
        for i, (a, b) in enumerate(zip(qv, fv)):
            _check_value(a, b, f"{where}[{i}]", unit, strict, report)
    elif isinstance(qv, dict):
        if set(qv) != set(fv):
            raise AssertionError(f"{where}: keys changed in quantity mode")
        for k in qv:
            _check_value(qv[k], fv[k], f"{where}[{k!r}]", unit, strict, report)
    elif hasattr(type(qv), "model_fields"):
        _check_model(qv, fv, where, report, strict_spec=None)
    else:
        if _is_plain(qv):
            report.plain += 1
            if qv != fv:
                raise AssertionError(
                    f"{where}: quantity mode changed the number ({qv!r} vs {fv!r})")
        elif qv != fv:
            raise AssertionError(f"{where}: quantity mode changed the value "
                                 f"({qv!r} vs {fv!r})")


_SPEC_STACK: list[TwinUnits] = []


def _check_model(qm: Any, fm: Any, where: str, report: Report,
                 strict_spec: TwinUnits | None) -> None:
    spec = strict_spec or _SPEC_STACK[-1]
    model = type(qm).__name__
    if type(fm).__name__ != model:
        raise AssertionError(f"{where}: model changed in quantity mode")
    strict = model in spec.strict_models
    for fname in type(qm).model_fields:
        unit, _declared = _output_unit(model, fname, spec)
        _check_value(getattr(qm, fname), getattr(fm, fname),
                     f"{where}.{fname}", unit, strict, report)


def shortened(scenario: Any, ticks: int = 60, tail: int = 60, cap: int = 1200) -> Any:
    """The scenario cut to ``ticks`` steps, or to ``tail`` steps past its
    last event when that is later (so scripted events still fire), but never
    past ``cap`` steps: quantity mode costs a few milliseconds a tick, and an
    event after the cap is not exercised. The duration field is the one whose
    name starts ``duration``; it never drops below the model's own minimum."""
    fields = type(scenario).model_fields
    name = next((f for f in fields if f.startswith("duration")), None)
    if name is None:
        return scenario
    floor = 0
    for meta in fields[name].metadata:
        floor = max(floor, getattr(meta, "ge", 0) or 0)
    last = 0
    for ev in getattr(scenario, "events", None) or []:
        at = next((getattr(ev, f) for f in type(ev).model_fields if f.startswith("at_")), 0)
        last = max(last, at)
    current = getattr(scenario, name)
    target = min(current, max(ticks, min(last + tail, cap), floor))
    return scenario.model_copy(update={name: target})


def check_engine(*, app: Any, scenario: Any, spec: TwinUnits,
                 simulate: str = "simulate", modules: Iterable[str] = ("engine",),
                 overrides: Mapping[str, tuple[float, str]] | None = None,
                 label: str = "scenario", collect: bool = False) -> Report:
    """Run ``app.engine.<simulate>(scenario)`` twice, once with floats and
    once in quantity mode, and check every output field: same number, and
    the unit its name (or the twin's declaration) promises.

    ``app`` is the twin's imported ``app`` package; ``modules`` names the
    sub-modules to patch (the engine and any model module it calls). A
    dotted name is imported as written, for a shared module the engine
    calls (``twinkit.linkphy``).
    ``overrides`` replaces constants by ``name -> (value, unit)`` in *both*
    runs, which is how the negative tests plant a bug.
    """
    import importlib

    # A dotted name is a shared module imported as written (twinkit.linkphy);
    # a bare one is the twin's own.
    mods = [importlib.import_module(m if "." in m else f"{app.__name__}.{m}")
            for m in modules]
    engine = mods[0]
    constants = importlib.import_module(f"{app.__name__}.constants")
    models = importlib.import_module(f"{app.__name__}.models")
    fn = getattr(engine, simulate)

    # The float run, with any planted override in effect.
    saved_value = constants.value
    table = constants.CONSTANTS
    patched_consts: dict[str, Any] = {}
    try:
        if overrides:
            for name, (val, _unit) in overrides.items():
                patched_consts[name] = table[name]
                table[name] = table[name].model_copy(update={"value": val})
        float_result = fn(scenario)
    finally:
        for name, const in patched_consts.items():
            table[name] = const
    assert constants.value is saved_value

    report = Report(collect=collect)
    _SPEC_STACK.append(spec)
    try:
        with quantity_mode(mods, constants.CONSTANTS, spec, models, overrides):
            q_result = fn(_Proxy(scenario, spec))
        _check_value(q_result, float_result, f"{label}", None, False, report)
    finally:
        _SPEC_STACK.pop()
    return report
