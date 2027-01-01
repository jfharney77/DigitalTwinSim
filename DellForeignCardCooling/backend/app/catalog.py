"""What there is to choose when a card from elsewhere goes into a PowerEdge server."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("card", "The card", "Who made it decides what the server knows.", "The server knows only the cards on Dell's list", ["slot-4", "tag-4"],
             option("listed", "A card from Dell's list", "Known to the server.", "Dearer as a rule. The fans follow its real need."),
             option("foreign-cool", "A foreign card that stays cool", "A simple network card, for example.", "Any guess is too much for it, and switching the guess off does no harm."),
             option("foreign-hot", "A foreign card that gets hot", "A graphics card or a fast storage card.", "It needs a number, not silence."),
             option("maxtherm", "A foreign card with MaxTherm", "It carries a standard note of the air it needs.", "Dell's paper says that the server can read it. Ask the maker whether the card has it.")),
    category("setting", "The setting for the slot", "What this twin is about.", "One slot at a time, and only for cards the server calls foreign", ["switch-4", "fans"],
             option("guess", "Let the server guess", "The default.", "Safe in most cases and possibly very loud. The guess can also be too low."),
             option("off", "Switch the guess off", "Quiet at once.", "Nobody watches the card. Dell advises against it unless you know what the card needs."),
             option("number", "Type in an amount of air", "Taken from the card's data sheet.", "The same amount day and night. It may need a paid license for iDRAC.")),
    category("limit", "How warm the air may be", "A limit for the air that reaches the cards.", "The page for these settings asks for an iDRAC Enterprise or Datacenter license", ["fans", "controller"],
             option("limit-55", "55 °C", "The default.", "What most cards are built for."),
             option("limit-45", "45 °C", "For a foreign card that wants cooler air.", "More fan speed for the whole server.")),
    category("cooler", "The card's own cooler", "How the card gets rid of its heat.", "Written in the card's data sheet", ["slot-4", "need-4"],
             option("passive", "No fan on the card", "It relies wholly on the server's fans.", "With the guess switched off this is the dangerous one."),
             option("own-fan", "A fan of its own", "It helps itself.", "The server doesn't know that either and blows all the same.")),
    category("watch", "Who watches the card", "The server doesn't, so somebody else has to.", "Works only if the card's software shows a temperature", ["need-4"],
             option("card-software", "The card maker's program", "Runs in the server's operating system and reads the card.", "It can raise an alarm. It doesn't turn the fans up."),
             option("nobody", "Nobody", "What happens if nobody thinks of it.", "The first sign is a card that slows down or fails.")),
]
