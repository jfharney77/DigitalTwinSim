"""The addresses each slot keeps, as data for the map's address cards (DCI-306).

The trace already carries what every slot presents on the wire
(``slot_identities``), and that list is empty while a slot's links are down.
The card on the map has to show what the slot is still holding then, and what
a newly seated sled's own cards carry before the profile is written to them.
This module serves those three things beside the trace, from the engine's own
functions; nothing is added to the trace.

Every address is the twin's illustrative value, not a Dell figure.
"""

from __future__ import annotations

from .engine import (
    MACS_PER_SLOT,
    SLOTS,
    factory_identities,
    pool_identities,
)
from .models import ReplaceState

#: States in which a sled is seated but the slot's profile is not yet on it.
NOT_YET_DEPLOYED = ("standby", "deploying")


def reserved() -> list[list[str]]:
    """What each slot's profile reserved from the pool, slot 1 first."""
    return [pool_identities(s) for s in SLOTS]


def roles() -> list[str]:
    """What each of a slot's lines is: virtual MACs first, then WWPNs."""
    n = len(pool_identities(SLOTS[0]))
    return ["vmac" if i < MACS_PER_SLOT else "vwwpn" for i in range(n)]


def profile_on_sled(state: ReplaceState) -> list[bool]:
    """Per slot: a sled is seated and carries this slot's profile. False for
    an empty bay and for a sled seated but not yet deployed to."""
    return [
        tag is not None and st not in NOT_YET_DEPLOYED
        for tag, st in zip(state.sled_tags, state.slot_states)
    ]


def tags_in(traces: list[list[ReplaceState]]) -> list[str]:
    """Every service tag the given traces seat anywhere, sorted."""
    return sorted(
        {tag for trace in traces for s in trace for tag in s.sled_tags if tag}
    )


def factory(traces: list[list[ReplaceState]]) -> dict[str, list[str]]:
    """Each sled's own burned-in addresses, by service tag."""
    return {tag: factory_identities(tag) for tag in tags_in(traces)}
