"""DCI-060: every number an "Ask the twin" answer quotes is looked up in the
step or source its sentence cites. Nothing here calls a model: the answers
are written by hand (``ask_answers_synthetic.json`` says so) and the check is
deterministic."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

import pytest

from twinkit import ask
from twinkit.ask_numbers import (
    Figure,
    figures_from_value,
    ground_answer,
    matches,
    read_quantities,
    split_sentences,
    summarise,
    unit_for_key,
)
from twinkit.tests import test_ask as base

REPO = pathlib.Path(__file__).resolve().parents[2]
ANSWERS = pathlib.Path(__file__).with_name("ask_answers_synthetic.json")

#: Steps 5 to 7 of DellIR7000's default trace, numeric fields only, with step
#: 7's description. `test_the_worked_example_on_the_real_trace` checks this
#: copy against the engine.
IR7000_STEPS = {
    5: {"itLoadWatts": 60000, "liquidWatts": 55000, "airWatts": 5000, "flowLpm": 90,
        "elapsedSeconds": 3000, "cycleCost": 1},
    6: {"itLoadWatts": 150000, "liquidWatts": 137000, "airWatts": 13000, "flowLpm": 225,
        "elapsedSeconds": 3600, "cycleCost": 2},
    7: {"itLoadWatts": 264000, "liquidWatts": 240000, "airWatts": 24000, "flowLpm": 395,
        "elapsedSeconds": 4200, "cycleCost": 1},
}
WORKED_EXAMPLE = (
    "At full load the rack carries 264 kW [step 7]. About 91 % of it leaves "
    "through the liquid loop [step 7]. The rear door takes 26 kW of air heat "
    "[step 7]. The pumps reach 395 L/min as the load arrives [step 5]."
)


def context_of(steps: dict[int, dict], **extra) -> ask.AskContext:
    trace = [
        {"step": sid, "phase": "p", "label": fields.get("label", f"Stage {chr(97 + i)}"),
         "description": fields.get("description", ""), "activeRegions": [],
         **{k: v for k, v in fields.items() if k not in ("label", "description")}}
        for i, (sid, fields) in enumerate(steps.items())
    ]
    content = {"trace": trace, "anatomy": extra.get("anatomy", {}), "catalog": extra.get("catalog", [])}
    return ask.build_context(twin="T", content=content, readme=extra.get("readme", ""))


def statuses(answer: str, context: ask.AskContext) -> list[tuple[str, str]]:
    return [(row["text"], row["status"]) for row in ground_answer(answer, context)]


def codes(answer: str, context: ask.AskContext) -> list[str]:
    return [flag["code"] for flag in ask.check_answer(answer, context)["flags"]]


# ---- the worked example ---------------------------------------------------


def assert_worked_example(result: dict) -> None:
    figures = {row["text"]: row for row in result["figures"]}
    assert list(figures) == ["264 kW", "91 %", "26 kW", "395 L/min"]
    assert figures["264 kW"]["status"] == "grounded"
    assert figures["264 kW"]["key"] == "itLoadWatts" and figures["264 kW"]["step"] == 7
    assert figures["91 %"]["status"] == "derived"
    assert figures["91 %"]["key"] == "100 × liquidWatts (step 7) / itLoadWatts (step 7)"
    assert figures["26 kW"]["status"] == "figure_not_in_cited_step"
    assert figures["395 L/min"]["status"] == "figure_in_other_step"
    assert figures["395 L/min"]["step"] == 7 and figures["395 L/min"]["key"] == "flowLpm"
    grounding = [f for f in result["flags"] if f["code"].startswith("figure_")]
    assert grounding == [
        {"code": "figure_not_in_cited_step",
         "detail": '"26 kW" is not in step 7, nor anywhere else in this twin\'s content'},
        {"code": "figure_in_other_step",
         "detail": '"395 L/min" is not in step 5; step 7 has it (flowLpm)'},
    ]


def test_the_worked_example_classifies_as_the_spec_states():
    assert_worked_example(ask.check_answer(WORKED_EXAMPLE, context_of(IR7000_STEPS)))


def test_the_worked_example_on_the_real_trace():
    """DellIR7000's own app, through its own .venv: the real trace, anatomy,
    catalog and README, and the copy above checked against the engine."""
    backend = REPO / "DellIR7000" / "backend"
    python = backend / ".venv" / "bin" / "python"
    if not python.exists():
        pytest.skip("DellIR7000 has no .venv")
    code = (
        "import json, sys\n"
        "import app.main\n"
        "from twinkit import ask\n"
        "from twinkit.static_dispatch import encode\n"
        "mounted = ask.MOUNTED['DellIR7000']\n"
        "trace = encode(dict(mounted.content(3)))['trace']\n"
        "result = ask.check_answer(sys.argv[1], mounted.context(3))\n"
        "print(json.dumps({'trace': trace, 'result': result}))\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    env["PYTHONPATH"] = f"{backend}{os.pathsep}{REPO}"
    out = subprocess.run(
        [str(python), "-c", code, WORKED_EXAMPLE], cwd=backend, env=env,
        capture_output=True, text=True, timeout=120,
    )
    assert out.returncode == 0, out.stderr
    payload = json.loads(out.stdout.strip().splitlines()[-1])
    by_step = {state["step"]: state for state in payload["trace"]}
    for sid, fields in IR7000_STEPS.items():
        assert {key: by_step[sid][key] for key in fields} == fields
    assert_worked_example(payload["result"])


# ---- the prompt is untouched ----------------------------------------------

TOY_PROMPT = (
    '<twin id="Toy" name="Toy array">\n\n<trace>\n<step id="0" phase="off" label="AC connected">\n'
    "Nothing runs yet.\nfigures (illustrative unless a source states them): powerWatts=0\n</step>\n"
    '<step id="1" phase="power" label="PSUs energize">\nThe rails come up.\n'
    "figures (illustrative unless a source states them): powerWatts=60\nregions doing work: psu-a\n"
    '</step>\n</trace>\n\n<section id="anatomy">\nname: Toy array\noverview: A toy.\nstat: Nodes = 2\n'
    '<region id="psu-a" kind="power" label="PSU A">A supply.</region>\n</section>\n\n'
    '<section id="catalog">\n[{"id": "models", "name": "Model", "options": []}]\n</section>\n\n'
    '<sources>\n<source id="src-1" label="Toy spec sheet" url="https://example.com/spec"/>\n</sources>\n\n'
    '<section id="readme">\nProvenance notes from the twin\'s README. A figure is sourced only if these '
    "notes or a listed source state it; every other figure in the trace is illustrative.\n"
    "Wattages and timings are illustrative.\n</section>\n\n</twin>"
)


def test_the_prompt_bytes_are_what_they_were_before_figures_were_kept():
    """Recorded from `build_context` at the commit before DCI-060. Keeping
    the figures as data must not move a byte of what is sent."""
    context = base.toy_context()
    assert context.text == TOY_PROMPT
    assert context.step_figures == {
        0: (Figure("powerWatts", 0.0, "W"),),
        1: (Figure("powerWatts", 60.0, "W"),),
    }
    assert context.source_figures["anatomy"] == (Figure("stat: Nodes", 2.0, None),)
    assert "src-1" not in context.source_figures


def test_no_number_flag_fires_on_the_existing_answer_fixtures():
    context = base.toy_context()
    for answer in (
        "The pool assembles here [step 9], after the rails [step 1].",
        "The supplies draw 60 W here, an illustrative figure [step 1]. "
        "The supply is described in the anatomy [source: anatomy].",
        "The rails come up.",
        "See the manual [source: src-7].",
        "Both steps matter [steps 0, 1].",
        "It draws 60 W [step 1].",
        "It draws 60 W, which is illustrative [step 1].",
        "It draws 60 W per the spec sheet [source: src-1].",
        "The rails come up [step 1].",
        "Fine [step 0].",
    ):
        assert not [c for c in codes(answer, context) if c.startswith("figure_")], answer


def test_the_response_carries_the_figures():
    fake = base.FakeClient("It draws 61 W, an illustrative figure [step 1].")
    result = ask.answer_question(base.toy_context(), "How much power?", client=fake)
    assert result["figures"] == [
        {"text": "61 W", "start": 9, "end": 13, "status": "figure_not_in_cited_step", "cited": ["step 1"]}
    ]
    assert result["flags"] == [
        {"code": "figure_not_in_cited_step",
         "detail": '"61 W" is not in step 1, nor anywhere else in this twin\'s content'}
    ]


# ---- units ----------------------------------------------------------------


@pytest.mark.parametrize(
    "key, expected",
    [
        ("itLoadWatts", ("W", 1.0)), ("busW", ("W", 1.0)), ("loadKw", ("W", 1e3)), ("siteMW", ("W", 1e6)),
        ("elapsedSeconds", ("s", 1.0)), ("holdS", ("s", 1.0)), ("latencyMs", ("s", 1e-3)),
        ("runtimeHours", ("s", 3600.0)), ("runtimeH", ("s", 3600.0)), ("flowLpm", ("L/min", 1.0)),
        ("fanPercent", ("%", 1.0)), ("dutyPct", ("%", 1.0)), ("inletC", ("°C", 1.0)),
        ("poolGb", ("GB", 1.0)), ("rawTb", ("GB", 1e3)), ("railVolts", ("V", 1.0)), ("busV", ("V", 1.0)),
        ("shelfAmps", ("A", 1.0)), ("busA", ("A", 1.0)),
        ("cycleCost", None), ("phaseA", None), ("nodeC", None), ("s", None), ("gpus", None),
    ],
)
def test_the_suffix_table(key, expected):
    assert unit_for_key(key) == expected


def test_trace_fields_are_kept_in_the_base_unit():
    assert figures_from_value("loadKw", 19.21) == (Figure("loadKw", 19210.0, "W"),)
    assert figures_from_value("latencyMs", 250) == (Figure("latencyMs", 0.25, "s"),)
    assert figures_from_value("rawTb", [1, 2]) == (Figure("rawTb", 1000.0, "GB"), Figure("rawTb", 2000.0, "GB"))
    assert figures_from_value("ready", True) == ()
    assert figures_from_value("note", "holds 30 to 40 °C") == (
        Figure("note", 30.0, "°C"), Figure("note", 40.0, "°C"),
    )
    assert figures_from_value("pool", {"usedGb": 5, "nodes": 3}) == (
        Figure("usedGb", 5.0, "GB"), Figure("nodes", 3.0, None),
    )


@pytest.mark.parametrize(
    "quote, fields",
    [
        ("264000 W", {"loadWatts": 264000}), ("264 kW", {"loadWatts": 264000}),
        ("0.264 MW", {"loadWatts": 264000}), ("264,000 watts", {"loadWatts": 264000}),
        ("264 kilowatts", {"loadWatts": 264000}), ("1.39 kW", {"maxKw": 1.39}),
        ("250 ms", {"waitSeconds": 0.25}), ("0.25 s", {"waitMs": 250}),
        ("90 seconds", {"waitSeconds": 90}), ("1.5 minutes", {"waitSeconds": 90}),
        ("70 minutes", {"elapsedSeconds": 4200}), ("2 hours", {"elapsedSeconds": 7200}),
        ("2 h", {"elapsedSeconds": 7200}), ("120 min", {"runtimeHours": 2}),
        ("2 TB", {"poolGb": 2000}), ("2,000 GB", {"poolTb": 2}), ("2.3 TB", {"hbmGb": 2304}),
        ("395 lpm", {"flowLpm": 395}), ("395 liters per minute", {"flowLpm": 395}),
        ("45 °C", {"inletC": 45}), ("45 degrees Celsius", {"inletC": 45}),
        ("54 volts", {"busV": 54}), ("1,250 A", {"busAmps": 1250}), ("40 percent", {"fanPercent": 40}),
        ("72", {"gpuCount": 72}), ("72 GPUs", {"gpuCount": 72}), ("40 Gbps", {"linkGbps": 40}),
    ],
)
def test_a_quote_in_another_unit_of_the_same_kind_is_grounded(quote, fields):
    context = context_of({1: fields})
    assert statuses(f"It reads {quote} here [step 1].", context) == [(quote.split(" GPUs")[0].split(" Gbps")[0], "grounded")]


@pytest.mark.parametrize(
    "quote, fields",
    [
        ("395 kW", {"flowLpm": 395}),  # W against L/min never matches
        ("395 L/min", {"loadWatts": 395}),
        ("45 °C", {"fanPercent": 45}),
        ("2 TB", {"poolGb": 2}),
        ("264 W", {"loadKw": 264}),
        ("70 seconds", {"elapsedSeconds": 4200}),
    ],
)
def test_a_unit_that_cannot_convert_never_matches(quote, fields):
    context = context_of({1: fields})
    assert statuses(f"It reads {quote} here [step 1].", context) == [(quote, "figure_not_in_cited_step")]


def test_a_field_with_no_unit_suffix_is_matched_on_value_alone():
    context = context_of({1: {"budget": 395, "utilization": 0.83}})
    assert statuses("The budget is 395 W [step 1].", context) == [("395 W", "grounded")]
    assert statuses("It runs 83 % busy [step 1].", context) == [("83 %", "grounded")]
    assert statuses("It runs 0.83 busy [step 1].", context) == [("0.83", "grounded")]


# ---- the rounding and hedge windows ---------------------------------------


@pytest.mark.parametrize(
    "quote, grounded",
    [
        ("19 kW", True), ("19.2 kW", True), ("19.21 kW", True), ("19.3 kW", False), ("19.1 kW", False),
        ("20 kW", False), ("18 kW", False), ("19,210 W", True), ("19,211 W", False),
        # 19.5 kW is half a unit from both neighbours: the edge is inside.
    ],
)
def test_exact_within_rounding(quote, grounded):
    context = context_of({1: {"loadWatts": 19210}})
    expected = "grounded" if grounded else "figure_not_in_cited_step"
    assert statuses(f"The load is {quote} [step 1].", context) == [(quote, expected)]


def test_the_rounding_edge_is_inside_the_window():
    q = read_quantities("19 kW")[0]
    assert matches(q, Figure("x", 19500.0, "W")) and matches(q, Figure("x", 18500.0, "W"))
    assert not matches(q, Figure("x", 19501.0, "W")) and not matches(q, Figure("x", 18499.0, "W"))
    q = read_quantities("19.2 kW")[0]
    assert matches(q, Figure("x", 19250.0, "W")) and not matches(q, Figure("x", 19251.0, "W"))


@pytest.mark.parametrize("hedge", ["about", "roughly", "around", "nearly", "~", "approximately", "About"])
def test_a_hedge_widens_the_window_to_two_percent(hedge):
    context = context_of({1: {"loadWatts": 255000}, 2: {"loadWatts": 254000}})
    gap = "" if hedge == "~" else " "
    # 250 kW hedged: 2 % is 5 kW, so 255,000 W is on the edge and inside.
    assert statuses(f"The load is {hedge}{gap}250 kW [step 1].", context) == [("250 kW", "grounded")]
    assert statuses("The load is 250 kW [step 1].", context)[0][1] != "grounded"
    q = read_quantities(f"{hedge}{gap}250 kW")[0]
    assert q.hedged
    assert matches(q, Figure("x", 245000.0, "W")) and not matches(q, Figure("x", 255001.0, "W"))


def test_a_hedge_never_narrows_the_rounding_window():
    q = read_quantities("about 4 kW")[0]  # 2 % of 4 is 0.08; rounding gives 0.5
    assert matches(q, Figure("x", 4400.0, "W"))


# ---- derived --------------------------------------------------------------


@pytest.mark.parametrize(
    "sentence, text, how",
    [
        ("The rest, 24 kW, goes to air [step 7].", "24 kW", None),  # grounded, not derived
        ("That leaves 204 kW more than before [steps 5, 7].", "204 kW",
         "itLoadWatts (step 7) − itLoadWatts (step 5)"),
        ("The two paths together carry 264,000 W [step 7].", "264,000 W", None),
        ("Liquid and air at the first tranche sum to 60 kW [step 5].", "60 kW", None),
        ("About 9 % leaves in air [step 7].", "9 %", "100 × airWatts (step 7) / itLoadWatts (step 7)"),
        ("Liquid carries 10 times what air does [step 7].", "10", "liquidWatts (step 7) / airWatts (step 7)"),
        ("The load is 4.4 times the first tranche [steps 5, 7].", "4.4",
         "itLoadWatts (step 7) / itLoadWatts (step 5)"),
        ("Flow rose by 305 L/min [steps 5, 7].", "305 L/min", "flowLpm (step 7) − flowLpm (step 5)"),
        ("This stage lasts 10 minutes [step 7].", "10 minutes",
         "elapsedSeconds (step 7) − elapsedSeconds (step 6)"),
    ],
)
def test_derived_pairs(sentence, text, how):
    (row,) = ground_answer(sentence, context_of(IR7000_STEPS))
    assert row["text"] == text
    if how is None:
        assert row["status"] == "grounded"
    else:
        assert (row["status"], row["key"]) == ("derived", how)
        assert not ask.check_answer(sentence, context_of(IR7000_STEPS))["flags"][1:]


def test_a_sum_of_two_cited_figures_is_derived():
    context = context_of({1: {"aWatts": 300, "bWatts": 450}})
    assert ground_answer("Together they draw 750 W [step 1].", context)[0]["key"] == "aWatts (step 1) + bWatts (step 1)"
    # Watts and litres per minute are never added.
    context = context_of({1: {"aWatts": 300, "flowLpm": 450}})
    assert statuses("Together they draw 750 W [step 1].", context) == [("750 W", "figure_not_in_cited_step")]


def test_a_derivation_needs_the_step_cited():
    # 204 kW is step 7 less step 5; citing only step 7 does not show it.
    context = context_of(IR7000_STEPS)
    assert statuses("That is 204 kW more [step 7].", context) == [("204 kW", "figure_not_in_cited_step")]


# ---- what the reader skips ------------------------------------------------


def test_years_step_numbers_names_and_list_markers_are_not_quantities():
    text = (
        "1. In 2024 the R760 and the 5200T shipped; see step 7 and steps 5 to 7 [steps 5, 7].\n"
        "2) The PG25 mix, DDR5 and src-2 are names, 5:1 is a ratio and 3/4 a fraction [source: src-2].\n"
        "The label \"Ramp to 264 kW\" is quoted. It takes 2U."
    )
    assert read_quantities(text, skip_labels=["Ramp to 264 kW"]) == []


def test_a_year_with_a_unit_and_a_number_with_a_separator_are_read():
    read = [(q.text, q.value, q.unit) for q in read_quantities("It draws 2000 W, or 2,024 in all, since 2021.")]
    assert read == [("2000 W", 2000.0, "W"), ("2,024", 2024.0, None)]


def test_thousands_separators_decimals_and_sentence_ends():
    text = "The rack holds 36,864 cores and 1,152 GB. It draws 19.2. Then 7."
    read = [(q.text, q.value, q.decimals, q.unit) for q in read_quantities(text)]
    assert read == [("36,864", 36864.0, 0, None), ("1,152 GB", 1152.0, 0, "GB"), ("19.2", 19.2, 1, None),
                    ("7", 7.0, 0, None)]
    assert [len(p) for p in split_sentences(text)] == [3]


def test_both_ends_of_a_range_are_read():
    for text in ("between 30 and 40 °C", "30 to 40 °C", "30–40 °C", "30-40 °C"):
        assert [(q.value, q.unit) for q in read_quantities(text)] == [(30.0, "°C"), (40.0, "°C")], text
    context = context_of({1: {"inletC": 30, "returnC": 40}})
    assert statuses("The loop runs between 30 and 41 °C [step 1].", context) == [
        ("30", "grounded"), ("41 °C", "figure_not_in_cited_step"),
    ]


def test_a_negative_number_and_a_hyphenated_unit():
    read = [(q.text, q.value, q.unit) for q in read_quantities("It holds -5 °C on a 25-minute hold.")]
    assert read == [("-5 °C", -5.0, "°C"), ("25-minute", 25.0, "s")]


# ---- which citation a sentence rests on -----------------------------------


def test_a_sentence_with_no_citation_borrows_the_next_one_in_the_paragraph():
    context = context_of(IR7000_STEPS)
    answer = "The rack carries 264 kW. Of that, 24 kW goes to air [step 7]."
    assert statuses(answer, context) == [("264 kW", "grounded"), ("24 kW", "grounded")]
    wrong = "The rack carries 265 kW. Of that, 24 kW goes to air [step 7]."
    assert statuses(wrong, context)[0] == ("265 kW", "figure_not_in_cited_step")


def test_borrowing_stops_at_the_paragraph_and_never_looks_back():
    context = context_of(IR7000_STEPS)
    answer = "Air takes 24 kW [step 7]. The rack carries 999 kW.\n\nFlow is 90 L/min [step 5]."
    assert statuses(answer, context) == [
        ("24 kW", "grounded"), ("999 kW", "unchecked"), ("90 L/min", "grounded"),
    ]


def test_a_citation_after_the_full_stop_stays_with_its_sentence():
    context = context_of(IR7000_STEPS)
    answer = "Flow is 90 L/min. [step 5] The rack then carries 264 kW. [step 7]"
    assert statuses(answer, context) == [("90 L/min", "grounded"), ("264 kW", "grounded")]


def test_an_illustrative_figure_with_nothing_cited_is_unchecked_not_flagged():
    context = context_of(IR7000_STEPS)
    answer = "A rack like this might draw 300 kW, an illustrative figure."
    result = ask.check_answer(answer, context)
    assert [(f["text"], f["status"]) for f in result["figures"]] == [("300 kW", "unchecked")]
    assert [f["code"] for f in result["flags"]] == ["no_citation"]


def test_a_listed_source_holds_no_text_so_its_figures_are_unchecked():
    context = context_of(
        IR7000_STEPS,
        anatomy={"sources": [{"label": "Spec sheet", "url": "https://example.com/s"}],
                 "stats": [{"label": "CDU", "value": "up to 160 kW"}]},
    )
    assert statuses("The sheet gives 480 kW [source: src-1].", context) == [("480 kW", "unchecked")]
    # A figure the cited step does hold is still found.
    assert statuses("It carries 264 kW per the sheet [step 7] [source: src-1].", context) == [
        ("264 kW", "grounded"),
    ]


def test_a_figure_in_a_section_the_sentence_did_not_cite():
    context = context_of(
        IR7000_STEPS,
        anatomy={"stats": [{"label": "CDU", "value": "up to 160 kW"}]},
        catalog=[{"id": "shelf", "ratedKw": 33}],
        readme="The 480 kW roadmap figure is Dell's.",
    )
    assert statuses("The CDU is rated to 160 kW [source: anatomy].", context) == [("160 kW", "grounded")]
    assert statuses("A shelf is 33 kW [source: catalog].", context) == [("33 kW", "grounded")]
    assert statuses("The roadmap says 480 kW [source: readme].", context) == [("480 kW", "grounded")]
    result = ask.check_answer("The CDU is rated to 160 kW [step 7].", context)
    assert result["figures"][0]["status"] == "figure_in_other_source"
    assert result["flags"][-1] == {
        "code": "figure_in_other_source",
        "detail": '"160 kW" is not in step 7; the anatomy section has it (stat: CDU)',
    }
    # A step is preferred to a section, and a section must agree on the kind of unit.
    assert statuses("Flow is 395 L/min [source: anatomy].", context) == [("395 L/min", "figure_in_other_step")]
    assert statuses("It moves 160 L/min [step 7].", context) == [("160 L/min", "figure_not_in_cited_step")]


def test_numbers_in_a_step_description_and_label_count():
    context = context_of({3: {"label": "Hold for 25 minutes", "description": "Flow settles near 80 liters per minute."}})
    assert statuses("Flow settles near 80 L/min [step 3].", context) == [("80 L/min", "grounded")]
    assert statuses("The hold is 25 minutes long [step 3].", context) == [("25 minutes", "grounded")]
    # The label quoted verbatim is a name, not a claim.
    assert statuses('This is "Hold for 25 minutes" [step 3].', context) == []


def test_the_check_is_deterministic_and_counts_add_up():
    context = context_of(IR7000_STEPS)
    first, second = ground_answer(WORKED_EXAMPLE, context), ground_answer(WORKED_EXAMPLE, context)
    assert first == second
    assert summarise(first) == {"quantities": 4, "grounded": 1, "derived": 1, "unchecked": 0, "flagged": 2}


# ---- the evaluation script ------------------------------------------------


def run_eval(*args: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    return subprocess.run(
        [sys.executable, str(REPO / "scripts" / "eval_ask.py"), *args],
        env=env, capture_output=True, text=True, timeout=300,
    )


needs_ir7000 = pytest.mark.skipif(
    not (REPO / "DellIR7000" / "backend" / ".venv" / "bin" / "python").exists(),
    reason="DellIR7000 has no .venv",
)


@needs_ir7000
def test_the_dry_run_needs_no_key_and_sends_nothing():
    out = run_eval("DellIR7000", "--dry-run")
    assert out.returncode == 2, out.stderr
    assert "DRY RUN: nothing was sent and nothing was evaluated." in out.stdout
    assert out.stdout.count("keys ['betas', 'fallbacks', 'max_tokens', 'messages', 'model', "
                            "'output_config', 'system', 'thinking']") == 4


def test_without_a_key_or_recorded_answers_nothing_runs():
    out = run_eval("DellIR7000")
    assert out.returncode == 2 and "NOT RUN: ANTHROPIC_API_KEY is not set" in out.stderr


@needs_ir7000
def test_recorded_answers_are_checked_with_no_key(tmp_path):
    kept = tmp_path / "out.json"
    out = run_eval("DellIR7000", "--answers", str(ANSWERS), "--json", str(kept))
    assert out.returncode == 0, out.stdout + out.stderr
    assert "nothing was sent to any model" in out.stdout
    assert "4 of 4 questions passed." in out.stdout
    assert "  numbers: 8 quantities read, 4 grounded, 2 derived, 0 unchecked, 2 flagged" in out.stdout
    assert 'flag figure_in_other_step: "395 L/min" is not in step 5; step 7 has it (flowLpm)' in out.stdout
    assert 'derived "25 minutes": elapsedSeconds (step 3) − elapsedSeconds (step 2)' in out.stdout

    strict = run_eval("DellIR7000", "--answers", str(ANSWERS), "--strict")
    assert strict.returncode == 1
    assert "3 of 4 questions passed (strict: no flags)." in strict.stdout

    # A results file from a run can be checked again as it stands.
    again = run_eval("DellIR7000", "--answers", str(kept))
    assert again.returncode == 0
    assert "8 quantities read, 4 grounded, 2 derived, 0 unchecked, 2 flagged" in again.stdout


def test_the_check_never_raises_on_arbitrary_text():
    import random

    context = context_of(IR7000_STEPS)
    rnd = random.Random(60)
    alphabet = "abc 0123456789.,-–%°CkWs[]:/\n~()stepource"
    for _ in range(2000):
        text = "".join(rnd.choice(alphabet) for _ in range(rnd.randint(0, 160)))
        for row in ask.check_answer(text, context)["figures"]:
            assert text[row["start"]:row["end"]] == row["text"]
