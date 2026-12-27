"""Pure engine for the Dell Pro 5 Wireless Speakerphone (SL525) twin.

``simulate()`` returns the deterministic trace of one meeting on a battery
speakerphone in an untreated 6 x 4 m room: charged, paired to a laptop and
a phone, four people seated at 0.6 to 2.5 m, the far end talking, both ends
talking at once, the puck moved to the middle of the table, and the battery
after six hours of calls. Same purity rule as every twin in this repo: no
FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock.

Every number on a state is computed from ``room.py`` and ``battery.py``;
none is typed. On every step

    rated_wh == battery_wh + used_wh

and the two seat counts are recounted from the seat list.

Whose numbers. The 2.5 m pickup range, the four microphones, the 8 paired
and 2 connected devices, the 12 hours of talk and the "3200" are Dell's
(``sources.json``). The rooms, the reverberation times, the seats, the
128 ms and 256 ms canceller filters, the suppression rule and the 3.7 V
cell are the twin's estimates, and every surface that shows a result says
so.
"""

from __future__ import annotations

from . import battery, room
from .leveling import L
from .models import Figure, MeetingState, SeatReading

ROOM = room.BY_ID[room.DEFAULT_ROOM]
LAYOUT = room.LAYOUTS[ROOM.id]

#: Dell: "Maximum Number of Paired Devices Supported 8" and "Maximum Number
#: of Simultaneous Connections 2".
MAX_PAIRED = 8
MAX_CONNECTED = 2

ECHO_LOOP = ["far-end", "laptop", "receiver", "controller", "aec", "speaker", "walls", "mics"]


