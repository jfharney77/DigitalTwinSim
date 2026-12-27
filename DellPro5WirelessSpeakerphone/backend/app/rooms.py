"""The three-room table of the SL525 twin, as served by ``GET /api/rooms``.

Pure data built at import from ``room.py``: nothing here is typed that the
formulas can compute. The page draws each room in plan from this response
and repeats the estimates table beside the result."""

from __future__ import annotations

from . import room
from .leveling import L
from .models import Estimate, RoomRow, RoomSeat, RoomsResponse


def room_row(r: room.Room) -> RoomRow:
    layout = room.LAYOUTS[r.id]
    puck = layout.puck_start
    seats = []
    for s in layout.seats:
        d = room.distance(puck, s)
        seats.append(
            RoomSeat(
                id=s.id,
                label=s.label,
                x=s.x,
                y=s.y,
                distance_m=round(d, 3),
                drr_db=round(room.drr(r, d), 2),
                alcons_pct=round(room.alcons(r, d), 2),
                in_pickup_range=room.in_pickup_range(d),
                inside_critical_distance=room.inside_critical_distance(r, d),
            )
        )
    return RoomRow(
        id=r.id,
        name=r.name,
        length_m=r.l,
        width_m=r.w,
        height_m=r.h,
        t60_s=r.t60,
        volume_m3=round(r.volume, 2),
        surface_m2=round(r.surface, 2),
        absorption_m2=round(r.absorption, 2),
        mean_alpha=round(r.mean_alpha, 3),
        room_constant_m2=round(r.room_constant, 2),
        critical_distance_m=round(room.critical_distance(r), 4),
        critical_distance_sabine_m=round(room.critical_distance_sabine(r), 4),
        drr_at_pickup_range_db=round(room.drr(r, room.PICKUP_RANGE_M), 2),
        alcons_at_pickup_range_pct=round(room.alcons(r, room.PICKUP_RANGE_M), 2),
        residual_echo_db=round(room.aec_residual_db(r, room.AEC_TAIL_S), 2),
        residual_echo_long_db=round(room.aec_residual_db(r, room.AEC_TAIL_LONG_S), 2),
        suppression_hold_ms=round(room.suppression_hold_ms(r, room.AEC_TAIL_S), 1),
        suppression_hold_long_ms=round(room.suppression_hold_ms(r, room.AEC_TAIL_LONG_S), 1),
        table=list(layout.table),
        puck_x=puck[0],
        puck_y=puck[1],
        seats=seats,
        seats_inside_pickup_range=room.seats_inside_pickup_range(puck, layout.seats),
        seats_inside_critical_distance=room.seats_inside_critical_distance(r, puck, layout.seats),
    )


ROOMS_TITLE = L(
    novice="The same four seats in three rooms",
    plain="Three rooms, one speakerphone",
    standard="What 2.5 m means in three rooms",
    technical="Critical distance, DRR and residual echo by room",
    expert="d_c, DRR, residual by room",
)

ROOMS_INTRO = L(
    novice=(
        "Pick a room. Each one is drawn from above, to scale, with the "
        "puck on the table and four people 0.6, 1.0, 1.5 and 2.5 metres "
        "from it. The dashed ring is the 2.5 metres Dell says the "
        "microphones reach. The small solid ring is the distance inside "
        "which a voice arrives louder than its own echo off the walls. "
        "That small ring changes from room to room and the dashed one "
        "does not. The strip underneath shows the room's echo dying away, "
        "with the part an echo canceller could remove shaded. The rooms, "
        "the rings' sizes and the echo figures are this twin's estimates."
    ),
    plain=(
        "Three rooms in plan, to scale, with the same four seats. The "
        "dashed ring is Dell's 2.5 m pickup range. The solid ring is the "
        "room's critical distance, the twin's estimate. Underneath, the "
        "room's echo decay with an assumed 128 ms canceller filter shaded."
    ),
    standard=(
        "Each room is drawn in plan to scale with the puck on the table "
        "and four seats 0.6, 1.0, 1.5 and 2.5 m from it. The dashed ring "
        "is Dell's 2.5 m pickup range; the solid ring is the room's "
        "critical distance, where direct and reverberant sound are equal. "
        "The strip below is the room's echo decay, 60 dB per T60, with "
        "the assumed 128 ms and 256 ms canceller filters marked. Every "
        "room, ring radius and decibel is the twin's estimate; only the "
        "2.5 m is Dell's."
    ),
    technical=(
        "Plan view to scale. Dashed ring: pickup range 2.5 m (Dell). "
        "Solid ring: d_c = sqrt(R / 16 pi) (estimate). Decay strip: "
        "-60 t / T60 dB with the 128 ms and 256 ms tails (assumed)."
    ),
    expert="Dashed 2.5 m (Dell); solid d_c (est.); decay with assumed tails.",
)

ROOMS_NOTE = (
    "Sabine's and Peutz's formulas assume a diffuse sound field. A small "
    "furnished room is not one, so read these as a mental model, good to a "
    "decibel or two. Dell's AI noise cancelling may also reduce "
    "reverberation, which the page read does not say; if it does, the "
    "ratio is what the processing has to undo."
)

ROOMS_RESPONSE = RoomsResponse(
    rooms=[room_row(r) for r in room.ROOMS],
    default_room=room.DEFAULT_ROOM,
    pickup_range_m=room.PICKUP_RANGE_M,
    pickup_range_in=room.PICKUP_RANGE_IN,
    aec_tail_ms=room.AEC_TAIL_S * 1000,
    aec_tail_long_ms=room.AEC_TAIL_LONG_S * 1000,
    suppression_target_db=room.SUPPRESSION_TARGET_DB,
    estimates=[Estimate(id=i, label=l, value=v, note=n) for i, l, v, n in room.ESTIMATES],
    title=ROOMS_TITLE,
    intro=ROOMS_INTRO,
    note=ROOMS_NOTE,
)
