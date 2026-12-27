"""The click's ledger with the monitor and the mouse chosen (DCI-339, and the
hook DCI-347 asked for). Pure; nothing here changes the trace.

``engine.ledger`` takes two optional arguments, ``scanout_ms`` and
``peripheral_ms``. This module fills them from a monitor's timing
(``monitors.py``) and a mouse's report rate (``twinkit.reportrate``), runs the
same ledger for Reflex on and off, and sets the result beside the trace's own
23.5 ms and 40 ms. With the default monitor and the default 1,000 Hz mouse it
reproduces them exactly, which a test pins.
"""

from __future__ import annotations

from twinkit.reportrate import avg_wait_ms, avg_wait_saved_ms, worst_wait_ms

from . import engine as e
from .leveling import L
from .models import LedgerResponse, LedgerStage, MonitorRow
from .monitors import BY_ID, DEFAULT_MONITOR_ID, MONITORS, Monitor

DEFAULT_MOUSE_RATE_HZ = 1000
MIN_MOUSE_RATE_HZ = 125
MAX_MOUSE_RATE_HZ = 8000

_ND = 3  # served to a thousandth of a millisecond


def peripheral_ms(mouse_rate_hz: int) -> float:
    """The mouse's own 1 ms plus the average wait for its next report."""
    return e.MOUSE_MS + avg_wait_ms(mouse_rate_hz)


def ledgers(monitor: Monitor, mouse_rate_hz: int) -> tuple[dict, dict]:
    """The Reflex-on and Reflex-off rows for this monitor and mouse."""
    kwargs = dict(scanout_ms=monitor.scanout_ms, peripheral_ms=peripheral_ms(mouse_rate_hz))
    return e.ledger("reflex", **kwargs), e.ledger("off", **kwargs)


def monitor_row(monitor: Monitor, mouse_rate_hz: int = DEFAULT_MOUSE_RATE_HZ) -> MonitorRow:
    on, off = ledgers(monitor, mouse_rate_hz)
    base_on, _ = ledgers(BY_ID[DEFAULT_MONITOR_ID], mouse_rate_hz)
    t = monitor.timing
    return MonitorRow(
        id=monitor.id,
        label=monitor.label,
        basis=monitor.basis,
        note=monitor.note,
        refresh_hz=int(t.refresh_hz) if t else 0,
        v_total=t.v_total if t else 0,
        line_time_us=round(t.line_time_s * 1e6, _ND) if t else 0.0,
        scanout_ms=round(monitor.scanout_ms, _ND),
        end_to_end_ms=round(e.end_to_end(on), _ND),
        cf_end_to_end_ms=round(e.end_to_end(off), _ND),
        change_ms=round(e.end_to_end(on) - e.end_to_end(base_on), _ND),
    )


def monitor_spread_ms() -> float:
    """The slowest monitor's scanout less the fastest's."""
    timed = [m.scanout_ms for m in MONITORS if m.timing is not None]
    return max(timed) - min(timed)


