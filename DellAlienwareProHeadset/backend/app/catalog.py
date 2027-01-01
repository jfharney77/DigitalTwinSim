"""What there is to choose around the headset, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("connection", "How the game gets in", "One of three ways at a time.", "The two radios are never on together", ["fast-radio", "blue-radio", "door"],
             option("dongle", "The dongle", "Fast sound for PC and PlayStation.", "The telephone can't reach the headset meanwhile."),
             option("bluetooth", "Bluetooth", "For a telephone, a tablet or a train ride.", "75 hours by Dell's figure. Sound comes a little later than by dongle."),
             option("cable", "The USB-C cable", "Plays while it charges.", "Ties you to the desk.")),
    category("calls", "How calls get in", "The choice this twin is about.", "The headset remembers one Bluetooth device", ["phone", "link", "table"],
             option("by-pc", "Telephone connected to the PC", "Calls and game arrive together.", "Needs Windows, Bluetooth in the PC, and a few minutes to set up."),
             option("by-button", "Telephone paired with the headset", "Press the button when a call is due.", "The game is silent as long as the call lasts, and you have to know that somebody is calling."),
             option("on-the-table", "Telephone on the table", "Nothing to set up.", "Heard only with noise cancelling off, and perhaps not then."),
             option("not-at-all", "Not at all", "Nobody disturbs the game.", "Some people buy it for that.")),
    category("quiet-mode", "Noise cancelling", "Can be turned on and off.", "Halves the time on one charge by dongle", ["quiet"],
             option("quiet-on", "On", "Fan and street are gone.", "So is anything else that is low, wanted or not."),
             option("quiet-off", "Off", "70 hours on a charge.", "The closed cushions still keep a good deal out.")),
    category("machine", "Where you play", "Decides whether the way round exists.", "Phone Link is a Windows program", ["source"],
             option("windows-pc", "A Windows PC with Bluetooth", "Everything in this twin works.", "Not every PC has Bluetooth; a small adapter adds it."),
             option("console", "A PlayStation", "The dongle works.", "There is no way for a call to come in with the game.")),
    category("other-headset", "Another headset", "If you must be reachable and have no PC.", "A different product", ["door", "headset"],
             option("this-one", "This one", "Quiet, light and long-running.", "One side at a time."),
             option("two-at-once", "One that keeps both radios on", "Game and telephone are mixed in the headset.", "You can still speak to only one side at a time.")),
]
