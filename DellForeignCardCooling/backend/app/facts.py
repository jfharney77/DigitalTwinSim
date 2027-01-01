"""What the foreign-card cooling twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Everything the fans can give, in percent of their speed.
FULL = 100
#: What each of the three known cards asks for. Illustrative; the largest is the
#: 12 percent that a customer's fans fell back to.
KNOWN_NEEDS = (12, 10, 8)
#: A card from Dell's own list in slot 4. Illustrative.
LISTED_NEED = 25
#: What the foreign card really needs, idle and at work. Illustrative, and never seen by the server.
IDLE_NEED = 12
BUSY_NEED = 60

_READ = "2026-12-30"
_PAPER = ("Dell, PCIe cooling in 14th generation PowerEdge servers, white paper, December 2019",
          "https://dl.dell.com/manuals/common/poweredge_pcie_cooling.pdf")
_OLD = ("Dell article 000135682, third-party PCIe card default cooling response",
        "https://www.dell.com/support/kbdoc/en-us/000135682")
_FORUM = ("Dell Community, iDRAC9 and the fan response for 3rd party PCI cards, 2018",
          "https://www.dell.com/community/Systems-Management/iDRAC9-impossible-to-modify-Fan-Response-for-3rd-Party-PCI-cards/td-p/5975729")
_SETTINGS = ("Dell article 000257346, how to change the server thermal and fan settings",
             "https://www.dell.com/support/kbdoc/en-us/000257346/poweredge-how-to-change-the-fan-speed-offset")
_GRAID = ("Graid support article, PowerEdge servers run fans at maximum speed",
          "https://support.graidtech.com/portal/en/kb/articles/linux-dell-poweredge-servers-run-fans-at-maximum-speed-due-to-pcie-thermal-policy")

FACTS = [
    from_dell("For a card that Dell knows and that has a thermometer, the server reads the temperature and adjusts the air to it. A known card without one gets a fixed amount that is on record.", *_PAPER, _READ),
    from_dell("For a third-party card the server guesses the air from the electrical power that the slot is expected to deliver, so that the air reaching the card is no warmer than 55 °C. The paper says "
              "that the guess can be too high or too low.", *_PAPER, _READ),
    from_dell("The guess can be switched off, one slot at a time, or replaced by a number for that slot. Dell advises against switching it off unless you know what the card needs. "
              "Other fans still move some air past it.", *_PAPER, _READ),
    from_dell("A message in the server's log says that a third-party card was found. Without that message the server doesn't treat the card as foreign, and there is nothing to set.", *_PAPER, _READ),
    from_dell("If a maker builds in the industry's MaxTherm standard, the server can read from a foreign card how much air it needs.", *_PAPER, _READ),
    from_dell("On servers of the 13th generation the same response was switched on and off with a typed command.", *_OLD, _READ),
    from_dell("The limit of 55 °C can be lowered to 45 for a foreign card that wants cooler air. The page asks for an Enterprise or Datacenter license. Read in a copy from 2026-10-12.", *_SETTINGS, _READ),
    from_dell("Words of a customer with a T640 and foreign graphics cards: \"all the 6 fans dedicated to PCI slots are running full speed\". After the change they ran "
              "\"at 12%, which is almost inaudible\". Dell's staff added that the normal cooling can't be switched off.", *_FORUM, _READ),
    from_other("Newer servers do it too. On a PowerEdge XE7745 a foreign storage card sent its fans to full speed. The card's maker shows how to switch that off for one slot and "
               "warns that it bypasses Dell's safeguard.", *_GRAID, _READ),
    worked_out("If 12 percent of fan speed is enough and the fans run at 100, 88 percent are blown on suspicion."),
    from_dell("The rules by which the fans are set are part of iDRAC, the small computer inside a PowerEdge server that looks after it. For a slot left on automatic, the amount of air is \"controlled by iDRAC\".", *_PAPER, "2026-12-31"),
    illustrative("What each card needs: 12, 10 and 8 percent for the three known ones, 25 for the one from Dell's list, 12 and 60 for the foreign one idle and at work. Percent of fan speed stands in "
                 "for the airflow that Dell gives in feet per minute."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellForeignCardCooling.md, and why.
CHANGES = [
    "The spec says that the server assumes the worst. Dell's paper says that it guesses from the power the slot can deliver, and that the guess can also be too low. The twin says so.",
    "A sixth step was added: an amount of air set by hand for the slot. It is the answer Dell's paper gives to the problem in step five.",
    "The spec asked how a foreign card could report its needs and what newer servers do. Dell's paper names the MaxTherm standard, and a card maker's article shows the same behavior on an XE7745. "
    "No Dell page on the newest servers was found.",
    "Full speed is what one customer and one card maker saw. A slot that delivers little power gets a smaller guess, and the twin says so.",
    "Whether Dell gives support with the response switched off is still open.",
]
