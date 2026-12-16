"""A second model beside the policy (TI-040): how much GPU time it may take.

The catalog offers a second model because 128 GB has room for it. Memory is
not what limits it: the loop in ``engine.py`` has 3,100 µs of slack and the
policy call holds the GPU for 39,900 µs of every 50,000 µs. This module works
out three ways of giving a second workload the GPU. Same purity rule as the
engine: integer arithmetic only, no IO, no timers, no random numbers. Nothing
here is in the default trace, and every stage time is read from the engine.

* ``time-slice``: the second model holds a share ``s`` of the GPU while the
  policy runs, so the call takes ``39,900 / (1 - s)`` µs.
* ``run-to-completion``: the second model's kernels of length ``b`` are not
  interrupted. At worst one has just started when the policy call is
  submitted, and the call waits ``b``.
* ``chunked``: the policy is called every ``h`` ticks (``chunking.py``) and
  the second model gets only the GPU time with no policy call on it.

A fourth row, Multi-Instance GPU, is not computed: NVIDIA publishes no time
for the policy on a slice.

**Assumption behind every figure:** all 39.9 ms of NVIDIA's call is bound by
the GPU. NVIDIA's table does not attribute 9.1 ms of it. A real scheduler
also divides time less cleanly than a share, so the result is a lower bound
on the harm. The second model's kernel length is the reader's estimate.
"""

from __future__ import annotations

from .chunking import chunk_plan
from .engine import (
    ACTIONS_PER_CHUNK,
    INFERENCE_PHASES,
    NVIDIA_E2E_US,
    PERIOD_US,
    _ceil_div,
    _work_stages,
)
from .leveling import L
from .models import (
    PartitionRow,
    SharingBlock,
    SharingResponse,
    SharingSchedule,
    SourceLink,
)

#: Two ticks of the loop: what the timeline draws and what GPU time is
#: quoted against.
WINDOW_TICKS = 2
WINDOW_US = WINDOW_TICKS * PERIOD_US

#: The second model's share of the GPU while the policy runs, in permille.
MAX_SHARE_PERMILLE = 500
#: The longest second-model kernel accepted, in microseconds.
MAX_KERNEL_US = 40_000

#: What the panel offers as one-press choices. 72 and 73 permille, and 3,100
#: and 3,101 µs, sit either side of the break-even.
SHARE_CHOICES = (0, 72, 73, 200)
KERNEL_CHOICES_US = (1_000, 3_100, 3_101, 10_000)
HORIZON_CHOICES = (1, 2, 4, 8)


def _stage_times() -> tuple[int, int, int]:
    """(before the call, the call, after the call) in µs, from the engine."""
    before = call = after = 0
    for s in _work_stages():
        if s["phase"] in INFERENCE_PHASES:
            call += s["us"]
        elif call:
            after += s["us"]
        else:
            before += s["us"]
    return before, call, after


def work_us() -> int:
    return sum(_stage_times())


def slack_us() -> int:
    return PERIOD_US - work_us()


def break_even_share_permille() -> int:
    """The largest whole permille at which the stretched call still fits:
    ``ceil(X·1000/(1000-s)) <= X + slack`` exactly when
    ``s <= 1000·slack/(X + slack)``."""
    return 1000 * slack_us() // (_stage_times()[1] + slack_us())


def stretched_call_us(share_permille: int) -> int:
    if not 0 <= share_permille < 1000:
        raise ValueError("share must be 0 to 999 permille")
    return _ceil_div(_stage_times()[1] * 1000, 1000 - share_permille)


def _block(lane: str, kind: str, start: int, end: int) -> list[SharingBlock]:
    """One block, cut at the window's end (nothing if it is empty)."""
    end = min(end, WINDOW_US)
    if end <= start:
        return []
    return [SharingBlock(lane=lane, kind=kind, start_us=start, end_us=end)]


def _cycle(base: int, call_us: int, wait_us: int = 0) -> list[SharingBlock]:
    """The policy lane of one tick, starting at ``base``, that holds a call.
    The stages before the call run on time; only the call waits."""
    before, _, after = _stage_times()
    call_start = base + before + wait_us
    end = call_start + call_us
    return (
        _block("policy", "stage", base, base + before)
        + _block("policy", "call", call_start, end)
        + _block("policy", "stage", end, end + after)
    )


