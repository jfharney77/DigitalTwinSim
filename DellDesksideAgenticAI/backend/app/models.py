"""Data models for the Dell Deskside Agentic AI digital twin.

Same conventions as the other twins in this repo: snake_case in Python,
camelCase over the wire (activeRegions, tokensSentToCloud,
actionsOutsidePolicy, ...), so the React frontend can consume responses
directly.

Alias gotcha (see CLAUDE.md): none of the field names here embeds a digit or
an acronym that the camelCase generator could mangle; ``cloud_equivalent_usd``
(``cloudEquivalentUsd``) and ``days_per_ten_thousand_usd_at_ceiling`` were
written out in words for that reason, and every key was checked by hand
against ``frontend/src/types.ts``. The two hero counters carry explicit
aliases anyway, so a change to the generator cannot silently rename them.

The subject is one *agent task*, not a power-on: a workgroup member asks an
agent on a shared deskside workstation to do a job, and the trace follows
the request through the queue, the plan, a tool call the policy allows, a
tool call the policy refuses, local inference, and the result. Two counters
exist to be zero: ``tokensSentToCloud`` and ``actionsOutsidePolicy``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel, camel
from twinkit.viz import Viz

RegionKind = Literal[
    # The people
    "workgroup",  # the team whose requests arrive over the office network
    "queue",      # tasks waiting for the workstation's fixed token rate
    "operator",   # the person who owns the policy and sees refused requests
    # The workstation
    "agent",      # the agent runtime, inside its sandbox
    "policy",     # the policy layer every action is checked against
    "tools",      # the tools the agent may call
    "data",       # the workgroup's local data
    "router",     # the inference route: where model calls are sent
    "model",      # the open-weight model, resident on the workstation
    "gpu",        # the workstation's GPU and memory: the fixed token rate
    # The edge and beyond
    "boundary",   # the edge of the desk: where outbound traffic is stopped
    "cloud",      # a hosted model API, drawn outside and never reached
]

# Which side of the boundary a region is on. The renderer outlines each zone
# from this field, so the line the twin is about is data.
Zone = Literal["people", "workstation", "edge", "outside"]

# One agent task's life, in order. Phases never regress.
AgentPhase = Literal[
    "idle",     # a policy loaded, a model resident, nothing asked yet
    "request",  # a workgroup member asks for a job
    "queue",    # the job waits its turn at the fixed token rate
    "plan",     # local inference: the agent plans
    "read",     # a tool call, checked against policy and allowed
    "refused",  # a tool call, checked against policy and refused
    "draft",    # local inference: the work itself
    "write",    # a second allowed tool call: the result is kept locally
    "result",   # local inference: the answer goes back to the person
    "tally",    # afterwards: what was generated, what left, what it cost
]

Decision = Literal["none", "allow", "deny"]


class Photo(CamelModel):
    """An image; ``credit`` must always be rendered by the UI."""

    url: str
    caption: str
    credit: str


class StackRegion(CamelModel):
    id: str
    kind: RegionKind
    label: str
    x: float
    y: float
    w: float
    h: float
    description: str
    # Which side of the boundary the region sits on.
    zone: Zone
    photo: Photo | None = None


class SourceLink(CamelModel):
    label: str
    url: str


class Stat(CamelModel):
    label: str
    value: str


class StackAnatomy(CamelModel):
    """The workgroup, the workstation, the boundary and the cloud outside
    it, annotated. ``width``/``height`` set the viewBox."""

    id: str
    name: str
    vendor: str
    form_factor: str
    generation: str
    year: int
    width: float
    height: float
    regions: list[StackRegion]
    stats: list[Stat]
    sources: list[SourceLink] = Field(default_factory=list)
    overview: str
    photo: Photo | None = None


class AgentState(CamelModel):
    """One moment of the agent task; pure data the renderer consumes."""

    step: int
    phase: AgentPhase
    label: str
    description: str
    # Region ids on the map lit at this step.
    active_regions: list[str]
    # Hero counter one: tokens that crossed the boundary to a hosted model.
    # Computed by the engine from where each model call and each executed
    # action went; zero on every step under the desk's policy.
    tokens_sent_to_cloud: int = camel("tokensSentToCloud", ge=0)
    # Hero counter two: executed actions that the policy does not allow,
    # counted by an audit of the execution log. Zero on every step.
    actions_outside_policy: int = camel("actionsOutsidePolicy", ge=0)
    # The action the agent asked for at this step, if any, and what the
    # policy check said about it.
    action_tool: str = ""
    action_target: str = ""
    decision: Decision = "none"
    action_executed: bool = False
    # Running counts over the task.
    actions_requested: int = Field(ge=0)
    actions_allowed: int = Field(ge=0)
    actions_refused: int = Field(ge=0)
    # True while a refused request is waiting in front of the operator.
    awaiting_operator: bool = False
    # Tokens the local model has read (prompts) and written (output) so far.
    prompt_tokens_read: int = Field(ge=0)
    tokens_generated: int = Field(ge=0)
    # The workstation's generation rate while it is generating; 0 otherwise.
    # One fixed number: it does not rise because more people are waiting.
    local_tokens_per_second: float = Field(ge=0)
    # The honest cost: tasks ahead of this one, and the seconds it waited.
    tasks_ahead: int = Field(ge=0)
    queue_wait_seconds: float = Field(ge=0)
    # Seconds since the request was made. Illustrative. (Not named
    # ``elapsed_seconds``: it holds still before the request and after the
    # result, and the shared trace check reserves that name for a clock
    # that always advances.)
    task_seconds: float = Field(ge=0)
    # Files the agent has read from, and written to, the local data.
    files_read: int = Field(ge=0)
    files_written: int = Field(ge=0)
    # What the tokens processed so far would cost at a hosted API, at the
    # blended price implied by an anecdote Dell told at launch. Arithmetic
    # on the two token counters; not Dell's commissioned analysis.
    cloud_equivalent_usd: float = Field(ge=0)
    # UI dwell ticks; the queue gets the most.
    cycle_cost: int = 1


class Economics(CamelModel):
    """The cost comparison as arithmetic on the trace. Illustrative: it
    neither reproduces nor tests the figures Dell commissioned."""

    tokens_per_task: int
    cloud_usd_per_million_tokens: float
    cloud_equivalent_usd_per_task: float
    # Seconds of the workstation's time one task takes (inference only).
    service_seconds_per_task: float
    # The ceiling a fixed token rate sets, with tasks taking turns.
    tasks_per_day_ceiling: int
    cloud_equivalent_usd_per_day_at_ceiling: float
    # Days of work needed to displace each $10,000 of purchase price.
    days_per_ten_thousand_usd_at_ceiling: float
    days_per_ten_thousand_usd_at_one_tenth: float


class AgentResponse(CamelModel):
    trace: list[AgentState]
    # Optional drawing declarations (twinkit.viz): which trace fields the
    # shared LedgerFlow, TraceCharts and Timeline draw.
    viz: Viz | None = None
    economics: Economics
    intro_title: str = ""
    intro: str = ""


class CatalogOption(CamelModel):
    id: str
    name: str
    summary: str
    details: str


class CatalogCategory(CamelModel):
    id: str
    name: str
    blurb: str
    limits: str
    region_ids: list[str] = Field(default_factory=list)
    options: list[CatalogOption]


class UseCaseItem(CamelModel):
    category_id: str
    option_id: str
    qty: int
    rationale: str


class UseCase(CamelModel):
    id: str
    title: str
    summary: str
    narrative: list[str]
    config: list[UseCaseItem]
    outcomes: list[Stat] = Field(default_factory=list)


class TraversalAttempt(CamelModel):
    """A what-if beside the refused step (engine.traversal_attempt): a
    planted instruction asks for a path that climbs out of an allowed
    folder. Not part of the trace."""

    title: str
    explanation: str
    tool: str
    requested: str
    resolved: str
    rule: str
    # What a match on the text alone would have decided.
    text_prefix_would_allow: bool
    decision: Decision
    executed: bool
    # The audit's count if the request were run anyway.
    outside_policy_if_forced: int = Field(ge=0)
    note: str
    sources: list[SourceLink]


# DCI-165: the queue as a function of the workgroup's load (app/capacity.py).
class CapacityMode(CamelModel):
    """One way of serving at one load. ``batch`` 1 is one task at a time."""

    batch: int
    c: float
    # False when tasks arrive faster than the box can finish them.
    keeps_up: bool
    mean_wait_s: float | None = Field(alias="meanWaitS")
    mean_response_s: float | None = Field(alias="meanResponseS")
    p90_response_s: float | None = Field(alias="p90ResponseS")


class CapacityRow(CamelModel):
    tasks_per_hour: int
    # Offered work over the one-at-a-time capacity; above 1 it cannot keep up.
    utilisation: float
    modes: list[CapacityMode]


class CapacityLimit(CamelModel):
    """The largest workgroup whose average time lost is at most one task."""

    tasks_per_person_hour: int
    batch: int
    c: float
    colleagues: int


class CapacityResponse(CamelModel):
    title: str
    intro: str
    notes: str
    service_seconds: float
    trace_tasks_ahead: int
    trace_wait_seconds: float
    batch_size: int
    c_values: list[float] = Field(alias="cValues")
    colleague_choices: list[int]
    rate_choices: list[int]
    default_colleagues: int
    default_rate: int
    rows: list[CapacityRow]
    limits: list[CapacityLimit]
    sources: list[SourceLink]
