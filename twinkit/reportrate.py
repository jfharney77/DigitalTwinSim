"""Report rate and the wait for the next report (DCI-347).

An input device that reports at a fixed rate sends one report every
``1 / rate`` seconds. An event that happens at a moment unrelated to that
clock (a finger on a button) waits for the next report: nothing if it lands
on a report, a whole interval if it just missed one, and half an interval on
average when every moment in the interval is equally likely.

Pure arithmetic with nothing imported, so an engine can use it and stay
pure. The Alienware Pro mouse twin uses it for its one idea; the constant
``USB_POLL_WAIT_MS = 0.5`` in ``NvidiaReflex/backend/app/engine.py`` is
``avg_wait_ms(1000)``.
"""

from __future__ import annotations


def _check(rate_hz: float) -> float:
    if not rate_hz > 0:
        raise ValueError(f"report rate must be positive, got {rate_hz!r}")
    return float(rate_hz)


def interval_ms(rate_hz: float) -> float:
    """Milliseconds between two reports at ``rate_hz`` reports a second."""
    return 1000.0 / _check(rate_hz)


def worst_wait_ms(rate_hz: float) -> float:
    """The longest an event can wait for the next report: one interval."""
    return interval_ms(rate_hz)


def avg_wait_ms(rate_hz: float) -> float:
    """The mean wait for the next report when the event is equally likely
    anywhere in the interval: half of it."""
    return interval_ms(rate_hz) / 2.0


def avg_wait_saved_ms(from_hz: float, to_hz: float) -> float:
    """Average wait removed by going from one report rate to another.
    Negative when ``to_hz`` is the slower rate."""
    return avg_wait_ms(from_hz) - avg_wait_ms(to_hz)