def _late(blocks: list[SharingBlock]) -> list[SharingBlock]:
    """Mark the part of the policy lane past the first deadline as missed."""
    out: list[SharingBlock] = []
    for b in blocks:
        if b.lane != "policy" or b.end_us <= PERIOD_US:
            out.append(b)
            continue
        if b.start_us < PERIOD_US:
            out.append(b.model_copy(update={"end_us": PERIOD_US}))
        out.append(
            b.model_copy(
                update={"start_us": max(b.start_us, PERIOD_US), "late": True}
            )
        )
    return out


def _sync_schedule(
    schedule_id: str,
    setting: str,
    call_us: int,
    blocker_us: int,
    second: list[SharingBlock],
) -> SharingSchedule:
    """A call every tick. An overrunning cycle skips the tick it missed (the
    twin's rule in ``loop-overruns``), so the two-tick window then holds one
    call."""
    total = work_us() - NVIDIA_E2E_US + blocker_us + call_us
    missed = total > PERIOD_US
    blocks = _cycle(0, call_us, blocker_us)
    if not missed:
        blocks += _cycle(PERIOD_US, call_us, blocker_us)
    return SharingSchedule(
        id=schedule_id,
        setting=setting,
        call_us=call_us,
        wait_us=blocker_us,
        work_us=total,
        missed=missed,
        missed_deadlines=1 if missed else 0,
        over_us=max(0, total - PERIOD_US),
        blocks=(_late(blocks) if missed else blocks) + second,
    )


def time_slice(share_permille: int) -> SharingSchedule:
    """The second model always has work and the GPU preempts it: it runs
    alone outside the policy call and holds ``share`` of it inside."""
    before, _, after = _stage_times()
    call = stretched_call_us(share_permille)
    missed = before + call + after > PERIOD_US
    second: list[SharingBlock] = []
    free_from = 0
    for tick in range(1 if missed else WINDOW_TICKS):
        start = tick * PERIOD_US + before
        second += _block("second", "alone", free_from, start)
        if share_permille:
            second += _block("second", "shared", start, start + call)
        free_from = start + call
    second += _block("second", "alone", free_from, WINDOW_US)
    return _sync_schedule(
        "time-slice", f"{share_permille} permille", call, 0, second
    )


def run_to_completion(kernel_us: int) -> SharingSchedule:
    """Worst case: a kernel that cannot be interrupted starts just before the
    policy call is submitted, on every call."""
    if not 0 <= kernel_us <= MAX_KERNEL_US:
        raise ValueError(f"kernel must be 0 to {MAX_KERNEL_US} µs")
    before, call, after = _stage_times()
    missed = before + kernel_us + call + after > PERIOD_US
    second: list[SharingBlock] = []
    for tick in range(1 if missed else WINDOW_TICKS):
        start = tick * PERIOD_US + before
        second += _block("second", "blocking", start, start + kernel_us)
    return _sync_schedule(
        "run-to-completion", f"{kernel_us / 1000:g} ms kernels", call,
        kernel_us, second,
    )


def free_gpu_us_per_window(h: int) -> int:
    """GPU time with no policy call on it, per two ticks, averaged over the
    re-plan interval."""
    interval = h * PERIOD_US
    return (interval - _stage_times()[1]) * WINDOW_US // interval


def chunked(h: int) -> SharingSchedule:
    """The policy every ``h`` ticks; the second model only in the gaps, its
    kernels finished before the next call starts."""
    if not 1 <= h <= ACTIONS_PER_CHUNK:
        raise ValueError(f"horizon must be 1 to {ACTIONS_PER_CHUNK}")
    before, call, after = _stage_times()
    plan = chunk_plan(h, call / 1000)
    runs = plan.feasible and not plan.runs_dry
    blocks: list[SharingBlock] = []
    second: list[SharingBlock] = []
    free_from = 0
    for tick in range(WINDOW_TICKS):
        base = tick * PERIOD_US
        start = base + before
        if tick % h == 0:
            blocks += _cycle(base, call)
            second += _block("second", "alone", free_from, start)
            free_from = start + call
        else:
            # No call: the other stages still run, playing the last chunk.
            blocks += _block("policy", "stage", base, start + after)
    second += _block("second", "alone", free_from, WINDOW_US)
    return SharingSchedule(
        id="chunked",
        setting=f"a call every {h} {'tick' if h == 1 else 'ticks'}",
        call_us=call,
        wait_us=0,
        work_us=work_us(),
        missed=False,
        missed_deadlines=0,
        over_us=0,
        horizon=h,
        runs_dry=not runs,
        free_gpu_us=free_gpu_us_per_window(h) if runs else None,
        longest_gap_us=h * PERIOD_US - call if runs else None,
        blocks=blocks + second if runs else blocks,
    )


