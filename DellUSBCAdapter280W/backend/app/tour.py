"""The adapter's tour: along the queue to the laptop that gets everything, and then without the adapter."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "forty-watts-off-the-book"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a queue of devices at one charger, to see who gets how much and why.",
            standard="Seven stops: one plug, four laptops, and forty watts that aren't in the rulebook.", expert="USB PD contracts up to 240 W, and one beyond."),
    beats=[
        beat("a-tank", "A charger drawn as a tank", "One adapter, one small plug", ["inside", "beyond", "cable"], dict(
            novice="On the left is Dell's charger, drawn as a tank with 280 watts in it. The blue part follows the common rules for this plug. The yellow strip on top is forty watts that the rules don't mention.",
            standard="Dell's charger as a tank of 280 W: 240 inside the USB rules, in blue, and 40 above them, in yellow. The plug is an ordinary USB-C.", expert="280 W: 240 EPR, 40 private."), ms=20_000),
        beat("a-bargain", "First they talk", "The device asks first", ["volts", "amps", "cable"], dict(
            novice="Before much power flows, the two make a bargain. The charger says what it has. The device picks a voltage and a current. Multiply them and you have the watts.",
            standard="The charger lists its voltages and the device picks one, with a current. Their product is the power. A device can only pick what it knows.", expert="PD negotiation: V x I."),
             whole=True, ms=20_000),
        beat("an-older-one", "An older laptop", "An older laptop", ["older", "cable", "inside"], dict(
            novice="The first in the queue knows 20 volts and 5 amperes. That makes 100 watts. It is content, and the rest stays in the tank.",
            standard="20 volts and 5 amperes, 100 W. The other 180 stay in the adapter.", expert="100 W, 180 unused."), whole=True, ms=18_000),
        beat("the-end-of-the-rules", "To the end of the rules", "One that goes to the end of the rules", ["strong", "inside", "beyond"], dict(
            novice="The third in the queue asks for the last thing in the rulebook: 48 volts and 5 amperes, 240 watts. The blue part of the tank is all in use. The yellow strip hasn't moved.",
            standard="A strong laptop from another maker asks for 48 V and 5 A. The 240 W inside the rules are all in use, and the 40 above them are not.", expert="48 V / 5 A: 240 W, 40 idle."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="Next comes Dell's own large laptop, working as hard as it can. The plug is the same. How much will it get?",
                                       standard="Next is Dell's own Pro Max at full load, on the same plug. How much does it get?", expert="Pro Max at full load on the same connector?"),
                               [(dict(novice="240 watts, because the rules end there for everybody", standard="240 W, where the rules end", expert="240 W, spec limit"), False),
                                (dict(novice="280 watts, because charger and laptop have an agreement of their own", standard="280 W, by an agreement of their own", expert="280 W, private contract"), True),
                                (dict(novice="140 watts, because a laptop's plug can't take more", standard="140 W, the usual top for a laptop", expert="140 W"), False)],
                               dict(novice="Charger and laptop are both from Dell. They know one more offer than the rulebook has, with a little more current: 5.83 amperes and not 5.",
                                    standard="Both ends come from Dell and know an offer that isn't in the rules: 5.83 A at 48 V.", expert="5.83 A at 48 V, Dell to Dell."))),
        beat(SIGNATURE_STEP_ID, "Forty watts off the book", "The Dell Pro Max at full load", ["beyond", "cable", "dell", "amps"], dict(
            novice="The yellow strip is moving at last. The Dell laptop has asked for 48 volts and 5.83 amperes. The rules stop at 5. But the charger is from Dell too, and it knows what is meant. All 280 watts flow. "
                   "The plug looks the same as on every other charger, and nothing on it says that this pair has a secret.",
            standard="Dell's laptop asks for 5.83 A where the rules stop at 5, and Dell's adapter understands. All 280 W flow, and the last 40 of them are in no rulebook. From the outside it is the same plug as "
                     "everywhere else.",
            expert="48 V x 5.83 A = 280 W. 40 W outside USB PD, same connector."), whole=True, ms=36_000),
        beat("a-borrowed-charger", "On a borrowed charger", "The adapter was left at home", ["stranger", "dell", "battery"], dict(
            novice="The charger was left at home. A colleague lends one from another maker, as strong as the rules allow. The plug fits, and the laptop runs. But forty watts are missing, and "
                   "they come out of the battery, for a little over two hours at full load.",
            standard="The best charger that the rules allow is 40 W short of what this laptop wants at full load. If the laptop takes all of it, the battery adds the rest and is empty after 2.4 hours.",
            expert="Third-party 240 W: -40 W, 2.4 h."), whole=True, ms=24_000),
        beat("perhaps-less", "It may take even less", "Perhaps the laptop takes even less", ["stranger", "dell", "battery"], dict(
            novice="Dell lets many of its laptops take only a part of what another maker's charger has. The generation before this one stopped at 96 watts. For this laptop we found no number. So before you travel "
                   "without Dell's charger, try the other one at full load for ten minutes and watch the battery. For letters and mail nearly every charger will do.",
            standard="Dell holds other makers' chargers to 96 W on the generation before this one. For the Pro Max no figure was found. Test a borrowed charger at full load before you rely on it. For office work nearly "
                     "any will do. Try the pairs under the map on the first page.",
            expert="Known cap on Precision xx90: 96 W. Pro Max: unpublished, test it."), whole=True, ms=28_000),
    ],
)
