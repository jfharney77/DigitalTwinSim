"""A glossary marked at source: ``term(name, text)`` (future_enhancements/28).

Each twin spells out its vocabulary where a reader first meets it, so one word
is explained in ninety places and can be looked up in none. ``term`` marks the
words that do the explaining, the way :func:`twinkit.leveling.L` marks a
reading-level variant::

    from twinkit.glossary import term

    description=(
        "The busbar, "
        + term("busbar", "a solid copper bar that carries the rack's current")
        + ", goes live last."
    )

* ``term(name, text)`` **returns** ``text`` **unchanged**. The data module
  holds the same string it held before, the wire format does not move, and
  dropping the call is always a safe edit. It composes with ``L(...)``: build
  the string first, then hand it to ``standard=`` or a variant.
* It **registers** ``(name, text)``. ``scripts/gen_glossary.py`` imports each
  twin in turn, reads what the twin registered, finds the passages that carry
  the text, and writes ``glossary.json`` and the search index.
* ``text`` is the definition itself, a phrase or a sentence, exactly as the
  reader sees it. Two twins may define one term in the same words. If they
  define it in different words, :func:`conflicts` reports it and
  ``twinkit/tests/test_glossary.py`` fails until they agree or one of them
  qualifies the name (``"domain (NVLink)"``).

**Who may import this.** Any backend module that holds prose: ``anatomy.py``,
``catalog.py``, ``usecases.py``, ``pagecopy.py``, ``tour.py`` and, for trace
step descriptions, ``engine.py``. The module imports nothing but ``typing``,
keeps no clock and does no IO, so the AST purity checks on ``engine.py``,
``tour.py`` and ``labs.py`` (``twinkit.testing.assert_engine_is_pure``) still
pass. Import it as ``from twinkit.glossary import term``: there is no
per-component binding to add.

**One registry, read one twin at a time.** Unlike the leveling registry, which
is read on every request, this one is read only by the generator, which calls
:func:`reset` before importing a twin and :func:`registered` after. In a
server, or in a root ``pytest`` that imports every twin, the registry simply
fills up to :data:`MAX_REGISTERED` pairs and stops; nothing reads it there.
``term`` never raises on a disagreement, because a twin must not fail to
import over what another twin wrote.
"""

from __future__ import annotations

from typing import Any, Iterable, NamedTuple

__all__ = [
    "MAX_REGISTERED",
    "Glossary",
    "Conflict",
    "term",
    "registered",
    "reset",
    "term_key",
    "definition_key",
    "conflicts",
]

#: A twin that builds its prose per request (the Alienware twin interpolates
#: the scenario) registers a new pair for each distinct sentence. Past this
#: many pairs the registry stops growing; the text is still returned.
MAX_REGISTERED = 8192

# Quotation marks and dashes that differ between two authors' keyboards and
# not between two definitions.
_FOLD = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "‑": "-", " ": " ",
}
_EDGE = " \t\r\n.,;:!?()[]\"'-"


def _fold(text: str) -> str:
    for odd, plain in _FOLD.items():
        text = text.replace(odd, plain)
    return " ".join(text.split())


def term_key(name: str) -> str:
    """The key two spellings of one term share: case and spacing do not count."""
    return _fold(name).casefold()


def definition_key(text: str) -> str:
    """The key two wordings of one definition share.

    Case, runs of white space, curly or straight quotes, dash style, and
    punctuation or an article at either end do not make a different
    definition. Any other difference does.
    """
    key = _fold(text).casefold().strip(_EDGE)
    for article in ("a ", "an ", "the "):
        if key.startswith(article):
            key = key[len(article):]
            break
    return key


class Glossary:
    """A registry of ``(name, text)`` pairs in the order they were first seen."""

    def __init__(self, max_registered: int = MAX_REGISTERED):
        self.max_registered = max_registered
        self._pairs: dict[tuple[str, str], None] = {}

    def term(self, name: str, text: str) -> str:
        """Register ``text`` as the definition of ``name`` and return ``text``."""
        if not isinstance(name, str) or not isinstance(text, str):
            raise TypeError("term(name, text) takes two strings")
        if not name.strip() or not text.strip():
            raise ValueError("term(name, text): neither the name nor the definition may be empty")
        pair = (name, text)
        if pair not in self._pairs and len(self._pairs) < self.max_registered:
            self._pairs[pair] = None
        return text

    def registered(self) -> list[tuple[str, str]]:
        """Every pair registered so far, first seen first."""
        return list(self._pairs)

    def reset(self) -> None:
        self._pairs.clear()


_GLOSSARY = Glossary()

term = _GLOSSARY.term
registered = _GLOSSARY.registered
reset = _GLOSSARY.reset


class Conflict(NamedTuple):
    """One term with more than one definition."""

    term: str
    #: ``(definition as written, the twins that wrote it)``, one per wording.
    definitions: tuple[tuple[str, tuple[str, ...]], ...]

    def describe(self) -> str:
        lines = [f"'{self.term}' is defined {len(self.definitions)} ways:"]
        for text, twins in self.definitions:
            lines.append(f"  {', '.join(twins)}: {text}")
        return "\n".join(lines)


def conflicts(entries: Iterable[tuple[str, str, Any]]) -> list[Conflict]:
    """Terms that ``entries`` define in more than one way.

    ``entries`` is ``(name, text, twin)`` triples. Two entries agree when
    :func:`term_key` of their names and :func:`definition_key` of their texts
    both match. A term with two or more distinct definitions is one
    :class:`Conflict`, whether the wordings come from two twins or from two
    places in one. The result is sorted by term, so it is stable.
    """
    by_term: dict[str, dict[str, tuple[str, list[str]]]] = {}
    spelled: dict[str, str] = {}
    for name, text, twin in entries:
        key = term_key(name)
        spelled.setdefault(key, name)
        slot = by_term.setdefault(key, {})
        wording = slot.setdefault(definition_key(text), (text, []))
        if str(twin) not in wording[1]:
            wording[1].append(str(twin))
    found = []
    for key in sorted(by_term):
        wordings = by_term[key]
        if len(wordings) > 1:
            found.append(Conflict(
                spelled[key],
                tuple((text, tuple(sorted(twins))) for text, twins in
                      sorted(wordings.values(), key=lambda w: (sorted(w[1]), w[0]))),
            ))
    return found
