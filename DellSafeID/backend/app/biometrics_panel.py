"""The ``/api/biometrics`` answer (DCI-290): Microsoft's reader limits, the
stranger's odds for the opening policy, the PIN beside them, and the fleet's
day under even and clustered reject rates. The page's sliders redo the same
sums in ``frontend/src/biometrics.ts``, tested against this answer."""

from __future__ import annotations

from . import biometrics as B
from .leveling import L
from .models import (
    BiometricSensor,
    BiometricSource,
    BiometricsResponse,
    FleetCase,
    ImpostorRow,
    PinRow,
)

FINDING = L(
    standard=(
        "The chip keeps the template safe. How often it says yes to the wrong finger is a policy "
        "choice. A reader's false accept rate is per comparison, and a stranger's touch is "
        "compared with every enrolled finger on every try, so fingers and tries multiply. Ten "
        "fingers and five tries on a small reader at Microsoft's limit is about 1 in 1,000, twice "
        "the odds of guessing a random four-digit PIN in the same five tries."
    ),
    novice=(
        "The laptop locks your fingerprint away where nothing else can read it. A separate "
        "question is how picky the reader is. Now and then a reader will accept a finger that is "
        "not yours. Each finger you register is one more finger a stranger's touch could be "
        "mistaken for, and each try they are allowed is one more chance. Register all ten fingers "
        "and allow five tries, and a stranger has about a 1 in 1,000 chance, which is worse than "
        "a four-digit code with five guesses."
    ),
    plain=(
        "Where the fingerprint is kept is one question. How often the reader wrongly says yes is "
        "another, and the person who sets the rules decides it. The reader's error rate is for "
        "one comparison. A stranger's touch is checked against every registered finger, on every "
        "try, so the two numbers multiply. Ten fingers and five tries on a small reader comes to "
        "about 1 in 1,000. A random four-digit PIN with five guesses is 1 in 2,000."
    ),
    technical=(
        "P(impostor accepted) = 1 - (1 - FAR)^(m k) for m enrolled templates and k attempts. At "
        "Microsoft's small-area limit (FAR < 0.002 %) with m = 10 and k = 5 that is 0.1 %, "
        "against 5 / 10^4 = 0.05 % for a uniformly random four-digit PIN in five distinct "
        "guesses. At the large-area limit (0.001 %) the same policy only matches the PIN."
    ),
    expert="P = 1 - (1 - FAR)^(mk). Small-area limit, m = 10, k = 5: 1 in 1,000; four-digit PIN, five guesses: 1 in 2,000.",
)

FLOOR = L(
    standard=(
        "The rates are Microsoft's limits for a certified reader, not measured values for a Dell "
        "model. A reader must do better than the limit to be certified and may do much better. "
        "The sum also treats every comparison as independent, when a stranger brings the same "
        "fingers to every try. So these odds are the worst a certified reader is allowed to be, "
        "not what a given laptop does. Which class Dell's readers are certified in was not found "
        "on a page that could be read; the small-area default is an assumption."
    ),
    novice=(
        "These are not test results for this laptop. Microsoft sets a pass mark that every "
        "approved reader has to beat, and the numbers here are that pass mark. A real reader may "
        "be far better than it. We also counted every try as a completely fresh chance, which is "
        "kinder to the stranger than real life. Read the odds as the worst case the rules allow. "
        "We could not find out which kind of reader Dell fits, so we guessed the smaller kind."
    ),
    plain=(
        "The error rates are Microsoft's limits for approved readers. They are not measurements "
        "of a Dell reader, which may be much better. The sum also assumes each try is "
        "independent, which overstates the stranger's chance. Treat the result as the worst an "
        "approved reader may be. Dell's reader class was not found, so the small one is assumed."
    ),
    technical=(
        "FAR and FRR are Windows Hello certification ceilings (FAR < 0.001 % large area, < 0.002 % "
        "small area and swipe; effective FRR < 10 %), not per-model measurements. Independence "
        "across attempts is assumed, so the figure is an upper bound on an upper bound. The "
        "ControlVault reader's class is an assumption (small area)."
    ),
    expert="Certification ceilings, not measurements; independence assumed. Upper bound. Reader class assumed small-area.",
)

