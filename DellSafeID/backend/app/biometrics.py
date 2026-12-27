"""Fingers, tries and the false-accept budget (DCI-290). Pure arithmetic.

The rest of this twin is about where the fingerprint secret is kept. This
module is about the other half of a fingerprint sign-in: how often the match
says yes to the wrong finger, and how often it says no to the right one.

Microsoft's Windows Hello biometric requirements set a ceiling on both for a
certified reader (``SENSORS``, read 2026-12-19). Those are limits a reader
must beat to be certified. They are not measurements of any Dell reader, and
a real reader may be far better.

A false accept rate is per comparison. A stranger's touch is compared with
every enrolled finger, and the stranger gets several touches::

    P(stranger in) = 1 - (1 - FAR) ** (fingers * tries)

That treats every comparison as independent, which is generous to the
attacker (the stranger brings the same few fingers to every try), so with the
certification ceiling for FAR it is an upper bound twice over.

``fallback_rate`` is the reject side for a fleet. A sign-in falls back to the
PIN when every allowed touch is rejected. Rejections cluster: a dry, wet or
cut finger fails all day. The same average reject rate gives hundreds of
times more fallbacks when it is concentrated on a few bad finger-days than
when it is spread evenly. The clustered constants are estimates.
"""

from __future__ import annotations

from typing import NamedTuple

REQUIREMENTS_URL = (
    "https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/windows-hello-biometric-requirements"
)
HELLO_FAQ_URL = "https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/faq"
TPM_URL = "https://learn.microsoft.com/en-us/windows/security/hardware-security/tpm/tpm-fundamentals"


class Sensor(NamedTuple):
    id: str
    label: str
    definition: str
    far_limit: float  # per comparison; the requirement is "less than" this
    frr_limit: float  # effective, real world, with anti-spoofing


#: Microsoft's fingerprint reader requirements, as limits.
SENSORS: tuple[Sensor, ...] = (
    Sensor("large", "Large area", "a sensor matrix of 160 x 160 pixels or more at 320 dpi or greater", 0.00001, 0.10),
    Sensor("small", "Small area", "a sensor matrix of less than 160 x 160 pixels at 320 dpi or greater", 0.00002, 0.10),
    Sensor("swipe", "Swipe", "a swipe sensor", 0.00002, 0.10),
)

#: Assumption. No Dell page that could be read says which class a ControlVault
#: reader is certified in; a reader in a power button is a small one.
DEFAULT_SENSOR = "small"
DEFAULT_FINGERS = 2
#: Assumption. Microsoft says biometric sign-in becomes unavailable "after
#: multiple unsuccessful attempts" and does not publish the number.
DEFAULT_TRIES = 5
MAX_FINGERS = 10
MAX_TRIES = 10

#: Windows locks a TPM 2.0 after this many authorization failures and forgets
#: one failure every ten minutes (TPM_URL). The PIN's own limit.
TPM_LOCK_FAILURES = 32
TPM_FORGET_MINUTES = 10
#: The Hello PIN prompt asks for a challenge phrase after this many wrong PINs.
PIN_CHALLENGE_AFTER = 3

#: Fleet defaults. Users and sign-ins are an example; the rest are estimates.
USERS = 1000
SIGNINS_PER_DAY = 8
FRR_GOOD = 0.05     # a normal finger-day
FRR_BAD = 0.50      # a dry, wet or cut finger
BAD_DAY = 0.05      # share of user-days that are bad


def impostor_accept(far: float, fingers: int, tries: int) -> float:
    """Chance a stranger is accepted within ``tries`` touches against
    ``fingers`` enrolled templates. An upper bound: see the module docstring."""
    if not 0.0 <= far <= 1.0:
        raise ValueError("far is a probability")
    if fingers < 1 or tries < 1:
        raise ValueError("at least one finger and one try")
    return 1.0 - (1.0 - far) ** (fingers * tries)


def pin_guess(digits: int, tries: int) -> float:
    """Chance of guessing a random PIN of ``digits`` digits in ``tries``
    different guesses."""
    if digits < 1 or tries < 0:
        raise ValueError("digits >= 1, tries >= 0")
    return min(1.0, tries / 10**digits)


def one_in(p: float) -> float:
    """A probability as "1 in N"."""
    if p <= 0:
        raise ValueError("no finite odds for a zero probability")
    return 1.0 / p


def fallback_rate(
    users: int = USERS,
    signins: int = SIGNINS_PER_DAY,
    tries: int = DEFAULT_TRIES,
    frr_good: float = FRR_GOOD,
    frr_bad: float = FRR_BAD,
    bad_day: float = BAD_DAY,
) -> dict[str, float]:
    """A day of sign-ins for a fleet. ``first_try_failures`` are sign-ins
    whose first touch was rejected; a fallback is a sign-in whose every
    allowed touch was. ``independent`` is the same average reject rate with no
    bad days, for the comparison."""
    for p in (frr_good, frr_bad, bad_day):
        if not 0.0 <= p <= 1.0:
            raise ValueError("rates are probabilities")
    if tries < 1:
        raise ValueError("at least one try")
    total = users * signins
    average = bad_day * frr_bad + (1.0 - bad_day) * frr_good
    clustered = total * (bad_day * frr_bad**tries + (1.0 - bad_day) * frr_good**tries)
    independent = total * average**tries
    return {
        "signins": float(total),
        "average_frr": average,
        "first_try_failures": total * average,
        "fallbacks_clustered": clustered,
        "fallbacks_independent": independent,
        "ratio": clustered / independent if independent > 0 else 0.0,
    }


def sensor(sensor_id: str) -> Sensor:
    for s in SENSORS:
        if s.id == sensor_id:
            return s
    raise KeyError(sensor_id)


#: The rows the page opens on: (sensor, fingers, tries).
TABLE_ROWS: tuple[tuple[str, int, int], ...] = (
    ("large", 1, 1),
    ("large", 1, 5),
    ("large", 2, 5),
    ("large", 10, 5),
    ("small", 2, 5),
    ("small", 10, 5),
)
