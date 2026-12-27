"""Pin once or pin per message: the registration cache (DCI-199).

The trace pins one 64 GB region and keeps it. Real applications send from many
buffers, and what happens then is arithmetic on the twin's own constants: the
link rate (through ``engine.transfer_ms``), the pin time (``REGISTER_MS``) and
the socket path's copy rate. Same purity rule as the engine: no FastAPI, no
IO, no timers, no randomness.

The model, per message of ``message_gb`` sent from one of ``buffers`` equally
sized buffers with Zipf popularity:

* pin every message, one after the other: ``transfer + pin``;
* an LRU registration cache holding ``cache`` buffers: ``transfer +
  (1 - h) * pin``, with the hit rate ``h`` from Che's approximation;
* pipelined (the next buffer is pinned while the current one transfers, which
  assumes it is known in time): only ``max(0, pin - transfer)`` shows;
* register once: the whole pool is pinned at startup, so ``h = 1``. It needs
  the pool to fit what the host can pin.

``REGISTER_MS`` is the twin's choice inside NVIDIA's "up to milliseconds",
the same for every message size: the GPUDirect RDMA guide (re-read
2026-12-12) says nothing about how pin time grows with region size.
Deregistration on eviction is not charged. The buffer mix is illustrative.
"""

from __future__ import annotations

from math import exp

from .anatomy import LINK_GBPS
from .engine import REGISTER_MS, SETUP_MS, socket_transfer_ms, transfer_ms
from .leveling import L
from .models import CacheInputs, CachePlan, CacheRow

DEFAULT_INPUTS = CacheInputs()

#: NVIDIA's own words, from the guide this twin already cites.
NVIDIA_BOUND = "taking up to milliseconds"


def zipf(k: int, alpha: float) -> list[float]:
    """Request probabilities of ``k`` buffers, most popular first."""
    if k < 1:
        raise ValueError("there must be at least one buffer")
    weights = [1 / (i ** alpha) for i in range(1, k + 1)]
    total = sum(weights)
    return [w / total for w in weights]


def che_hit_rate(probs: list[float], capacity: int) -> float:
    """LRU hit rate by Che's approximation: find the characteristic time T
    with ``sum(1 - exp(-p T)) == capacity``, then ``sum p (1 - exp(-p T))``."""
    if capacity <= 0:
        return 0.0
    if capacity >= len(probs):
        return 1.0

    def held(t: float) -> float:
        return sum(1 - exp(-p * t) for p in probs)

    low, high = 0.0, 1.0
    while held(high) < capacity:
        high *= 2
    for _ in range(100):
        mid = (low + high) / 2
        if held(mid) < capacity:
            low = mid
        else:
            high = mid
    return sum(p * (1 - exp(-p * high)) for p in probs)


def message_ms(message_gb: float) -> float:
    """Wire time of one message: ``engine.transfer_ms`` for one gigabyte,
    scaled (it is linear)."""
    return transfer_ms(1) * message_gb


def per_message_ms(message_gb: float, hit: float, pipelined: bool = False) -> float:
    """Time one message takes: its transfer plus whatever part of a pin the
    link has to wait for on a miss."""
    transfer = message_ms(message_gb)
    exposed = max(0.0, REGISTER_MS - transfer) if pipelined else REGISTER_MS
    return transfer + (1 - hit) * exposed


def link_share(message_gb: float, hit: float, pipelined: bool = False) -> float:
    """The part of the time the link is carrying payload."""
    return message_ms(message_gb) / per_message_ms(message_gb, hit, pipelined)


def hidden_from_gb() -> float:
    """Smallest message whose transfer covers a pin, so pipelining hides it."""
    return REGISTER_MS / transfer_ms(1)


def break_even_gb() -> float:
    """One message, once: setup plus the RDMA transfer against the socket
    path, ``SETUP_MS + transfer * s == socket * s``."""
    return SETUP_MS / (socket_transfer_ms(1) - transfer_ms(1))


