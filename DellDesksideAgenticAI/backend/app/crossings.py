"""What would have crossed the edge of the desk (DCI-301).

Pure: the engine run three more times, and the totals. The trace reads zero
tokens sent on every step, and the engine computes that zero from where each
model call and each executed action went. This module publishes the other
runs' totals so the map can draw them beside the zero:

* ``OPEN_EGRESS_POLICY``: outbound posts allowed. The post the desk refuses
  runs, and its payload crosses.
* ``HOSTED_INFERENCE_POLICY``: the inference route points at a hosted model.
  Every prompt the model reads has to be sent to it.
* the desk's own policy with enforcement off, as a check that the audit has
  teeth: the refused post runs and is counted as one action outside policy.

Nothing here is a vendor's figure. The task, its token counts and the payload
size are the engine's illustrative ones. ``/api/agent`` is not changed.
"""

from __future__ import annotations

from pydantic import Field

from twinkit.models import CamelModel

from .engine import DESK_POLICY, HOSTED_INFERENCE_POLICY, OPEN_EGRESS_POLICY, run
from .leveling import L


class CounterfactualSend(CamelModel):
    """One other configuration, and what it would have sent to a hosted model."""

    policy_id: str
    # The configuration in words, for the label on the map.
    label: str
    # The same words cut into short lines that fit inside the band.
    lines: list[str] = Field(default_factory=list)
    tokens_sent: int = Field(ge=0)
    # The first step of that run on which a token crosses.
    first_step: int = Field(ge=0)
    # What the tokens are.
    what: str


class CrossingsResponse(CamelModel):
    """``GET /api/crossings``: the desk's zero and the two runs beside it."""

    # The desk as traced: what the local model read and wrote, and what left.
    desk_tokens_sent: int = Field(ge=0, le=0)
    desk_prompt_tokens_read: int = Field(ge=0)
    desk_tokens_generated: int = Field(ge=0)
    counterfactual_sent: list[CounterfactualSend]
    # The largest count drawn; the tally and the bands share this scale.
    scale_tokens: int = Field(gt=0)
    # Enforcement off, desk policy: the audit's own counterexample.
    unenforced_tokens_sent: int = Field(ge=0)
    unenforced_actions_outside_policy: int = Field(ge=0)
    explain_title: str
    explain: str


_LABELS = {
    "open-egress": (
        "if outbound posts were allowed",
        ["if outbound", "posts were", "allowed:"],
        "the payload of the post the desk refuses: the contract text",
    ),
    "hosted-inference": (
        "if inference were hosted",
        ["if inference", "were hosted:"],
        "every prompt token the model reads, sent to the hosted model",
    ),
}

EXPLAIN = L(
    standard=(
        "Under the desk's policy nothing is sent to a hosted model, so no "
        "solid mark crosses the edge of the desk on any step. The zero is "
        "computed, not typed in, and the two dashed bands are what the same "
        "task sends under two other configurations, drawn on the scale of "
        "the token bar beside the model. If outbound posts were allowed, the "
        "post that is refused here would run and its 19,800-token payload "
        "would cross. If the inference route pointed at a hosted model, all "
        "29,400 prompt tokens would cross, because a hosted model has to be "
        "sent a prompt to answer it. They are dashed and empty because "
        "neither happened. They appear from the refused step on, when the "
        "question of what would have left first comes up. The token counts "
        "are illustrative."
    ),
    novice=(
        "The line on the right is the edge of the desk. In this task nothing "
        "crosses it, which is why you never see a solid line or a filled "
        "shape going over. The two dashed outlines are not things that "
        "happened. They show how much would have gone out if the rules were "
        "set up differently. One shows the contract text the helper tried to "
        "send to an outside service and was stopped from sending. The other "
        "shows everything the AI model was given to read, which would all "
        "have to be sent away if the model lived on someone else's computer "
        "and not on this workstation. Each outline is as thick as the bar "
        "next to the model is long for the same number of tokens, so you can "
        "compare them by eye. The numbers are made-up examples."
    ),
    plain=(
        "Nothing is sent to a hosted model in this task, so nothing solid is "
        "drawn across the edge of the desk. The two dashed bands are the "
        "same task under different settings. With outbound posts allowed, "
        "the refused request would go through and carry 19,800 tokens of "
        "contract text out. With the model hosted elsewhere, all 29,400 "
        "tokens of prompt would have to be sent to it. The bands share a "
        "scale with the token bar beside the model, and they are empty "
        "because neither thing happened. Token counts are illustrative."
    ),
    technical=(
        "tokensSentToCloud is computed per step from the inference route "
        "and the execution log. The bands are engine.run under "
        "OPEN_EGRESS_POLICY (net.post to any https host allowed: the "
        "19,800-token payload crosses at the refused step) and "
        "HOSTED_INFERENCE_POLICY (route = hosted: 2,400 + 22,800 + 4,200 = "
        "29,400 prompt tokens cross at plan, draft and result). Band "
        "thickness and the tally's length use one tokens-per-unit scale. "
        "With enforcement off under the desk policy the post also runs, and "
        "the audit counts 1 action outside policy. Illustrative counts."
    ),
    expert=(
        "Zero is computed. Dashed: run(OPEN_EGRESS_POLICY) = 19,800 sent; "
        "run(HOSTED_INFERENCE_POLICY) = 29,400 sent. Same scale as the "
        "tally. Illustrative."
    ),
)


def _send(policy_id: str, policy: dict) -> CounterfactualSend:
    trace, _ = run(policy)
    label, lines, what = _LABELS[policy_id]
    return CounterfactualSend(
        policy_id=policy_id,
        label=label,
        lines=lines,
        tokens_sent=trace[-1].tokens_sent_to_cloud,
        first_step=next(s.step for s in trace if s.tokens_sent_to_cloud > 0),
        what=what,
    )


def crossings_response() -> CrossingsResponse:
    desk, _ = run(DESK_POLICY)
    sends = [
        _send("open-egress", OPEN_EGRESS_POLICY),
        _send("hosted-inference", HOSTED_INFERENCE_POLICY),
    ]
    forced, _ = run(DESK_POLICY, enforce=False)
    return CrossingsResponse(
        desk_tokens_sent=desk[-1].tokens_sent_to_cloud,
        desk_prompt_tokens_read=desk[-1].prompt_tokens_read,
        desk_tokens_generated=desk[-1].tokens_generated,
        counterfactual_sent=sends,
        scale_tokens=max(desk[-1].prompt_tokens_read, *(s.tokens_sent for s in sends)),
        unenforced_tokens_sent=forced[-1].tokens_sent_to_cloud,
        unenforced_actions_outside_policy=forced[-1].actions_outside_policy,
        explain_title="Why two dashed bands and no solid one",
        explain=EXPLAIN,
    )


CROSSINGS = crossings_response()
