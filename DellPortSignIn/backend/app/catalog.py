"""What there is to choose when sockets start asking, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("wait", "How long the switch waits", "The choice this page is about.", "Longer than the slowest laptop, or that laptop stands outside", ["wait", "door-silent"],
             option("wait-90", "90 seconds", "As found on an N3048P.", "Every silent device is dark for a minute and a half each time it is plugged in."),
             option("wait-45", "45 seconds", "Just more than the slowest laptop in this story.", "Measure your own laptops first. This is a number from an example."),
             option("wait-10", "10 seconds", "What the owner in Dell's forum chose.", "Good where nothing but printers hang on the sockets.")),
    category("proof", "How a laptop proves itself", "What it answers to the question.", "The server has to be able to check it", ["laptops", "question"],
             option("certificate", "A certificate", "A digital identity card on each laptop.", "Somebody has to hand it out and renew it."),
             option("password", "A name and a password", "Less work at the start.", "Whoever knows the password can sign in with another device.")),
    category("silent", "Devices that can't answer", "Printers, cameras, door locks.", "On OS10 a Dell moderator found no way to go by the address", ["silent", "addresses", "door-silent"],
             option("by-address", "By their address", "The server has a list of them.", "Each new one has to be entered, and the address is only a number that the device states."),
             option("open-socket", "A socket without the rule", "The printer is there at once.", "So is whatever somebody plugs in instead of the printer.")),
    category("servers", "Sign-in servers", "They know the right answers.", "A switch asks the second only if it has been set up", ["server", "second-server"],
             option("one-server", "One", "Enough on a good day.", "When it is down, nobody new gets in."),
             option("two-servers", "Two", "The second answers when the first doesn't.", "Both need the same list and the same certificates.")),
    category("server-down", "If no server answers", "What the switch does with newcomers.", "Depends on the model and its software", ["switch", "server"],
             option("stay-shut", "Everybody stays out", "All there is on an N3048P with software 6.5.4.18.", "Safe, and the office stands still."),
             option("fallback-net", "A separate small network", "Seen on an N2048P: newcomers are put in a network set aside for this.", "Look in the guide of your model whether it knows the command.")),
    category("where", "Which sockets", "The rule is set for each socket.", "Start with few", ["switch", "strangers"],
             option("public-rooms", "Meeting rooms and hallways", "Where a stranger can reach a socket.", "Few printers, and much gained."),
             option("every-socket", "Every socket", "Nobody gets in without a word.", "Needs the whole list of silent devices first.")),
]
