"""Inputs of different shapes: what the dynamic batcher cannot join.

``run_schedule`` (``app/engine.py``) is run over the trace's own 68 arrivals
with an input shape on each request. Triton batches two requests only if each
input has the same shape in both, unless the model config marks that input
``allow_ragged_batch``, and a request of another shape sends the pending batch
as it is
(https://github.com/triton-inference-server/server/blob/main/docs/user_guide/ragged_batching.md).
Four mixes are run: one shape, two strictly alternating, four drawn
at random, and those four padded to the longest.

The trace engine is untouched and pure. The one impurity here is the seeded
generator that draws the random mix (``random.Random(SEED)``), so the same
seed gives the same requests on every run. ``tests/test_shapes.py`` checks
that by reading this file's syntax tree.

What is the twin's own estimate: the lengths, the cost line, and the padding
factor. A request of any length costs ``EXEC_PER_ITEM_US`` when it is not
padded. Padding to the longest length costs longest / mean length times that
per request, the fixed cost of an execution unchanged.
"""

from __future__ import annotations

import random

from .engine import (
    EXEC_BASE_US,
    EXEC_PER_ITEM_US,
    MAX_BATCH_SIZE,
    MAX_QUEUE_DELAY_US,
    TOTAL_REQUESTS,
    Schedule,
    arrivals,
    dispatch_reason,
    end_us,
    gpu_busy_us_by,
    run_schedule,
    served_by,
    unaccounted_at,
)
from .leveling import L
from .models import Remedy, ShapeBatch, ShapeRow, ShapesResponse

#: Input lengths, in tokens, of the variable-length input. Illustrative.
SHAPE_LENGTHS: tuple[int, ...] = (32, 64, 96, 128)
#: The one-shape mix sends this length every time.
ONE_LENGTH = 64
#: The alternating mix.
ALTERNATING: tuple[int, int] = (64, 128)
#: Seed of the random mix.
SEED = 7


def one_shape() -> list[int]:
    return [ONE_LENGTH] * TOTAL_REQUESTS


def alternating() -> list[int]:
    return [ALTERNATING[i % 2] for i in range(TOTAL_REQUESTS)]


def random_four(seed: int = SEED) -> list[int]:
    """Each request's length drawn from ``SHAPE_LENGTHS``, each equally
    likely. Uses only ``Random.random()``, the sequence Python documents as
    reproducible across versions."""
    rng = random.Random(seed)
    return [
        SHAPE_LENGTHS[int(rng.random() * len(SHAPE_LENGTHS))]
        for _ in range(TOTAL_REQUESTS)
    ]


def padding_factor(lengths: list[int]) -> float:
    """Estimate: the padded length over the mean length sent."""
    return max(lengths) * len(lengths) / sum(lengths)


def run_mix(lengths: list[int], factor: float = 1.0) -> Schedule:
    """The trace's arrivals and configuration, with these input lengths."""
    return run_schedule(
        arrivals(),
        MAX_BATCH_SIZE,
        MAX_QUEUE_DELAY_US,
        shapes=[str(n) for n in lengths],
        padding_factor=factor,
    )


def _row(
    id: str,
    name: str,
    description: str,
    lengths: list[int],
    *,
    pad: bool = False,
) -> ShapeRow:
    """``pad`` pads every input to the longest length: the scheduler then
    sees one shape, and each request costs more. The lanes keep the lengths
    the clients actually sent."""
    factor = padding_factor(lengths) if pad else 1.0
    s = run_mix([max(lengths)] * len(lengths) if pad else lengths, factor)
    end = end_us(s)
    latencies = sorted(r.complete_us - r.arrival_us for r in s.requests)
    return ShapeRow(
        id=id,
        name=name,
        description=description,
        padded_length=max(lengths) if pad else None,
        padding_factor=round(factor, 3),
        requests_served=served_by(s, end),
        requests_dropped=unaccounted_at(s, end),
        executions=len(s.batches),
        mean_batch=round(TOTAL_REQUESTS / len(s.batches), 2),
        gpu_us=gpu_busy_us_by(s, end),
        # Nearest rank, an observed value, as on the frontier page.
        p99_us=latencies[int(0.99 * (len(latencies) - 1))],
        batches=[
            ShapeBatch(
                lengths=[lengths[i] for i in b.request_ids],
                reason=dispatch_reason(s, b),
            )
            for b in s.batches
        ],
    )


TITLE = "Inputs of different shapes"

INTRO = L(
    standard=(
        "The trace's 68 requests are identical, the best case for batching. "
        "Here the same arrivals carry a variable-length input. Triton batches "
        "requests together only when each input has the same shape in all of "
        "them, so which requests happen to be next to each other in the queue "
        "decides how much batching is left."
    ),
    novice=(
        "Every request on the main page is exactly the same size, which is "
        "the easiest case there is. Real requests differ: one sentence is "
        "short, the next is long. The model takes a stack of requests only "
        "if they are all the same size, like a tray that fits one size of "
        "cup. So this panel sends the same 68 requests at the same moments, "
        "but with different lengths, and counts how many times the GPU had "
        "to start."
    ),
    expert=(
        "Same arrivals and config, one shape per request. Equal-shape head "
        "run only; no reordering."
    ),
)

