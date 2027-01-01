"""Two players, one of whom should not buy this headset. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("parent-at-the-pc", "A parent who plays when the children are out", "Two evenings a week, on a Windows PC, with a telephone that must not be missed.",
         ["In the first week three calls went unheard. The headset was turned to the game, noise cancelling was on, and the telephone buzzed on the table beside a hand that held a mouse. Nothing was broken, and nothing said that somebody had called.",
          "The way out took ten minutes. The telephone was connected to the PC with Windows' own program. Since then a call rings in the middle of the game, and one press answers it. Of twenty sounds in the evening all twenty arrive, with noise "
          "cancelling on."],
         [item("connection", "dongle", 1, "The game needs fast sound."), item("calls", "by-pc", 1, "Every call arrives with the game."), item("quiet-mode", "quiet-on", 1, "The PC's fan is loud."),
          item("machine", "windows-pc", 1, "Has Bluetooth."), item("other-headset", "this-one", 1, "Does the job once the telephone is on the right side.")],
         [("Missed before", "3 of 20"), ("Missed now", "none"), ("Cost", "ten minutes")]),
    case("nurse-on-call", "A nurse on call with a PlayStation", "Plays in the living room and has to answer the hospital at any time.",
         ["At a console there is no program that takes the telephone's calls. The headset would play the game through its dongle, and the telephone would be out of reach. Turning noise cancelling off and hoping to hear a buzz isn't a plan for "
          "somebody the hospital has to reach.",
          "This buyer should take a headset that keeps both radios on, or leave one ear free. For one who plays without being on call, this headset is a good one, and the silence is what they pay for."],
         [item("connection", "dongle", 1, "The console takes nothing else from this headset."), item("calls", "by-button", 1, "Would mean knowing beforehand when the hospital calls."),
          item("quiet-mode", "quiet-off", 1, "Not reliable enough."), item("machine", "console", 1, "No way round here."), item("other-headset", "two-at-once", 1, "Mixes the telephone in by itself.")],
         [("Missed with this one", "3 of 20"), ("Right choice", "another headset")]),
]
