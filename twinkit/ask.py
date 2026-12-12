"""Ask the twin a question (future_enhancements/31).

An optional assistant that answers from one twin's own data: its trace, its
anatomy, its catalog, and the provenance its README and source list give.
Nothing else goes to the model, and nothing about the reader does.

The feature is off unless ``ANTHROPIC_API_KEY`` is set in the backend's
environment (and the ``anthropic`` package is installed). Off means
``GET /api/ask/status`` answers ``{"enabled": false}``, ``POST /api/ask``
refuses with 503, and the frontend panel renders nothing and asks nothing.

A twin adopts it with one call in ``main.py``; the engine stays pure because
none of this is imported by it:

    from twinkit.ask import mount_ask

    mount_ask(
        app,
        twin="DellPowerStore",
        content=lambda level: {
            "trace": leveled_all(simulate(), level),
            "anatomy": leveled(ANATOMY, level),
            "catalog": leveled_all(CATALOG, level),
        },
    )

Three rules are enforced twice, once in the prompt and once after the answer
comes back (:func:`check_answer`):

* every answer cites the trace step (``[step 4]``) or source
  (``[source: src-2]``) it rests on;
* a cited id must exist in the content that was sent;
* a figure that no source backs is called illustrative where it is quoted.

A fourth check runs only after the answer comes back (DCI-060): every number
an answer quotes is looked up in the step or source its sentence cites
(:mod:`twinkit.ask_numbers`). A number that is in a different step, or in a
section the sentence did not cite, or nowhere, is flagged beside the answer.

The module is importable with neither FastAPI nor ``anthropic`` installed;
both are imported only where they are used.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

from .ask_numbers import (
    SOURCE_CITE as _SOURCE_CITE,
    STEP_CITE as _STEP_CITE,
    Figure,
    figures_from_text,
    figures_from_value,
    ground_answer,
    grounding_flags,
)
from .static_dispatch import encode

__all__ = [
    "MODEL",
    "SYSTEM_PROMPT",
    "MAX_QUESTION_CHARS",
    "AskError",
    "AskTwin",
    "AskContext",
    "Figure",
    "MOUNTED",
    "availability",
    "status_payload",
    "build_context",
    "build_request",
    "check_answer",
    "answer_question",
    "mount_ask",
]

#: The model that answers. One place, so a change is one edit.
MODEL = "claude-opus-5-5"

#: Server-side fallback when the model declines on policy grounds: the API
#: reruns the same request on a fallback model inside the same call.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

MAX_TOKENS = 16000
MAX_QUESTION_CHARS = 600
REQUEST_TIMEOUT_SECONDS = 120.0

_REPO = Path(__file__).resolve().parent.parent

SYSTEM_PROMPT = """\
You answer a reader's questions about one hardware digital twin: a small \
teaching simulation of a real product. The reader is looking at one step of \
the twin's trace and wants to understand it. Everything you may use is in the \
twin content that follows this message: the trace steps, the anatomy, the \
catalog, the sources, and the provenance notes.

Answer only from that content. It is a teaching model, and the reader needs to \
know which part of it an answer rests on, so that they can go and look. If the \
content does not answer the question, say so plainly and point to the step or \
source that comes closest. Do not fill the gap from what you know about the \
product from elsewhere. If the reader asks what would change with a different \
part, answer from the catalog and say that the trace itself plays one \
configuration.

Citations. Every answer must cite what it rests on, in exactly these forms:
- a trace step, by its id: [step 4]
- a source or content section, by its id: [source: src-2], [source: anatomy], \
[source: catalog], [source: readme]
Put the citation at the end of the sentence it supports. Cite only ids that \
appear in the twin content; never invent a step id or a source id. An answer \
with no citation is not acceptable. When the answer is about something that \
happens in the trace, cite the step.

Illustrative figures. The numbers in the trace (watts, seconds, percentages, \
temperatures, flow rates, counts) are illustrative teaching values unless the \
provenance notes or a listed source state them. Whenever you quote such a \
figure, say in the same sentence that it is illustrative. Never present an \
illustrative figure as a product specification. A figure that a listed source \
or the provenance notes back may be stated as sourced, with its citation.

Write for the reading level named with the question: 1 is a newcomer who needs \
terms opened up, 3 is the standard register, 5 is a specialist who wants the \
argument only. Keep the answer short, at most about 150 words, in plain \
sentences with no headings and no lists. Refer to a step by its label as well \
as its id, because the reader sees the label on screen.
"""

#: Trace-step keys that are structure, not figures.
_STEP_STRUCTURE = {"step", "phase", "label", "description", "activeRegions"}

#: Anatomy keys that are drawing geometry or media; they carry no teaching text.
_REGION_KEEP = ("id", "kind", "label", "description")


class AskError(Exception):
    """A refusal to answer, with the HTTP status the route should return."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


