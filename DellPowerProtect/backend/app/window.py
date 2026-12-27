"""How long the air gap has to stay open: one division, in closed form (DCI-395).

    T_open   = U / (eta * B) + T_setup
    exposure = T_open / P
    U_max(W) = eta * B * (W - T_setup)

``U`` is the unique (already deduplicated) data that has to cross, ``B`` the
replication link's line rate, ``eta`` the share of that rate that carries
data, ``T_setup`` the time to open, verify and close, ``P`` the sync period
and ``W`` the window the operator allows.

Pure arithmetic: no IO, no clock, no state. Terabytes are decimal (1e12
bytes) and link rates are decimal gigabits per second, as link speeds are
sold.

**What is sourced and what is not.** Dell's Cyber Recovery reference
architecture (H18661.4, read 2026-12-18) recommends "the fastest link speed
possible, preferably 10 Gb/s Ethernet", says the replication link is
"supported up to 25 Gb/s", and lists "replication window enforcement that
stops a sync operation if it runs longer than the replication window". Those
are the two link rates below and the ``stop`` policy in ``app/replication.py``.
Dell publishes no sizing formula there: the division above is this twin's
arithmetic, not Dell's method, and ``ETA``, ``SETUP_MIN``, ``WINDOW_H`` and
``PERIOD_H`` are this twin's estimates.
"""

from __future__ import annotations

# Dell's reference architecture: 10 GbE preferred, supported up to 25 Gb/s.
RECOMMENDED_GBPS = 10.0
MAX_SUPPORTED_GBPS = 25.0

# Estimates. None of these is a Dell figure.
ETA = 0.9          # share of the line rate that carries replicated data
SETUP_MIN = 5.0    # minutes to enable the link, verify, and disable it again
WINDOW_H = 1.0     # the window an operator allows; the engine's own hour
PERIOD_H = 24.0    # one sync a day, as in the engine's last day

BITS_PER_TB = 8e12  # decimal terabyte


def transfer_seconds(unique_tb: float, link_gbps: float, eta: float = ETA) -> float:
    """Seconds for ``unique_tb`` to cross at ``eta`` of the line rate."""
    if unique_tb < 0:
        raise ValueError("unique_tb must not be negative")
    if link_gbps <= 0 or not 0 < eta <= 1:
        raise ValueError("link_gbps must be positive and eta in (0, 1]")
    return unique_tb * BITS_PER_TB / (eta * link_gbps * 1e9)


def open_hours(
    unique_tb: float,
    link_gbps: float,
    eta: float = ETA,
    setup_min: float = SETUP_MIN,
) -> float:
    """``T_open``: hours the gap is open to move ``unique_tb`` across."""
    if setup_min < 0:
        raise ValueError("setup_min must not be negative")
    return transfer_seconds(unique_tb, link_gbps, eta) / 3600 + setup_min / 60


def exposure(open_h: float, period_h: float = PERIOD_H) -> float:
    """Share of the sync period the gap is open, as a fraction."""
    if period_h <= 0:
        raise ValueError("period_h must be positive")
    return open_h / period_h


def max_unique_tb(
    link_gbps: float,
    eta: float = ETA,
    window_h: float = WINDOW_H,
    setup_min: float = SETUP_MIN,
) -> float:
    """``U_max``: the most unique data one window of ``window_h`` carries."""
    if link_gbps <= 0 or not 0 < eta <= 1:
        raise ValueError("link_gbps must be positive and eta in (0, 1]")
    usable_s = max(0.0, window_h * 3600 - setup_min * 60)
    return eta * link_gbps * 1e9 * usable_s / BITS_PER_TB


def required_gbps(unique_tb: float, hours: float) -> float:
    """The useful rate (Gb/s of data, after overhead) that moves
    ``unique_tb`` in ``hours``."""
    if hours <= 0:
        raise ValueError("hours must be positive")
    return unique_tb * BITS_PER_TB / (hours * 3600) / 1e9
