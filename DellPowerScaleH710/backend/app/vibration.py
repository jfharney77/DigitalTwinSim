"""Do the chassis's own fans slow its disks? (DCI-323)

The trace caps the H710 pool's read at the disk ceiling: 4 nodes x 15 drives
x 200 MB/s. That 200 MB/s is a bench figure. This module asks what the fans'
blade-pass tone does to it, with the chain in ``twinkit.vibration``: fan
speed, tone, carrier, servo, the write-inhibit limit, and a revolution lost
for every wedge outside it.

Two drives are offered. ``exos-x18`` takes two figures from Seagate's Exos
X18 SATA product manual and fits one number, the feed-forward gain, so that
the manual's rotary vibration leaves exactly the 90 % of write throughput it
promises "greater than". ``no-feed-forward`` is the catalog spec's own set of
estimates. Neither is the H710's drive: Dell names none.

The fan forcing (how hard a fan at a given speed turns the drive carrier) is
an estimate with no published basis, so the reader moves it. Nothing here
touches the trace or the read ceilings; it is a separate route. Pure, like
the engine. Derivation and deviations: ``spec_fan_vibration.md``.
"""

from __future__ import annotations

import dataclasses
import math

from twinkit import vibration as V

from .engine import CONSTANTS, pools
from .models import (
    DemandRow,
    SkipChoice,
    VibrationInput,
    VibrationOption,
    VibrationResponse,
    VibrationRow,
)

EXOS_MANUAL = "https://www.seagate.com/www-content/product-content/enterprise-hdd-fam/exos-x18/_shared/en-us/docs/100865854a.pdf"

#: Read from the manual on 2026-12-19.
EXOS_KTPI = 482.0                 # "Track density, KTPI (ktracks/in avg.)"
EXOS_SPINDLE_RPM = 7200
EXOS_RV_RMS = 12.5                # "Random Rotary Operating Vibration 20-1500Hz: 12.5 rads/s^2"
EXOS_RV_BAND_HZ = (20.0, 1500.0)
EXOS_RV_THROUGHPUT = 0.90         # "greater than 90% throughput for sequential and random write"
EXOS_MAX_DRIVE_C = 60.0           # "maximum allowable drive reported temperature"

NM_PER_INCH = 25.4e6

#: The reader's choices. All estimates.
FORCINGS = (3.0, 6.0, 12.0)       # rad/s^2 at 6,000 rpm
FORCING_DEFAULT = 3.0             # the catalog spec's figure
FORCING_REF_RPM = 6000
DEMAND_RPM = (5000, 6000, 7000, 7700, 9000, 11000, 12000)
DRIVE_MAX_C = (45.0, EXOS_MAX_DRIVE_C)
SWEEP_RPM = tuple(range(3000, 13001, 100))
FLOOR = 0.9

#: The fan curve and the drive's temperature rise. Estimates.
CURVE_MIN_RPM, CURVE_MAX_RPM = 4000, 12000
CURVE_BASE_C = 25.0
CURVE_RPM_PER_C = 400.0
RISE_REF_C = 12.0                 # drive over inlet at RISE_REF_RPM
RISE_REF_RPM = 6000.0

DRIVES: dict[str, VibrationOption] = {
    "exos-x18": VibrationOption(
        id="exos-x18",
        name="Fitted to a published tolerance",
        note=(
            "Track pitch and rotary vibration tolerance from Seagate's Exos X18 "
            "manual; one gain fitted to them. The other figures are estimates."
        ),
    ),
    "no-feed-forward": VibrationOption(
        id="no-feed-forward",
        name="No vibration feed-forward",
        note="Every figure an estimate, and a drive that does not sense the chassis turning.",
    ),
}
DRIVE_DEFAULT = "exos-x18"

_SPEC_DRIVE = V.DEFAULT


def _fitted() -> V.VibrationConfig:
    base = dataclasses.replace(
        _SPEC_DRIVE, track_pitch_nm=NM_PER_INCH / (EXOS_KTPI * 1000.0),
        spindle_rpm=EXOS_SPINDLE_RPM)
    gain = V.calibrate_ff_gain(EXOS_RV_RMS, *EXOS_RV_BAND_HZ, EXOS_RV_THROUGHPUT, base)
    return dataclasses.replace(base, ff_gain=gain)


