"""Property-based testing for the physics engines (future_enhancements/38).

The physics apps all have the same shape: a pydantic ``Scenario`` goes into a
pure ``simulate`` and a per-tick trace comes out. Their conservation
identities were asserted on a handful of authored scenarios. This module lets
a test assert them on scenarios nobody wrote, with Hypothesis, and keeps the
eighteen test files down to what is theirs to say: which domain an unbounded
field really has, what each event's value means, and which identities hold.

What is here:

* **Strategies derived from the models.** :func:`model_strategy` reads a
  pydantic model's own ``ge`` / ``le`` / ``gt`` / ``lt`` bounds, ``Literal``
  members, booleans and nested models. A numeric field with no bound on one
  side has no domain to derive, so it must be given one by name
  (``overrides={"ServerConfig.cpu_tdp_w": st.sampled_from(TIERS)}``) or the
  build fails with :class:`UnboundedField`. :func:`like` returns the strategy
  for one field, which is how an event that sets a field stays inside that
  field's range.
* **Scenarios.** :func:`scenarios` draws a duration (capped, so a run stays a
  few hundred ticks), every other field, and a list of timed events placed
  from tick zero to just past the last tick. With ``wild=True`` it instead
  draws *anything the model accepts*: unbounded numbers go wide and event
  payloads are whatever their types allow. That is the input the HTTP edge
  really admits.
* **Invalid payloads.** :func:`invalid_payloads` takes a valid scenario,
  breaks exactly one field (below a bound, above a bound, a non-member
  literal, the wrong type) and names what it broke. :func:`assert_rejected`
  says the model must refuse it with a ``ValidationError``.
* **Per-tick checks** that are the same in every app: :func:`assert_finite`,
  :func:`assert_no_negatives`, :func:`assert_monotone`,
  :func:`assert_tick_clock`, :func:`assert_replays_identically`,
  :func:`assert_close`.
* **Regression fixtures.** :func:`save_regression` writes a failing scenario
  to ``tests/regressions/<name>.json`` and :func:`regression_params` turns
  the directory into ``pytest`` parameters, ``xfail(strict=True)`` where the
  fixture says the engine still fails.

Reproducibility: :func:`property_settings` is derandomised and uses no
example database, so every run generates the same scenarios in the same
order on every machine. Randomness lives here, in tests; the engines stay
free of ``random``.

Hypothesis is a test-only dependency. Nothing outside ``tests/`` may import
this module.
"""

from __future__ import annotations

import enum
import json
import math
import pathlib
import types
import typing
from typing import Any, Callable, Iterable, Iterator, Mapping, Sequence

import annotated_types as at
from hypothesis import HealthCheck, Phase, settings
from hypothesis import note as _hypothesis_note
from hypothesis.errors import InvalidArgument
from hypothesis import strategies as st
from pydantic import BaseModel, ValidationError


def _no_local_constants() -> None:
    """Make generation independent of what else the interpreter imported.

    Hypothesis (6.131+) mixes literals scraped from every first-party module
    in ``sys.modules`` into its numeric draws, about one draw in twenty. Which
    modules are loaded depends on which tests ran first (one app's suite
    alone, the root run with forty ``app`` packages, ``twinkit.units`` pulled
    in by a units test), so the same derandomised property generated
    different scenarios in different runs: ``facilitySupplyC`` came out 10.0
    alone and 9.5 after ``test_units.py``. Hypothesis has no setting for it,
    so its private hook is replaced by an empty pool; if a later version
    moves the hook this does nothing and the order dependence returns.
    """
    try:
        from hypothesis.internal.conjecture import providers as _providers
        from hypothesis.internal.constants_ast import Constants as _Constants
    except ImportError:  # pragma: no cover
        return
    if not hasattr(_providers, "_get_local_constants"):  # pragma: no cover
        return
    empty = _Constants()
    _providers._get_local_constants = lambda: empty
    _providers.CONSTANTS_CACHE.cache.clear()


_no_local_constants()

