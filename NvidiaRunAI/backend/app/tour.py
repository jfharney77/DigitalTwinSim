"""Guided tour of the NVIDIA Run:ai twin, as data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats that
start on the whole map, go down from the projects and their quotas to the
pool they share, follow ten GPUs out on loan and eight of them back, and
come out again on the day's ledger. The frontend player owns the clock;
nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``borrowed-then-returned``: NLP has asked for GPUs
inside its own quota, the workload that borrowed them has been evicted, and
NLP's workload is running on them one minute later. Every claim the scripts
make is one the engine, the anatomy or ``tests/test_engine.py`` already
makes; the trace index named in each beat is the step whose description says
the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``PoolAnatomy`` is unchanged:

    0  the declaration: control plane, scheduler, department, projects, queues
    1  the supply: the node pool, its nodes and the checkpoint storage
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourPhoto,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .checkpoint_day import checkpoint_model
from .leveling import L
from .models import PoolAnatomy

#: The checkpoint-interval figures one beat quotes (DCI-104), read from the
#: model the trace page serves so the narration cannot drift from it.
_CK = checkpoint_model()
_IN_QUOTA_HOURS = next(
    r.optimal_interval_minutes for r in _CK.rows if r.quota_state == "inquota"
) / 60

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "borrowed-then-returned"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="dgx-b200-gpu-board",
        url="/photos/dgx-b200-gpu-board-1600.webp",
        caption=(
            "The eight-GPU board of an NVIDIA DGX B200 server, out of its "
            "chassis. Run:ai is software; a node in the pool it schedules is a "
            "server built around a board like this one."
        ),
        credit="Pokiiri · CC BY-SA 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "dgx-b200-gpu-board": ["node-pool", "node-1", "node-2", "node-3", "node-4"],
}

_DECLARED = 0
_SUPPLY = 1

_SUPPLY_KINDS = {"pool", "node", "storage"}
_PROJECTS = ["project-vision", "project-nlp", "project-robotics"]
_QUEUES = ["queue-vision", "queue-nlp", "queue-robotics"]
_NODES = ["node-1", "node-2", "node-3", "node-4"]


def layer_map(anatomy: PoolAnatomy) -> dict[str, int]:
    """Every region id -> its layer, derived from the region's kind so a new
    region lands somewhere sensible without an edit here."""
    return {
        r.id: (_SUPPLY if r.kind in _SUPPLY_KINDS else _DECLARED)
        for r in anatomy.regions
    }


def build_tour(anatomy: PoolAnatomy) -> Tour:
    """The tour, built from the anatomy so cameras follow the geometry."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="one-pool-three-projects",
            title="One pool, three projects",
            script=L(
                novice=(
                    "This is a map of three teams sharing 32 GPUs, the "
                    "chips that train and run AI models. The software in "
                    "charge is NVIDIA Run:ai. The teams are in the middle "
                    "of the map and the GPUs are in the four servers "
                    "below them. Each team has been promised a number of "
                    "GPUs, called its quota: 12, 12 and 8. Count the "
                    "servers. There are four, for three teams, and no "
                    "server has a team's name on it. Keep that in mind. "
                    "The quota is a promise about how many GPUs a team "
                    "can have. It does not say which ones, and it is not "
                    "a wall."
                ),
                standard=(
                    "NVIDIA Run:ai schedules GPU workloads on Kubernetes. "
                    "This map is one node pool of 32 GPUs shared by three "
                    "projects, with deserved quotas of 12, 12 and 8. The "
                    "projects are drawn as wide as their quotas. Below "
                    "them is one pool band over four identical nodes, "
                    "and no node boundary sits under a project boundary. "
                    "Nothing has been submitted yet. The idea to follow "
                    "is that a quota here is a guarantee and not a fence."
                ),
                expert="32 GPUs, 4 nodes, three project queues, quotas 12/12/8. No per-project nodes.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DECLARED,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="declared-not-placed",
            title="Declared in one place, placed by another",
            script=L(
                novice=(
                    "The two blocks at the top are the software. On the "
                    "left is where an administrator writes down the "
                    "rules: which teams exist and how many GPUs each is "
                    "promised. On the right is the scheduler, the part "
                    "that looks at the waiting jobs and the free GPUs "
                    "many times a minute and decides what runs where. "
                    "NVIDIA has published the scheduler as open source "
                    "software under the name KAI Scheduler, and in "
                    "October 2026 announced the rest as open source too. "
                    "The band underneath is a department, a group of "
                    "teams. Nothing here touches a GPU yet."
                ),
                standard=(
                    "The control plane is where departments, projects "
                    "and deserved quotas are declared. The scheduler is "
                    "the only component that binds a workload to a GPU. "
                    "NVIDIA open-sourced it in April 2025 as KAI "
                    "Scheduler under Apache 2.0, and in October 2026 "
                    "announced the full Run:ai platform as open source. "
                    "Projects sit in a department, which has a quota of "
                    "its own. DellOpenManageEnterprise/ has the same "
                    "split one layer down: a declared state, and "
                    "something that closes the gap to it."
                ),
                expert="Control plane declares tenancy and quota; KAI Scheduler (Apache 2.0) binds.",
            ),
            camera=frame("control-plane", "kai-scheduler", "dept-research", *_PROJECTS),
            region_ids=["control-plane", "dept-research", *_PROJECTS],
            layer_reveal=_DECLARED,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="in-quota-first",
            title="Inside quota comes first",
            script=L(
                novice=(
                    "By nine in the morning four jobs are running. "
                    "Vision has an app service on 4 GPUs and a training "
                    "job on 8. That training job needs all 8 at once, "
                    "so the scheduler gives it all 8 together or none "
                    "at all. Vision is now using 12, exactly its "
                    "promise. NLP is using 2 of its 12 and Robotics 4 "
                    "of its 8. Fourteen GPUs are idle, and nobody is "
                    "waiting for them. So far, a wall between the teams "
                    "would change nothing."
                ),
                standard=(
                    "By 09:00 every request has been inside its "
                    "project's deserved quota, and in-quota requests are "
                    "what the scheduler allocates first. Vision's 8-GPU "
                    "distributed training job was bound as a gang: all "
                    "of its pods together or none. Vision is at 12 of "
                    "12, NLP at 2 of 12, Robotics at 4 of 8. Eighteen "
                    "GPUs are allocated and 14 idle, with nothing "
                    "pending. A static partition is indistinguishable "
                    "from this so far."
                ),
                expert="09:00: all in-quota, one 8-GPU gang. 18 allocated, 14 idle, 0 pending.",
            ),
            camera=frame("kai-scheduler", *_PROJECTS, *_QUEUES, "node-pool", *_NODES),
            region_ids=["kai-scheduler", "node-pool", "project-vision", "node-2", "node-3"],
            layer_reveal=_SUPPLY,
            trace_cursor=2,
            duration_ms=22_000,
            photo_id="dgx-b200-gpu-board",
        ),
        TourStep(
            id="ten-on-loan",
            title="Ten GPUs on loan",
            script=L(
                novice=(
                    "By eleven, Vision has asked for 8 more GPUs than "
                    "its promise and Robotics for 2 more. The GPUs were "
                    "idle, so both got them. Borrowed GPUs are drawn "
                    "with a dashed outline. All ten come out of NLP's "
                    "share, which NLP is not using. There is one "
                    "condition on borrowing. Only a job that can be "
                    "stopped and restarted is allowed to do it. With "
                    "walls between the teams, look at the table: ten "
                    "GPUs would be idle right now and two jobs would be "
                    "waiting for them."
                ),
                standard=(
                    "At 11:00 the pool is full. Vision runs 8 GPUs over "
                    "quota and Robotics 2, and the ten borrowed GPUs "
                    "equal NLP's ten unused. NVIDIA's documentation "
                    "gives the two rules: over-quota resources go only "
                    "to preemptible workloads, and only after every "
                    "in-quota request is satisfied. The static-partition "
                    "run of the same demand has 10 GPUs idle and two "
                    "workloads waiting. Here gpusIdleWhileJobsWait is 0."
                ),
                expert="11:00: 32 allocated, 10 borrowed = NLP unused 10. Static: 10 idle, 2 pending.",
            ),
            camera=frame(*_PROJECTS, *_QUEUES, "node-pool", *_NODES),
            region_ids=["kai-scheduler", "node-pool", "project-robotics", "node-4"],
            layer_reveal=_SUPPLY,
            trace_cursor=4,
            duration_ms=24_000,
        ),
        TourStep(
            id="the-owner-returns",
            title="The owner comes back",
            script=L(
                novice=(
                    "At ten past two NLP submits a job that needs 8 "
                    "GPUs. That is inside NLP's promise, and every GPU "
                    "is busy. This is the test of the promise. The "
                    "scheduler does not ask NLP to wait for someone to "
                    "finish. It finds the job running on the most "
                    "borrowed GPUs, which is Vision's sweep with 8, and "
                    "tells it to stop. The sweep has done 250 minutes "
                    "of work and last saved at minute 225. Robotics "
                    "keeps the 2 it borrowed, because NLP asked for "
                    "only 8."
                ),
                standard=(
                    "At 14:10 NLP submits an 8-GPU job inside its quota "
                    "with no GPU idle. The scheduler reclaims: an "
                    "action between projects that takes back resources "
                    "used over quota. It is not preemption by priority; "
                    "both workloads are priority 40. The victim is "
                    "Vision's sweep, 8 GPUs over quota, now "
                    "terminating. Its last checkpoint is 25 minutes "
                    "old. Robotics' 2 over-quota GPUs are untouched. "
                    "With borrowing and no reclaim, NLP would wait "
                    "here for 230 minutes."
                ),
                expert="14:10: in-quota request, 0 idle. Reclaim: v-sweep (8 over quota) terminating.",
            ),
            camera=frame("kai-scheduler", *_PROJECTS, *_QUEUES, "node-pool", *_NODES, "checkpoint-store"),
            region_ids=[
                "kai-scheduler", "node-pool", "project-nlp", "project-vision",
                "node-3", "node-4", "queue-nlp", "checkpoint-store",
            ],
            layer_reveal=_SUPPLY,
            trace_cursor=5,
            question=TourQuestion(
                prompt=L(
                    novice="The NLP team has asked for 8 of the GPUs it is guaranteed, and the Vision team's borrowed job is being stopped to free them. What do you think happens to that stopped job, and how long does the NLP team end up waiting?",
                    standard="NLP's in-quota job is waiting and Vision's over-quota sweep is terminating. One minute on, what has happened to the sweep and to NLP's job?",
                    expert="Reclaim in progress. State of the sweep and of NLP's job one minute on?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="The stopped job is cancelled for good, and the NLP team gets its GPUs. Someone on the Vision team has to submit their job again later",
                        standard="The sweep is cancelled and must be resubmitted by its owner; NLP's job is bound",
                        expert="Sweep cancelled, resubmission needed; NLP bound",
                    )),
                    TourChoice(text=L(
                        novice="The stopped job gives up only some of its GPUs and carries on with the rest, so the NLP team gets a part of what it asked for and waits for more",
                        standard="The sweep shrinks to fewer GPUs and keeps running; NLP's job starts on part of its request",
                        expert="Sweep shrinks; NLP partially bound",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="The stopped job goes back to pending in its own team's waiting line, to be started again later, and the NLP team's job gets all 8 GPUs after a wait of one minute",
                        standard="The sweep goes back to pending in its own queue, and NLP's job is bound to all 8 GPUs after a one-minute wait",
                        expert="Sweep back to pending; NLP bound to 8 after one minute",
                    )),
                ],
                explanation=L(
                    novice="At 14:11 the borrowed job has been stopped and goes back to pending in its own team's waiting line, and the NLP team's job is given the 8 GPUs it freed. The guarantee was kept after a wait of one minute. The borrower pays the price. It had saved its progress 25 minutes earlier, so 25 minutes of work on 8 GPUs is lost, 200 GPU-minutes. The GPUs were lent while their owner did not need them, and returned when it did.",
                    standard="At 14:11 the sweep is evicted and goes back to pending in its project's queue, and NLP's job is bound to the 8 GPUs it freed. The guarantee was honoured after a one-minute wait, and the price is paid by the borrower: lostGpuMinutes is 25 x 8 = 200. The GPUs were lent while their owner did not need them and returned when it did.",
                    expert="14:11: sweep evicted to pending in its queue; NLP bound to the 8 freed GPUs; ownerWaitMinutes 1. Borrower pays: lostGpuMinutes 25 x 8 = 200.",
                ),
            ),
            duration_ms=26_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Borrowed, then returned",
            script=L(
                novice=(
                    "One minute later the 8 GPUs are back with their "
                    "owner and NLP's job is running on them. NLP waited "
                    "one minute for what it was promised. That is what "
                    "makes lending safe: a team gives up nothing by "
                    "leaving its GPUs free for others, because it can "
                    "have them back when it asks. The sweep is not "
                    "cancelled. It is back in Vision's waiting line. "
                    "The same GPUs were useful all morning to a team "
                    "that had no right to them, and useful all "
                    "afternoon to the team that did."
                ),
                standard=(
                    "At 14:11 the sweep has been evicted to pending and "
                    "NLP's job is bound to the 8 GPUs it held. The "
                    "guarantee was honoured after a one-minute wait, "
                    "and guaranteesViolated never left 0. The sweep is "
                    "pending with no idle GPU in the pool, so "
                    "gpusIdleWhileJobsWait is 0 as well. That is the "
                    "one idea in a single step: the GPUs were lent "
                    "while their owner did not need them and returned "
                    "when it did. A quota is a guarantee, not a fence."
                ),
                expert="14:11: sweep evicted, NLP bound. Owner wait 1 min. Both hero counters 0.",
            ),
            camera=frame("kai-scheduler", *_PROJECTS, *_QUEUES, "node-pool", *_NODES, "checkpoint-store"),
            region_ids=[
                "kai-scheduler", "node-pool", "project-nlp", "node-3", "node-4",
                "project-vision", "queue-vision", "checkpoint-store",
            ],
            layer_reveal=_SUPPLY,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="lost-since-the-checkpoint",
            title="The cost: work since the last save",
            script=L(
                novice=(
                    "Now the price, and the borrower pays it. The sweep "
                    "saves its progress every 45 minutes to the shared "
                    "disk at the bottom of the map. It had worked 250 "
                    "minutes and saved 225. The last 25 minutes, on 8 "
                    "GPUs, are gone: 200 GPU-minutes of work to do "
                    "again. Run:ai does not save a job's progress for "
                    "it. A job can be written to save the moment it is "
                    "told to stop, and it gets 30 seconds for that, or "
                    "up to 5 minutes if set. This one was not written "
                    "that way."
                ),
                standard=(
                    "The honest cost is here. The sweep checkpoints "
                    "every 45 minutes to shared storage; it had 250 "
                    "minutes of progress and 225 saved, so "
                    "lostGpuMinutes is 25 x 8 = 200. Run:ai stops and "
                    "restarts workloads; saving state is the "
                    "workload's job. NVIDIA documents a signal hook "
                    "with 30 seconds by default, up to 5 minutes, to "
                    "save on exit, which this sweep does not use. "
                    "PhysicsAIFactory/ works out the checkpoint "
                    "interval for failures; eviction is the same "
                    "arithmetic."
                ),
                expert="Lost: 25 min x 8 GPUs = 200 GPU-min (45-min periodic checkpoints, no exit hook).",
            ),
            camera=frame("queue-vision", "node-pool", *_NODES, "checkpoint-store"),
            region_ids=["queue-vision", "node-3", "node-4", "checkpoint-store"],
            layer_reveal=_SUPPLY,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="how-often-to-save",
            title="How often to save depends on who can stop you",
            script=L(
                novice=(
                    f"Could the sweep have lost less? Saving is not free. "
                    f"Say each save stops the work for {_CK.write_minutes} "
                    f"minutes. Save too often and the time goes on saving. "
                    f"Save too seldom and a stop throws a lot away. The "
                    f"best gap depends on how often you expect to be "
                    f"stopped. A job on borrowed GPUs can be stopped at any "
                    f"moment. If that happens about every "
                    f"{_CK.borrow_mean_minutes} minutes, the best gap is "
                    f"about {_CK.borrower_interval_minutes} minutes, and a "
                    f"stop then costs {_CK.expected_loss_minutes:g} minutes "
                    f"of work on average, where a save every "
                    f"{_CK.fixed_interval_minutes} costs "
                    f"{_CK.fixed_expected_loss_minutes:g}. A job inside its "
                    f"own team's share is stopped only by a broken GPU, "
                    f"which is rare, and for it the same sum says to save "
                    f"less than once a day. These figures are guesses, and "
                    f"this day has only one stop in it."
                ),
                standard=(
                    f"The sweep's loss was set by its interval. If a write "
                    f"takes {_CK.write_minutes} minutes and a borrower is "
                    f"reclaimed on average every {_CK.borrow_mean_minutes}, "
                    f"the waste is the share of time spent writing plus the "
                    f"expected loss, and it is least at Young's interval, "
                    f"the square root of 2 x {_CK.write_minutes} x "
                    f"{_CK.borrow_mean_minutes}: about "
                    f"{_CK.borrower_interval_minutes} minutes. A reclaim "
                    f"then costs half an interval on average, "
                    f"{_CK.expected_loss_minutes:g} minutes of work against "
                    f"{_CK.fixed_expected_loss_minutes:g} at the sweep's "
                    f"{_CK.fixed_interval_minutes}. Run this day at "
                    f"{_CK.borrower_interval_minutes} minutes and the sweep "
                    f"loses {_CK.lost_gpu_minutes} GPU-minutes where it "
                    f"lost {_CK.fixed_lost_gpu_minutes}, but that is one "
                    f"draw: the reclaim happened to land soon after a "
                    f"write. Inside quota only hardware interrupts a "
                    f"workload, and the same formula gives "
                    f"{_IN_QUOTA_HOURS:.1f} hours for 8 GPUs. The write "
                    f"time, the reclaim interval and the GPU failure "
                    f"interval are estimates. The trace page plays this "
                    f"day under its checkpoint switch."
                ),
                expert=(
                    f"Young: sqrt(2 x {_CK.write_minutes} x "
                    f"{_CK.borrow_mean_minutes}) = "
                    f"{_CK.borrower_interval_minutes} min while borrowing, "
                    f"{_IN_QUOTA_HOURS:.1f} h in quota. Expected loss "
                    f"{_CK.expected_loss_minutes:g} vs "
                    f"{_CK.fixed_expected_loss_minutes:g} min. Inputs are "
                    f"estimates; one reclaim."
                ),
            ),
            camera=frame("kai-scheduler", *_PROJECTS, *_QUEUES, "node-pool", *_NODES, "checkpoint-store"),
            region_ids=[
                "kai-scheduler", "node-pool", "project-nlp", "node-3", "node-4",
                "project-vision", "queue-vision", "checkpoint-store",
            ],
            layer_reveal=_SUPPLY,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="resumed-inside-quota",
            title="Resumed, inside quota this time",
            script=L(
                novice=(
                    "At six in the evening Vision's first training job "
                    "finishes and frees 8 GPUs. The sweep, which has "
                    "waited 229 minutes, starts again without anyone "
                    "resubmitting it. It reads its saved progress from "
                    "the shared disk and continues from minute 225. "
                    "This time Vision is using exactly 12, so the "
                    "sweep is inside the promise and cannot be taken "
                    "away again. With walls between teams, this would "
                    "be the first minute the sweep had ever run."
                ),
                standard=(
                    "At 18:00 Vision's training job completes and the "
                    "sweep, pending for 229 minutes, is bound again in "
                    "the in-quota pass: Vision is at 4 + 8 = 12. It "
                    "loads its checkpoint from shared storage, as "
                    "NVIDIA's documentation says the startup script "
                    "must, and continues from minute 225. Under the "
                    "static partition this is the sweep's first start, "
                    "480 minutes after submission."
                ),
                expert="18:00: v-train done; sweep rebinds in-quota from the 225-min checkpoint.",
            ),
            camera=frame(*_PROJECTS, *_QUEUES, "node-pool", *_NODES, "checkpoint-store"),
            region_ids=[
                "kai-scheduler", "node-pool", "project-vision", "node-2", "node-3",
                "checkpoint-store",
            ],
            layer_reveal=_SUPPLY,
            trace_cursor=7,
            duration_ms=22_000,
        ),
        TourStep(
            id="the-days-ledger",
            title="The day's ledger",
            script=L(
                novice=(
                    "At eight in the evening, add up the day. This way "
                    "of sharing kept 20,312 GPU-minutes of work. Walls "
                    "between the teams would have kept 17,440, and one "
                    "job would never have run. Lending with no taking "
                    "back would have kept a little more, 20,520, and "
                    "made NLP wait almost four hours for its own "
                    "share. Run:ai's price was 200 GPU-minutes of "
                    "repeated work and a one-minute wait. The numbers "
                    "come from an invented day. The rules are NVIDIA's."
                ),
                standard=(
                    "At 20:00 the ledger closes exactly: 20,520 "
                    "GPU-minutes allocated plus 4,440 idle is 32 GPUs "
                    "times 780 minutes, and the allocated minutes are "
                    "20,312 useful, 200 lost and 8 held during the "
                    "eviction. The static partition delivers 17,440 "
                    "useful; no-reclaim delivers 20,520 and a "
                    "230-minute wait inside quota. Only this policy "
                    "holds both counters at 0 on every step. The "
                    "demand is illustrative; the rules are from "
                    "NVIDIA's documentation."
                ),
                expert="20,312 useful vs 17,440 static vs 20,520 no-reclaim; 200 lost; owner wait 1 vs 230 min.",
            ),
            camera=whole_map(anatomy),
            region_ids=["kai-scheduler", "node-pool", "project-robotics", "node-4"],
            layer_reveal=_DECLARED,
            trace_cursor=8,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="nvidia-run-ai-tour",
        title="A quota is a guarantee, not a fence",
        intro=L(
            novice=(
                "A narrated walk through one day on a shared pool of "
                "GPUs: three teams, a promise to each, GPUs lent while "
                "idle and given back when asked for. The picture moves "
                "by itself and the captions stay on screen. Pause at any "
                "time to click around the map."
            ),
            standard=(
                "A narrated walk through one day on a pool shared under "
                "NVIDIA Run:ai, from the projects and their quotas to a "
                "reclaim and its cost. Pause at any point to explore "
                "the map; resuming restores the framing."
            ),
            expert="Narrated scheduling walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: PoolAnatomy) -> TourResponse:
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
