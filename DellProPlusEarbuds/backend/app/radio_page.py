"""The "Why it cuts out" page: ``radio.py``'s answers as one response.

Pure, like ``radio.py``. Every number in the prose is computed here, so it
cannot drift from the model."""

from __future__ import annotations

from .leveling import L
from .models import (
    RadioBuffer,
    RadioCase,
    RadioFigure,
    RadioMotion,
    RadioNow,
    RadioResponse,
)
from .radio import (
    BUDGET,
    BUFFERS,
    CALL_MS,
    CLEAR_VIEW,
    ESTIMATE,
    FREQUENCY_HZ,
    LOOKS,
    MOTIONS,
    MUSIC_MS,
    SLOT_PAIR_MS,
    TARGET_PER_MIN,
    buffer_cycles,
    coherence_time_s,
    curve,
    doppler_hz,
    dropouts_per_min,
    exponential_tail_per_min,
    lcr_afd,
    margin_db,
    needed_margin,
    range_m,
    share_faded,
    with_values,
)
from .radio_tables import MARGINS_DB, STRIP_BEST_OF_FOUR, STRIP_ONE_LOOK, STRIP_STEPS_PER_CYCLE

DEFAULT_MOTION = "walking"
DEFAULT_DISTANCE_M = 10.0
DEFAULT_BODY_DB = BUDGET.body_db.value

SPEED = {m.id: m.speed_m_s for m in MOTIONS}


def _sig(x: float) -> float:
    """Six significant figures: more than the model is worth, and stable."""
    return float(f"{x:.6g}")


def _range(motion: str, ms: int, looks: int = 1) -> float:
    return range_m(BUDGET, doppler_hz(SPEED[motion]), ms / 1000, looks)


def _case(motion: str, ms: int, looks: int) -> RadioCase:
    fd = doppler_hz(SPEED[motion])
    points = curve(buffer_cycles(fd, ms / 1000), looks)
    need = needed_margin(fd, ms / 1000, looks)
    return RadioCase(
        motion=motion,
        buffer_ms=ms,
        looks=looks,
        per_min=[_sig(p.per_cycle * 60 * fd) for p in points],
        counted=sum(p.counted for p in points),
        needed_db=_sig(need.margin_db),
        at_floor=need.floor,
        range_m=_sig(_range(motion, ms, looks)),
    )


CASES = [_case(m.id, b.ms, n) for m in MOTIONS for b in BUFFERS for n in LOOKS]

CALL_WALK, CALL_TURN = _range("walking", CALL_MS), _range("turning", CALL_MS)
MUSIC_WALK, MUSIC_TURN = _range("walking", MUSIC_MS), _range("turning", MUSIC_MS)
HOP_CALL_WALK, HOP_CALL_TURN = _range("walking", CALL_MS, 4), _range("turning", CALL_MS, 4)
COHERENCE = {m.id: 1000 * coherence_time_s(m.speed_m_s) for m in MOTIONS}

_TURN_HZ = doppler_hz(SPEED["turning"])
_AT_15 = dropouts_per_min(15, _TURN_HZ, CALL_MS / 1000).per_cycle
_SHORTER = dropouts_per_min(15, _TURN_HZ, (CALL_MS - SLOT_PAIR_MS) / 1000).per_cycle
MULTIPOINT_RISE = _SHORTER / _AT_15 - 1

CLEAR_30M_DB = margin_db(CLEAR_VIEW, 30)
CLEAR_CALL_TURN = range_m(CLEAR_VIEW, _TURN_HZ, CALL_MS / 1000)

TITLE = "Why a call cuts out when music does not"

