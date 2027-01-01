"""The tour of Controlled Turbo: a top speed that can't be relied on, and what is gained by giving it up."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-load-changes-and-the-clock-does-not"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a processor, to find out why somebody would pay to make it slower.",
            standard="Seven stops: forty steps of speed, six of which can't be relied on.", expert="Few-core turbo bins against jitter."),
    beats=[
        beat("sixteen-cores", "A processor with sixteen cores", "Sixteen cores and one clock speed that isn't one", ["cores", "turbo", "speed"], dict(
            novice="The squares are the sixteen cores of a processor. Each can work by itself. If only a few have work, they may run faster than usual. That is called turbo, and it happens without anybody asking.",
            standard="Sixteen cores and turbo. A few busy cores get more speed than many.", expert="16 cores, load-dependent turbo."), ms=20_000),
        beat("forty-steps", "Speed as forty steps", "The same speed drawn as forty steps", ["bar"], dict(
            novice="The bar shows the speed as forty steps. Thirty-four are green and always there. Six are orange. They are there when few cores are busy and gone when many are.",
            standard="Of 40 steps up to the top speed, 34 can always be reached and six depend on how many cores are busy.", expert="34 all-core bins, 6 opportunistic."), whole=True, ms=20_000),
        beat("uneven", "Early, late and very late", "As delivered, the speed keeps changing", ["cores", "speed", "bar", "before"], dict(
            novice="Look at the blue marks. Each is a moment at which answers arrive. Most lie on the left, spread out, because the speed goes up and down. Three lie far to the right. Those had to wait while the processor changed its speed.",
            standard="With turbo free, the answers are spread out. Three moments lie well to the right, where an answer had to wait for a change of clock. The length of that wait is drawn and not measured.", expert="Spread from clock plus stalls."),
             whole=True, ms=26_000),
        beat("six-less", "Six steps are given up", "The setting takes six steps away", ["controlled", "bar", "now"], dict(
            novice="Now the setting is on. The six orange steps are dark. In the lowest row there is only one mark. It is not further left than before. No answer is faster than four microseconds now, and none is slower either. Four cores are "
                   "busy at the moment.",
            standard="Controlled Turbo is on, the six steps are unused, and four cores are busy. All answers take 4.0 microseconds. The early ones are gone and so are the late ones.", expert="Controlled Turbo on, 4 active: a single point at 4.0 µs."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="In a moment all sixteen cores will get work at once. What happens to the time an answer takes?",
                                       standard="The load goes from 4 busy cores to all 16. What happens to the answers?", expert="4 to 16 active cores: latency?"),
                               [(dict(novice="It gets longer, because more cores have to share the speed", standard="They get slower", expert="Rises"), False),
                                (dict(novice="It stays just the same, because all are already held at a speed that sixteen can keep up", standard="They take exactly as long as before", expert="Unchanged"), True),
                                (dict(novice="It gets shorter, because sixteen cores do more than four", standard="They get faster", expert="Falls"), False)],
                               dict(novice="The speed was chosen so that all sixteen can hold it together. So it doesn't matter how many of them are busy.",
                                    standard="The clock is held at the all-core speed, which 16 busy cores reach as well as 4.", expert="Already at the all-core ratio."))),
        beat(SIGNATURE_STEP_ID, "The load changes and the clock doesn't", "All cores get work at once", ["cores", "speed", "bar", "now"], dict(
            novice="All sixteen squares are yellow. Compare the rest of the picture with the one before. The speed is the same. The bar is the same. The one mark in the lowest row is in the same place. This is what was bought with six steps of speed: "
                   "whatever happens on the other cores, my answer takes as long as it always does.",
            standard="All 16 cores are busy, and nothing else on the map has moved. Speed, bar and answers are as they were with four. Six steps of speed were given up so that the load no longer shows in the answers.",
            expert="16 active, same 3.4 GHz, same 4.0 µs. Load invariance for six bins."), whole=True, ms=36_000),
        beat("turbo-off", "The blunt way", "Turbo off, to compare", ["turbo", "bar", "now"], dict(
            novice="One could also turn turbo off altogether. That is even as well, but look how much of the bar is dark now, and how far to the right the mark has gone. It is the same calm for more than twice the price.",
            standard="Turbo off is even too, at 2.6 GHz. It gives up 14 steps where the setting gives up 6, and every answer takes 5.2 microseconds.", expert="Turbo off: 14 bins, 5.2 µs."), whole=True, ms=22_000),
        beat("who-pays", "Who should leave it off", "One long calculation on one core", ["cores", "controlled", "speed"], dict(
            novice="In the evening one core works through a long calculation. It could have the top speed, and the setting doesn't let it. An hour becomes seventy-one minutes, for nothing. That is why the setting is off when a server is "
                   "delivered. Try your own mixture under the map on the first page.",
            standard="A lone calculation takes 71 minutes in place of 60 and gains nothing. For such work, and for most servers, the setting should stay off, as it is delivered.", expert="Single-thread batch pays 18%. Leave it off."),
             whole=True, ms=26_000),
    ],
)