__all__ = [
    "UnboundedField",
    "property_settings",
    "model_strategy",
    "like",
    "event_strategy",
    "scenarios",
    "invalid_payloads",
    "assert_rejected",
    "assert_http_rejects",
    "numeric_leaves",
    "assert_finite",
    "assert_no_negatives",
    "assert_monotone",
    "assert_tick_clock",
    "assert_replays_identically",
    "assert_close",
    "save_regression",
    "known_failures",
    "regression_params",
    "describe",
]

#: Generated scenarios per property. The spec's floor, not a ceiling.
DEFAULT_EXAMPLES = 200

#: How far a ``wild`` draw goes past a missing bound.
WIDE_INT = 1_000_000
WIDE_FLOAT = 1.0e6


class UnboundedField(TypeError):
    """A field has no bound to derive a strategy from and no override."""


def note(text: str) -> None:
    """Attach a line to a Hypothesis failure report; outside a property (a
    regression replay, a plain test) there is no report and this is a no-op."""
    try:
        _hypothesis_note(text)
    except InvalidArgument:
        pass


# --- settings ---------------------------------------------------------------

def property_settings(max_examples: int = DEFAULT_EXAMPLES) -> settings:
    """The one profile every property runs under.

    ``derandomize`` seeds the generator from the test function itself, so the
    same scenarios come out on every run and every machine. ``database=None``
    keeps a previous failure on one machine from changing what another one
    runs: a failure worth keeping is saved as a regression fixture instead.
    There is no deadline because the first call pays for imports; the wall
    clock budget is checked per app, not per example.
    """
    return settings(
        max_examples=max_examples,
        derandomize=True,
        database=None,
        deadline=None,
        suppress_health_check=list(HealthCheck),
        print_blob=False,
        # No ``explain`` phase: on a failure it reruns the engine hundreds of
        # times to annotate the report, and the shrunk scenario's JSON (see
        # :func:`describe`) already says what failed.
        phases=(Phase.explicit, Phase.reuse, Phase.generate, Phase.shrink),
    )


# --- reading a model's bounds -----------------------------------------------

class _Bounds(typing.NamedTuple):
    lo: float | None
    hi: float | None
    lo_open: bool
    hi_open: bool
    min_len: int | None
    max_len: int | None


def _bounds(metadata: Iterable[Any]) -> _Bounds:
    lo = hi = None
    lo_open = hi_open = False
    min_len = max_len = None
    for m in metadata:
        if isinstance(m, at.Ge):
            lo, lo_open = m.ge, False
        elif isinstance(m, at.Gt):
            lo, lo_open = m.gt, True
        elif isinstance(m, at.Le):
            hi, hi_open = m.le, False
        elif isinstance(m, at.Lt):
            hi, hi_open = m.lt, True
        elif isinstance(m, at.Interval):
            if m.ge is not None:
                lo, lo_open = m.ge, False
            if m.gt is not None:
                lo, lo_open = m.gt, True
            if m.le is not None:
                hi, hi_open = m.le, False
            if m.lt is not None:
                hi, hi_open = m.lt, True
        elif isinstance(m, at.MinLen):
            min_len = m.min_length
        elif isinstance(m, at.MaxLen):
            max_len = m.max_length
    return _Bounds(lo, hi, lo_open, hi_open, min_len, max_len)


def _unwrap(annotation: Any, metadata: Sequence[Any]) -> tuple[Any, list[Any]]:
    """Peel ``Annotated[...]`` layers, collecting their metadata."""
    meta = list(metadata)
    while typing.get_origin(annotation) is typing.Annotated:
        annotation, *extra = typing.get_args(annotation)
        meta.extend(extra)
    return annotation, meta


def _split_optional(annotation: Any) -> tuple[Any, bool]:
    origin = typing.get_origin(annotation)
    if origin in (typing.Union, types.UnionType):
        args = [a for a in typing.get_args(annotation) if a is not type(None)]
        if len(args) == 1 and len(args) != len(typing.get_args(annotation)):
            return args[0], True
    return annotation, False


def _is_model(tp: Any) -> bool:
    return isinstance(tp, type) and issubclass(tp, BaseModel)