LOCKOUT = L(
    standard=(
        "Microsoft says fingerprint sign-in becomes unavailable after multiple unsuccessful "
        "attempts and that the number cannot be changed by the user or the organisation. It does "
        "not publish the number, so the tries control is a what-if and five is this twin's "
        "example. The PIN is drawn at the same number of tries for a like-for-like comparison. "
        "Its real limit is the TPM's: Windows sets a TPM 2.0 to lock after 32 wrong "
        "authorisations and to forget one every 10 minutes, and 32 guesses at a random four-digit "
        "PIN is about 1 in 312."
    ),
    novice=(
        "Windows stops accepting fingerprints after several wrong touches and asks for the PIN. "
        "Microsoft does not say how many touches that is, and nobody can change it, so the "
        "slider here lets you try different numbers and five is only our example. The PIN is "
        "shown with the same number of guesses to keep the comparison fair. In real life the "
        "security chip allows 32 wrong PINs before it locks, which for a random four-digit PIN "
        "is about a 1 in 312 chance."
    ),
    plain=(
        "After several failed touches Windows turns fingerprint sign-in off until you use the "
        "PIN. Microsoft does not publish how many, and it cannot be changed, so five is an "
        "example and the slider is a what-if. The PIN is compared at the same number of tries. "
        "Its own limit comes from the TPM: 32 wrong tries before a lock, about 1 in 312 for a "
        "random four-digit PIN."
    ),
    technical=(
        "Biometric anti-hammering threshold: unpublished and not configurable (Hello for Business "
        "FAQ). PIN marks use the same k. Actual PIN limit is TPM 2.0 anti-hammering as Windows "
        "configures it: lockout at 32 failures, one forgotten per 10 minutes, so 32 / 10^4 = "
        "0.32 % for a random four-digit PIN before the first lockout."
    ),
    expert="Biometric attempt limit unpublished, fixed. PIN: TPM 2.0 locks at 32 failures, heals 1 per 10 min; 4 digits, 32 guesses = 1 in 312.",
)

FLEET_NOTE = L(
    standard=(
        "A sign-in falls back to the PIN when every allowed touch is rejected. If rejections were "
        "spread evenly, five in a row would almost never happen. They are not spread evenly: a "
        "dry, wet or cut finger fails all day. With 5 % of user-days bad at a 50 % reject rate "
        "and the rest at 5 %, the average is 7.25 % and the fleet sees about 12.5 PIN fallbacks a "
        "day, about 780 times what that average predicts. Size the help desk on bad days. The "
        "three rates are estimates; move them."
    ),
    novice=(
        "Sometimes the reader refuses your own finger. If it refuses every touch you are "
        "allowed, you type your PIN. On an ordinary day that hardly ever happens. On a day when "
        "your finger is wet, very dry or cut, it happens a lot, because the same finger fails "
        "again and again. So a company should plan for bad finger days. An average hides them. "
        "The three percentages below are our guesses, and you can change them."
    ),
    plain=(
        "You fall back to the PIN when every allowed touch is refused. Refusals bunch up: a wet, "
        "dry or cut finger fails all day. With one user-day in twenty bad, the fleet sees about "
        "12.5 fallbacks a day. Spread the same refusals evenly and it would be about 0.016. The "
        "rates are estimates you can move."
    ),
    technical=(
        "Fallbacks/day = N [b f_bad^k + (1 - b) f_good^k] against N f_avg^k for the same mean. "
        "N = 8,000, k = 5, b = 0.05, f_bad = 0.5, f_good = 0.05: mean FRR 7.25 %, 12.5 clustered "
        "against 0.016 independent, a factor of about 780. A flat 10 % (Microsoft's ceiling) "
        "gives 0.08. b, f_bad and f_good are estimates."
    ),
    expert="Clustered FRR (5 % of days at 50 %, else 5 %; mean 7.25 %): 12.5 fallbacks/day in 8,000 sign-ins vs 0.016 independent. Estimates.",
)


