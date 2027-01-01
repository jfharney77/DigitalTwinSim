"""The PowerShare tour: up to the moment at which the laptop says that this is enough, and what two other mornings cost."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "enough-is-left-for-me"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short journey with an empty phone and a laptop in the bag, to see how much one battery can give another.",
            standard="Seven stops: a laptop shares its battery with a phone, stops at a line, and on another day shares nothing at all.", expert="PowerShare by state and threshold."),
    beats=[
        beat("the-sign", "Look for the sign", "One socket has a sign beside it", ["marked-socket", "plain-socket"], dict(
            novice="This is a laptop in a bag, drawn as blocks, with three phones on the right. In the middle are two of the laptop's sockets. One has a small lightning bolt printed beside it, and that is the one we need.",
            standard="A laptop on the left, phones on the right, and two sockets between them. Only the one with the lightning bolt can give power while the laptop isn't awake.",
            expert="Two ports; only the marked one does PowerShare."), ms=20_000),
        beat("a-line", "Somebody has drawn a line", "A line is set, and the lid is shut", ["setting", "state-asleep", "battery"], dict(
            novice="In the settings below Windows, sharing was turned on and a line was drawn at half. You see it as a mark on the battery. Then the lid was shut, and the laptop went to sleep.",
            standard="Sharing is turned on in the BIOS, and the line is at half. The mark on the battery shows it. The laptop is asleep, the state in which it shares from its battery.",
            expert="Enabled, 50% threshold, S3."), whole=True),
        beat("full-jug", "A full battery and empty phones", "Out of the door", ["battery", "phones"], dict(
            novice="The laptop holds 54 watt-hours and a phone 15, so at first sight there is enough for three phones and more. The charger is at home.",
            standard="54 Wh in the laptop, 15 in a full phone. Divided simply, that would be more than three phones.",
            expert="54 against 15 Wh, before losses and threshold."), whole=True, ms=18_000),
        beat("one-phone", "One phone costs a third", "The first phone is full", ["battery", "lost", "phone-1"], dict(
            novice="The first phone is full. It holds 15, and the laptop has lost 18. The orange block is the difference: it became warmth on the way.",
            standard="15 Wh have arrived and 18 have left. Three became warmth. The battery stands at 36, and the line is at 27.",
            expert="36 Wh left, threshold at 27, 18 Wh per phone."), whole=True, ms=26_000,
             question=question(L, dict(novice="The laptop has 36 watt-hours left, and its line is at 27. A second empty phone is plugged in, and it would cost 18. What does it get?",
                                       standard="36 Wh left, the line at 27, and the next phone would cost 18. How full does it get?", expert="36 left, floor 27, demand 18: phone 2 reaches?"),
                               [(dict(novice="It gets full, because 36 is more than 18", standard="Full, since 36 is more than 18", expert="100%"), False),
                                (dict(novice="It gets half full, and then the laptop stops", standard="Half full", expert="50%"), True),
                                (dict(novice="Nothing, because the laptop shares with one phone only", standard="Nothing, one phone is the limit", expert="0%"), False)],
                               dict(novice="Only 9 watt-hours may still go before the line is reached. That is half of the 18 that a phone costs.",
                                    standard="From 36 down to 27 there are 9 Wh, half of what a phone costs.", expert="(36 − 27) / 18 = 50%."))),
        beat(SIGNATURE_STEP_ID, "Enough is left for me", "The line is reached", ["battery", "tap", "phone-2"], dict(
            novice="The blue has come down to the mark, and the tap is shut. The second phone is half full and would gladly have more. The laptop has kept 27 watt-hours, so whoever opens it in the evening can work. It was told to "
                   "be generous up to a point, and this is the point.",
            standard="The battery is at the line, the tap is shut, and the second phone stays half full. 27 of 54 Wh remain for the laptop itself. Without the line the phone would be full and the laptop's evening shorter.",
            expert="Cutoff at 27 Wh. 22.5 Wh delivered, 4.5 lost."), whole=True, ms=34_000),
        beat("a-generous-line", "A generous line, and its price", "The same morning, with the line at a quarter", ["battery", "phones", "setting"], dict(
            novice="With the line at a quarter, two phones get full and a third gets a sip. Look at the battery: a quarter is left. What the phones gained, the evening has lost.",
            standard="Line at a quarter: two and a quarter phones, and 13.5 Wh left for the laptop.",
            expert="25%: 33.75 Wh delivered, 13.5 kept."), whole=True),
        beat("shut-down", "Meant well, and no use", "The same morning, but shut down", ["states", "state-off", "marked-socket", "phones"], dict(
            novice="Here somebody shut the laptop down to save its battery. The battery is full, the cable is in the right socket, and the phone is empty. Shut down, the laptop shares only when its own charger is plugged in. If you "
                   "want help from it on the way, let it sleep.",
            standard="Shut down and without its charger, the laptop gives nothing. The battery arrives full and the phone empty. On battery, sleep is the only state that shares.",
            expert="S5 on battery: nothing. Use S3."), ms=26_000),
    ],
)