INTRO = L(
    novice=(
        "Radio waves bounce off walls, desks and people, and the copies that "
        "reach your ears sometimes cancel each other out. Where that happens "
        "the signal almost vanishes, and as you move you pass through one "
        "such spot after another. The earbuds cover a short gap with sound "
        "they have already stored. Music can store a lot, because nobody "
        "minds if a song starts a moment late. A call cannot, because you "
        "would talk over each other. So the same gap that music hides is one "
        f"you hear in a call. On this twin's guesses a call stays clean to "
        f"about {CALL_WALK:.0f} metres while you walk and about "
        f"{CALL_TURN:.0f} metres while you turn your head, if the radio gets "
        "no help from changing channel."
    ),
    plain=(
        "The signal fades briefly as you move, because reflections cancel. "
        "Stored audio hides a short fade. A call stores far less than music, "
        f"so it breaks first: at about {CALL_WALK:.0f} m walking and "
        f"{CALL_TURN:.0f} m turning your head, on this twin's estimates and "
        "with no help from channel hopping."
    ),
    standard=(
        "A dropout is a fade that lasts longer than the audio in the buffer. "
        "Reflections make the signal fade as the wearer moves, and a call "
        f"keeps about {CALL_MS} ms in hand where music keeps about "
        f"{MUSIC_MS} ms. On the twin's estimated link budget, with one radio "
        f"channel, a call drops out at most once in ten minutes up to "
        f"{CALL_WALK:.1f} m walking and {CALL_TURN:.1f} m turning the head. "
        f"Music reaches {MUSIC_WALK:.0f} m and {MUSIC_TURN:.0f} m."
    ),
    technical=(
        "Dropout = Rayleigh fade outlasting the playout buffer. At one per "
        f"ten minutes on one channel: call ({CALL_MS} ms) {CALL_WALK:.1f} m "
        f"walking, {CALL_TURN:.1f} m turning; music ({MUSIC_MS} ms) "
        f"{MUSIC_WALK:.0f} m and {MUSIC_TURN:.0f} m. Budget estimated."
    ),
    expert=(
        f"Fade > buffer. 0.1/min, single channel: {CALL_WALK:.1f}/"
        f"{CALL_TURN:.1f} m at {CALL_MS} ms, {MUSIC_WALK:.0f}/"
        f"{MUSIC_TURN:.0f} m at {MUSIC_MS} ms (walk/turn)."
    ),
)

HOW = [
    L(
        novice=(
            "Moving slowly is worse than moving fast. A walker crosses a dead "
            "spot in an instant. Someone turning their head at a desk drifts "
            "through it, so each gap lasts longer and outlives the stored "
            "sound, even though gaps come less often."
        ),
        plain=(
            "Slow movement is worse than fast. Fades come less often when you "
            "only turn your head, but each lasts longer, and length is what "
            "empties the buffer."
        ),
        standard=(
            "Slow motion is worse than fast motion. Fades come a quarter as "
            "often when the head turns at 0.3 m/s as when the wearer walks at "
            "1.2 m/s, and each lasts four times as long. It is the length "
            "that beats the buffer."
        ),
        technical=(
            "Rate scales with speed and duration with its inverse, so a 0.3 "
            "m/s head turn needs "
            f"{needed_margin(_TURN_HZ, CALL_MS / 1000).margin_db:.1f} dB for a "
            "call against "
            f"{needed_margin(doppler_hz(1.2), CALL_MS / 1000).margin_db:.1f} dB "
            "walking."
        ),
        expert="LCR scales with v, AFD with 1/v; the tail past B favours fast motion.",
    ),
    L(
        novice=(
            "Why not just send the missing piece again? The earbuds do, but a "
            "dead spot does not clear at once. While you turn your head the "
            f"signal stays much the same for about {COHERENCE['turning']:.0f} "
            "thousandths of a second, and every repeat sent in that time on "
            "the same channel falls into the same hole."
        ),
        plain=(
            "Sending the packet again helps only once the fade has passed. "
            f"The signal holds for about {COHERENCE['walking']:.0f} ms when "
            f"you walk and {COHERENCE['turning']:.0f} ms when you turn your "
            "head, longer than a call can wait."
        ),
        standard=(
            "Repeats on the same channel do not rescue a fade. The signal "
            f"stays much the same for about {COHERENCE['walking']:.0f} ms "
            f"walking and {COHERENCE['turning']:.0f} ms turning the head, so "
            f"every retry inside a {CALL_MS} ms buffer fails with the first."
        ),
        technical=(
            f"Coherence time 0.423/f: {COHERENCE['walking']:.0f} ms walking, "
            f"{COHERENCE['turning']:.0f} ms turning. Same-channel retries "
            f"within {CALL_MS} ms are one attempt."
        ),
        expert=(
            f"Tc {COHERENCE['walking']:.0f}/{COHERENCE['turning']:.0f} ms: "
            "same-channel ARQ inside B is fully correlated."
        ),
    ),
]

