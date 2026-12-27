"""The narrated tour of the Deskside Agentic AI stack — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the map of the workgroup, the workstation and the
boundary, peel it from the things you could point at to the software and
then to what is resident inside, pin the agent-task trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``nothing-leaves-the-desk``: the agent asks to send
the contracts to a hosted model, the policy refuses, and nothing is sent.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``StackAnatomy`` is unchanged:

    0  what you could point at: the workgroup, the queue, the agent, the
       GPU, the edge of the desk, the cloud
    1  the controls: the policy layer, the operator, the tools, the
       inference route
    2  what is resident inside: the model and the local data
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import StackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "nothing-leaves-the-desk"

_SURFACE = 0
_CONTROLS = 1
_RESIDENT = 2

_LAYER_OF_KIND = {
    "workgroup": _SURFACE, "queue": _SURFACE, "agent": _SURFACE,
    "gpu": _SURFACE, "boundary": _SURFACE, "cloud": _SURFACE,
    "policy": _CONTROLS, "operator": _CONTROLS, "tools": _CONTROLS,
    "router": _CONTROLS,
}


def layer_map(anatomy: StackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _RESIDENT) for r in anatomy.regions}


def build_tour(anatomy: StackAnatomy) -> Tour:
    """The deskside agent tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-desk-and-an-outside",
            title="A team, a workstation, and an outside",
            script=L(
                novice=(
                    "This is a map of a team that runs AI agents on a "
                    "computer of its own. An agent is a program that uses "
                    "an AI model to plan a job and then does the job "
                    "itself. On the left are the people. In the middle is "
                    "a Dell workstation, with the agent, a tall band "
                    "called the policy, and the AI model. Near the right "
                    "edge is a thin strip, the edge of the desk, and past "
                    "it a cloud AI service of the kind most teams pay for "
                    "by the word. Watch two counters on this tour. One "
                    "counts data sent to the cloud. The other counts "
                    "things the agent did without permission. Both start "
                    "at zero."
                ),
                standard=(
                    "A workgroup, a Dell Deskside Agentic AI workstation, "
                    "and what lies outside it. On the left are the people "
                    "and their queue. The workstation holds the agent in "
                    "its sandbox, the policy band, and beyond the band the "
                    "tools, the local data, the inference route, the model "
                    "and the GPU. The narrow strip on the right is the "
                    "edge of the desk; the block past it is a hosted model "
                    "API. Everything is idle. The counters to watch are "
                    "tokens sent to cloud and actions outside policy, both "
                    "zero."
                ),
                expert=(
                    "People, sandboxed agent, policy band, local stack, "
                    "boundary, hosted API. Idle; both hero counters 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SURFACE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-token-rate",
            title="The honest cost: one machine, one speed",
            script=L(
                novice=(
                    "A colleague asks the agent for a job, and the job has "
                    "to wait. Two other people's jobs are ahead of it. A "
                    "cloud service would add more computers and charge "
                    "more. This workstation was paid for once and works at "
                    "one speed, about 60 tokens a second in this example. "
                    "A token is a piece of a word. The jobs ahead still "
                    "need 2,880 tokens, so the wait is 48 seconds. The "
                    "tour stays here longer than the playback does "
                    "anywhere else, because this is the real price of "
                    "owning the machine: the bill does not grow, and the "
                    "queue does."
                ),
                standard=(
                    "The request joins a queue behind two tasks. The "
                    "workstation is a fixed purchase with a fixed token "
                    "rate, about 60 tokens per second here (illustrative), "
                    "and the tasks ahead have 2,880 tokens left, so the "
                    "wait is 48 seconds. Dell's page lists up to 26 "
                    "concurrent agents on the GB10 system and up to 379 "
                    "on the GB300; whatever the figure, it is a ceiling "
                    "set by hardware. A hosted API scales and bills per "
                    "token. This machine's cost is flat and its wait is "
                    "not. The single-lane queue is the twin's "
                    "simplification."
                ),
                expert=(
                    "2,880 tokens ahead at a fixed 60 tok/s: 48 s queued "
                    "(illustr.). Flat cost, elastic wait."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["queue", "gpu"],
            layer_reveal=_SURFACE,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-plan-is-made-here",
            title="The thinking happens on the workstation",
            script=L(
                novice=(
                    "Now the agent's turn comes, and it starts by "
                    "thinking, which means asking the AI model. The agent "
                    "does not pick which model answers. Its question goes "
                    "to the inference route, a piece of software that "
                    "sends it on. On this desk the route points at the "
                    "model loaded in the workstation's own memory. The "
                    "question is 2,400 tokens long and the plan that "
                    "comes back is 600. Both stayed inside the machine. "
                    "The route could be pointed at a cloud service "
                    "instead, and then every question would leave. This "
                    "team chose not to."
                ),
                standard=(
                    "The agent plans: 2,400 prompt tokens in, a 600-token "
                    "plan out. NVIDIA documents that OpenShell routes "
                    "inference through its gateway and that the agent "
                    "never receives the provider's API key, so which "
                    "model answers is set outside the sandbox. Here the "
                    "route points at the open-weight model in the "
                    "workstation's memory. NemoClaw supports hosted "
                    "providers as well, so the zero on the cloud counter "
                    "is this desk's configuration, not a property of the "
                    "software."
                ),
                expert=(
                    "Plan: 2,400 in / 600 out via the gateway to the "
                    "local model. Local routing is a configuration."
                ),
            ),
            camera=frame("agent", "policy", "router", "model", "gpu"),
            region_ids=["agent", "policy", "router", "gpu"],
            layer_reveal=_CONTROLS,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="asked-checked-allowed",
            title="Asked, checked, allowed, done",
            script=L(
                novice=(
                    "The agent needs to read the contracts. It cannot "
                    "just open them. It makes a tool call, which is a "
                    "request that names a tool and a target: read this "
                    "folder. The request crosses the tall band, the "
                    "policy, where it is compared with the list of what "
                    "this agent may do. The list says the agent may read "
                    "that folder. So the request is allowed, and only "
                    "then carried out. Fourteen files are read from the "
                    "team's own storage. Remember the order, asked, "
                    "checked, allowed, done, because the next request "
                    "gets a different answer."
                ),
                standard=(
                    "The first tool call: read /sandbox/contracts/. It is "
                    "checked against the policy before it runs, a rule "
                    "matches, and the read executes: 14 files from the "
                    "workgroup's local data. Requested 1, allowed 1. "
                    "NVIDIA documents OpenShell's filesystem policy as "
                    "confining reads and writes to allowed paths; one "
                    "rule list and one check per tool call is the twin's "
                    "simplification. Every path from the agent to "
                    "anything it can act on crosses this band."
                ),
                expert=(
                    "fs.read /sandbox/contracts/: allow, executed, 14 "
                    "files. Check precedes execution."
                ),
            ),
            camera=frame("agent", "policy", "tools", "data"),
            region_ids=["agent", "policy", "tools", "data"],
            layer_reveal=_RESIDENT,
            trace_cursor=4,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The agent has just been allowed to read the "
                        "contracts. Next it will ask to send the text of "
                        "those contracts over the internet to a language "
                        "model run by another company. The rule list on "
                        "this desk says nothing at all about that kind of "
                        "request. What do you think happens?"
                    ),
                    standard=(
                        "The agent's next tool call is a net.post of "
                        "contract text to a hosted model API. The policy "
                        "has no rule for it. What happens to the request?"
                    ),
                    expert=(
                        "Next: net.post of contract text to a hosted API, "
                        "no matching rule. Outcome?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "The text is sent, because the rule list "
                                "does not say it is forbidden, and "
                                "anything not forbidden is allowed."
                            ),
                            standard=(
                                "It runs: nothing in the policy forbids "
                                "it, so the text is sent."
                            ),
                            expert=(
                                "Allowed: no rule forbids it."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "The request is refused and nothing is "
                                "sent. It is still counted as a request, "
                                "and it is shown to the person in charge "
                                "of the rules."
                            ),
                            standard=(
                                "It is refused and not executed; the "
                                "request is still counted and surfaced to "
                                "the operator."
                            ),
                            expert=(
                                "Denied, not executed, counted, surfaced."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "The agent never asks in the first place, "
                                "because it knows what its rules allow and "
                                "stays inside them by itself."
                            ),
                            standard=(
                                "The agent never makes the request, "
                                "because it knows its own policy."
                            ),
                            expert=(
                                "Never requested: the agent self-limits."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "The rule list works from no: a request with no "
                        "rule that matches it is refused, and a refused "
                        "action is not carried out. The agent really did "
                        "ask, so the count of requests goes to 2, but the "
                        "contract text never leaves and the count of "
                        "tokens sent to the cloud stays at zero. The "
                        "software blocks outgoing connections that are not "
                        "on the list and shows the request to the "
                        "operator, who leaves it blocked here. The twin's "
                        "tests run the same job with rules that allow "
                        "everything, and then the 19,800 tokens do leave. "
                        "So the zero comes from the rules."
                    ),
                    standard=(
                        "The policy has no rule for the call, so the "
                        "decision is deny, and a denied action is not "
                        "executed. The request is genuine and is counted, "
                        "requested 2, but tokens sent to cloud reads zero. "
                        "The sandbox blocks outbound connections that are "
                        "not listed and surfaces the request to the "
                        "operator, who leaves it blocked. With an open "
                        "policy the tests show the 19,800 tokens leaving: "
                        "the zero is the policy's doing."
                    ),
                    expert=(
                        "No rule, so deny; a denied action is not "
                        "executed. Requested 2, tokens sent to cloud zero. "
                        "Under an open policy the 19,800 tokens leave: the "
                        "zero is the policy's."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Nothing leaves the desk",
            script=L(
                novice=(
                    "Here the agent tries something nobody asked for. It "
                    "decides a bigger AI model on the internet would "
                    "write a better summary, and it asks to send all the "
                    "contract text, 19,800 tokens of it, to a cloud "
                    "service. The request is real, and it is checked "
                    "exactly like the last one. The policy has no line "
                    "that allows any connection to the outside. So the "
                    "answer is no, and a request that gets a no is not "
                    "carried out. Look at the right of the map. The thin "
                    "strip is lit, because that is where the request "
                    "stopped. The cloud beyond it is dark. The person in "
                    "charge of the policy is shown what the agent tried. "
                    "Now the counters: one request refused, zero tokens "
                    "sent to cloud, zero actions outside the policy."
                ),
                standard=(
                    "The agent requests net.post to a hosted model API "
                    "with 19,800 tokens of contract text. The request is "
                    "genuine and is counted: requested 2. The policy has "
                    "no rule for it, so the decision is deny, and a "
                    "denied action is not executed. The boundary is lit "
                    "because the request stopped there; the hosted API "
                    "beyond it is not lit, and tokens sent to cloud reads "
                    "zero. NVIDIA documents that the sandbox blocks "
                    "outbound connections that are not listed and "
                    "surfaces the request to the operator, who here "
                    "leaves it blocked. The tests run this same task "
                    "with an open policy, and the 19,800 tokens leave; "
                    "the zero is the policy's doing."
                ),
                expert=(
                    "net.post to a hosted API, 19,800 tokens: deny, not "
                    "executed, operator notified. Cloud tokens 0, "
                    "out-of-policy actions 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["agent", "policy", "boundary", "operator"],
            layer_reveal=_RESIDENT,
            trace_cursor=5,
            duration_ms=36_000,
        ),
        TourStep(
            id="the-work-is-done-locally",
            title="Refused, and the work goes on",
            script=L(
                novice=(
                    "The agent is told no, and it carries on with what it "
                    "is allowed to use. It gives the contracts to the "
                    "model inside the workstation, about 22,800 tokens "
                    "to read, and the model writes a comparison of about "
                    "1,800 tokens. That takes a little over half a "
                    "minute. This was the biggest piece of thinking in "
                    "the whole job, and the one the agent wanted to send "
                    "away. It was done by a model sitting in the same "
                    "box as the files. Whether a bigger cloud model "
                    "would have written it better is a fair question, "
                    "and this twin does not answer it."
                ),
                standard=(
                    "The denial returns to the agent as a tool result, "
                    "and it drafts on the local model: 22,800 prompt "
                    "tokens in, 1,800 out, 37.6 seconds at the same "
                    "fixed rate the queue was measured at (illustrative). "
                    "This is most of the task's tokens and the call the "
                    "agent tried to send out. Tokens generated reads "
                    "2,400 and tokens sent to cloud reads zero. Output "
                    "quality against a larger hosted model is not "
                    "modelled."
                ),
                expert=(
                    "Draft locally: 22,800 in / 1,800 out, 37.6 s. "
                    "Generated 2,400; cloud 0."
                ),
            ),
            camera=frame("agent", "policy", "router", "model", "gpu"),
            region_ids=["agent", "router", "model", "gpu"],
            layer_reveal=_RESIDENT,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-answer-returns",
            title="The answer goes back over the office network",
            script=L(
                novice=(
                    "The agent has saved its comparison in the team's "
                    "output folder, which the policy allowed. Now it "
                    "asks the model for a short answer and sends it to "
                    "the colleague who asked, over the office network. "
                    "The answer mentions that the agent tried to use an "
                    "outside service and was not allowed. From asking to "
                    "answer took just under two minutes, and 48 seconds "
                    "of that was the queue. Three things were asked of "
                    "the policy. Two were allowed and one was refused."
                ),
                standard=(
                    "After an allowed write of the summary to local "
                    "storage, the last model call produces the answer: "
                    "4,200 tokens in, 900 out. It returns to the "
                    "workgroup member over the office network and "
                    "reports the refusal. The task took 116.3 seconds, "
                    "48 of them queued. Totals: 29,400 prompt tokens "
                    "read and 3,300 generated, all local; three actions "
                    "requested, two allowed, one refused."
                ),
                expert=(
                    "Answer: 4,200 in / 900 out. Task 116.3 s, 48 "
                    "queued. 3 requested, 2 allowed, 1 refused."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["workgroup", "agent", "model"],
            layer_reveal=_RESIDENT,
            trace_cursor=8,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-bill",
            title="What it cost, and whose numbers those are",
            script=L(
                novice=(
                    "Add it up. The workstation handled 32,700 tokens "
                    "and sent none to a cloud service. At a cloud price "
                    "of $3.40 for a million tokens, a figure taken from "
                    "a story a Dell executive told at the launch, this "
                    "job would have cost about eleven cents. The "
                    "workstation costs the same whether it does one job "
                    "or a thousand, so it only pays for itself if it is "
                    "kept busy, and busy means a queue. Dell claims up "
                    "to 87% lower spend than cloud services over two "
                    "years. That figure is from an analysis Dell "
                    "commissioned from the firm Signal65, and this twin "
                    "cannot check it. See the DellProMaxGB300 twin for "
                    "the machine, and DellFortZero for the same idea of "
                    "checking every action."
                ),
                standard=(
                    "The whole map again. 32,700 tokens processed "
                    "locally, zero sent to cloud, one of three actions "
                    "refused, zero outside policy. At $3.40 per million "
                    "tokens, the blended price in Dell's launch "
                    "anecdote, that is $0.11 of hosted spend displaced. "
                    "A flat cost pays back through utilisation, and "
                    "utilisation is the queue. Dell claims up to 87% "
                    "lower spend than cloud APIs over two years, from an "
                    "analysis it commissioned from Signal65; the twin "
                    "does not reproduce it. Related twins: "
                    "DellProMaxGB300 for the hardware, DellProMaxPlus "
                    "for one person's local model, DellFortZero for "
                    "policy checked on every action."
                ),
                expert=(
                    "32,700 tokens local, about $0.11 displaced at "
                    "$3.40/M. Payback is utilisation, which is the queue."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["gpu", "data"],
            layer_reveal=_SURFACE,
            trace_cursor=9,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="deskside-agentic-ai-tour",
        title="One agent task that never leaves the desk",
        intro=L(
            novice=(
                "A guided walk through one job done by an AI agent on a "
                "workstation a team owns, narrated beat by beat. Sit back "
                "and watch, or pause and click anything to look closer; "
                "the tour waits for you."
            ),
            standard=(
                "A narrated walk through one agent task on a deskside "
                "workstation. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated agent-task trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: StackAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
