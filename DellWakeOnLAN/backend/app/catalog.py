"""What there is to set and to check before a call at night, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("deep", "Deep sleep", "The setting this twin is about.", "As delivered it is on with some models and off with others", ["deep-sleep", "ear"],
             option("deep-off", "Off", "The network port goes on listening.", "Costs a little power on every night. Dell's pages give no figure."),
             option("deep-on", "On", "Saves that power.", "Nothing wakes the computer over the network any more.")),
    category("reach", "How far the call goes", "A call has to get to the computer's own network.", "The number in it has to be that of the wired port", ["caller", "door"],
             option("reach-one", "To one address", "Simple.", "It may not be passed on to a computer that has been off for a while. Dell then advises calling everybody."),
             option("reach-all", "To everybody in a network", "Each computer hears it and looks for its own number.", "Once for each network, and the router has to let it through."),
             option("reach-inside", "From a helper in each network", "One computer that is always on calls its neighbors.", "No change to the router, and one more machine to look after.")),
    category("check", "The check", "How to know before two in the morning.", "Nothing reports a deaf computer by itself", ["light"],
             option("check-light", "Look at the lights", "With the computer off, the light at the network socket stays on.", "A walk through the building, and it tells the truth."),
             option("check-try", "Call them once by day", "Shut them down at noon and call.", "Shows the whole chain, door included.")),
    category("windows", "Fast start in Windows", "Shutting down only halfway, to start sooner.", "Dell says to switch it off for waking", ["fast-start"],
             option("fast-off", "Off", "The computer shuts down properly.", "Starting takes a little longer."),
             option("fast-on", "On", "Starts sooner in the morning.", "May not hear the call.")),
    category("dock", "Laptops on a dock", "The network cable is in the dock and not in the laptop.", "Depends on the dock", ["mains", "ear"],
             option("dock-old", "An old WD15 or a DA200", "Wakes a laptop from sleep.", "The WD15 can do more from version A04 on. The DA200 never could."),
             option("dock-able", "A TB16 or WD19", "Also from hibernation and off.", "The WD19 with some Dell computers only.")),
    category("instead", "Without a call", "Other ways to an update at night.", "Each has a price of its own", ["computer"],
             option("instead-clock", "An alarm in the computer", "It starts by itself at a set time.", "Every night, whether there is an update or not."),
             option("instead-on", "Leave them on", "Always works.", "Costs far more power than a listening port."),
             option("instead-day", "Update by day", "While people work.", "Somebody waits for a restart.")),
]