def _meeting() -> list[dict]:
    """The meeting as events with their prose. ``puck`` is where the puck
    is; ``seated`` whether the talkers are in the room yet."""
    return [
        dict(
            phase="charged", puck="start", seated=False, call_h=0.0, minute=0,
            active=["usb-c", "battery"], flow=["usb-c", "battery"],
            label="Out of the box and charged: Dell's 12 hours of talk",
            description=L(
                novice=(
                    "This is a speakerphone: a round puck, about as wide "
                    "as a hand, that sits on a meeting table so a whole "
                    "room can join a call. It has four microphones, one "
                    "loudspeaker and a rechargeable battery. Here it is "
                    "new and fully charged through its USB-C cable. Dell "
                    "says a full charge lasts 12 hours of calls or 9 hours "
                    "of music, and takes up to two and a half hours to put "
                    "back. Dell gives the size of the battery as the "
                    "number 3200 with no unit beside it. This twin reads "
                    "that as 3,200 milliamp-hours, and that reading is the "
                    "twin's guess, not Dell's statement."
                ),
                plain=(
                    "The speakerphone, new and full. Dell's figures: 12 "
                    "hours in talk mode, 9 hours in music mode, up to 2.5 "
                    "hours to recharge, charging at 2.5 to 15 W. Dell "
                    "lists the battery capacity as 3200 with no unit. The "
                    "twin reads it as 3,200 mAh at 3.7 V, about 11.8 Wh, "
                    "and labels that as an assumption."
                ),
                standard=(
                    "Charged over its USB-C cable, the SL525 starts full. "
                    "Dell gives 12 hours in talk mode and 9 in music mode, "
                    "a recharge of up to 2.5 hours, and a charging power "
                    "of 2.5 W minimum and 15 W maximum. The capacity is "
                    "listed as \"3200\" with no unit. Read as 3,200 mAh at "
                    "an assumed 3.7 V it is 11.84 Wh, which makes talk "
                    "mode about 0.99 W and music mode about 1.32 W on "
                    "average. Those watts are the twin's; the hours are "
                    "Dell's."
                ),
                technical=(
                    "Full pack. Dell: 12 h talk, 9 h music, recharge up to "
                    "2.5 h, 2.5 to 15 W. Capacity \"3200\", unit not "
                    "given; assumed 3,200 mAh at 3.7 V = 11.84 Wh, so "
                    "0.99 W talk and 1.32 W music (derived on that "
                    "assumption)."
                ),
                expert="Full. 12 h talk / 9 h music (Dell). 11.84 Wh assumed: 0.99 / 1.32 W.",
            ),
            cost=2,
        ),
        dict(
            phase="paired", puck="start", seated=False, call_h=0.0, minute=3,
            active=["controller", "receiver", "laptop", "phone"],
            flow=["controller", "receiver", "laptop", "phone"],
            label="Paired to a laptop and a phone: two links, Dell's limit",
            description=L(
                novice=(
                    "The speakerphone has to be joined to whatever is "
                    "running the call. Here it is joined to two things at "
                    "once. A small USB-C plug, which Dell calls a wireless "
                    "audio receiver and ships in the box, goes into the "
                    "laptop and talks to the puck by radio. A phone is "
                    "joined over Bluetooth. Dell says the speakerphone "
                    "remembers up to eight devices and can be connected to "
                    "two of them at the same time. So this is two of eight "
                    "remembered, and two of two connected: the limit. A "
                    "third person's phone would have to wait for one of "
                    "these to let go."
                ),
                plain=(
                    "Two connections. The laptop reaches the puck through "
                    "the USB-C wireless audio receiver from the box, and a "
                    "phone connects over Bluetooth 5.3. Dell allows 8 "
                    "paired devices and 2 connected at once, so 2 of 8 "
                    "slots are used and both live links are taken."
                ),
                standard=(
                    "The puck is paired with a laptop through the in-box "
                    "USB-C wireless audio receiver and with a phone over "
                    "Bluetooth 5.3. Dell's tech specs allow up to 8 paired "
                    "devices and 2 simultaneous connections, so two of the "
                    "eight slots are used and both live connections are "
                    "taken, which is Dell's limit. What radio the receiver "
                    "uses and which codec either link carries are not on "
                    "the page read."
                ),
                technical=(
                    "Paired 2 of 8, connected 2 of 2 (Dell's maxima): "
                    "laptop via the USB-C receiver, phone via Bluetooth "
                    "5.3. Receiver radio and codecs not published on the "
                    "page read."
                ),
                expert="2/8 paired, 2/2 connected. Receiver + BT 5.3. Codecs unpublished.",
            ),
            cost=1,
        ),
        dict(
            phase="seated", puck="start", seated=True, call_h=0.0, minute=5,
            active=["talkers", "walls", "mics"], flow=["talkers", "walls", "mics"],
            label="Four people sit down: all in range, none close enough",
            description=L(
                novice=(
                    "Four people sit down, and the puck is near one end of "
                    "the table beside the laptop. They are 0.6, 1.0, 1.5 "
                    "and 2.5 metres from it. Dell says the microphones "
                    "pick up voices up to 2.5 metres away, so all four are "
                    "in range. But a voice reaches a microphone two ways. "
                    "Some of it goes straight there. The rest bounces off "
                    "the walls, the ceiling and the table first and "
                    "arrives late and smeared, which is the room's echo. "
                    "The straight part gets weaker with every step away; "
                    "the echo is about as loud everywhere. In this room, "
                    "by the twin's estimate, the two are equal at about "
                    "0.59 metres. Every one of the four sits farther than "
                    "that. So the count in range is 4 of 4, and the count "
                    "close enough to be heard mostly directly is 0 of 4. "
                    "The person at 2.5 metres arrives nearly 13 decibels "
                    "below the echo of their own voice. The room is the "
                    "twin's invention: 6 by 4 metres, hard surfaces."
                ),
                plain=(
                    "Four talkers at 0.6, 1.0, 1.5 and 2.5 m. All four are "
                    "inside Dell's 2.5 m pickup range. The room's critical "
                    "distance, where a voice's direct sound and its echo "
                    "are equally loud, is about 0.59 m here by the twin's "
                    "estimate, and nobody sits inside it. At 2.5 m the "
                    "direct sound is 12.6 dB below the room's echo. The "
                    "words still get through, but the far end hears a "
                    "hollow, distant voice. The room, 6 x 4 x 2.7 m with a "
                    "0.7 s reverberation time, is the twin's assumption."
                ),
                standard=(
                    "Four people sit 0.6, 1.0, 1.5 and 2.5 m from a puck "
                    "placed near one end of the table. Seats inside Dell's "
                    "2.5 m pickup range: 4 of 4. Seats inside the room's "
                    "critical distance: 0 of 4. In an assumed 6 x 4 x "
                    "2.7 m room with a reverberation time of 0.7 s the "
                    "critical distance is about 0.59 m, and past it the "
                    "microphones hear more room than talker: the "
                    "direct-to-reverberant ratio is -0.2, -4.6, -8.1 and "
                    "-12.6 dB at the four seats. Peutz's consonant loss "
                    "stays near 6 % at the worst seat, so the words "
                    "survive; what the far end gets is a distant, "
                    "reverberant voice that noise suppression aimed at "
                    "steady noise does not fix. The range is Dell's; the "
                    "room and every decibel are the twin's estimates."
                ),
                technical=(
                    "Seats at 0.6 / 1.0 / 1.5 / 2.5 m. In pickup range "
                    "(Dell, 2.5 m): 4 of 4. Inside critical distance "
                    "(estimate, 0.59 m for V = 64.8 m3, T60 = 0.7 s): 0 "
                    "of 4. DRR -0.2 / -4.6 / -8.1 / -12.6 dB; ALcons at "
                    "2.5 m about 6 % (Peutz). Diffuse-field estimates."
                ),
                expert="In range 4/4; inside d_c (0.59 m, estimate) 0/4. DRR at 2.5 m: -12.6 dB.",
            ),
            cost=4,
        ),
        dict(
            phase="far-end", puck="start", seated=True, call_h=0.1, minute=11,
            active=ECHO_LOOP, flow=ECHO_LOOP, far=True,
            label="The far end talks, and the room answers for 0.7 seconds",
            description=L(
                novice=(
                    "Now someone on the other end of the call speaks. "
                    "Their voice comes out of the puck's loudspeaker, "
                    "fills the room, bounces off the walls and goes "
                    "straight back into the puck's own microphones. If "
                    "nothing stopped it, the far end would hear "
                    "themselves a moment later. So the speakerphone runs "
                    "an echo canceller. It knows what it just played and "
                    "subtracts that from what the microphones hear. But "
                    "it can only remember a short stretch of the room's "
                    "echo. Dell says the product has echo cancellation "
                    "and does not say how long that stretch is, so the "
                    "twin assumes 128 thousandths of a second. This room "
                    "keeps ringing for about 0.7 seconds. The part of the "
                    "echo that arrives after the canceller has stopped "
                    "listening is, by the twin's estimate, only 11 "
                    "decibels quieter than the whole echo. That is easy "
                    "to hear. With a memory twice as long it would be "
                    "about 22 decibels quieter."
                ),
                plain=(
                    "The far end talks. Their voice leaves the speaker, "
                    "comes back off the walls and re-enters the "
                    "microphones. An echo canceller subtracts what it can "
                    "predict, which is the echo inside its filter length. "
                    "Dell lists echo cancellation but no filter length, so "
                    "the twin assumes 128 ms. In a room that rings for "
                    "0.7 s the echo left outside the filter is about "
                    "11 dB down; with a 256 ms filter, about 22 dB down. "
                    "Both are estimates."
                ),
                standard=(
                    "The far end talks. Dell rates the 60 mm speaker at "
                    "82 dB SPL, and what it plays returns from the walls "
                    "into the four microphones for as long as the room "
                    "rings. An acoustic echo canceller removes only the "
                    "part of that return its filter spans. Dell lists "
                    "echo cancellation and full-duplex audio and "
                    "publishes no filter length, so the twin assumes two: "
                    "with a 128 ms filter, the echo arriving after the "
                    "filter ends is about 11.0 dB below the whole in this "
                    "room; with 256 ms it is about 21.9 dB below. Neither "
                    "is inaudible, so something other than cancellation "
                    "has to deal with the rest."
                ),
                technical=(
                    "Echo path live: speaker (82 dB SPL, Dell), room, "
                    "microphones. Residual outside the AEC filter, "
                    "exponential decay: -60 x tail / T60 = -11.0 dB at "
                    "128 ms and -21.9 dB at 256 ms for T60 = 0.7 s. Both "
                    "tails assumed; Dell publishes none."
                ),
                expert="Residual echo -11.0 dB (128 ms) / -21.9 dB (256 ms), T60 0.7 s. Tails assumed.",
            ),
            cost=3,
        ),
        dict(
            phase="double-talk", puck="start", seated=True, call_h=0.2, minute=17,
            active=["talkers", *ECHO_LOOP], flow=["talkers", "mics", "aec", "speaker", "walls"],
            far=True, clipped=True,
            label="Both ends talk at once: suppression clips the room",
            description=L(
                novice=(
                    "Someone in the room starts answering before the far "
                    "end has finished. This is the hard case. The echo "
                    "the canceller could not remove is still in the "
                    "microphones, and the simplest way to hide it is to "
                    "turn the microphones down for a moment. That hides "
                    "the echo and also the start of what the person in "
                    "the room is saying. The twin estimates how long each "
                    "of those moments lasts: the time the room takes to "
                    "die away by 30 decibels, less the 128 thousandths of "
                    "a second the canceller already covers. Here that is "
                    "about 222 thousandths of a second. Over six "
                    "interruptions it adds up to about 1.3 seconds of "
                    "clipped speech. The six interruptions, the 30 "
                    "decibels and the canceller's memory are all the "
                    "twin's assumptions. Dell says the product is full "
                    "duplex, meaning both sides can talk at once, and "
                    "gives no figure to check this against."
                ),
                plain=(
                    "Both ends talk at once. The echo left over after "
                    "cancellation has to be suppressed, and suppression "
                    "pushes down the near talker too. The twin's rule: "
                    "the device holds the microphones down until the "
                    "room's echo has decayed 30 dB, less the 128 ms the "
                    "filter covers. In this room that is 222 ms each "
                    "time. Six interruptions clip about 1,332 ms. Every "
                    "input to that sum is the twin's estimate."
                ),
                standard=(
                    "Double-talk. With the far end's echo only 11 dB "
                    "down, the device has to fall back on suppression, "
                    "and suppression attenuates the near talker along "
                    "with the echo. The twin's estimate of the cost: "
                    "after each far-end phrase the room needs 350 ms to "
                    "decay by an assumed 30 dB, the assumed 128 ms filter "
                    "covers the first part, and the microphones are held "
                    "down for the remaining 222 ms. Six assumed "
                    "interruptions clip 1,332 ms of near-end speech. A "
                    "256 ms filter would clip 564 ms. Dell lists "
                    "full-duplex audio as a feature; how its processing "
                    "behaves in a live room is not published, and its "
                    "AI noise cancelling may do more than this rule "
                    "assumes."
                ),
                technical=(
                    "Double-talk. Suppression hold per interruption = "
                    "max(0, 30/60 x T60 - tail) = 350 - 128 = 222 ms; x 6 "
                    "= 1,332 ms clipped (564 ms at 256 ms). Target, tail "
                    "and count assumed. Dell: full duplex, no figures."
                ),
                expert="Hold 222 ms x 6 = 1,332 ms clipped (128 ms tail; 564 ms at 256 ms). All assumed.",
            ),
            cost=3,
        ),
        dict(
            phase="moved", puck="middle", seated=True, call_h=0.35, minute=26,
            active=["talkers", "walls", "mics"], flow=["talkers", "mics"],
            label="The puck moves to the middle of the table",
            description=L(
                novice=(
                    "Somebody slides the puck to the middle of the table. "
                    "Nothing about the device or the room has changed. "
                    "Only the distances have. The person who was 2.5 "
                    "metres away is now 1.5 metres away, and nobody is "
                    "farther than that. The farthest voice used to arrive "
                    "about 12.6 decibels below its own echo and now "
                    "arrives about 8.1 below, by the twin's estimate, so "
                    "it sounds noticeably closer to the far end. It is still not inside the "
                    "0.59 metres where a voice is heard mostly directly: "
                    "that count is still 0 of 4. Moving the puck is free "
                    "and helps. Getting the rest of the way takes a room "
                    "that rings less, or more microphones nearer the "
                    "people."
                ),
                plain=(
                    "The puck goes to the middle of the table. The "
                    "farthest talker drops from 2.5 m to 1.5 m and their "
                    "direct sound rises from 12.6 dB below the room's "
                    "echo to 8.1 dB below, by the twin's estimate. Seats "
                    "inside the critical distance: still 0 of 4. Placement helps by a few "
                    "decibels. It does not change the room."
                ),
                standard=(
                    "The puck is moved to the middle of the table. The "
                    "four distances become about 1.44, 0.85, 0.70 and "
                    "1.50 m, so the worst seat falls from 2.5 m to 1.5 m "
                    "and its direct-to-reverberant ratio rises from "
                    "-12.6 dB to -8.1 dB. That is a gain of 4.4 dB for no "
                    "money. The count inside the 0.59 m critical distance "
                    "is still 0 of 4, because the critical distance "
                    "belongs to the room. In the same room with a treated "
                    "ceiling (0.4 s, an estimate) it would be about "
                    "0.83 m and the worst seat would sit at -5.1 dB."
                ),
                technical=(
                    "Puck to table centre: seats 1.44 / 0.85 / 0.70 / "
                    "1.50 m; worst DRR -12.6 to -8.1 dB (20 log10 of "
                    "2.5 / 1.5 = 4.4 dB). Inside d_c: still 0 of 4. "
                    "Treated ceiling (T60 0.4 s): d_c 0.83 m, worst seat "
                    "-5.1 dB. All estimates."
                ),
                expert="Worst seat 2.5 to 1.5 m: DRR -12.6 to -8.1 dB (estimate). Inside d_c still 0/4.",
            ),
            cost=2,
        ),
        dict(
            phase="day-end", puck="middle", seated=True, call_h=battery.DAY_CALL_HOURS, minute=480,
            active=["battery", "controller"], flow=["battery", "controller"],
            label="After six hours of calls: half the charge is left",
            description=L(
                novice=(
                    "The day ends after six hours of calls. Dell says a "
                    "full charge gives 12 hours of calls, so six hours "
                    "uses half of it and half is left. That sum does not "
                    "depend on what the 3200 on Dell's page means. A day "
                    "like this one needs a charge every second day. The "
                    "twin also turns the battery into energy, about 11.8 "
                    "watt-hours, which rests on its own reading of 3200 "
                    "and on a typical battery voltage. On that reading "
                    "the speakerphone draws about one watt during a call."
                ),
                plain=(
                    "Six hours of calls later the battery is at 50 %: six "
                    "of Dell's 12 talk hours. That is two such days per "
                    "charge. In energy, about 5.9 of 11.8 Wh are left, on "
                    "the twin's assumption of 3,200 mAh at 3.7 V."
                ),
                standard=(
                    "After a day with six hours of calls the pack is at "
                    "50 %, six of Dell's twelve talk-mode hours, so one "
                    "charge covers two such days. The percentage needs no "
                    "assumption. The energy does: on the twin's reading "
                    "of \"3200\" as 3,200 mAh at 3.7 V, 5.92 Wh of 11.84 "
                    "are left, and the average draw in a call was 0.99 W. "
                    "Recharging takes up to 2.5 hours by Dell's figure, "
                    "an average of 4.7 W into the pack against the 15 W "
                    "maximum."
                ),
                technical=(
                    "6 h of talk mode: 50 % left (6 / 12 h, Dell). "
                    "Assumed 11.84 Wh: 5.92 Wh used at 0.99 W. Recharge "
                    "up to 2.5 h (Dell) = 4.74 W average of 15 W maximum."
                ),
                expert="6 h talk: 50 % (Dell's 12 h). 5.92 of 11.84 Wh assumed.",
            ),
            cost=2,
        ),
    ]


