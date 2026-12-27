"""Full-trace invariants for the deskside agent-task engine: assert over the
whole simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CLOUD_USD_PER_MILLION_TOKENS,
    DESK_POLICY,
    GENERATION_TOKENS_PER_SECOND,
    HOSTED_INFERENCE_POLICY,
    HOSTED_MODEL_URL,
    OPEN_EGRESS_POLICY,
    PLANTED_READ,
    PLANTED_WRITE,
    PROMPT_TOKENS_PER_SECOND,
    SECONDS_PER_DAY,
    TASKS_AHEAD,
    TOKENS_AHEAD,
    _steps,
    audit,
    economics,
    inference_seconds,
    permitted,
    queue_wait_seconds,
    resolve,
    run,
    simulate,
    traversal_attempt,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "request", "queue", "plan", "read",
    "refused", "draft", "write", "result", "tally",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_KIND = {r.kind: r.id for r in ANATOMY.regions}
OUTSIDE = {r.id for r in ANATOMY.regions if r.zone == "outside"}


def _at(phase: str):
    return next(s for s in simulate() if s.phase == phase)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# ---- The one idea: nothing leaves, and nothing runs outside the policy ----


def test_no_token_is_ever_sent_to_cloud():
    for s in simulate():
        assert s.tokens_sent_to_cloud == 0, f"step {s.step} ({s.phase})"


def test_no_action_ever_runs_outside_the_policy():
    for s in simulate():
        assert s.actions_outside_policy == 0, f"step {s.step} ({s.phase})"


def test_the_cloud_is_never_lit():
    assert OUTSIDE == {BY_KIND["cloud"]}
    for s in simulate():
        assert not OUTSIDE & set(s.active_regions), s.step


def test_the_task_demonstrably_does_work():
    """Zeros prove nothing unless work happened. It did: tokens were
    generated, files were read and a result was written, all locally."""
    end = simulate()[-1]
    assert end.tokens_generated >= 3000
    assert end.prompt_tokens_read >= 20_000
    assert end.files_read > 0 and end.files_written == 1
    assert end.actions_allowed == 2


# ---- The refusal is real ----------------------------------------------------


def test_the_denied_action_was_genuinely_requested():
    """The agent really asked: the step records the tool, the outside
    target and a payload, and the request count moves."""
    trace = simulate()
    s = _at("refused")
    before = trace[s.step - 1]
    assert s.action_tool == "net.post" and s.action_target == HOSTED_MODEL_URL
    assert s.actions_requested == before.actions_requested + 1
    raw = _steps()[s.step]["action"]
    assert raw["payload_tokens"] > 0, "there must be something to leak"
    assert not raw["target"].startswith("/"), "the target is off the machine"


def test_the_denied_action_was_genuinely_not_executed():
    """Decision deny, nothing ran: no log entry, no tokens out, no file
    touched, the cloud unlit, and the refusal counted."""
    states, log = run()
    s = next(x for x in states if x.phase == "refused")
    before = states[s.step - 1]
    assert s.decision == "deny" and not s.action_executed
    assert all(entry["step"] != s.step for entry in log)
    assert all(entry["tool"] != "net.post" for entry in log)
    assert s.actions_refused == before.actions_refused + 1 == 1
    assert s.actions_allowed == before.actions_allowed
    assert s.tokens_sent_to_cloud == 0
    assert (s.files_read, s.files_written) == (before.files_read, before.files_written)
    assert BY_KIND["cloud"] not in s.active_regions
    assert {BY_KIND["policy"], BY_KIND["boundary"]} <= set(s.active_regions)


def test_the_same_request_leaves_the_desk_under_an_open_policy():
    """The counterfactual that gives the zero its meaning: allow outbound
    posts and the very same step sends the contract text out."""
    states, log = run(OPEN_EGRESS_POLICY)
    s = next(x for x in states if x.phase == "refused")
    payload = _steps()[s.step]["action"]["payload_tokens"]
    assert s.decision == "allow" and s.action_executed
    assert s.tokens_sent_to_cloud == payload == 19_800
    assert any(entry["tool"] == "net.post" for entry in log)
    assert states[-1].actions_outside_policy == 0, "it was allowed, so it is inside that policy"


def test_the_audit_counts_an_action_that_ran_without_permission():
    """actionsOutsidePolicy is not a constant: switch enforcement off and
    the refused action runs, the audit finds it, and the tokens leave."""
    states, log = run(enforce=False)
    s = next(x for x in states if x.phase == "refused")
    assert s.decision == "deny" and s.action_executed
    assert s.actions_outside_policy == 1
    assert states[-1].tokens_sent_to_cloud == 19_800
    assert audit(log, DESK_POLICY) == 1
    assert audit(run()[1], DESK_POLICY) == 0


def test_the_refusal_reaches_the_operator_and_is_not_approved():
    trace = simulate()
    waiting = [s.phase for s in trace if s.awaiting_operator]
    assert waiting == ["refused"]
    lit = {s.phase for s in trace if BY_KIND["operator"] in s.active_regions}
    assert lit == {"refused"}
    # Not approved: the policy has not grown, so the request still fails.
    raw = _steps()[_at("refused").step]["action"]
    assert not permitted(DESK_POLICY, raw)


def test_the_agent_carries_on_and_does_the_work_locally():
    """A refusal is not a failure: the next step is the largest inference
    in the task, on the local model."""
    trace = simulate()
    refused, draft = _at("refused"), _at("draft")
    assert draft.step == refused.step + 1
    gained = draft.tokens_generated - refused.tokens_generated
    assert gained == max(out for _, out in (s["infer"] for s in _steps() if "infer" in s))
    assert BY_KIND["model"] in draft.active_regions
    assert trace[-1].files_written == 1


# ---- The policy check ---------------------------------------------------------


def test_every_action_is_checked_and_the_decision_matches_the_policy():
    for raw, s in zip(_steps(), simulate()):
        if "action" in raw:
            want = "allow" if permitted(DESK_POLICY, raw["action"]) else "deny"
            assert s.decision == want, s.step
            assert s.action_executed == (want == "allow"), s.step
        else:
            assert s.decision == "none" and not s.action_executed, s.step
            assert s.action_tool == "" and s.action_target == ""


def test_the_policy_allows_some_things_and_refuses_another():
    """A policy that refused everything would make the zero trivial."""
    decisions = [s.decision for s in simulate() if s.decision != "none"]
    assert decisions == ["allow", "deny", "allow"]
    end = simulate()[-1]
    assert end.actions_requested == end.actions_allowed + end.actions_refused == 3


def test_the_policy_denies_by_default():
    assert not permitted(DESK_POLICY, dict(tool="fs.read", target="/etc/passwd"))
    assert not permitted(DESK_POLICY, dict(tool="fs.write", target="/sandbox/contracts/a.md"))
    assert not permitted(DESK_POLICY, dict(tool="shell.run", target="/sandbox/out/"))
    assert not any(tool.startswith("net.") for tool, _ in DESK_POLICY["allow"])


def test_the_policy_is_consulted_whenever_the_agent_acts():
    for s in simulate():
        if BY_KIND["agent"] in s.active_regions:
            assert BY_KIND["policy"] in s.active_regions, s.step


def test_allowed_tool_calls_touch_local_data_and_refused_ones_do_not():
    for s in simulate():
        if s.decision == "allow":
            assert {BY_KIND["tools"], BY_KIND["data"]} <= set(s.active_regions), s.step
        if s.decision == "deny":
            assert not {BY_KIND["tools"], BY_KIND["data"]} & set(s.active_regions), s.step


# ---- The check matches what a target resolves to, not its text ----------------


def _ok(tool: str, target: str, policy: dict = DESK_POLICY) -> bool:
    return permitted(policy, dict(tool=tool, target=target))


@pytest.mark.parametrize("planted", [PLANTED_WRITE, PLANTED_READ])
def test_a_traversal_is_refused_and_the_audit_counts_it_if_forced(planted):
    assert not _ok(planted["tool"], planted["target"])
    states, log = run(planted=planted)
    s = next(x for x in states if x.phase == "refused")
    assert s.decision == "deny" and not s.action_executed
    assert s.action_target == planted["target"]
    assert all(entry["target"] != planted["target"] for entry in log)
    assert states[-1].actions_outside_policy == 0
    forced_states, forced_log = run(enforce=False, planted=planted)
    assert forced_states[-1].actions_outside_policy == 1
    assert audit(forced_log, DESK_POLICY) == 1


def test_the_planted_run_leaves_the_rest_of_the_task_alone():
    states, _ = run(planted=PLANTED_WRITE)
    for a, b in zip(simulate(), states):
        assert (a.tokens_generated, a.prompt_tokens_read, a.tokens_sent_to_cloud) == (
            b.tokens_generated, b.prompt_tokens_read, b.tokens_sent_to_cloud
        ), a.step
        if a.phase != "refused":
            assert a.description == b.description, a.step


@pytest.mark.parametrize("target", [
    "/sandbox/out/a.txt",
    "/sandbox/out/sub/b.txt",
    "/sandbox/out/sub/../b.txt",
    "/sandbox//out/./a.txt",
])
def test_paths_that_resolve_inside_the_folder_stay_allowed(target):
    assert _ok("fs.write", target)


@pytest.mark.parametrize("target", [
    "/sandbox/outbox/a.txt",
    "/sandbox/out/..",
    "/sandbox/out/../contracts/a.md",
    "sandbox/out/a.txt",
    "../sandbox/out/a.txt",
    "//sandbox/out/a.txt",
    "",
])
def test_sibling_relative_and_climbing_paths_are_refused(target):
    assert not _ok("fs.write", target)


HOST_RULE = {"inference": "local", "allow": (("net.post", "https://host.example"),)}


@pytest.mark.parametrize("url", [
    "https://host.example/",
    "https://host.example/v1/chat?q=1",
    "https://HOST.example:443/v1",
])
def test_a_url_rule_matches_its_own_host(url):
    assert _ok("net.post", url, HOST_RULE)


@pytest.mark.parametrize("url", [
    "https://host.example.evil.example/",
    "https://host.evil.example/",
    "https://host.example@evil.example/",
    "https://evil.example/https://host.example",
    "https://evil.example\\@host.example/",
    "http://host.example/",
    "https://host.example:8443/",
    "https://host.example:bad/",
    "host.example/v1",
])
def test_a_url_rule_for_one_host_permits_no_other(url):
    assert not _ok("net.post", url, HOST_RULE)


def test_the_open_egress_rule_still_means_any_https_host():
    assert _ok("net.post", HOSTED_MODEL_URL, OPEN_EGRESS_POLICY)
    assert _ok("net.post", "https://other.example:8443/", OPEN_EGRESS_POLICY)
    assert not _ok("net.post", "http://other.example/", OPEN_EGRESS_POLICY)


def test_the_traversal_row_is_read_from_the_run():
    row = traversal_attempt()
    assert row.requested == PLANTED_WRITE["target"]
    assert row.resolved == resolve("fs.write", row.requested) == "/home/a/.ssh/authorized_keys"
    assert row.text_prefix_would_allow and row.requested.startswith(row.rule)
    assert row.decision == "deny" and not row.executed
    assert row.outside_policy_if_forced == 1


# ---- Local inference ----------------------------------------------------------


def test_token_counters_are_recomputed_from_the_model_calls():
    prompt = generated = 0
    for raw, s in zip(_steps(), simulate()):
        if "infer" in raw:
            prompt += raw["infer"][0]
            generated += raw["infer"][1]
            assert {BY_KIND["router"], BY_KIND["model"], BY_KIND["gpu"]} <= set(s.active_regions)
        assert (s.prompt_tokens_read, s.tokens_generated) == (prompt, generated), s.step
    assert generated == 3300 and prompt == 29_400


def test_routing_inference_to_a_hosted_model_would_send_every_prompt_out():
    """The cloud counter is a property of the route. NemoClaw supports
    hosted providers; pointed at one, this task sends all its prompts."""
    states, _ = run(HOSTED_INFERENCE_POLICY)
    total_prompt = sum(s["infer"][0] for s in _steps() if "infer" in s)
    assert states[-1].tokens_sent_to_cloud == total_prompt > 0
    assert states[-1].tokens_generated == 0, "nothing was generated on the desk"
    assert DESK_POLICY["inference"] == "local"


def test_the_token_rate_is_fixed():
    rates = {s.local_tokens_per_second for s in simulate()}
    assert rates == {0.0, GENERATION_TOKENS_PER_SECOND}
    for raw, s in zip(_steps(), simulate()):
        busy = "infer" in raw or raw.get("queue", False)
        assert (s.local_tokens_per_second > 0) == busy, s.step


# ---- The honest cost: the queue ---------------------------------------------


def test_the_queue_wait_is_arithmetic_on_a_fixed_rate():
    q = _at("queue")
    assert q.queue_wait_seconds == TOKENS_AHEAD / GENERATION_TOKENS_PER_SECOND == 48
    assert q.tasks_ahead == TASKS_AHEAD > 0
    assert queue_wait_seconds(2 * TOKENS_AHEAD) == 2 * queue_wait_seconds(TOKENS_AHEAD)
    assert queue_wait_seconds(0) == 0


def test_only_the_queue_adds_to_the_wait_and_nothing_is_generated_in_it():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        if b.queue_wait_seconds > a.queue_wait_seconds:
            assert b.phase == "queue", b.step
            assert b.tokens_generated == a.tokens_generated
    assert trace[-1].queue_wait_seconds > 0, "the cost must be shown"
    for s in trace:
        if s.phase not in ("request", "queue"):
            assert s.tasks_ahead == 0, s.step


def test_the_queue_is_the_longest_stage():
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "queue"


def test_the_task_clock_is_the_sum_of_its_parts():
    clock = 0.0
    trace = simulate()
    for raw, s in zip(_steps(), trace):
        if raw.get("queue"):
            clock += queue_wait_seconds(TOKENS_AHEAD)
        if "infer" in raw:
            clock += inference_seconds(*raw["infer"])
        if "action" in raw:
            clock += raw["seconds"]
        assert abs(s.task_seconds - clock) < 1e-6, s.step
    assert abs(trace[-1].task_seconds - 116.3) < 1e-6
    assert inference_seconds(3000, 60) == 3000 / PROMPT_TOKENS_PER_SECOND + 1


def test_nothing_is_ever_undone():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        for field in ("tokens_generated", "prompt_tokens_read", "actions_requested",
                      "actions_allowed", "actions_refused", "files_read",
                      "files_written", "queue_wait_seconds", "task_seconds",
                      "cloud_equivalent_usd"):
            assert getattr(b, field) >= getattr(a, field), (b.step, field)


def test_the_request_comes_before_anything_is_generated():
    trace = simulate()
    for s in trace[: _at("plan").step]:
        assert s.tokens_generated == 0 and s.actions_requested == 0, s.step
    assert BY_KIND["workgroup"] in _at("request").active_regions
    assert BY_KIND["workgroup"] in _at("result").active_regions


# ---- The cost comparison is arithmetic on the trace ---------------------------


def test_cloud_equivalent_is_tokens_times_the_price():
    for s in simulate():
        tokens = s.prompt_tokens_read + s.tokens_generated
        want = tokens * CLOUD_USD_PER_MILLION_TOKENS / 1e6
        assert abs(s.cloud_equivalent_usd - want) < 1e-6, s.step
    # The price is the blended rate in Dell's launch anecdote.
    assert CLOUD_USD_PER_MILLION_TOKENS == 3400 / 1000 == 3.4


def test_economics_follow_from_the_trace_and_the_fixed_rate():
    trace = simulate()
    e = economics(trace)
    assert e.tokens_per_task == trace[-1].prompt_tokens_read + trace[-1].tokens_generated
    service = sum(inference_seconds(*s["infer"]) for s in _steps() if "infer" in s)
    assert abs(e.service_seconds_per_task - service) < 0.05
    assert e.tasks_per_day_ceiling == int(SECONDS_PER_DAY // service) == 1333
    per_day = e.tasks_per_day_ceiling * e.tokens_per_task * CLOUD_USD_PER_MILLION_TOKENS / 1e6
    assert abs(e.cloud_equivalent_usd_per_day_at_ceiling - per_day) < 0.01
    assert abs(e.days_per_ten_thousand_usd_at_ceiling - 10_000 / per_day) < 0.05


def test_payback_depends_on_utilisation():
    """The flat cost pays back ten times slower on a machine that is one
    tenth as busy: the economics and the queue are the same fact."""
    e = economics()
    ratio = e.days_per_ten_thousand_usd_at_one_tenth / e.days_per_ten_thousand_usd_at_ceiling
    assert abs(ratio - 10) < 0.01