_CONFIGS: dict[str, V.VibrationConfig] = {
    "exos-x18": _fitted(),
    "no-feed-forward": _SPEC_DRIVE,
}


def config(drive: str = DRIVE_DEFAULT, forcing: float = FORCING_DEFAULT) -> V.VibrationConfig:
    """The drive, with the fan forcing scaled to ``forcing`` rad/s^2 at 6,000
    rpm. The default leaves the catalog spec's constant as it is (3.004)."""
    cfg = _CONFIGS[drive]
    return dataclasses.replace(cfg, k_alpha=cfg.k_alpha * forcing / FORCING_DEFAULT)


def h710_pool():
    return next(p for p in pools() if p.id == "h710")


def demanded_rpm(inlet_c: float) -> float:
    """The fan curve: speed the controller asks for at an inlet temperature."""
    rpm = CURVE_MIN_RPM + CURVE_RPM_PER_C * (inlet_c - CURVE_BASE_C)
    return min(CURVE_MAX_RPM, max(CURVE_MIN_RPM, rpm))


def inlet_for(rpm: float) -> float:
    """The inlet temperature at which the curve asks for ``rpm``."""
    return CURVE_BASE_C + (rpm - CURVE_MIN_RPM) / CURVE_RPM_PER_C


def _row(rpm: float, cfg: V.VibrationConfig, bench: float) -> dict:
    amp = V.residual_nm(rpm, cfg)
    w = V.write_eta(rpm, cfg)
    return dict(
        fan_rpm=round(rpm),
        blade_pass_hz=round(V.blade_pass_hz(rpm, cfg.fan_blades), 1),
        accel_rad_per_s_sq=round(V.alpha_rad_s2(rpm, cfg), 3),
        residual_nm=round(amp, 3),
        residual_over_write_limit=round(amp / cfg.write_limit_nm, 3),
        write_fraction=round(w, 4),
        read_fraction=round(V.read_eta(rpm, cfg), 6),
        write_ceiling_mbps=round(bench * w, 1),
    )


def _inputs(drive: str, cfg: V.VibrationConfig, forcing: float) -> list[VibrationInput]:
    fitted = drive == "exos-x18"
    est = "estimate"
    rows = [
        ("forcing", "Fan forcing at 6,000 rpm", forcing, "rad/s^2",
         "estimate, with no published basis; grows with speed squared", False),
        ("fan_blades", "Fan blades", cfg.fan_blades, "blades", f"{est}; Dell publishes no fan figure for this chassis", False),
        ("carrier_fn_hz", "Drive carrier's natural frequency", cfg.carrier_fn_hz, "Hz", est, False),
        ("carrier_zeta", "Carrier damping ratio", cfg.carrier_zeta, "", est, False),
        ("head_radius_mm", "Head radius", cfg.head_radius_m * 1000, "mm", f"{est}: mid-stroke on a 3.5-inch platter", False),
        ("servo_fc_hz", "Servo crossover", cfg.servo_fc_hz, "Hz", est, False),
        ("servo_zeta", "Servo damping ratio", cfg.servo_zeta, "", est, False),
        ("track_pitch_nm", "Track pitch", round(cfg.track_pitch_nm, 2), "nm",
         f"25.4 mm / 482,000 tracks per inch, {EXOS_MANUAL}" if fitted else f"{est} (about 565,000 tracks per inch)",
         fitted),
        ("write_limit_pct", "Write-inhibit limit", cfg.write_limit_frac * 100, "% of pitch", est, False),
        ("read_limit_pct", "Read-retry limit", cfg.read_limit_frac * 100, "% of pitch", est, False),
        ("runout_pct", "Runout, one deviation", cfg.runout_frac * 100, "% of pitch", est, False),
        ("wedges", "Servo wedges per track", cfg.wedges, "wedges", est, False),
        ("spindle_rpm", "Spindle speed", cfg.spindle_rpm, "rpm",
         EXOS_MANUAL if fitted else f"{est}: a nearline drive", fitted),
        ("ff_gain", "Residual left after feed-forward", round(cfg.ff_gain, 4), "",
         (f"fitted: the gain at which {EXOS_RV_RMS} rad/s^2 of random rotary vibration, "
          f"{EXOS_RV_BAND_HZ[0]:.0f} to {EXOS_RV_BAND_HZ[1]:,.0f} Hz, leaves exactly 90 % of write "
          f"throughput. The manual promises more than 90 % ({EXOS_MANUAL}). Assumes a flat spectrum; "
          "the manual's is shaped and its shape was not read")
         if fitted else "none: the drive does not sense the chassis turning", False),
        ("bench_mbps", "One drive, undisturbed", CONSTANTS["hdd_seq_mbps"].value, "MB/s",
         "the twin's estimate; the Exos X18 manual gives 270 MB/s at most, at the outer tracks", False),
        ("curve", "Fan curve", CURVE_RPM_PER_C, "rpm per degree C",
         f"{est}: {CURVE_MIN_RPM:,} rpm at {CURVE_BASE_C:.0f} C inlet, up to {CURVE_MAX_RPM:,}", False),
        ("rise", "Drive over inlet at 6,000 rpm", RISE_REF_C, "C", f"{est}; falls as airflow rises", False),
    ]
    return [VibrationInput(id=i, label=l, value=v, unit=u, basis=b, sourced=s) for i, l, v, u, b, s in rows]


