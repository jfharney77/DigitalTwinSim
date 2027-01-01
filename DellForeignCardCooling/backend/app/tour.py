"""The foreign card's tour: up to the step where nothing is warm and everything howls, and what silence costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "loud-because-unsure"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a server that gets very loud over a card that is perfectly cool, and why making it quiet can be a mistake.",
            standard="Seven stops at the card slots of a server, up to the point where it blows at full speed without having measured anything.", expert="Third-party PCIe fan response, start to finish."),
    beats=[
        beat("a-server-from-the-side", "A server from the side", "Fans in front, cards behind", ["fans", "slot-1", "slot-2", "slot-3"], dict(
            novice="You are looking into a server. The fans are on the left, and the cards they cool are in the middle. The hundred squares are what the fans can give at full speed. At full speed you would have to shout.",
            standard="Fans on the left, four slots for cards in the middle, and on the right what the server knows about each slot.",
            expert="PCIe zone: fans, slots, iDRAC's view."), ms=20_000),
        beat("three-that-are-known", "Three cards that are known", "Three cards introduce themselves", ["tag-1", "tag-2", "tag-3"], dict(
            novice="These three cards came from Dell. The server has a line in its notebook for each. One wants 12 percent, the others less. The server follows the hungriest.",
            standard="For cards on Dell's list the server knows the need or reads the temperature. The largest need sets the fans.",
            expert="Known demand per slot; max wins."), whole=True, ms=20_000),
        beat("a-hungry-guest", "A guest who speaks up", "A card from Dell's list", ["slot-4", "tag-4", "fans"], dict(
            novice="A fourth card from Dell goes in. It needs more, it says so, and it gets 25 percent. Remember this one. In a moment a card from another shop takes its place, and that one has nothing at all to do.",
            standard="A hungrier card from Dell's list gets exactly its 25 percent. Next, a foreign card takes its place, idle and cool.",
            expert="Qualified card: 25%. Next: third-party, idle."), whole=True, ms=26_000,
             question=question(L, dict(novice="The foreign card is plugged in, and all the fans run at full speed. What has the server measured?",
                                       standard="With the foreign card the fans go to full speed. What did the server measure?", expert="Full fans on a third-party card. Trigger?"),
                               [(dict(novice="That the new card is hot", standard="The card is hot", expert="Card over temperature"), False),
                                (dict(novice="Nothing. It has no way to ask the card", standard="Nothing, and that is why", expert="No telemetry, open loop"), True),
                                (dict(novice="That one of the fans has failed", standard="A fan has failed", expert="Fan failure compensation"), False)],
                               dict(novice="The card is cool and all the fans are fine. The server doesn't know this card, so it can't find out how warm it is.",
                                    standard="It can't read a foreign card. It guesses from the power the slot can deliver.", expert="Slot power estimate, no measurement."))),
        beat(SIGNATURE_STEP_ID, "Loud because it isn't sure", "A stranger, and the fans howl", ["fans", "slot-4", "tag-4"], dict(
            novice="Look at the question mark on the right. The server doesn't know this card. It behaves like a careful host whose guest might have an allergy and doesn't say. It goes by what the slot could feed, expects a hot card and blows with "
                   "everything it has. Twelve squares were asked for. The 88 blue ones are there because the server doesn't know. Nothing in this picture is warm.",
            standard="The question mark sets the fans. With nothing to read, the server guesses from the slot's power and goes to full speed: 12 percent asked for, 88 on suspicion, over a card that is cool.",
            expert="Unknown card, slot-power estimate, 100% fans. 88 points of it unmeasured."), whole=True, ms=36_000),
        beat("quiet-and-no-wiser", "Quiet, and no wiser", "Somebody switches the guess off", ["switch-4", "tag-4"], dict(
            novice="Somebody switches the guessing off for this slot, and it is quiet. The question mark is still there. Nobody has told the server anything about the card.",
            standard="The guess is off for slot 4, and the fans are back at 12 percent. The server knows no more than before.", expert="lfmmode disabled. Still blind."), whole=True, ms=20_000),
        beat("the-price-of-silence", "The price of silence", "The stranger gets to work", ["slot-4", "need-4", "fans"], dict(
            novice="In the afternoon the card is hard at work and would need 60 percent. It gets 12. The server's notebook on the right looks as it did an hour ago. Only the orange bar has changed, and the server can't see that one.",
            standard="The working card needs 60 percent and gets 12. None of the server's own figures has changed. Whoever switched the guess off was the only one who could have known.",
            expert="Demand 60%, supply 12%, no alert from the slot."), whole=True, ms=28_000),
        beat("a-number-instead", "A number in place of a guess", "A number from the card's data sheet", ["switch-4", "fans", "need-4"], dict(
            novice="The better way is to look up what the card needs and type it in for this slot. The fans then run at 60 percent, busy or not. It takes a person who reads the data sheet. Try the settings yourself under the map on the first page.",
            standard="An amount set by hand keeps the card safe at 60 percent, day and night. It costs noise, a look into the data sheet and perhaps a license.",
            expert="Custom LFM: safe, constant, manual."), whole=True, ms=24_000),
    ],
)