def _int_strategy(b: _Bounds, where: str, wild: bool) -> st.SearchStrategy[int]:
    lo = None if b.lo is None else math.floor(b.lo) + 1 if b.lo_open else math.ceil(b.lo)
    hi = None if b.hi is None else math.ceil(b.hi) - 1 if b.hi_open else math.floor(b.hi)
    if lo is None or hi is None:
        if not wild:
            raise UnboundedField(
                f"{where}: int with no "
                f"{'lower' if lo is None else 'upper'} bound in the model. "
                f"Give its domain in overrides={{'{where}': ...}}."
            )
        if lo is None and hi is None:
            lo, hi = -WIDE_INT, WIDE_INT
        elif lo is None:
            lo = hi - WIDE_INT
        else:
            hi = lo + WIDE_INT
        # A field the model does not bound is where zero and minus one get
        # through, so a wild draw goes there on purpose as well as far out.
        near = [v for v in (0, 1, -1, 2, -2) if lo <= v <= hi] or [lo]
        return st.one_of(st.sampled_from(near), st.integers(lo, hi))
    return st.integers(lo, hi)


def _float_strategy(b: _Bounds, where: str, wild: bool) -> st.SearchStrategy[float]:
    lo, hi = b.lo, b.hi
    if lo is None or hi is None:
        if not wild:
            raise UnboundedField(
                f"{where}: float with no "
                f"{'lower' if lo is None else 'upper'} bound in the model. "
                f"Give its domain in overrides={{'{where}': ...}}."
            )
        if lo is None and hi is None:
            lo, hi = -WIDE_FLOAT, WIDE_FLOAT
        elif lo is None:
            lo = hi - WIDE_FLOAT
        else:
            hi = lo + WIDE_FLOAT
        near = [v for v in (0.0, 1.0, -1.0, 0.5, -0.5) if lo <= v <= hi] or [float(lo)]
        return st.one_of(
            st.sampled_from(near),
            st.floats(float(lo), float(hi), allow_nan=False, allow_infinity=False),
        )
    return st.floats(
        float(lo), float(hi),
        allow_nan=False, allow_infinity=False,
        exclude_min=b.lo_open and b.lo is not None,
        exclude_max=b.hi_open and b.hi is not None,
    )


def _type_strategy(
    annotation: Any,
    metadata: Sequence[Any],
    where: str,
    overrides: Mapping[str, st.SearchStrategy[Any]],
    wild: bool,
) -> st.SearchStrategy[Any]:
    annotation, meta = _unwrap(annotation, metadata)
    inner, optional = _split_optional(annotation)
    if optional:
        return st.one_of(
            st.none(), _type_strategy(inner, meta, where, overrides, wild)
        )
    origin = typing.get_origin(annotation)
    b = _bounds(meta)
    if origin is typing.Literal:
        return st.sampled_from(list(typing.get_args(annotation)))
    if annotation is bool:
        return st.booleans()
    if annotation is int:
        return _int_strategy(b, where, wild)
    if annotation is float:
        return _float_strategy(b, where, wild)
    if isinstance(annotation, type) and issubclass(annotation, enum.Enum):
        return st.sampled_from(list(annotation))
    if _is_model(annotation):
        return model_strategy(annotation, overrides=overrides, wild=wild)
    if origin in (list, typing.List):
        (item,) = typing.get_args(annotation)
        return st.lists(
            _type_strategy(item, (), where + "[]", overrides, wild),
            min_size=b.min_len or 0,
            max_size=b.max_len if b.max_len is not None else 4,
        )
    raise UnboundedField(
        f"{where}: no strategy can be derived for {annotation!r}. "
        f"Give one in overrides={{'{where}': ...}}."
    )


def _build(
    model: type[BaseModel], parts: Mapping[str, st.SearchStrategy[Any]]
) -> st.SearchStrategy[Any]:
    """``model(**drawn)`` for exactly the fields in ``parts``.

    Not ``st.builds``: that reads the constructor's signature, which on a
    model with an alias generator lists the camelCase aliases, and it then
    invents a value for every required alias it was not handed. The invented
    ``atS`` wins over the ``at_s`` the strategy drew, and events land a
    billion ticks past the end of the run.
    """
    return st.fixed_dictionaries(dict(parts)).map(lambda drawn: model(**drawn))


def _field_key(model: type[BaseModel], name: str) -> str:
    return f"{model.__name__}.{name}"