INTRO = L(
    novice=(
        "The computer has memory to spare for a second AI model, one that "
        "might watch for people or plan in words. Memory is not what stops "
        "it. Both models need the same graphics processor, and the one that "
        "moves the robot has only about 3 thousandths of a second to spare in "
        "each trip round the loop. The pictures below show two trips and "
        "three ways of letting the second model in."
    ),
    standard=(
        "128 GB holds a second model easily. GPU time is the limit: the "
        "policy call takes 39.9 ms of a 50 ms period and the loop has 3.1 ms "
        "of slack. Below, the same two ticks under three ways of scheduling "
        "a second workload, with the policy every tick or every h ticks."
    ),
    expert=(
        "Memory fits; 3.1 ms of slack does not. Time-slice, "
        "non-preempted kernel, gap-fenced chunking; two ticks each."
    ),
)

ASSUMPTION = L(
    novice=(
        "Every number here assumes the graphics processor is busy for all "
        "39.9 thousandths of a second of the model's call. NVIDIA does not "
        "say that it is. How long the second model's pieces of work run is "
        "your own estimate."
    ),
    standard=(
        "Assumption beside every figure: all 39.9 ms of NVIDIA's call is "
        "GPU-bound. NVIDIA's table does not attribute 9.1 ms of it. Kernel "
        "lengths are your estimate."
    ),
    expert="Assumes the 39.9 ms call is wholly GPU-bound; kernel lengths are inputs.",
)

LIMITS = L(
    novice=(
        "These limits belong to this robot loop only: this model, the "
        "computer's top power setting, and 20 trips a second. They are not a "
        "rating of the product. Real computers share time less tidily than "
        "this, so expect the second model to do at least this much harm."
    ),
    standard=(
        "The break-even belongs to this build: GR00T N1.7 with mixed NVFP4, "
        "in MAXN, at 20 Hz. It is not a product limit. Real schedulers do "
        "not divide time as cleanly as a share, so treat the figures as a "
        "lower bound on the harm."
    ),
    expert="Build-specific (N1.7 NVFP4, MAXN, 20 Hz); a lower bound on harm.",
)

SCHEDULE_NOTES = {
    "time-slice": L(
        novice=(
            "The processor takes turns between the two models, so the "
            "robot's model gets only part of the time and takes longer."
        ),
        standard=(
            "The GPU switches between the two while the call runs, so the "
            "call takes 39.9 ms / (1 - share). Outside the call the second "
            "model runs alone and is preempted when the next call arrives."
        ),
        expert="Call = 39.9/(1-s) ms; second model preempted at the call.",
    ),
    "run-to-completion": L(
        novice=(
            "Here a piece of the second model's work cannot be stopped once "
            "it starts. In the worst case one starts just before the robot's "
            "model asks for the processor, which then has to wait."
        ),
        standard=(
            "The second model's kernel is not interrupted. Worst case, it "
            "starts just before the policy call is submitted and the call "
            "waits its whole length, so a kernel longer than the 3.1 ms of "
            "slack can miss."
        ),
        expert="Non-preempted kernel b: worst case +b; miss iff b > slack.",
    ),
    "chunked": L(
        novice=(
            "The robot asks its model for a run of movements only now and "
            "then, and the second model works in between. Its pieces of work "
            "have to be finished before the next request."
        ),
        standard=(
            "The policy is called every h ticks and the second model gets "
            "the GPU time with no call on it, finishing its kernels before "
            "the next call starts. The free time is averaged over h ticks. "
            "h is NVIDIA's execution horizon, not the 40-action chunk."
        ),
        expert="Second model fenced to gaps; free time = (hT - X)/h per tick.",
    ),
}

