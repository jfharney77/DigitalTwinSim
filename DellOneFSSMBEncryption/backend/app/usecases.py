"""A law firm with one scanner, and a factory with machines that will never learn. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("law-firm", "A law firm that thought it was finished", "A law firm has to encrypt client files on its own network, and switched the setting on last spring.",
         ["The setting is on, and the firm has written so in its security report. Then somebody lists the sessions. Of 100 computers 92 speak SMB3. The other eight, a scanner and seven old PCs, have been sending and fetching in the open for nine months, from "
          "every share.",
          "Seven old PCs are cheap to replace, and the scanner is rented. So the firm replaces all eight and then switches on the second setting. In that order nobody stands in front of a dead scanner.",
          "From then on the second setting does the watching. If somebody brings an old machine, it doesn't get in, and that is noticed on the same day."],
         [item("first", "encrypt-on", 1, "On since spring."), item("second", "reject-on", 1, "After the old ones are gone."), item("where", "whole-box", 1, "One zone only, and its value was checked."), item("old-ones", "replace", 8, "Seven PCs and a scanner."),
          item("check", "look-at-sessions", 1, "What the setting didn't say."), item("switching", "test-first", 1, "One share, one week.")],
         [("Open before", "8 of 100"), ("Open after", "none"), ("Turned away", "none, because they were replaced first")]),
    case("factory", "A factory with eight machines that can't be changed", "A factory's milling machines fetch their drawings from the box, and their computers can't be updated.",
         ["Turning them away would stop the workshop, so the second setting for the whole box is out of the question. Letting them in everywhere means that the lines of eight machines can be read, with access to wages and contracts.",
          "The factory makes a zone with one folder, the drawings for the week. In the main zone everything unsealed is refused. The same eight computers are still open, and that count will never get better. What a listener can reach has gone from twelve shares "
          "to one.",
          "If those drawings are the company's secret, this isn't enough. Then the machines belong on a network of their own, and no setting on the box replaces that."],
         [item("first", "encrypt-on", 1, "For the 92 in the offices."), item("second", "reject-on", 1, "In the main zone."), item("where", "per-zone", 2, "Two entrances, two rules."), item("old-ones", "side-door", 8, "One folder."),
          item("check", "look-at-sessions", 1, "Every month."), item("switching", "gently", 1, "Nobody is thrown out.")],
         [("Open before and after", "8 of 100"), ("What they reach", "1 share and not 12"), ("Still readable", "the drawings of the week")]),
]