RULE = L(
    standard=(
        "The batcher takes requests in the order they arrived. A batch is the "
        "run of same-shaped requests at the head of the queue, up to 8. When "
        "the next request has another shape, the batch is sent as it is, "
        "without waiting out the delay, and the batcher does not look further "
        "back for a match."
    ),
    novice=(
        "The server takes requests strictly in turn, like a queue at a till. "
        "It keeps adding to the current group while the next request is the "
        "same size, up to eight. The moment the next one is a different size, "
        "it sends off the group it has, even if that group is one request. "
        "It never skips ahead to find another of the right size."
    ),
    expert=(
        "GetDynamicBatch: shape mismatch at the cursor marks the payload "
        "saturated and sends the pending batch. FIFO, no search past it."
    ),
)

REMEDIES: list[Remedy] = [
    Remedy(
        name="Pad at the client",
        text=L(
            standard=(
                "The client pads every input to one length, or to a few. "
                "Batches form again, and the GPU also computes the padding."
            ),
            novice=(
                "Before sending, the program that asks can fill short "
                "requests out with blanks until all are the same size. They "
                "can then travel together, but the GPU spends time on the "
                "blanks too."
            ),
            expert="Pad to fixed length(s); batching restored, padded elements computed.",
        ),
    ),
    Remedy(
        name="Bucket into separate models",
        text=L(
            standard=(
                "Serve one model entry per length range and route each request "
                "to its bucket, padding only up to the bucket's length. Each "
                "queue then holds one shape, but fills more slowly. Not "
                "simulated here."
            ),
            novice=(
                "Set up several copies of the model, one for short requests, "
                "one for longer ones, and send each request to the matching "
                "copy. Less filling with blanks is needed, but each copy gets "
                "fewer requests, so its groups take longer to fill. This "
                "panel does not simulate it."
            ),
            expert="Per-length-range model entries; less padding, thinner queues. Not simulated.",
        ),
    ),
    Remedy(
        name="allow_ragged_batch",
        text=L(
            standard=(
                "Mark the input ragged in the model config and Triton batches "
                "different lengths without the shape check. The model must "
                "accept it: the ONNX Runtime, TensorFlow, PyTorch and TensorRT "
                "backends concatenate ragged inputs into one 1-dimensional "
                "tensor, so the model usually needs a batch input giving each "
                "request's offsets. Not simulated here."
            ),
            novice=(
                "A setting in the model's configuration file tells Triton to "
                "group requests of different sizes anyway. The model has to be "
                "built for it: the requests arrive joined end to end in one "
                "long list, along with a note saying where each one ends. This "
                "panel does not simulate it."
            ),
            expert=(
                "input { allow_ragged_batch: true } plus batch_input (e.g. "
                "BATCH_ACCUMULATED_ELEMENT_COUNT); ORT/TF/PyTorch/TensorRT "
                "concatenate to 1-D. Not simulated."
            ),
        ),
    ),
]

COST_NOTE = L(
    standard=(
        "Estimates of this twin: the lengths, and a cost of "
        f"{EXEC_BASE_US:,} µs per execution plus {EXEC_PER_ITEM_US:,} µs per "
        "request whatever its length. Padding multiplies the per-request part "
        "by the padded length over the mean length sent. A real model's cost "
        "against length has to be measured. Strictly alternating shapes are "
        "the worst case, not a typical one; the random mix is the one to "
        "compare with."
    ),
    novice=(
        "The timings here are made up to show the idea, not measured. Each "
        f"start costs {EXEC_BASE_US:,} µs and each request adds "
        f"{EXEC_PER_ITEM_US:,} µs, and a padded request adds more because it "
        "is longer. Sizes that take turns perfectly are the unluckiest "
        "possible order. The random mix is closer to what you might see."
    ),
    expert=(
        f"Illustrative: {EXEC_BASE_US:,} + {EXEC_PER_ITEM_US:,}·b µs; padded "
        "per-item × (max len / mean len). Alternating is the worst case."
    ),
)


def shape_rows() -> list[ShapeRow]:
    mixed = random_four()
    a, b = ALTERNATING
    return [
        _row(
            "one", "One shape", f"Every input is {ONE_LENGTH} tokens.", one_shape()
        ),
        _row(
            "alternating",
            "Two shapes, alternating",
            f"{a} and {b} tokens in strict turn: the worst case.",
            alternating(),
        ),
        _row(
            "random",
            "Four shapes, random",
            f"{', '.join(map(str, SHAPE_LENGTHS))} tokens, each equally likely "
            f"(seed {SEED}).",
            mixed,
        ),
        _row(
            "padded",
            "Four shapes, padded",
            f"The same random requests, each padded to {max(mixed)} tokens.",
            mixed,
            pad=True,
        ),
    ]


def shapes_response() -> ShapesResponse:
    return ShapesResponse(
        title=TITLE,
        intro=INTRO,
        rule=RULE,
        remedies=REMEDIES,
        cost_note=COST_NOTE,
        shape_lengths=list(SHAPE_LENGTHS),
        rows=shape_rows(),
    )
