"""Ask the twin a question (future_enhancements/31). No test here touches the
network: the client is a recording double, or the feature is off."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import types

import pytest
from fastapi.testclient import TestClient

from twinkit import ask
from twinkit.api import make_app

REPO = pathlib.Path(__file__).resolve().parents[2]
PILOTS = ["DellPowerStore", "DellPowerEdgeR760", "DellIR7000"]

CONTENT = {
    "trace": [
        {"step": 0, "phase": "off", "label": "AC connected", "description": "Nothing runs yet.",
         "activeRegions": [], "powerWatts": 0},
        {"step": 1, "phase": "power", "label": "PSUs energize", "description": "The rails come up.",
         "activeRegions": ["psu-a"], "powerWatts": 60},
    ],
    "anatomy": {
        "name": "Toy array",
        "overview": "A toy.",
        "stats": [{"label": "Nodes", "value": "2"}],
        "regions": [{"id": "psu-a", "kind": "power", "label": "PSU A", "description": "A supply.",
                     "x": 1, "y": 2, "w": 3, "h": 4}],
        "sources": [{"label": "Toy spec sheet", "url": "https://example.com/spec"}],
    },
    "catalog": [{"id": "models", "name": "Model", "options": []}],
}
README = "Wattages and timings are illustrative."


def toy_context() -> ask.AskContext:
    return ask.build_context(twin="Toy", content=CONTENT, readme=README)


class FakeClient:
    """Stands in for ``anthropic.Anthropic``: records the one call it gets."""

    def __init__(self, text: str, stop_reason: str = "end_turn") -> None:
        self.calls: list[dict] = []
        self._text = text
        self._stop = stop_reason
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        return types.SimpleNamespace(
            stop_reason=self._stop,
            model=ask.MODEL,
            content=[
                types.SimpleNamespace(type="thinking", thinking=""),
                types.SimpleNamespace(type="text", text=self._text),
            ],
        )


def toy_app(**kwargs) -> TestClient:
    app = make_app(title="Toy", frontend_port=5999)
    ask.mount_ask(app, twin="Toy", content=lambda level: CONTENT, readme=README, **kwargs)
    return TestClient(app)


# ---- off unless a key is configured ---------------------------------------


def test_with_no_key_the_status_is_off_and_the_route_refuses(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client = toy_app()
    status = client.get("/api/ask/status")
    assert status.status_code == 200
    assert status.json() == {
        "enabled": False, "reason": "ANTHROPIC_API_KEY is not set", "model": None,
    }
    refused = client.post("/api/ask", json={"question": "Why?", "step": 1, "level": 3})
    assert refused.status_code == 503
    assert "ANTHROPIC_API_KEY" in refused.json()["detail"]


def test_an_empty_key_is_no_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "   ")
    assert ask.availability()[0] is False


def test_the_status_never_carries_the_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-not-a-real-key")
    monkeypatch.setitem(__import__("sys").modules, "anthropic", types.ModuleType("anthropic"))
    payload = ask.status_payload()
    assert payload["enabled"] is True and payload["model"] == ask.MODEL
    assert "sk-ant" not in json.dumps(payload)


@pytest.mark.parametrize("twin", PILOTS)
def test_each_pilot_is_off_with_no_key(twin):
    """The real app of each pilot, through its own .venv, with the key unset."""
    backend = REPO / twin / "backend"
    python = backend / ".venv" / "bin" / "python"
    if not python.exists():
        pytest.skip(f"{twin} has no .venv")
    code = (
        "import json\n"
        "from fastapi.testclient import TestClient\n"
        "from app.main import app\n"
        "c = TestClient(app)\n"
        "s = c.get('/api/ask/status')\n"
        "p = c.post('/api/ask', json={'question': 'Why?', 'step': 1, 'level': 3})\n"
        "print(json.dumps([s.status_code, s.json(), p.status_code]))\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    env["PYTHONPATH"] = f"{backend}{os.pathsep}{REPO}"
    out = subprocess.run(
        [str(python), "-c", code], cwd=backend, env=env, capture_output=True, text=True, timeout=120,
    )
    assert out.returncode == 0, out.stderr
    status_code, status, post_code = json.loads(out.stdout.strip().splitlines()[-1])
    assert status_code == 200 and status["enabled"] is False
    assert post_code == 503


def test_the_post_route_declares_no_pydantic_body():
    """A pydantic body would make the static build bundle a Python engine for
    a narrative twin (docs/STATIC_HOSTING.md). The body is a plain object."""
    from twinkit.static_dispatch import api_routes, route_params

    app = make_app(title="Toy", frontend_port=5999)
    ask.mount_ask(app, twin="Toy", content=lambda level: CONTENT, readme=README)
    route = next(r for r in api_routes(app) if r.path == "/api/ask")
    assert all(p["kind"] != "body" for p in route_params(route).values())


# ---- the request holds twin content and the question, nothing else --------


def test_the_request_contains_only_twin_content_and_the_question():
    context = toy_context()
    request = ask.build_request(context, "Why is the counter zero?", step=1, level=2)
    assert set(request) == {
        "model", "max_tokens", "betas", "fallbacks", "thinking", "output_config", "system", "messages",
    }
    # Nothing that could identify the reader has a place to go.
    for forbidden in ("metadata", "user", "user_id", "user_profile_id", "extra_headers", "extra_body"):
        assert forbidden not in request
    assert request["model"] == ask.MODEL
    assert [block["text"] for block in request["system"]] == [ask.SYSTEM_PROMPT, context.text]
    assert request["messages"] == [
        {
            "role": "user",
            "content": 'The reader is on [step 1], "PSUs energize".\nReading level: 2.\n\n'
                       "Question: Why is the counter zero?",
        }
    ]


def test_the_route_sends_nothing_from_the_http_request(monkeypatch):
    """Headers, cookies and the client address never reach the model."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    fake = FakeClient("The rails come up [step 1].")
    client = toy_app(client_factory=lambda: fake)
    response = client.post(
        "/api/ask",
        json={"question": "What happens here?", "step": 1, "level": 3, "name": "Reader Name"},
        headers={"User-Agent": "marker-agent", "Cookie": "session=marker-cookie", "X-User": "marker-user"},
    )
    assert response.status_code == 200
    (sent,) = fake.calls
    wire = json.dumps(sent)
    for marker in ("marker-agent", "marker-cookie", "marker-user", "Reader Name", "testclient"):
        assert marker not in wire
    assert "What happens here?" in wire