def like(
    model: type[BaseModel], name: str, *, wild: bool = False
) -> st.SearchStrategy[Any]:
    """The strategy for one field, from that field's own bounds.

    An event that sets a field mid-run should stay inside the range the field
    has at the start: ``"set-inlet": {"value": like(Environment, "inlet_c")}``.
    """
    info = model.model_fields[name]
    return _type_strategy(
        info.annotation, info.metadata, _field_key(model, name), {}, wild
    )


def model_strategy(
    model: type[BaseModel],
    *,
    overrides: Mapping[str, st.SearchStrategy[Any]] | None = None,
    skip: Iterable[str] = (),
    wild: bool = False,
) -> st.SearchStrategy[Any]:
    """Instances of ``model`` drawn from the model's own field bounds.

    ``overrides`` maps ``"ClassName.field"`` to a strategy and applies at any
    depth. It is how a field with no bounds in the model gets its domain; with
    ``wild=True`` an override is ignored wherever the model itself would
    accept more, because the point of a wild draw is everything the model
    lets through. ``skip`` leaves fields at their defaults.

    Every instance is built through the model's constructor, so a strategy
    that could draw something the model refuses fails loudly at once.
    """
    overrides = overrides or {}
    skipped = set(skip)
    parts: dict[str, st.SearchStrategy[Any]] = {}
    for name, info in model.model_fields.items():
        if name in skipped:
            continue
        key = _field_key(model, name)
        if key in overrides and not wild:
            parts[name] = overrides[key]
            continue
        try:
            parts[name] = _type_strategy(
                info.annotation, info.metadata, key, overrides, wild
            )
        except UnboundedField:
            if wild and key in overrides:
                # A type nothing can be derived for (a dict, a str): the
                # override is all there is.
                parts[name] = overrides[key]
            else:
                raise
    return _build(model, parts)


# --- events and scenarios ---------------------------------------------------

def _literal_members(model: type[BaseModel], name: str) -> list[Any]:
    annotation, _ = _unwrap(model.model_fields[name].annotation, ())
    if typing.get_origin(annotation) is not typing.Literal:
        raise TypeError(f"{_field_key(model, name)} is not a Literal")
    return list(typing.get_args(annotation))


def _tick_strategy(horizon: int) -> st.SearchStrategy[int]:
    """When an event lands: weighted toward the edges nobody authors: tick
    zero, the last tick, and just past the end (never applied)."""
    return st.one_of(
        st.integers(0, horizon),
        st.sampled_from([0, horizon, max(horizon - 1, 0), horizon + 1]),
    )


def event_strategy(
    event_model: type[BaseModel],
    *,
    at: str,
    horizon: int,
    actions: Mapping[str, Mapping[str, st.SearchStrategy[Any]]],
    action_field: str = "action",
) -> st.SearchStrategy[Any]:
    """One timed event whose payload makes sense for its action.

    ``actions`` maps every member of the model's action ``Literal`` to the
    payload fields that action reads and a strategy for each. The mapping must
    cover the Literal exactly: an action added to a model with no entry here
    is an untested action, and that is an error, not a silent gap.
    """
    members = _literal_members(event_model, action_field)
    missing = sorted(set(members) - set(actions))
    extra = sorted(set(actions) - set(members))
    if missing or extra:
        raise ValueError(
            f"{event_model.__name__} actions out of step with the model: "
            f"missing {missing}, unknown {extra}"
        )
    per_action = [
        _build(event_model, {
            at: _tick_strategy(horizon),
            action_field: st.just(action),
            **dict(actions[action]),
        })
        for action in members
    ]
    return st.one_of(per_action)


def _wild_event_strategy(
    event_model: type[BaseModel],
    at: str,
    horizon: int,
    overrides: Mapping[str, st.SearchStrategy[Any]],
) -> st.SearchStrategy[Any]:
    parts: dict[str, st.SearchStrategy[Any]] = {at: _tick_strategy(horizon)}
    for name, info in event_model.model_fields.items():
        if name == at:
            continue
        parts[name] = _type_strategy(
            info.annotation, info.metadata, _field_key(event_model, name),
            overrides, True,
        )

    @st.composite
    def one(draw: Any) -> Any:
        drawn = {name: draw(s) for name, s in parts.items()}
        try:
            return event_model(**drawn)
        except ValidationError:
            # A validator ties the value to the action and refuses this pair: an
            # event without a value is what is left of it.
            optional = {n: None for n in drawn if event_model.model_fields[n].default is None}
            return event_model(**{**drawn, **optional})

    return one()