def seat_readings(r: room.Room, puck: tuple[float, float], seats: tuple[room.Seat, ...]) -> list[SeatReading]:
    out = []
    for s in seats:
        d = room.distance(puck, s)
        out.append(
            SeatReading(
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
    return out


def simulate() -> list[MeetingState]:
    """The deterministic trace of the meeting in the untreated room."""
    rated = round(battery.energy_wh(), 4)
    states: list[MeetingState] = []
    clipped = 0.0
    for i, s in enumerate(_meeting()):
        puck = LAYOUT.puck_start if s["puck"] == "start" else LAYOUT.puck_middle
        seats = LAYOUT.seats if s["seated"] else ()
        readings = seat_readings(ROOM, puck, seats)
        distances = [room.distance(puck, seat) for seat in seats]
        worst = max(distances, default=0.0)
        if s.get("clipped"):
            clipped += room.double_talk_clipped_ms(ROOM, room.AEC_TAIL_S)
        used = round(battery.used_wh(s["call_h"]), 4)
        states.append(
            MeetingState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=list(s["active"]),
                flow_regions=list(s["flow"]),
                room_id=ROOM.id,
                puck_x=puck[0],
                puck_y=puck[1],
                seats=readings,
                pickup_range_m=room.PICKUP_RANGE_M,
                critical_distance_m=round(room.critical_distance(ROOM), 3),
                seats_total=len(seats),
                seats_inside_pickup_range=room.seats_inside_pickup_range(puck, seats),
                seats_inside_critical_distance=room.seats_inside_critical_distance(ROOM, puck, seats),
                worst_seat_m=round(worst, 3),
                worst_drr_db=round(room.drr(ROOM, worst), 2) if seats else 0.0,
                paired_devices=0 if i == 0 else 2,
                connected_devices=0 if i == 0 else 2,
                far_end_talking=bool(s.get("far")),
                aec_tail_ms=room.AEC_TAIL_S * 1000,
                residual_echo_db=round(room.aec_residual_db(ROOM, room.AEC_TAIL_S), 2),
                residual_echo_long_db=round(room.aec_residual_db(ROOM, room.AEC_TAIL_LONG_S), 2),
                double_talk_clipped_ms=round(clipped, 1),
                call_hours=s["call_h"],
                rated_wh=rated,
                battery_wh=round(rated - used, 4),
                used_wh=used,
                battery_pct=round(battery.remaining_pct(s["call_h"]), 2),
                charging=i == 0,
                elapsed_min=float(s["minute"]),
                cycle_cost=s["cost"],
            )
        )
    return states


FIGURES_NOTE = (
    "Dell: read on Dell's US product page on 2026-12-19. Derived: Dell's "
    "figures divided or converted, nothing assumed. Assumed: the twin's "
    "estimate. Dell publishes no echo-canceller filter length, no room the "
    "pickup range was measured in and no unit for the battery capacity, so "
    "every decibel, every metre of critical distance and every watt on this "
    "page is the twin's."
)


def figures() -> list[Figure]:
    """Every figure of the trace, with whose it is."""
    r = ROOM
    f1 = lambda x: f"{x:.1f}"  # noqa: E731
    return [
        Figure(id="pickup", label="Microphone pickup range", value='98.40 in; "up to 2.5 meters" in the feature copy',
               basis="dell"),
        Figure(id="mics", label="Microphones", value="4, omni-directional, digital MEMS, 100 Hz to 14 kHz", basis="dell"),
        Figure(id="speaker", label="Speaker", value="60 mm dynamic, mono, 8 W RMS, 82 dB SPL, 86 dB peak",
               basis="dell"),
        Figure(id="speaker-band", label="Speaker frequency response",
               value="100 Hz to 14 kHz (talk mode), 90 Hz to 20 kHz (music mode)", basis="dell"),
        Figure(id="features", label="Listed features",
               value="Echo cancellation, full-duplex audio, digital signal processing, AI noise cancelling",
               basis="dell", note="no filter length, no figures"),
        Figure(id="links", label="Connections", value="8 paired devices, 2 simultaneous; Bluetooth 5.3, 98.43 ft",
               basis="dell"),
        Figure(id="battery", label="Battery capacity", value='"3200", no unit; lithium polymer', basis="dell"),
        Figure(id="hours", label="Run time", value="12 hours talk mode, 9 hours music mode", basis="dell",
               note="Dell's footnote: Dell analysis (talk time mode), April 2025"),
        Figure(id="recharge", label="Recharge", value="up to 2.50 hours; 2.50 W minimum, 15 W maximum; no charger in the box",
               basis="dell"),
        Figure(id="price", label="Price (Dell US, 2026-12-19)", value="$189.99", basis="dell"),
        Figure(id="pickup-m", label="98.40 in, in metres", value="2.499 m", basis="derived"),
        Figure(id="day", label="Charge left after 6 hours of calls", value="50 %", basis="derived",
               note="6 of Dell's 12 hours"),
        Figure(id="room", label="The room", value="6 x 4 x 2.7 m, reverberation time 0.7 s", basis="assumed"),
        Figure(id="critical", label="Critical distance in that room", value=f"{room.critical_distance(r):.2f} m",
               basis="assumed", note=f"sqrt(R / 16 pi); the 0.057 sqrt(V / T60) shortcut gives {room.critical_distance_sabine(r):.2f} m"),
        Figure(id="drr", label="Direct-to-reverberant ratio at 2.5 m", value=f"{f1(room.drr(r, 2.5))} dB", basis="assumed"),
        Figure(id="alcons", label="Consonant loss at 2.5 m (Peutz)", value=f"{f1(room.alcons(r, 2.5))} %", basis="assumed"),
        Figure(id="tail", label="Echo canceller filter", value="128 ms; 256 ms as a second case", basis="assumed",
               note="Dell publishes none"),
        Figure(id="residual", label="Echo left outside the filter",
               value=f"{f1(room.aec_residual_db(r, room.AEC_TAIL_S))} dB at 128 ms, {f1(room.aec_residual_db(r, room.AEC_TAIL_LONG_S))} dB at 256 ms",
               basis="assumed"),
        Figure(id="hold", label="Suppression hold per interruption",
               value=f"{room.suppression_hold_ms(r, room.AEC_TAIL_S):.0f} ms", basis="assumed",
               note="time for the room to decay 30 dB, less the filter"),
        Figure(id="energy", label="Battery energy", value=f"{battery.energy_wh():.2f} Wh", basis="assumed",
               note="3200 read as mAh, at 3.7 V"),
        Figure(id="talk-w", label="Average draw, talk mode", value=f"{battery.talk_w():.2f} W", basis="assumed",
               note="the assumed energy over Dell's 12 hours"),
        Figure(id="music-w", label="Average draw, music mode", value=f"{battery.music_w():.2f} W", basis="assumed",
               note="the assumed energy over Dell's 9 hours"),
        Figure(id="charge-w", label="Average charging power", value=f"{battery.recharge_avg_w():.2f} W", basis="assumed",
               note="the assumed energy over Dell's 2.5 hours"),
    ]