def vibration(drive: str = DRIVE_DEFAULT, forcing: float = FORCING_DEFAULT) -> VibrationResponse:
    cfg = config(drive, forcing)
    pool = h710_pool()
    bench = float(pool.disk_ceiling_mbps)
    band = V.skip_band(cfg, FLOOR)
    worst = V.worst_rpm(cfg)

    demands = []
    for rpm in DEMAND_RPM:
        inlet = inlet_for(rpm)
        choices = []
        for limit in DRIVE_MAX_C:
            d = V.skip_decision(rpm, band, inlet, limit, RISE_REF_C, RISE_REF_RPM)
            choice = d.choice
            if choice == "jump-high" and d.run_rpm > CURVE_MAX_RPM:
                # The fans cannot reach the far edge: hold the near one, hot.
                d = V.skip_decision(rpm, band, inlet, math.inf, RISE_REF_C, RISE_REF_RPM)
                choice = "hold-low-hot"
            w = V.write_eta(d.run_rpm, cfg)
            choices.append(SkipChoice(
                drive_max_c=limit,
                choice=choice,
                # Outward, so the speed shown is never inside the band.
                run_rpm=(math.floor(d.run_rpm) if choice.startswith("hold-low")
                         else math.ceil(d.run_rpm) if choice == "jump-high" else round(d.run_rpm)),
                drive_temp_c=round(d.drive_temp_c, 1),
                write_fraction=round(w, 4),
                write_ceiling_mbps=round(bench * w, 1),
                fan_power_ratio=round(d.fan_power_ratio, 2),
            ))
        demands.append(DemandRow(
            **_row(rpm, cfg, bench),
            inlet_c=round(inlet, 2),
            drive_temp_c=round(V.drive_temp_c(rpm, inlet, RISE_REF_C, RISE_REF_RPM), 1),
            choices=choices,
        ))

    return VibrationResponse(
        drive=drive,
        drives=list(DRIVES.values()),
        forcing=forcing,
        forcings=list(FORCINGS),
        pool_name=pool.name,
        pool_drives=pool.drives,
        bench_mbps_per_drive=CONSTANTS["hdd_seq_mbps"].value,
        bench_ceiling_mbps=bench,
        floor=FLOOR,
        band_low_rpm=None if band is None else math.floor(band[0]),
        band_high_rpm=None if band is None else math.ceil(band[1]),
        band_power_ratio=None if band is None else round(V.fan_power_ratio(band[1], band[0]), 2),
        worst=VibrationRow(**_row(worst, cfg, bench)),
        peak_accel_rms_rad_per_s_sq=round(V.alpha_rad_s2(worst, cfg) / math.sqrt(2.0), 2),
        sweep=[VibrationRow(**_row(n, cfg, bench)) for n in SWEEP_RPM],
        demands=demands,
        drive_max_options=list(DRIVE_MAX_C),
        fan_max_rpm=CURVE_MAX_RPM,
        revolution_ms=round(cfg.revolution_ms, 2),
        feed_forward_gain=round(cfg.ff_gain, 4),
        inputs=_inputs(drive, cfg, forcing),
    )