def scenarios(
    scenario_model: type[BaseModel],
    *,
    duration: str,
    max_ticks: int,
    event_model: type[BaseModel] | None = None,
    at: str | None = None,
    actions: Mapping[str, Mapping[str, st.SearchStrategy[Any]]] | None = None,
    overrides: Mapping[str, st.SearchStrategy[Any]] | None = None,
    events_field: str = "events",
    max_events: int = 5,
    wild: bool = False,
) -> st.SearchStrategy[Any]:
    """Scenarios the model accepts.

    The duration is drawn between the model's own minimum and ``max_ticks``
    (the model's maximum if that is smaller), which keeps a generated run to a
    few hundred ticks. Events land anywhere from tick zero to one past the
    end. Everything else comes from :func:`model_strategy`.

    ``wild=False`` (the default) is the in-domain draw: unbounded fields take
    the domains in ``overrides`` and each event's payload is the one
    ``actions`` gives its action. ``wild=True`` draws anything the model
    accepts.
    """
    overrides = overrides or {}
    info = scenario_model.model_fields[duration]
    b = _bounds(_unwrap(info.annotation, info.metadata)[1])
    if b.lo is None:
        raise UnboundedField(f"{_field_key(scenario_model, duration)} has no minimum")
    lo = int(b.lo)
    hi = max_ticks if b.hi is None else min(int(b.hi), max_ticks)
    if hi < lo:
        raise ValueError(
            f"max_ticks={max_ticks} is below the model's minimum duration {lo}"
        )
    has_events = events_field in scenario_model.model_fields
    if has_events and (event_model is None or at is None):
        raise ValueError("a scenario with events needs event_model= and at=")
    if has_events and not wild and actions is None:
        raise ValueError("an in-domain scenario with events needs actions=")
    rest = model_strategy(
        scenario_model,
        overrides=overrides,
        skip=[duration, events_field] if has_events else [duration],
        wild=wild,
    )

    @st.composite
    def build(draw: Any) -> Any:
        ticks = draw(st.integers(lo, hi))
        base = draw(rest)
        update: dict[str, Any] = {duration: ticks}
        if has_events:
            one = (
                _wild_event_strategy(event_model, at, ticks, overrides)
                if wild
                else event_strategy(
                    event_model, at=at, horizon=ticks, actions=actions
                )
            )
            # Non-empty first: a plain ``st.lists`` comes back empty for
            # nearly half of a run, and a scenario with no event is the one
            # somebody already authored.
            update[events_field] = draw(st.one_of(
                st.lists(one, min_size=1, max_size=max_events), st.just([]),
            ))
        # Through the constructor again, so the whole scenario is validated.
        return scenario_model(**{
            **{name: getattr(base, name) for name in type(base).model_fields},
            **update,
        })

    return build()


# --- invalid payloads -------------------------------------------------------

_NOT_A_NUMBER = st.sampled_from(["not-a-number", "", [], {"value": 1}])