def capacities(k: int) -> list[int]:
    """The cache sizes the table shows: for 192 buffers, 0, 16, 32, 64, 128
    and all of them."""
    return sorted({0, k // 12, k // 6, k // 3, 2 * k // 3, k})


def row(probs: list[float], capacity: int, message_gb: float) -> CacheRow:
    hit = che_hit_rate(probs, capacity)
    return CacheRow(
        cache_buffers=capacity,
        hit_rate=round(hit, 3),
        per_message_ms=round(per_message_ms(message_gb, hit), 3),
        link_share=round(link_share(message_gb, hit), 4),
        link_gbps=round(LINK_GBPS * link_share(message_gb, hit)),
        pipelined_ms=round(per_message_ms(message_gb, hit, True), 3),
        pipelined_share=round(link_share(message_gb, hit, True), 4),
    )


_STRATEGY_LABEL = {
    "pin-per-message": "pinning on every message, no cache",
    "cache": "a registration cache",
    "pipelining": "pipelining, no cache",
    "cache-and-pipelining": "a registration cache with pipelining",
    "register-once": "register once: the whole pool pinned at startup",
}


def strategy(inputs: CacheInputs) -> str:
    if inputs.cache >= inputs.buffers:
        return "register-once"
    if inputs.pipelined:
        return "pipelining" if inputs.cache == 0 else "cache-and-pipelining"
    return "pin-per-message" if inputs.cache == 0 else "cache"


def plan(inputs: CacheInputs = DEFAULT_INPUTS) -> CachePlan:
    probs = zipf(inputs.buffers, inputs.alpha)
    held = min(inputs.cache, inputs.buffers)
    hit = che_hit_rate(probs, held)
    share = link_share(inputs.message_gb, hit, inputs.pipelined)
    which = strategy(inputs)
    return CachePlan(
        inputs=inputs,
        strategy=which,
        strategy_label=_STRATEGY_LABEL[which],
        hit_rate=round(hit, 3),
        per_message_ms=round(per_message_ms(inputs.message_gb, hit, inputs.pipelined), 3),
        link_share=round(share, 4),
        link_gbps=round(LINK_GBPS * share),
        pool_gb=round(inputs.buffers * inputs.message_gb, 1),
        register_ms=REGISTER_MS,
        transfer_ms=message_ms(inputs.message_gb),
        hidden_from_gb=hidden_from_gb(),
        break_even_gb=break_even_gb(),
        table=[row(probs, c, inputs.message_gb) for c in capacities(inputs.buffers)],
        title="When setup returns to the data path",
        explanation=L(
            novice=(
                "Before the network card can read a block of memory, the "
                "computer has to lock it in place, which is called pinning. "
                f"Here that takes {REGISTER_MS} thousandths of a second. If "
                "it is done again for every message, the fast link sits "
                "idle while it happens. Three habits avoid that: remember "
                "which blocks are already locked (a cache), lock the next "
                "block while the current one is being sent (pipelining), or "
                "lock the whole pool once at the start and leave it locked."
            ),
            standard=(
                "Registration pins a buffer and programs the adapter's "
                "translation tables. Paid on every message it sits in the "
                "data path, so libraries keep a registration cache, which "
                "helps as far as the hit rate goes. Pipelining pins the next "
                "buffer while the current one transfers and hides the pin "
                "whenever the pin is no longer than the transfer. Registering "
                "the whole pool once at startup removes every later pin, if "
                "the pool fits what the host can pin."
            ),
            expert=(
                "Per message: transfer + (1 - h) x pin; h by Che's "
                "approximation for LRU. Pipelined: exposed pin - transfer "
                "per miss. Register once: h = 1, subject to the pin limit."
            ),
        ),
        basis=L(
            novice=(
                "The link speed, 800 billion bits a second, is NVIDIA's "
                f"figure. The {REGISTER_MS} thousandths of a second to pin "
                "is this twin's own choice: NVIDIA says only that pinning "
                f"is slow, '{NVIDIA_BOUND}', and does not say how it changes "
                "with the size of the block. The set of buffers and how "
                "often each is used are made up to show the idea."
            ),
            standard=(
                f"REGISTER_MS = {REGISTER_MS} is the twin's choice inside "
                f"NVIDIA's bound (the GPUDirect RDMA guide: '{NVIDIA_BOUND}'), "
                "used for every message size because the guide says nothing "
                "about how pin time scales with size. The buffer mix (equal "
                "buffers, Zipf popularity) is illustrative. Eviction's "
                "unpinning is not charged, so a miss costs more in practice. "
                "Che's figure is an approximation."
            ),
            expert=(
                f"Pin {REGISTER_MS} ms: twin's choice within NVIDIA's bound, "
                "size-independent (guide gives no scaling). Zipf mix "
                "illustrative; eviction uncharged; Che approximation."
            ),
        ),
    )