# ---- availability ---------------------------------------------------------


def availability() -> tuple[bool, str]:
    """``(enabled, reason)``. Read from the environment on every call, so a
    key added or removed needs only a backend restart, never a code change."""
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        return False, "ANTHROPIC_API_KEY is not set"
    try:
        import anthropic  # noqa: F401
    except Exception:
        return False, "the anthropic package is not installed"
    return True, "configured"


def status_payload() -> dict[str, object]:
    """What ``GET /api/ask/status`` answers. Never includes the key."""
    enabled, reason = availability()
    return {"enabled": enabled, "reason": reason, "model": MODEL if enabled else None}


# ---- context --------------------------------------------------------------


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _attr(value: Any) -> str:
    return _text(value).replace('"', "'").replace("\n", " ")


def _sources(anatomy: Mapping[str, Any], extra: list[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Listed sources in a stable order with ids ``src-1``, ``src-2``, ...:
    the anatomy's own first, then any labelled entry of ``sources.json``."""
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for entry in list(anatomy.get("sources") or []) + list(extra):
        if not isinstance(entry, Mapping):
            continue
        url = _text(entry.get("url"))
        label = _text(entry.get("label"))
        if not url or not label or url in seen:
            continue
        seen.add(url)
        out.append({"id": f"src-{len(out) + 1}", "label": label, "url": url})
    return out


@dataclass(frozen=True)
class AskContext:
    """The twin content as sent, and the ids an answer is allowed to cite."""

    text: str
    step_ids: tuple[int, ...]
    step_labels: Mapping[int, str]
    source_ids: tuple[str, ...]
    #: The numbers each step holds, kept as data for the grounding check:
    #: its numeric fields (unit from the key's suffix) and the numbers in its
    #: label and description. Never part of ``text``.
    step_figures: Mapping[int, tuple[Figure, ...]] = field(default_factory=dict)
    #: The same for ``anatomy``, ``catalog`` and ``readme``. A listed source
    #: (``src-1``) is a label and a URL, so it holds no figures.
    source_figures: Mapping[str, tuple[Figure, ...]] = field(default_factory=dict)


def build_context(
    *,
    twin: str,
    content: Mapping[str, Any],
    readme: str = "",
    extra_sources: list[Mapping[str, Any]] | None = None,
) -> AskContext:
    """Serialise one twin's data for the model. Deterministic: the same data
    gives the same bytes, which is what lets the API cache the prefix.

    ``content`` holds ``trace`` (the list of steps), ``anatomy`` and
    ``catalog``, as models or plain data. Only teaching text and figures are
    kept; drawing geometry and photos are dropped.
    """
    data = encode(dict(content))
    trace = list(data.get("trace") or [])
    anatomy = data.get("anatomy") or {}
    catalog = data.get("catalog") or []
    sources = _sources(anatomy, list(extra_sources or []))

    lines: list[str] = [f'<twin id="{_attr(twin)}" name="{_attr(anatomy.get("name") or twin)}">', ""]

    lines.append("<trace>")
    step_ids: list[int] = []
    labels: dict[int, str] = {}
    step_figures: dict[int, tuple[Figure, ...]] = {}
    anatomy_figures: list[Figure] = []
    for position, state in enumerate(trace):
        sid = state.get("step", position)
        step_ids.append(sid)
        labels[sid] = _text(state.get("label"))
        lines.append(
            f'<step id="{sid}" phase="{_attr(state.get("phase"))}" label="{_attr(state.get("label"))}">'
        )
        lines.append(_text(state.get("description")))
        figures = [
            f"{key}={_text(value)}"
            for key, value in state.items()
            if key not in _STEP_STRUCTURE and value is not None and value != [] and value != ""
        ]
        if figures:
            lines.append("figures (illustrative unless a source states them): " + "; ".join(figures))
        kept_figures: list[Figure] = []
        for key, value in state.items():
            if key not in _STEP_STRUCTURE:
                kept_figures.extend(figures_from_value(key, value))
        kept_figures.extend(figures_from_text("description", state.get("description")))
        kept_figures.extend(figures_from_text("label", state.get("label")))
        step_figures[sid] = tuple(kept_figures)
        regions = state.get("activeRegions") or []
        if regions:
            lines.append("regions doing work: " + ", ".join(map(str, regions)))
        lines.append("</step>")
    lines += ["</trace>", ""]

    lines.append('<section id="anatomy">')
    for key in ("name", "vendor", "formFactor", "generation", "year"):
        if anatomy.get(key) not in (None, ""):
            lines.append(f"{key}: {_text(anatomy[key])}")
    if anatomy.get("overview"):
        lines.append("overview: " + _text(anatomy["overview"]))
        anatomy_figures.extend(figures_from_text("overview", _text(anatomy["overview"])))
    for stat in anatomy.get("stats") or []:
        if isinstance(stat, Mapping):
            lines.append(f"stat: {_text(stat.get('label'))} = {_text(stat.get('value'))}")
            anatomy_figures.extend(
                figures_from_text(f"stat: {_text(stat.get('label'))}", _text(stat.get("value")))
            )
    for region in anatomy.get("regions") or []:
        if isinstance(region, Mapping):
            kept = {k: region[k] for k in _REGION_KEEP if region.get(k) not in (None, "")}
            lines.append(
                f'<region id="{_attr(kept.get("id"))}" kind="{_attr(kept.get("kind"))}" '
                f'label="{_attr(kept.get("label"))}">{_text(kept.get("description"))}</region>'
            )
            anatomy_figures.extend(
                figures_from_text(f"region: {_text(kept.get('id'))}", _text(kept.get("description")))
            )
    lines += ["</section>", ""]

    lines.append('<section id="catalog">')
    lines.append(json.dumps(catalog, ensure_ascii=False, sort_keys=True))
    lines += ["</section>", ""]

    lines.append("<sources>")
    for source in sources:
        lines.append(f'<source id="{source["id"]}" label="{_attr(source["label"])}" url="{_attr(source["url"])}"/>')
    lines += ["</sources>", ""]

    lines.append('<section id="readme">')
    lines.append(
        "Provenance notes from the twin's README. A figure is sourced only if "
        "these notes or a listed source state it; every other figure in the "
        "trace is illustrative."
    )
    lines.append(readme.strip())
    lines += ["</section>", "", "</twin>"]

    source_ids = ("anatomy", "catalog", "readme") + tuple(s["id"] for s in sources)
    return AskContext(
        text="\n".join(lines),
        step_ids=tuple(step_ids),
        step_labels=labels,
        source_ids=source_ids,
        step_figures=step_figures,
        source_figures={
            "anatomy": tuple(anatomy_figures),
            "catalog": figures_from_value("catalog", catalog),
            "readme": figures_from_text("readme", readme),
        },
    )


# ---- the request ----------------------------------------------------------


def clean_question(question: Any) -> str:
    if not isinstance(question, str) or not question.strip():
        raise AskError(422, "question must be a non-empty string")
    question = question.strip()
    if len(question) > MAX_QUESTION_CHARS:
        raise AskError(422, f"question is longer than {MAX_QUESTION_CHARS} characters")
    return question


def build_request(
    context: AskContext, question: str, *, step: int | None = None, level: int = 3
) -> dict[str, Any]:
    """The keyword arguments for ``client.beta.messages.create``.

    The whole request is the system prompt, the twin content, and one user
    message holding the step the reader is on, their reading level, and the
    question. There is no ``metadata``, no user id, no header, no address:
    nothing that identifies who asked.

    The twin content sits in the cached prefix; the step, level and question
    vary per request and come after the cache breakpoint.
    """
    question = clean_question(question)
    where = "The reader is not on a particular step."
    if step is not None:
        if step not in context.step_ids:
            raise AskError(422, f"unknown step {step!r}")
        where = f'The reader is on [step {step}], "{context.step_labels.get(step, "")}".'
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "betas": [FALLBACK_BETA],
        "fallbacks": "default",
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": "medium"},
        "system": [
            {"type": "text", "text": SYSTEM_PROMPT},
            {"type": "text", "text": context.text, "cache_control": {"type": "ephemeral"}},
        ],
        "messages": [
            {
                "role": "user",
                "content": f"{where}\nReading level: {level}.\n\nQuestion: {question}",
            }
        ],
    }


# ---- checking the answer --------------------------------------------------

_FIGURE = re.compile(
    r"\d[\d,.]*\s?(?:kW|MW|W|watts?|%|percent|seconds?|minutes?|hours?|°\s?[CF]|"
    r"L/min|lpm|rpm|amps?|volts?|GB|TB|ms)\b",
    re.IGNORECASE,
)


def check_answer(answer: str, context: AskContext) -> dict[str, Any]:
    """Read the citations out of an answer and flag what breaks the rules.

    Returns ``{"citations": {"steps": [...], "sources": [...]}, "flags": [...],
    "figures": [...]}``. ``citations`` holds only ids that exist. ``figures``
    lists every quantity the answer quotes with how it was classified (see
    :func:`twinkit.ask_numbers.ground_answer`). Flag codes:

    * ``unknown_step`` — a cited step id is not in the trace;
    * ``unknown_source`` — a cited source id was not in the content;
    * ``no_citation`` — the answer cites nothing that exists;
    * ``unlabelled_figure`` — a figure with a unit is quoted and the answer
      never says "illustrative" and cites no listed source (a heuristic: it
      can fire on a sourced catalog figure, so it is shown as a caution);
    * ``figure_in_other_step`` — a quoted number is not in the step or
      source its sentence cites, and another step has it;
    * ``figure_in_other_source`` — the same, where no step has it and a
      content section the sentence did not cite does;
    * ``figure_not_in_cited_step`` — a quoted number is in nothing the
      sentence cites and nowhere else in the content.

    The three figure flags are cautions. A number that is a difference, sum,
    ratio or percentage of cited figures is reported ``derived`` in
    ``figures`` and is not flagged.
    """
    known_steps = {str(s): s for s in context.step_ids}
    steps: list[Any] = []
    sources: list[str] = []
    flags: list[dict[str, str]] = []

    for match in _STEP_CITE.finditer(answer):
        for raw in re.split(r"[,;&]|\band\b", match.group(1)):
            token = raw.strip().strip("\"'")
            if not token:
                continue
            if token in known_steps:
                if known_steps[token] not in steps:
                    steps.append(known_steps[token])
            else:
                flags.append({"code": "unknown_step", "detail": f"step {token} is not in this trace"})

    known_sources = {s.lower(): s for s in context.source_ids}
    for match in _SOURCE_CITE.finditer(answer):
        for raw in re.split(r"[,;]", match.group(1)):
            token = raw.strip().strip("\"'").lower()
            if not token:
                continue
            if token in known_sources:
                if known_sources[token] not in sources:
                    sources.append(known_sources[token])
            else:
                flags.append({"code": "unknown_source", "detail": f"source {token} is not listed by this twin"})

    if not steps and not sources:
        flags.append({"code": "no_citation", "detail": "the answer cites no step or source that exists"})

    backed = any(s.startswith("src-") or s == "readme" for s in sources)
    if _FIGURE.search(answer) and "illustrative" not in answer.lower() and not backed:
        flags.append(
            {
                "code": "unlabelled_figure",
                "detail": "the answer quotes a figure without saying whether it is illustrative",
            }
        )

    figures = ground_answer(answer, context)
    flags.extend(grounding_flags(figures))

    return {"citations": {"steps": steps, "sources": sources}, "flags": flags, "figures": figures}


# ---- calling the API ------------------------------------------------------


def _default_client() -> Any:
    import anthropic

    # Credentials come from the environment (ANTHROPIC_API_KEY); nothing here
    # reads, logs or forwards the key.
    return anthropic.Anthropic(timeout=REQUEST_TIMEOUT_SECONDS)


def _call(client: Any, request: dict[str, Any]) -> Any:
    """Send the request, turning the SDK's typed errors into ``AskError``.

    With a test double that raises nothing from ``anthropic``, the SDK is
    never imported."""
    try:
        import anthropic
    except Exception:
        return client.beta.messages.create(**request)
    try:
        return client.beta.messages.create(**request)
    except anthropic.AuthenticationError as exc:
        raise AskError(503, "the configured API key was rejected") from exc
    except anthropic.PermissionDeniedError as exc:
        raise AskError(503, "the configured API key may not use this model") from exc
    except anthropic.RateLimitError as exc:
        raise AskError(429, "the assistant is rate limited; try again shortly") from exc
    except anthropic.APIStatusError as exc:
        raise AskError(502, f"the assistant returned an error ({exc.status_code})") from exc
    except anthropic.APIConnectionError as exc:
        raise AskError(502, "the assistant could not be reached") from exc


def answer_question(
    context: AskContext,
    question: str,
    *,
    step: int | None = None,
    level: int = 3,
    client: Any = None,
) -> dict[str, Any]:
    """Ask the model and check what it said.

    Returns ``{"answer", "citations", "flags", "figures", "stepLabels",
    "model"}``. ``figures`` is one entry per quantity the answer quotes:
    ``{"text", "start", "end", "status"}`` plus ``step`` or ``source`` and
    ``key`` where the number was found, so a panel can mark a flagged one. A
    flagged answer is still returned: the caller shows the flags beside it
    rather than hiding a cited-but-wrong answer behind an error.
    """
    request = build_request(context, question, step=step, level=level)
    response = _call(client if client is not None else _default_client(), request)

    if getattr(response, "stop_reason", None) == "refusal":
        raise AskError(502, "the assistant declined to answer this question")
    answer = "".join(
        block.text for block in (getattr(response, "content", None) or [])
        if getattr(block, "type", None) == "text"
    ).strip()
    if not answer:
        raise AskError(502, "the assistant returned no answer")

    checked = check_answer(answer, context)
    if getattr(response, "stop_reason", None) == "max_tokens":
        checked["flags"].append({"code": "truncated", "detail": "the answer was cut off"})
    return {
        "answer": answer,
        "citations": checked["citations"],
        "flags": checked["flags"],
        "figures": checked["figures"],
        "stepLabels": {str(s): context.step_labels.get(s, "") for s in checked["citations"]["steps"]},
        "model": getattr(response, "model", MODEL),
    }


# ---- mounting on a twin ---------------------------------------------------


@dataclass
class AskTwin:
    """One twin's adoption: how to get its content, and its provenance."""

    twin: str
    content: Callable[[int], Mapping[str, Any]]
    readme: str = ""
    extra_sources: list[Mapping[str, Any]] = field(default_factory=list)
    client_factory: Callable[[], Any] | None = None

    def context(self, level: int = 3) -> AskContext:
        return build_context(
            twin=self.twin,
            content=self.content(level),
            readme=self.readme,
            extra_sources=self.extra_sources,
        )

    def ask(self, payload: Any, *, client: Any = None) -> dict[str, Any]:
        """Validate one request body and answer it. Refuses when off."""
        enabled, reason = availability()
        if not enabled and client is None and self.client_factory is None:
            raise AskError(503, f"ask is off: {reason}")
        if not isinstance(payload, Mapping):
            raise AskError(422, "the body must be a JSON object")
        level = payload.get("level", 3)
        if isinstance(level, bool) or not isinstance(level, int) or not 1 <= level <= 5:
            raise AskError(422, "level must be an integer from 1 to 5")
        step = payload.get("step")
        if step is not None and (isinstance(step, bool) or not isinstance(step, int)):
            raise AskError(422, "step must be an integer or null")
        if client is None and self.client_factory is not None:
            client = self.client_factory()
        return answer_question(
            self.context(level), payload.get("question"), step=step, level=level, client=client
        )


#: Every twin that called :func:`mount_ask` in this interpreter, by directory
#: name. The evaluation script reads the pilot's entry from here.
MOUNTED: dict[str, AskTwin] = {}


def _read_provenance(twin: str) -> tuple[str, list[Mapping[str, Any]]]:
    """The twin's README and ``sources.json``, if they are on disk. Under
    Pyodide (the static site) they are not, and the feature is off anyway."""
    readme = ""
    extra: list[Mapping[str, Any]] = []
    try:
        readme = (_REPO / twin / "README.md").read_text(encoding="utf-8")
    except OSError:
        pass
    try:
        loaded = json.loads((_REPO / twin / "sources.json").read_text(encoding="utf-8"))
        if isinstance(loaded, list):
            extra = [entry for entry in loaded if isinstance(entry, Mapping)]
    except (OSError, ValueError):
        pass
    return readme, extra


def mount_ask(
    app: Any,
    *,
    twin: str,
    content: Callable[[int], Mapping[str, Any]],
    readme: str | None = None,
    client_factory: Callable[[], Any] | None = None,
) -> AskTwin:
    """Add ``GET /api/ask/status`` and ``POST /api/ask`` to a twin's app.

    ``twin`` is the component directory; its ``README.md`` and
    ``sources.json`` are read once, here. ``content(level)`` returns
    ``{"trace": ..., "anatomy": ..., "catalog": ...}`` at a reading level.

    The POST body is declared as a plain JSON object and validated by hand.
    That is deliberate: the static build bundles a Python engine for any
    route with a pydantic body (docs/STATIC_HOSTING.md), and this route must
    not cause that. On the static site the panel never asks.
    """
    from fastapi import Body, HTTPException

    found_readme, extra = _read_provenance(twin)
    mounted = AskTwin(
        twin=twin,
        content=content,
        readme=found_readme if readme is None else readme,
        extra_sources=extra,
        client_factory=client_factory,
    )
    MOUNTED[twin] = mounted

    @app.get("/api/ask/status")
    def get_ask_status() -> dict[str, Any]:
        """Whether the assistant is configured. The panel renders only on
        ``enabled: true``."""
        return status_payload()

    @app.post("/api/ask")
    def post_ask(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        """Answer one question from this twin's data. 503 when off."""
        try:
            return mounted.ask(payload)
        except AskError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    return mounted
