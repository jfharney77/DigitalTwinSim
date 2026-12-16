"""How long DDR5 memory training takes for the DIMMs fitted (DCI-260).

Pure. A mental model, not firmware behaviour: the channels train in
parallel, the ranks on one channel train one after another, so the channel
with the most ranks sets the time.

    T_train = T_FIXED_S + T_PER_RANK_S * ranks on the fullest channel

All three constants are estimates of this twin. They were fitted so that the
build the trace has always played (32 dual-rank DIMMs) keeps its illustrative
120 s. Real time also depends on the firmware, the memory speed and the
margining options. No Dell or Intel figure is behind them, and this twin has
not confirmed which R770 BIOS setting, if any, reuses saved training.
"""

from __future__ import annotations

from dataclasses import dataclass

SOCKETS = 2
CHANNELS = SOCKETS * 8  # eight DDR5 channels per Xeon 6 socket
SLOTS_PER_CHANNEL = 2

T_FIXED_S = 20  # estimate: work done once however much is fitted
T_PER_RANK_S = 25  # estimate: one rank's timing and voltage sweeps
T_FAST_S = 10  # estimate: saved results loaded and checked, not redone

REBOOTS_PER_YEAR = 12  # a monthly patch cycle

#: The cycle_cost the default training step has always had.
FULL_CYCLE_COST = 6


@dataclass(frozen=True)
class Population:
    """Like DIMMs in every filled channel."""

    dimms_per_channel: int = 2
    ranks_per_dimm: int = 2
    channels_filled: int = CHANNELS

    def __post_init__(self) -> None:
        if self.dimms_per_channel not in (1, SLOTS_PER_CHANNEL):
            raise ValueError("a channel has two slots: 1 or 2 DIMMs")
        if self.ranks_per_dimm not in (1, 2):
            raise ValueError("this model covers single- and dual-rank DIMMs")
        if not 1 <= self.channels_filled <= CHANNELS:
            raise ValueError(f"1 to {CHANNELS} channels can be filled")

    @property
    def dimms(self) -> int:
        return self.dimms_per_channel * self.channels_filled

    @property
    def ranks_per_channel(self) -> int:
        """On the fullest channel. Empty channels do not shorten the wait."""
        return self.dimms_per_channel * self.ranks_per_dimm


DEFAULT = Population()

#: The builds the page offers: every channel filled, one or two DIMMs each.
POPULATIONS = [Population(d, r) for d in (1, 2) for r in (1, 2)]


def population_for(dimms: int, ranks: int) -> Population | None:
    """The offered build with this many DIMMs of this rank, or None."""
    for pop in POPULATIONS:
        if (pop.dimms, pop.ranks_per_dimm) == (dimms, ranks):
            return pop
    return None


def training_seconds(pop: Population = DEFAULT, warm: bool = False) -> int:
    """``warm`` reuses saved results, which needs unchanged memory."""
    if warm:
        return T_FAST_S
    return T_FIXED_S + T_PER_RANK_S * pop.ranks_per_channel


def training_cycle_cost(pop: Population = DEFAULT, warm: bool = False) -> int:
    """Playback dwell, in proportion to the default build's."""
    share = training_seconds(pop, warm) / training_seconds(DEFAULT)
    return max(1, round(FULL_CYCLE_COST * share))


def yearly_minutes_saved(pop: Population, reboots: int = REBOOTS_PER_YEAR) -> float:
    """Minutes a year one server stops waiting if every reboot reuses results."""
    return reboots * (training_seconds(pop) - training_seconds(pop, warm=True)) / 60
