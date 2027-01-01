"""Onsite Diagnosis on a tour: the same service in two places, a step back in one and a rescue in the other."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nobody-has-to-kneel"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through two ways of having a server repaired, and why the slower one can be the better one.", standard="Seven stops with ten faults, at head office and in a branch.", expert="Remote against onsite triage, two sites."),
    beats=[
        beat("two-ways", "Two ways to a repaired server", "Two ways to find out what is broken", ["phone", "service"], dict(
            novice="A server has failed. On the left somebody kneels in front of it and is told by telephone what to try. On the right a technician comes and looks. Below, ten squares will show how the ten faults of a year ended.",
            standard="Left: find the fault by telephone, then send the part. Right: send somebody to find the fault, then order the part.", expert="Remote triage left, onsite triage right."), ms=22_000),
        beat("the-expert", "Somebody who knows how", "Head office, with an expert on the telephone", ["person", "voice", "phone-part", "phone-visit", "faults"], dict(
            novice="At head office there is somebody who knows the server. Two hours on the telephone, and the broken part is known. The technician comes once and has it along. Nine of the ten squares are green.",
            standard="With an expert on the spot the telephone works well: nine faults with one visit at most, for 20 hours of that person's year.", expert="9 / 1 / 0 at 20 h."), whole=True, ms=20_000),
        beat("a-step-back", "Comfortable, and slower", "Head office buys the service", ["first-visit", "service-part", "second-visit", "faults"], dict(
            novice="Head office buys the service. The expert gets their hours back. But the technician arrives without a part, because nobody knew which one, and has to come again. Seven squares are blue now. The two hours on the telephone hadn't been for nothing.",
            standard="The service saves the expert 17.5 hours and turns six faults with one visit into faults with two. The part was found in those hours, and now it is found on the first visit.", expert="3 / 7 / 0 at 2.5 h: six extra returns."), whole=True, ms=24_000),
        beat("under-the-stairs", "Under the stairs", "A branch, with a shop assistant on the telephone", ["person", "phone-part", "phone-server", "faults", "hours"], dict(
            novice="Now a branch. The server stands under the stairs, and the person with the telephone sells shoes. It takes four hours each time, three times the wrong part comes, and two faults are never put right. The branch thinks of buying the same service.",
            standard="In the branch nobody knows servers: 40 hours, three wrong parts and two faults that stay open. Now the branch thinks of buying the service that was a step back at head office.", expert="5 / 3 / 2 at 40 h. Same add-on under consideration."), whole=True, ms=30_000,
             question=question(L, dict(novice="What does the branch gain from the same service?", standard="What does the branch gain from the service?", expert="Net effect at the branch?"),
                               [(dict(novice="Fewer second visits, because an expert comes at once", standard="Fewer second visits", expert="Fewer returns"), False),
                                (dict(novice="Everything is put right, and nobody there spends hours on it", standard="No fault stays open, and its own hours are gone", expert="0 open, labor gone, more returns"), True),
                                (dict(novice="The technician has the right part along the first time", standard="The right part on the first visit", expert="First-visit fix"), False)],
                               dict(novice="The technician still has to come twice for a part. But now somebody who knows servers looks at it every time, and it isn't the shop assistant.", standard="Second visits go up from three to seven. In return nothing stays open, and 40 hours become 2.5.",
                                    expert="Returns 3 to 7, open 2 to 0, labor 40 to 2.5 h."))),
        beat(SIGNATURE_STEP_ID, "Nobody has to kneel", "The branch buys the service", ["nobody", "first-visit", "second-visit", "faults", "hours"], dict(
            novice="The assistant rings up, opens the door and goes back to the customers. The technician comes twice, and that is the price. But no square is orange, and nobody has knelt under the stairs. Now compare it with head office: three green and seven blue there, three green and "
                   "seven blue here. It is the same service with the same figures. At head office it was a loss, and here it is a rescue. What makes the difference is who would have held the telephone.",
            standard="Three faults with one visit, seven with two, none open, 2.5 hours: to the last figure what head office got. There it replaced an expert, and here it replaces a shop assistant with 40 hours and two open faults. The place decides whether the service is worth it.",
            expert="Identical 3 / 7 / 0, 2.5 h. Baseline differs: 9 / 1 / 0 at HQ, 5 / 3 / 2 here."), whole=True, ms=40_000),
        beat("too-often", "And not for every trifle", "The branch calls for every trifle", ["first-visit", "faults", "service-server"], dict(
            novice="It can be overdone. Whoever calls about every little thing may be turned away, says the contract, and then also when it matters. Try your own case under the map on the first page: who is on the spot, and how many faults need a part.",
            standard="Dell may refuse a customer who overuses the service. It also needs a repair contract below it, or the parts aren't free. Dell's page gives no price, so ask for it before you count the hours saved.",
            expert="Overuse clause, onsite contract required, price on request."), whole=True, ms=24_000),
    ],
)