def _break_leaf(
    annotation: Any, metadata: Sequence[Any]
) -> list[tuple[str, st.SearchStrategy[Any]]]:
    """Ways to make one leaf field invalid: ``(what, strategy for the value)``."""
    annotation, meta = _unwrap(annotation, metadata)
    inner, optional = _split_optional(annotation)
    if optional:
        return [
            (what, strat) for what, strat in _break_leaf(inner, meta)
            if what != "null"
        ]
    origin = typing.get_origin(annotation)
    b = _bounds(meta)
    out: list[tuple[str, st.SearchStrategy[Any]]] = []
    if origin is typing.Literal:
        members = set(typing.get_args(annotation))
        out.append((
            "a value outside the Literal",
            st.text(min_size=1, max_size=12).filter(lambda s: s not in members),
        ))
        out.append(("null", st.none()))
    elif annotation is bool:
        out.append(("a non-boolean", st.sampled_from(["maybe", 7, [], 0.5])))
        out.append(("null", st.none()))
    elif annotation in (int, float):
        if b.lo is not None:
            if annotation is int:
                top = math.ceil(b.lo) - (0 if b.lo_open else 1)
                out.append(("below the minimum", st.integers(top - 1000, top)))
            else:
                out.append((
                    "below the minimum",
                    st.floats(0.001, 1e6).map(lambda d, lo=b.lo: lo - max(d, abs(lo) * 1e-6)),
                ))
        if b.hi is not None:
            if annotation is int:
                bottom = math.floor(b.hi) + (0 if b.hi_open else 1)
                out.append(("above the maximum", st.integers(bottom, bottom + 1000)))
            else:
                out.append((
                    "above the maximum",
                    st.floats(0.001, 1e6).map(lambda d, hi=b.hi: hi + max(d, abs(hi) * 1e-6)),
                ))
        if annotation is int:
            out.append(("a fractional number for an int", st.sampled_from([0.5, 1.25, -3.75])))
        out.append(("a non-number", _NOT_A_NUMBER))
        out.append(("null", st.none()))
    return out


def _sites(
    model: type[BaseModel], payload: Any, path: tuple[Any, ...]
) -> Iterator[tuple[tuple[Any, ...], str, st.SearchStrategy[Any]]]:
    """Every place in ``payload`` that can be broken, by walking the model."""
    if not isinstance(payload, dict):
        return
    for name, info in model.model_fields.items():
        key = info.alias or name
        if key not in payload:
            key = name
        if key not in payload:
            continue
        here = path + (key,)
        annotation, meta = _unwrap(info.annotation, info.metadata)
        inner, _optional = _split_optional(annotation)
        value = payload[key]
        if _is_model(inner):
            if value is not None:
                yield from _sites(inner, value, here)
            yield here, "a string where an object belongs", st.just("not-an-object")
            continue
        if typing.get_origin(inner) in (list, typing.List):
            (item,) = typing.get_args(inner)
            yield here, "a number where a list belongs", st.just(3)
            if _is_model(item):
                for i, element in enumerate(value or []):
                    yield from _sites(item, element, here + (i,))
            continue
        for what, strat in _break_leaf(annotation, meta):
            yield here, what, strat


def _set_path(payload: Any, path: tuple[Any, ...], value: Any) -> None:
    for step in path[:-1]:
        payload = payload[step]
    payload[path[-1]] = value


def invalid_payloads(
    scenario_model: type[BaseModel],
    valid: st.SearchStrategy[Any],
) -> st.SearchStrategy[tuple[dict[str, Any], str]]:
    """Wire payloads with exactly one field broken, and what was broken.

    Starts from a valid scenario in its camelCase wire form, picks one place
    the model constrains and puts a value there that the constraint excludes.
    Everything else in the payload stays valid, so a rejection can only be
    for the field named in the label.
    """

    @st.composite
    def build(draw: Any) -> tuple[dict[str, Any], str]:
        # Drawn before the scenario and reduced modulo the number of sites:
        # ``sampled_from`` over a list built after a long draw lands on its
        # first entry more than half the time, which would spend most of the
        # budget breaking one field.
        pick = draw(st.integers(0, 2**16))
        payload = draw(valid).model_dump(mode="json", by_alias=True)
        sites = list(_sites(scenario_model, payload, ()))
        if not sites:
            raise UnboundedField(
                f"{scenario_model.__name__} constrains nothing that can be broken"
            )
        # Scrambled first, because Hypothesis favours small integers and the
        # first few sites would otherwise take most of the draws.
        path, what, strat = sites[(pick * 2654435761 % 2**32 >> 8) % len(sites)]
        bad = draw(strat)
        _set_path(payload, path, bad)
        label = f"{'.'.join(str(p) for p in path)} = {bad!r} ({what})"
        return payload, label

    return build()


def assert_rejected(
    scenario_model: type[BaseModel], payload: Mapping[str, Any], label: str
) -> None:
    """The model refuses the payload with a ``ValidationError``.

    Accepting it is a failure (the engine would then be run on it), and so is
    any other exception (a crash is not a validation error).
    """
    note(f"invalid payload: {label}")
    try:
        scenario_model.model_validate(payload)
    except ValidationError:
        return
    except Exception as exc:  # noqa: BLE001 - the point is to name it
        raise AssertionError(
            f"{label}: validation raised {type(exc).__name__}, not a "
            f"ValidationError: {exc}"
        ) from exc
    raise AssertionError(f"{label}: the model accepted an invalid scenario")