HOPPING_NOTE = L(
    novice=(
        "Bluetooth keeps changing channel, and a dead spot on one channel may "
        "be fine on another. How much that helps depends on the room. In a "
        "large room the channels fade separately. In a small one they can all "
        "fade together. So this page shows both ends: no help, and the help "
        "of four channels that fade on their own. With four, a call reaches "
        f"about {HOP_CALL_WALK:.0f} metres walking and {HOP_CALL_TURN:.0f} "
        "metres turning your head. Your earbuds should fall in between."
    ),
    plain=(
        "Bluetooth hops between channels, and a fade on one may be missing on "
        "another. One channel is the worst case. With four that fade "
        f"separately a call reaches {HOP_CALL_WALK:.0f} m walking and "
        f"{HOP_CALL_TURN:.0f} m turning. A real room is somewhere between."
    ),
    standard=(
        "Bluetooth hops between channels, so one channel is the worst case. "
        "Measured office delay spreads of 10 to 20 ns suggest that channels "
        "some 10 MHz apart often fade separately, though the same study found "
        "spots where the whole band faded together. With four independent "
        f"channels the call reaches {HOP_CALL_WALK:.0f} m walking and "
        f"{HOP_CALL_TURN:.0f} m turning. Four is an estimate."
    ),
    technical=(
        "One channel is the no-diversity bound. Median rms delay spread of 10 "
        "to 20 ns (Janssen, office, 2.4 GHz) puts coherence near 10 MHz of an "
        "80 MHz band; some positions exceeded 250 MHz. Four independent looks "
        f"(estimate): {HOP_CALL_WALK:.0f} m and {HOP_CALL_TURN:.0f} m for a call."
    ),
    expert=(
        "1 look: no-diversity bound. 4 looks (estimate; 10 to 20 ns rms "
        f"delay spread): call {HOP_CALL_WALK:.0f}/{HOP_CALL_TURN:.0f} m."
    ),
)

MULTIPOINT_NOTE = L(
    novice=(
        "Is the second connected device to blame? Hardly. Keeping the idle "
        f"one linked takes about {SLOT_PAIR_MS} thousandths of a second at a "
        "time, by this twin's estimate. That is a tiny bite out of what a "
        f"call has stored. It makes dropouts about {100 * MULTIPOINT_RISE:.0f}% "
        "more frequent at a desk. Stepping a little closer undoes it."
    ),
    plain=(
        f"The idle second link takes about {SLOT_PAIR_MS} ms at a time "
        f"(estimate) from a {CALL_MS} ms buffer. At the desk that means about "
        f"{100 * MULTIPOINT_RISE:.0f}% more dropouts, which is far less than "
        "distance or your own head does."
    ),
    standard=(
        "The idle second connection is not the cause. Keeping it alive costs "
        f"at most one exchange of {SLOT_PAIR_MS} ms (estimate) out of the "
        f"call's {CALL_MS} ms, which raises the rate by "
        f"{100 * MULTIPOINT_RISE:.0f}% at 15 dB of margin with the head "
        "turning. Multipoint costs airtime, not range."
    ),
    technical=(
        f"Idle link: at most a {SLOT_PAIR_MS} ms slot pair (estimate) off a "
        f"{CALL_MS} ms buffer, +{100 * MULTIPOINT_RISE:.0f}% dropouts at 15 "
        "dB, turning."
    ),
    expert=(
        f"Multipoint: B {CALL_MS} to {CALL_MS - SLOT_PAIR_MS} ms, "
        f"+{100 * MULTIPOINT_RISE:.0f}% at 15 dB."
    ),
)

CLEAR_VIEW_NOTE = L(
    novice=(
        "Dell gives a range of 30 metres and does not say how it was "
        "measured. With nothing in the way, this twin still has plenty of "
        "signal at 30 metres, so the figure is believable for an open space. "
        "It is not a promise about a call in an office with your head between "
        "the earbud and the laptop."
    ),
    plain=(
        "Dell states 30 m with no conditions. With a clear view the twin has "
        f"{CLEAR_30M_DB:.0f} dB in hand there, so the figure fits open space. "
        "An office with your head in the way is another matter."
    ),
    standard=(
        "Dell's guide states a 30 m range and gives no conditions. With a "
        f"clear view and no body loss the twin has {CLEAR_30M_DB:.1f} dB of "
        "margin at 30 m. That is enough for a call while walking. On one "
        "channel it is not enough for slower movement: a call ends at "
        f"{CLEAR_CALL_TURN:.0f} m with the head turning, unless hopping helps."
    ),
    technical=(
        f"Clear view (n = 2, no body loss): {CLEAR_30M_DB:.1f} dB at Dell's "
        "30 m. Covers a walking call on one channel; a turning call ends at "
        f"{CLEAR_CALL_TURN:.0f} m."
    ),
    expert=(
        f"n = 2, no body: {CLEAR_30M_DB:.1f} dB at 30 m (Dell's figure); "
        f"turning call, 1 look, {CLEAR_CALL_TURN:.0f} m."
    ),
)

