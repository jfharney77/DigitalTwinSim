"""The contract's tour: one night, one bar, and where the four hours really lie in it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-clock-waits-for-the-talk"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one bad night, to find out what four hours means in a repair contract.", standard="Seven stops through one night with a broken server and a contract for four hours.", expert="ProSupport 4-hour: where the clock starts."),
    beats=[
        beat("ten-oclock", "Ten in the evening", "Ten in the evening", ["server", "night-strip"], dict(
            novice="At the top left is a server, and it has just stopped. It is ten in the evening. The long bar below is the night until ten in the morning, and each piece is half an hour. Keep an eye on that bar.",
            standard="A server stops at 22:00. The bar shows the night until 10:00 in half hours. The road above it, from left to right, is the way to a repair.", expert="Failure at 22:00. Axis to 10:00 in 30-minute bins."), ms=20_000),
        beat("what-was-bought", "What the company bought", "The contract says four hours", ["van", "hope-strip"], dict(
            novice="The company pays for a contract that says four hours. The manager counts on their fingers: ten, eleven, twelve, one, two. The bottom bar shows this hope. The contract has a few more words after the number, though.",
            standard="The contract is ProSupport with a four-hour response. The bottom bar shows how the manager reads it: from 22:00 to 02:00. The sentence in the contract goes on after the number.", expert="ProSupport 4 h. Naive reading: onsite by 02:00."), whole=True, ms=22_000,
             question=question(L, dict(novice="The server stops at ten. The contract says four hours. When do they begin?", standard="Failure at 22:00, contract for four hours. When does the counting start?", expert="4-hour SLA: start event?"),
                               [(dict(novice="At ten, when the server stops", standard="When the server stops", expert="Failure"), False),
                                (dict(novice="When somebody rings Dell and tells them", standard="When somebody rings Dell", expert="Case opened"), False),
                                (dict(novice="When both sides know what is broken", standard="When the fault has been found", expert="Isolation complete"), True)],
                               dict(novice="The contract says that a technician typically comes within four hours after the search for the fault is finished.", standard="The text says \"within 4 hours after completion of troubleshooting and isolating the issue\".", expert="Clock starts at completed isolation."))),
        beat(SIGNATURE_STEP_ID, "The clock waits for the talk", "Four hours that begin at half past one", ["telephone", "gate", "contract-strip", "night-strip"], dict(
            novice="Compare the two lower bars. The manager's four hours begin at ten. The contract's begin at half past one, because there is a gate in the road, and it opens only when the fault is found. First nobody noticed, and then came a long telephone call. That is the yellow part, three and a half hours, and nobody "
                   "ever promised that it would be short. The van kept its word, and the server was dark for eight and a half hours.",
            standard="The contract's bar starts where the yellow part of the night ends. An hour passed before anybody noticed and two and a half went on the telephone, and all that time the four hours hadn't begun. The van is on time at 05:30. The server has been dark for eight and a half hours by the time it works again.",
            expert="SLA window 01:30 to 05:30. 3.5 h of unpromised time in front of it. Onsite on time, 8.5 h down."), whole=True, ms=38_000),
        beat("rings-by-itself", "The part you can shorten", "The server rings by itself", ["gateway", "telephone", "night-strip"], dict(
            novice="Nobody can make the van faster. But look at the yellow part now. A helper program reported the failure at ten sharp and sent the details along, so the call was short. The contract is the same, and the server works two and a half hours sooner.",
            standard="With the gateway on, the case is open at 22:00 and the logs are there. The yellow part shrinks from seven cells to two, and the blue part is as long as before. That saves two and a half hours without a new contract.", expert="SCG on: 210 min down to 60, response unchanged. 2.5 h saved."), whole=True, ms=26_000),
        beat("round-the-gate", "The dearest road", "The van leaves during the call", ["early-road", "van", "gate"], dict(
            novice="The dearest contract builds a road round the gate. The van leaves while the two are still talking. It gains half an hour here, and only when Dell agrees that things are bad enough.", standard="ProSupport Plus can send the van while the search goes on. Here that gains another 30 minutes. Dell decides when it applies.", expert="Rapid Dispatch: 30 min more, at Dell's discretion."), whole=True, ms=20_000),
        beat("door-not-server", "A person at the door", "The person is there and the part isn't", ["van", "part", "fitting", "night-strip"], dict(
            novice="This is what no reading of the clock can cure. The technician is there on time and has nothing to put in, because the part comes from further away. The four hours are about a person at your door. If a server must never be dark, you need a second server.",
            standard="The technician arrives in time and the part arrives four hours later. The contract promises a response, and it doesn't promise a repair. Where that isn't enough, a second server is the answer. Try other nights under the map on the first page.",
            expert="Response met, restoration late. For uptime buy redundancy."), whole=True, ms=28_000),
    ],
)
