"""The tour: up to the look at the fifty boxes, and the Friday on which nobody looked."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-seal-inside-the-other"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the road that a new PC takes, to see what a strip of tape can tell and what it can't.",
            standard="Seven stops from the factory to the door: what two seals show, to whom, and when they show nothing.", expert="SafeSupply Chain seals: evidence, inspection, nesting."),
    beats=[
        beat("the-road", "The road", "500 PCs on a long road", ["factory", "sealing", "port", "customs", "door"], dict(
            novice="Along the top runs the road from the factory to your door. Five hundred PCs travel along it. For most of those days nobody who will use them can see them.",
            standard="The road runs along the top, from the factory on the left to your door on the right. The PCs are on it for days, among other people's goods.",
            expert="Transit path, build site to receiving."), ms=20_000),
        beat("two-seals", "Two strips that remember", "Two seals, and what they can do", ["sealing", "pallets", "boxes"], dict(
            novice="Dell puts a strip around each pallet, and tape over the lid of each box on it. A knife opens both at once. But a cut strip stays cut, and so it keeps a trace.",
            standard="A seal on each pallet and tape on each box. They hold nobody back. They only make an opening visible afterward.", expert="Two evidence layers, zero barrier."), whole=True),
        beat("somebody-looks", "Somebody has to look", "With seals, and somebody looks", ["pallets", "checker", "known"], dict(
            novice="At the door a person walks along the ten pallets and looks at each strip. All are whole, so the row at the lower left turns green. The strips did not do that by themselves. The phone "
                   "beside the person is silent, and will be silent when a strip is cut.",
            standard="Ten looks turn ten seals into ten answers. The seals send nothing to anybody. The person at the door is what makes them worth the money.", expert="Inspection converts seals to assurance."),
             whole=True, ms=24_000),
        beat("a-cut-strip", "One strip is cut", "One pallet was opened on the way", ["pallets", "known"], dict(
            novice="On the next delivery one of the ten strips is cut. One square turns orange, and the person at the door stops.",
            standard="The third delivery has one broken pallet seal. Nine pallets are in order, and one is held back.", expert="One pallet seal breached on arrival."), whole=True, ms=24_000,
             question=question(L, dict(novice="The strip around one pallet is cut. What do you know for certain?", standard="A pallet seal is broken on arrival. What is certain?",
                                       expert="Pallet seal breached. What is established?"),
                               [(dict(novice="Somebody has put something into a PC", standard="A PC has been changed", expert="A unit was tampered with"), False),
                                (dict(novice="Somebody opened the pallet, and nothing more than that", standard="The pallet was opened, and no more", expert="The pallet was opened"), True),
                                (dict(novice="A thief was at the pallet", standard="It was a thief", expert="Theft in transit"), False)],
                               dict(novice="The strip says that it was cut. An officer at a border leaves the same mark as a thief, and neither may have touched a box.",
                                    standard="The seal shows an opening. It can't tell who it was, or whether a box was touched.", expert="Evidence of access. Actor and effect unknown."))),
        beat(SIGNATURE_STEP_ID, "One seal inside the other", "The seal inside the seal", ["boxes", "pallets", "known"], dict(
            novice="Now look at the left. This is the opened pallet, box by box. Each box has its own tape, and all fifty strips are whole. So somebody was under the wrapping and in none of the boxes. The orange "
                   "square on the right stays orange, because a cut strip never heals. But the question is answered, and it took sixty looks. If there were only tape on the boxes, it would have taken five hundred.",
            standard="The 50 boxes of the opened pallet each have tape of their own, and every strip is whole. The outer seal says which pallet to look at. The inner ones say that no box was opened. Ten looks and "
                     "50 more settle it, where box tape alone would need all 500.",
            expert="Outer layer localizes, inner layer clears: 60 checks against 500."), whole=True, ms=40_000),
        beat("friday", "The Friday when nobody looked", "Friday afternoon", ["pallets", "checker", "known"], dict(
            novice="The same seals, paid for as before. But it is late on a Friday, and seven pallets are unpacked before anybody thinks of the list. The strips are in the bin. For those seven the company "
                   "knows as little as if it had bought none.",
            standard="Seven pallets are unpacked unseen. Their seals did their work, and nobody read them. That is the price of this product: it needs a person and a rule at the door, every time.",
            expert="Skip receiving inspection and assurance is nil, at full cost."), whole=True, ms=28_000),
    ],
)