MIG = PartitionRow(
    label="Multi-Instance GPU: cannot be computed",
    computable=False,
    text=L(
        novice=(
            "The processor can also be cut into two fixed pieces, one for "
            "each model (NVIDIA calls this Multi-Instance GPU). Then they "
            "cannot get in each other's way. But the robot's model would run "
            "on a smaller processor, and NVIDIA publishes no time for it "
            "there, so this page gives no number."
        ),
        standard=(
            "JetPack 7.2 splits the Thor GPU into two instances, of 12 and 8 "
            "streaming multiprocessors (1,536 and 1,024 CUDA cores). That "
            "isolates the policy from the second model, on less than the "
            "whole GPU. The 39.9 ms was measured on the whole GPU and NVIDIA "
            "publishes no policy time on a slice, so no figure is given."
        ),
        expert=(
            "MIG (JetPack 7.2): 12 SM + 8 SM. No published policy latency on "
            "either; not computed."
        ),
    ),
)

SCHEDULING = L(
    novice=(
        "What NVIDIA says about this computer: it can pause one program's "
        "graphics work to run another's, it has a service that lets several "
        "programs use the processor at once, and since its 7.2 software it "
        "can be cut into two pieces. NVIDIA's pages that were read give no "
        "length for a turn and no promise of how fast the pause happens."
    ),
    standard=(
        "What NVIDIA states for Jetson Thor: deviceQuery on the developer kit "
        "reports compute preemption; CUDA 13.0 brings the Multi-Process "
        "Service and green contexts, which give processes their own "
        "streaming multiprocessors; MPS on Tegra does not support client "
        "termination, CUDA IPC or cooperative launches; JetPack 7.2 adds "
        "MIG. No time-slice length or preemption latency was found, so the "
        "share and the kernel length are inputs."
    ),
    expert=(
        "Thor: compute preemption reported; MPS + green contexts (CUDA "
        "13.0); MIG (JetPack 7.2). No slice length or preemption latency "
        "found."
    ),
)

_SOURCES = [
    SourceLink(
        label="Jetson AGX Thor developer kit guide, CUDA setup (deviceQuery: compute preemption)",
        url="https://docs.nvidia.com/jetson/agx-thor-devkit/user-guide/latest/setup_cuda.html",
    ),
    SourceLink(
        label="NVIDIA blog, CUDA Toolkit 13.0 for Jetson Thor (MPS, green contexts)",
        url="https://developer.nvidia.com/blog/?p=105324",
    ),
    SourceLink(
        label="NVIDIA MPS documentation, when to use MPS (limits on Tegra)",
        url="https://docs.nvidia.com/deploy/mps/latest/when-to-use-mps.html",
    ),
    SourceLink(
        label="NVIDIA blog, JetPack 7.2 (MIG on Jetson Thor: two instances)",
        url="https://developer.nvidia.com/blog/deploy-agentic-ready-ai-at-the-edge-with-memory-efficiency-in-nvidia-jetpack-7-2",
    ),
    SourceLink(
        label="Jetson Linux developer guide 39.2, Multi-Instance GPU",
        url="https://docs.nvidia.com/jetson/archives/r39.2/DeveloperGuide/SD/MiG.html",
    ),
]


def sharing(
    share_permille: int = 0, kernel_us: int = 0, horizon: int = 2
) -> SharingResponse:
    """Everything ``GET /api/sharing`` serves: the three schedules at the
    asked settings, and at the panel's one-press choices."""
    before, call, _ = _stage_times()
    return SharingResponse(
        period_us=PERIOD_US,
        window_us=WINDOW_US,
        work_us=work_us(),
        slack_us=slack_us(),
        call_us=call,
        break_even_share_permille=break_even_share_permille(),
        max_kernel_us=slack_us(),
        max_share_permille=MAX_SHARE_PERMILLE,
        max_kernel_input_us=MAX_KERNEL_US,
        max_horizon=ACTIONS_PER_CHUNK,
        time_slice=time_slice(share_permille),
        run_to_completion=run_to_completion(kernel_us),
        chunked=chunked(horizon),
        share_choices=[time_slice(s) for s in SHARE_CHOICES],
        kernel_choices=[run_to_completion(b) for b in KERNEL_CHOICES_US],
        horizon_choices=[chunked(h) for h in HORIZON_CHOICES],
        partition=MIG,
        intro=INTRO,
        assumption=ASSUMPTION,
        limits=LIMITS,
        scheduling=SCHEDULING,
        time_slice_note=SCHEDULE_NOTES["time-slice"],
        run_to_completion_note=SCHEDULE_NOTES["run-to-completion"],
        chunked_note=SCHEDULE_NOTES["chunked"],
        sources=_SOURCES,
    )