def study(monitor_id: str = DEFAULT_MONITOR_ID, mouse_rate_hz: int = DEFAULT_MOUSE_RATE_HZ) -> LedgerResponse:
    monitor = BY_ID[monitor_id]
    on, off = ledgers(monitor, mouse_rate_hz)
    trace_on, trace_off = e.ledger("reflex"), e.ledger("off")
    stages = [
        LedgerStage(
            stage=stage,
            ms=round(on[stage], _ND),
            cf_ms=round(off[stage], _ND),
            start_ms=round(on["_spans"][stage][0], _ND),
            end_ms=round(on["_spans"][stage][1], _ND),
            cf_start_ms=round(off["_spans"][stage][0], _ND),
            cf_end_ms=round(off["_spans"][stage][1], _ND),
            changed=round(on[stage], 9) != round(trace_on[stage], 9),
        )
        for stage in e.STAGES
    ]
    total, cf_total = e.end_to_end(on), e.end_to_end(off)
    saved = cf_total - total
    spread = monitor_spread_ms()
    row = monitor_row(monitor, mouse_rate_hz)
    scan = f"{row.scanout_ms:.3f}"
    return LedgerResponse(
        monitor=row,
        monitors=[monitor_row(m, mouse_rate_hz) for m in MONITORS],
        mouse_rate_hz=mouse_rate_hz,
        default_mouse_rate_hz=DEFAULT_MOUSE_RATE_HZ,
        poll_wait_ms=round(avg_wait_ms(mouse_rate_hz), 4),
        worst_poll_wait_ms=round(worst_wait_ms(mouse_rate_hz), 4),
        peripheral_ms=round(peripheral_ms(mouse_rate_hz), 4),
        stages=stages,
        end_to_end_ms=round(total, _ND),
        cf_end_to_end_ms=round(cf_total, _ND),
        saved_ms=round(saved, _ND),
        stage_sum_ms=round(e.stage_sum(on), _ND),
        change_ms=round(total - e.end_to_end(trace_on), _ND),
        trace_end_to_end_ms=e.end_to_end(trace_on),
        trace_cf_end_to_end_ms=e.end_to_end(trace_off),
        monitor_spread_ms=round(spread, _ND),
        mouse_saved_ms=round(avg_wait_saved_ms(DEFAULT_MOUSE_RATE_HZ, mouse_rate_hz), 4),
        aim_age_ms_with_frame_warp=round(
            e.aim_age_with_frame_warp(monitor.scanout_ms, peripheral_ms(mouse_rate_hz)), _ND
        ),
        summary=L(
            standard=(
                f"Going from a 144 Hz monitor to a 320 Hz one takes {spread:.1f} ms off "
                f"this click. Turning Reflex on takes {saved:.1f} ms off it. Both are "
                "the twin's estimates; the monitor's are from standard video timing."
            ),
            novice=(
                f"A faster screen helps a little: swapping a 144 Hz screen for a 320 Hz "
                f"one makes this click show up about {spread:.1f} thousandths of a second "
                f"sooner. Turning Reflex on makes it show up {saved:.1f} thousandths "
                "sooner. These are worked estimates, not measurements."
            ),
            plain=(
                f"A 320 Hz screen in place of a 144 Hz one saves about {spread:.1f} ms on "
                f"this click. Reflex saves {saved:.1f} ms. Both figures are estimates."
            ),
            technical=(
                f"Scanout to mid-screen spans {spread:.3f} ms between the 144 Hz and "
                f"320 Hz timings (CVT reduced blanking v2); Reflex removes {saved:.1f} ms "
                "of back pressure, queue wait and driver lead. Estimates."
            ),
            expert=f"Monitor 144 to 320 Hz: {spread:.3f} ms. Reflex: {saved:.1f} ms. Estimates.",
        ),
        scan_note=L(
            standard=(
                "On a variable-refresh monitor the panel waits for the frame, then "
                "draws it top to bottom at its top line rate. The frame rate does not "
                f"change that speed. Here the middle of the screen is reached {scan} ms "
                "after the scan starts."
            ),
            novice=(
                "The screen is drawn top to bottom at the monitor's top speed, even "
                "when the game is slower. This game makes 100 pictures a second, and "
                "a faster screen still paints each one at its own full speed. Here "
                f"the paint reaches the middle of the screen in {scan} thousandths of "
                "a second."
            ),
            plain=(
                "The screen paints each picture from top to bottom at its own top "
                "speed, however slow the game is. Here the paint reaches the middle "
                f"of the screen in {scan} ms."
            ),
            technical=(
                "Under VRR the scan starts when the frame arrives and runs at the "
                "panel's maximum line rate: scanout to mid-screen = (v_active / 2) x "
                f"line time, with line time = 1 / (v_total x max refresh). {scan} ms "
                + (
                    f"at v_total {row.v_total} and a {row.line_time_us:.3f} us line."
                    if row.v_total
                    else "is the trace's rounded constant, with no timing behind it."
                )
            ),
            expert=(
                f"Mid-screen {scan} ms; v_total {row.v_total}, line {row.line_time_us:.3f} us."
                if row.v_total
                else f"Mid-screen {scan} ms (constant, no timing)."
            ),
        ),
        mouse_note=L(
            standard=(
                f"At {mouse_rate_hz:,} reports a second a click waits "
                f"{avg_wait_ms(mouse_rate_hz):g} ms on average for the next report, and "
                f"{worst_wait_ms(mouse_rate_hz):g} ms at worst. The mouse's own 1 ms is "
                "illustrative."
            ),
            novice=(
                f"The mouse tells the PC about itself {mouse_rate_hz:,} times a second. "
                "A click has to wait for the next of those messages: "
                f"{avg_wait_ms(mouse_rate_hz):g} thousandths of a second on average."
            ),
            expert=f"{mouse_rate_hz} Hz: mean wait {avg_wait_ms(mouse_rate_hz):g} ms, worst {worst_wait_ms(mouse_rate_hz):g} ms.",
        ),
        model_note=(
            "Only two stages change: scanout takes the monitor's time to mid-screen and "
            "the peripheral stage takes the mouse's average report wait. Every other "
            "stage is the trace's. The scanout figure is the timing's floor: a monitor "
            "may scan below its top line rate in variable-refresh mode or add "
            "processing delay, and neither is modelled."
        ),
    )