def assert_http_rejects(
    client: Any, path: str, payload: Mapping[str, Any], label: str
) -> None:
    """The HTTP edge answers an invalid scenario with 422, never a 500."""
    note(f"invalid payload: {label}")
    response = client.post(path, json=payload)
    assert response.status_code == 422, (
        f"{label}: POST {path} answered {response.status_code}, expected 422"
    )


# --- per-tick checks --------------------------------------------------------

def describe(scenario: BaseModel) -> None:
    """Attach the scenario's wire JSON to a Hypothesis failure report, ready
    to paste into a regression fixture or a ``curl``."""
    note("scenario: " + scenario.model_dump_json(by_alias=True))


def numeric_leaves(state: Any) -> Iterator[tuple[str, float]]:
    """Every number on one trace state: fields, and the values of dict- and
    list-valued fields (reported under the field's name). Booleans are not
    numbers here."""
    for name, value in vars(state).items():
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            yield name, value
        elif isinstance(value, dict):
            for key, item in value.items():
                if isinstance(item, (int, float)) and not isinstance(item, bool):
                    yield f"{name}[{key!r}]", item
        elif isinstance(value, (list, tuple)):
            for i, item in enumerate(value):
                if isinstance(item, (int, float)) and not isinstance(item, bool):
                    yield f"{name}[{i}]", item


def _tick(state: Any, clock: str) -> Any:
    return getattr(state, clock, "?")


def assert_finite(trace: Sequence[Any], *, clock: str) -> None:
    """No NaN and no infinity anywhere in the trace."""
    for state in trace:
        for name, value in numeric_leaves(state):
            assert math.isfinite(value), (
                f"{clock}={_tick(state, clock)}: {name} is {value}"
            )


def assert_no_negatives(
    trace: Sequence[Any],
    *,
    clock: str,
    signed: Iterable[str] = (),
    tol: float = 0.0,
) -> None:
    """Every number on every tick is finite and not negative.

    ``signed`` names the fields that may legitimately go below zero (a
    temperature in Celsius, a margin, a signed error). The list is the
    test's statement of which quantities are physical amounts; everything
    not on it is checked.
    """
    allowed = set(signed)
    unknown = allowed - set(vars(trace[0])) if trace else set()
    assert not unknown, f"signed= names fields the state does not have: {sorted(unknown)}"
    for state in trace:
        for name, value in numeric_leaves(state):
            assert math.isfinite(value), (
                f"{clock}={_tick(state, clock)}: {name} is {value}"
            )
            if name.split("[", 1)[0] in allowed:
                continue
            assert value >= -tol, (
                f"{clock}={_tick(state, clock)}: {name} = {value} is negative"
            )


def assert_monotone(
    trace: Sequence[Any],
    fields: Iterable[str],
    *,
    clock: str,
    tol: float = 0.0,
) -> None:
    """Each named counter never goes down from one tick to the next."""
    names = list(fields)
    assert names, "assert_monotone needs at least one field"
    for prev, cur in zip(trace, trace[1:]):
        for name in names:
            before, after = getattr(prev, name), getattr(cur, name)
            assert after >= before - tol, (
                f"{clock}={_tick(cur, clock)}: {name} fell from {before} to {after}"
            )


def assert_tick_clock(
    trace: Sequence[Any], *, clock: str, duration: int, dt: int = 1
) -> None:
    """One state per tick: the clock starts at zero, advances by ``dt`` and
    ends at the scenario's duration."""
    expected = list(range(0, duration + 1, dt))
    got = [getattr(state, clock) for state in trace]
    assert got == expected, (
        f"{clock} runs {got[:3]}…{got[-3:]} over {len(got)} states; expected "
        f"0…{expected[-1]} in steps of {dt} ({len(expected)} states)"
    )