def test_the_context_is_deterministic_and_drops_geometry():
    first, second = toy_context(), toy_context()
    assert first.text == second.text
    assert first.step_ids == (0, 1)
    assert first.source_ids == ("anatomy", "catalog", "readme", "src-1")
    assert '<step id="1" phase="power" label="PSUs energize">' in first.text
    assert "powerWatts=60" in first.text and README in first.text
    assert '"x"' not in first.text and "x=1" not in first.text


def test_a_question_must_be_a_short_string():
    context = toy_context()
    for bad in ("", "   ", None, 7, "x" * (ask.MAX_QUESTION_CHARS + 1)):
        with pytest.raises(ask.AskError) as err:
            ask.build_request(context, bad)
        assert err.value.status_code == 422
    with pytest.raises(ask.AskError):
        ask.build_request(context, "Why?", step=99)


# ---- the rules are in the prompt ------------------------------------------


def test_the_prompt_carries_the_citation_rule():
    prompt = ask.SYSTEM_PROMPT
    assert "Every answer must cite what it rests on" in prompt
    assert "[step 4]" in prompt and "[source: src-2]" in prompt
    assert "never invent a step id or a source id" in prompt
    assert "Answer only from that content" in prompt


def test_the_prompt_carries_the_illustrative_labelling_rule():
    prompt = ask.SYSTEM_PROMPT
    assert "say in the same sentence that it is illustrative" in prompt
    assert "Never present an illustrative figure as a product specification" in prompt
    # And the content itself marks the trace figures and carries the README.
    assert "figures (illustrative unless a source states them)" in toy_context().text


# ---- the answer is checked ------------------------------------------------


def test_a_mocked_answer_citing_a_missing_step_is_flagged():
    fake = FakeClient("The pool assembles here [step 9], after the rails [step 1].")
    result = ask.answer_question(toy_context(), "When does the pool assemble?", client=fake)
    assert result["citations"]["steps"] == [1]
    assert {"code": "unknown_step", "detail": "step 9 is not in this trace"} in result["flags"]
    assert result["stepLabels"] == {"1": "PSUs energize"}


def test_a_good_answer_has_no_flags():
    fake = FakeClient(
        "The supplies draw 60 W here, an illustrative figure [step 1]. "
        "The supply is described in the anatomy [source: anatomy]."
    )
    result = ask.answer_question(toy_context(), "How much power?", step=1, client=fake)
    assert result["flags"] == []
    assert result["citations"] == {"steps": [1], "sources": ["anatomy"]}


def test_missing_and_invented_citations_are_flagged():
    context = toy_context()
    codes = lambda text: [f["code"] for f in ask.check_answer(text, context)["flags"]]  # noqa: E731
    assert codes("The rails come up.") == ["no_citation"]
    assert codes("See the manual [source: src-7].") == ["unknown_source", "no_citation"]
    assert codes("Both steps matter [steps 0, 1].") == []
    assert codes("It draws 60 W [step 1].") == ["unlabelled_figure"]
    assert codes("It draws 60 W, which is illustrative [step 1].") == []
    assert codes("It draws 60 W per the spec sheet [source: src-1].") == []


def test_a_refusal_or_an_empty_answer_is_an_error_not_an_answer():
    for fake in (FakeClient("anything", stop_reason="refusal"), FakeClient("   ")):
        with pytest.raises(ask.AskError) as err:
            ask.answer_question(toy_context(), "Why?", client=fake)
        assert err.value.status_code == 502


def test_a_bad_body_is_a_422(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client = toy_app(client_factory=lambda: FakeClient("Fine [step 0]."))
    assert client.post("/api/ask", json={"question": "Why?", "level": 9}).status_code == 422
    assert client.post("/api/ask", json={"question": "Why?", "step": "one"}).status_code == 422
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/ask", json={"question": "Why?", "step": 0}).status_code == 200