ESTIMATE_NOTE = L(
    novice=(
        "Dell publishes none of the numbers behind this page except the 30 "
        "metre range. The rest are this twin's estimates, and the distances "
        "move with them: guess the signal 2.5 dB too strong and every "
        "distance comes out a quarter too long. Trust the comparisons between "
        "calls and music, and between walking and turning, more than any "
        "distance."
    ),
    plain=(
        "Apart from the 30 m range, every input is this twin's estimate. An "
        "error of 2.5 dB moves every distance by about a quarter. The "
        "comparisons are safer than the distances."
    ),
    standard=(
        "Every input is the twin's estimate; Dell publishes only the 30 m "
        "range. Each 2.5 dB of error moves every distance by a factor of "
        "1.26. The order, call before music and turning before walking, does "
        "not depend on the budget."
    ),
    technical=(
        "All inputs estimated. Range scales as 10^(dB / 25): 2.5 dB is a "
        "factor of 1.26. The ordering is budget-free."
    ),
    expert="All inputs estimated; 2.5 dB = 1.26x range. Ordering budget-free.",
)

STRIP_NOTE = L(
    novice=(
        "This is a simulated recording, not a measurement. It is centred on "
        "the deepest gap in the recording, so it looks worse than an average "
        "two seconds. Change the movement and the same gaps stretch or "
        "shrink. The bar shows how long the stored audio lasts."
    ),
    plain=(
        "A simulated recording, centred on its deepest fade, so it looks "
        "worse than average. The same fades stretch when you move more "
        "slowly. The bar is the buffer."
    ),
    standard=(
        "Two seconds of a simulated signal, centred on the deepest fade of "
        "the recording, so it looks worse than average. The same recording is "
        "stretched for each speed. The bar is the buffer: a fade longer than "
        "the bar is a dropout."
    ),
    technical=(
        "2 s of one simulated realisation centred on its deepest fade, time "
        "scaled by Doppler. Rates come from the full tables, not from this."
    ),
    expert="One realisation, centred on its deepest fade; rates are from the tables.",
)


def radio_now(motion: str, buffer_ms: float, distance_m: float, body_db: float,
              looks: int) -> RadioNow:
    fd = doppler_hz(SPEED[motion])
    budget = with_values(BUDGET, body_db=body_db)
    buffer_s = buffer_ms / 1000
    margin = margin_db(budget, distance_m)
    lcr, afd = lcr_afd(margin, fd, looks)
    rate = dropouts_per_min(margin, fd, buffer_s, looks)
    return RadioNow(
        motion=motion,
        buffer_ms=buffer_ms,
        distance_m=distance_m,
        body_db=body_db,
        looks=looks,
        margin_db=_sig(margin),
        share_faded=_sig(share_faded(margin, looks)),
        fades_per_min=_sig(60 * lcr),
        mean_fade_ms=_sig(1000 * afd),
        dropouts_per_min=None if rate is None else _sig(rate.per_cycle),
        counted=rate is not None and rate.counted,
        approx_per_min=_sig(exponential_tail_per_min(margin, fd, buffer_s, looks)),
        needed_db=_sig(needed_margin(fd, buffer_s, looks).margin_db),
        range_m=_sig(range_m(budget, fd, buffer_s, looks)),
    )


def radio_response(motion: str = DEFAULT_MOTION, buffer_ms: float = CALL_MS,
                   distance_m: float = DEFAULT_DISTANCE_M,
                   body_db: float = DEFAULT_BODY_DB, looks: int = 1) -> RadioResponse:
    return RadioResponse(
        title=TITLE,
        intro=INTRO,
        how=HOW,
        now=radio_now(motion, buffer_ms, distance_m, body_db, looks),
        margin_at_one_metre_db=_sig(margin_db(with_values(BUDGET, body_db=0.0), 1.0)),
        frequency_hz=FREQUENCY_HZ,
        target_per_min=TARGET_PER_MIN,
        budget=[RadioFigure(id=k, **f._asdict()) for k, f in BUDGET._asdict().items()],
        motions=[
            RadioMotion(id=m.id, label=m.label, speed=m.speed_m_s,
                        doppler_hz=_sig(doppler_hz(m.speed_m_s)),
                        coherence_ms=_sig(COHERENCE[m.id]), source=ESTIMATE)
            for m in MOTIONS
        ],
        buffers=[RadioBuffer(source=ESTIMATE, **b._asdict()) for b in BUFFERS],
        looks=list(LOOKS),
        margins_db=list(MARGINS_DB),
        cases=CASES,
        strip_steps_per_cycle=STRIP_STEPS_PER_CYCLE,
        strip_one_look=list(STRIP_ONE_LOOK),
        strip_best_of_four=list(STRIP_BEST_OF_FOUR),
        strip_note=STRIP_NOTE,
        hopping_note=HOPPING_NOTE,
        multipoint_note=MULTIPOINT_NOTE,
        clear_view_note=CLEAR_VIEW_NOTE,
        estimate_note=ESTIMATE_NOTE,
    )