def assert_replays_identically(
    run: Callable[[Any], Any], scenario: BaseModel, first: Any = None
) -> Any:
    """The same scenario gives the same answer twice, down to the last bit.

    ``run`` returns whatever ``simulate`` returns; pydantic models compare by
    value, so a tuple of trace, log and summary compares whole. Pass the
    result of a run already made as ``first`` to pay for only one more.
    Returns the first result.
    """
    if first is None:
        first = run(scenario)
    second = run(scenario.model_copy(deep=True))
    assert first == second, "the engine gave two different answers for one scenario"
    return first


def assert_close(
    actual: float, expected: float, tol: float, what: str, *, at: Any = None
) -> None:
    """``actual`` equals ``expected`` within ``tol``, with a message that
    carries both sides and the residual."""
    assert abs(actual - expected) <= tol, (
        f"{'' if at is None else f'at {at}: '}{what}: {actual} vs {expected} "
        f"(off by {actual - expected:+.6g}, tolerance {tol})"
    )


# --- regression fixtures ----------------------------------------------------

def _regression_dir(test_file: str) -> pathlib.Path:
    return pathlib.Path(test_file).resolve().parent / "regressions"


def save_regression(
    test_file: str,
    name: str,
    scenario: BaseModel | Mapping[str, Any],
    *,
    prop: str,
    reason: str,
    found: str,
    xfail: bool,
) -> pathlib.Path:
    """Write a failing example to ``tests/regressions/<name>.json``.

    ``prop`` names the property it broke, ``reason`` says what goes wrong in
    one sentence, ``found`` is the date, and ``xfail`` says whether the engine
    still fails on it. A fixture with ``xfail: true`` is replayed under
    ``xfail(strict=True)``: the day the engine is fixed the replay passes,
    the strict mark fails, and whoever fixed it flips the flag to keep the
    example as an ordinary regression test.
    """
    payload = (
        scenario.model_dump(mode="json", by_alias=True)
        if isinstance(scenario, BaseModel)
        else dict(scenario)
    )
    directory = _regression_dir(test_file)
    directory.mkdir(exist_ok=True)
    out = directory / f"{name}.json"
    out.write_text(
        json.dumps(
            {
                "property": prop,
                "reason": reason,
                "found": found,
                "xfail": xfail,
                "scenario": payload,
            },
            indent=2,
        )
        + "\n"
    )
    return out


def known_failures(
    test_file: str, prop: str, scenario_model: type[BaseModel]
) -> Callable[[Any], Any]:
    """Decorator: run every still-failing fixture for ``prop`` as an explicit
    ``@example`` of a property, before anything is generated.

    A property marked ``xfail(strict=True)`` because of a known engine defect
    must fail every time, not only when the search happens to rediscover the
    defect. With the saved example pinned, it fails at once on that example,
    and the day the engine is fixed the search runs again in full.
    """
    from hypothesis import example

    saved = [
        json.loads(path.read_text())
        for path in sorted(_regression_dir(test_file).glob("*.json"))
    ]
    failing = [
        scenario_model.model_validate(d["scenario"])
        for d in saved
        if d["property"] == prop and d.get("xfail")
    ]

    def decorate(test: Any) -> Any:
        for scenario in failing:
            test = example(scenario)(test)
        return test

    return decorate


def regression_params(test_file: str, prop: str | None = None) -> list[Any]:
    """``pytest.param`` entries for the saved fixtures beside ``test_file``.

    Each parameter is the fixture's raw scenario payload (validate it with the
    app's own ``Scenario`` in the test). ``prop`` keeps only the fixtures
    saved for that property. With no fixtures the list holds one skipped
    placeholder, so the replay test shows up as skipped instead of vanishing.
    """
    import pytest

    params = []
    for path in sorted(_regression_dir(test_file).glob("*.json")):
        data = json.loads(path.read_text())
        if prop is not None and data["property"] != prop:
            continue
        marks = (
            [pytest.mark.xfail(strict=True, reason=data["reason"])]
            if data.get("xfail")
            else []
        )
        params.append(pytest.param(data["scenario"], id=path.stem, marks=marks))
    if not params:
        params.append(pytest.param(
            None, id="none-saved",
            marks=pytest.mark.skip(reason="no regression fixtures saved"),
        ))
    return params
