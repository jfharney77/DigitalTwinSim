"""What the machine does after the stop signal reaches its drive. Pure.

The stop ledger ends when the drive removes torque. A moving mass does not end
there: it coasts on friction, or runs on until a holding brake bites, or is
ramped down under torque before the torque is taken away. This module computes
that mechanical stage, in integer milliseconds and millimetres, rounded up.

Three stop types, after IEC 61800-5-2 as drive makers quote it (the standard is
sold and was not read):

* ``sto-coast``: safe torque off, then friction only.
* ``sto-brake``: safe torque off, then a holding brake engages after a delay.
  The speed is taken as unchanged during the delay; on a vertical axis
  gravity adds speed during it.
* ``ss1``: safe stop 1: a ramp under torque, then torque off at standstill.

A vertical axis with ``sto-coast`` is refused (``MachineSpec``): with torque
off and no brake, gravity keeps it moving and there is no standstill to
compute.

Every speed, deceleration and delay is an estimate chosen for this twin.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    MachineMotion,
    MachineSpec,
    MachinesResponse,
    SourceLink,
    SpeedPoint,
)

#: Standard gravity, mm/s^2, rounded.
GRAVITY_MM_S2 = 9_810


def _ceil(numerator: int, denominator: int) -> int:
    return -(-numerator // denominator)


DEFAULT_MACHINE = MachineSpec(
    id="servo-brake", name="Servo axis with a holding brake",
    axis="horizontal", stop_type="sto-brake",
    speed_mm_s=1_000, decel_mm_s2=6_250, brake_delay_ms=40,
)

AT_REST = MachineSpec(
    id="at-rest", name="Axis already at rest",
    axis="horizontal", stop_type="sto-coast",
    speed_mm_s=0, decel_mm_s2=2_000,
)

MACHINES: list[MachineSpec] = [
    DEFAULT_MACHINE,
    MachineSpec(
        id="servo-coast", name="Servo axis, no brake (coasts)",
        axis="horizontal", stop_type="sto-coast",
        speed_mm_s=1_000, decel_mm_s2=2_000,
    ),
    MachineSpec(
        id="servo-ss1", name="Servo axis, ramped down first (SS1)",
        axis="horizontal", stop_type="ss1",
        speed_mm_s=1_000, decel_mm_s2=5_000,
    ),
    MachineSpec(
        id="lift-brake", name="Vertical axis, moving down, with a brake",
        axis="vertical", stop_type="sto-brake",
        speed_mm_s=500, decel_mm_s2=5_000, brake_delay_ms=40,
    ),
    AT_REST,
]


def motion(machine: MachineSpec, signal_ms: int) -> MachineMotion:
    """The mechanical stage for ``machine`` when the drive acts on the stop at
    ``signal_ms`` after the fault. All times are since the fault."""
    v, a, d = machine.speed_mm_s, machine.decel_mm_s2, machine.brake_delay_ms
    delay = d if machine.stop_type == "sto-brake" and v else 0
    gravity = GRAVITY_MM_S2 if machine.axis == "vertical" and delay else 0
    # Speed when deceleration starts: gravity adds to it while the brake waits.
    v1 = v + _ceil(gravity * delay, 1000)
    ramp = _ceil(v1 * 1000, a)
    # Distance = delay at v (plus g d^2 / 2), then v1^2 / 2a. Kept in one
    # integer fraction so it is rounded once.
    num = 2 * a * (2 * v * delay * 1000 + gravity * delay * delay) + v1 * v1 * 2_000_000
    coast = _ceil(num, 4_000_000 * a)

    torque_removed = signal_ms + (ramp if machine.stop_type == "ss1" else 0)
    standstill = signal_ms + delay + ramp
    points = [(0, v), (signal_ms, v)]
    if delay:
        points.append((signal_ms + delay, v1))
    points.append((standstill, 0))
    return MachineMotion(
        machine=machine,
        signal_ms=signal_ms,
        torque_removed_ms=torque_removed,
        standstill_ms=standstill,
        stopping_ms=standstill - signal_ms,
        coast_mm=coast,
        curve=[SpeedPoint(ms=t, speed_mm_s=s) for t, s in points],
    )


SOURCES = [
    SourceLink(
        label=(
            "SEW-EURODRIVE documentation: safety subfunctions (STO and SS1-t "
            "according to IEC 61800-5-2, stop categories 0 and 1)"
        ),
        url="https://download.sew-eurodrive.com/download/html/30588332/en-EN/34298116619.html",
    ),
    SourceLink(
        label=(
            "ABB: Safe torque off application guide for ACSM1, ACS850 and "
            "ACQ810 drives (a running drive stopped by STO coasts)"
        ),
        url="https://library.e.abb.com/public/1b2451642cc428b6c1257b01004c1c06/EN_ACSM1_ACS850_ACQ810_STO_ApplicationGuide_H_screen.pdf",
    ),
]

NOTE = L(
    novice=(
        "Taking the push off a motor is not the same as stopping it. A "
        "moving arm keeps going until a brake or friction stops it, and it "
        "travels some distance in that time. A lifting arm with no brake "
        "would simply fall, so this panel does not offer one. Every speed "
        "and braking figure here is an estimate chosen for the example."
    ),
    standard=(
        "Safe torque off (STO) removes torque; it does not brake. Drive "
        "makers describe the three behaviours here: STO with the mass "
        "coasting, STO with a holding brake that needs time to engage, and "
        "safe stop 1 (SS1), a ramp under torque before the torque comes off. "
        "A vertical axis with torque off and no brake is refused, because "
        "gravity keeps it moving. Speeds, decelerations and the brake delay "
        "are estimates. IEC 61800-5-2 itself was not read."
    ),
    expert=(
        "STO is uncontrolled (stop category 0); SS1-t is category 1. "
        "Vertical axis without a brake refused. v, a and brake delay are "
        "estimates; IEC 61800-5-2 quoted second-hand."
    ),
)


def machines_response(signal_ms: int) -> MachinesResponse:
    return MachinesResponse(
        default_id=DEFAULT_MACHINE.id,
        machines=[motion(m, signal_ms) for m in MACHINES],
        note=NOTE,
        sources=SOURCES,
    )