def _impostor(sensor_id: str, fingers: int, tries: int) -> ImpostorRow:
    p = B.impostor_accept(B.sensor(sensor_id).far_limit, fingers, tries)
    return ImpostorRow(sensor=sensor_id, fingers=fingers, tries=tries, probability=round(p, 12), one_in=round(B.one_in(p), 3))


def _pin(digits: int, tries: int) -> PinRow:
    p = B.pin_guess(digits, tries)
    return PinRow(digits=digits, tries=tries, probability=p, one_in=round(B.one_in(p), 3))


def _fleet(case_id: str, label: str, frr_good: float, frr_bad: float, bad_day: float) -> FleetCase:
    r = B.fallback_rate(frr_good=frr_good, frr_bad=frr_bad, bad_day=bad_day)
    return FleetCase(
        id=case_id, label=label, frr_good=frr_good, frr_bad=frr_bad, bad_day=bad_day,
        average_frr=round(r["average_frr"], 6),
        first_try_failures=round(r["first_try_failures"], 3),
        fallbacks_clustered=round(r["fallbacks_clustered"], 6),
        fallbacks_independent=round(r["fallbacks_independent"], 6),
        ratio=round(r["ratio"], 3),
    )


def build() -> BiometricsResponse:
    ceiling = B.sensor(B.DEFAULT_SENSOR).frr_limit
    return BiometricsResponse(
        sensors=[
            BiometricSensor(id=s.id, label=s.label, definition=s.definition, far_limit=s.far_limit, frr_limit=s.frr_limit)
            for s in B.SENSORS
        ],
        default_sensor=B.DEFAULT_SENSOR,
        default_fingers=B.DEFAULT_FINGERS,
        default_tries=B.DEFAULT_TRIES,
        max_fingers=B.MAX_FINGERS,
        max_tries=B.MAX_TRIES,
        impostor=[_impostor(*row) for row in B.TABLE_ROWS],
        pins=[_pin(4, B.DEFAULT_TRIES), _pin(6, B.DEFAULT_TRIES)],
        tpm_lock_failures=B.TPM_LOCK_FAILURES,
        tpm_forget_minutes=B.TPM_FORGET_MINUTES,
        pin_challenge_after=B.PIN_CHALLENGE_AFTER,
        tpm_burst=_pin(4, B.TPM_LOCK_FAILURES),
        users=B.USERS,
        signins_per_day=B.SIGNINS_PER_DAY,
        fleet=[
            _fleet("flat", "Every finger-day at Microsoft's 10 % ceiling", ceiling, ceiling, 0.0),
            _fleet("clustered", "Bad finger-days (estimates)", B.FRR_GOOD, B.FRR_BAD, B.BAD_DAY),
        ],
        finding=FINDING,
        floor=FLOOR,
        lockout=LOCKOUT,
        fleet_note=FLEET_NOTE,
        sources=[
            BiometricSource(
                label="Microsoft: Windows Hello biometric requirements",
                url=B.REQUIREMENTS_URL,
                supports="FAR under 0.001 % (large area) and 0.002 % (small area, swipe); effective FRR under 10 %",
            ),
            BiometricSource(
                label="Microsoft: Windows Hello for Business FAQ",
                url=B.HELLO_FAQ_URL,
                supports="biometric sign-in becomes unavailable after multiple failed attempts; the number is not published and cannot be changed",
            ),
            BiometricSource(
                label="Microsoft: TPM fundamentals",
                url=B.TPM_URL,
                supports="Windows sets a TPM 2.0 to lock after 32 authorisation failures and to forget one every 10 minutes",
            ),
        ],
    )


BIOMETRICS = build()
