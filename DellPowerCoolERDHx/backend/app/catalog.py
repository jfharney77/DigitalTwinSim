"""What there is to choose around a closed rack, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("rack", "How the rack is cooled", "The choice this twin is about.", "The closed rack takes up to 80 kW", ["cooler", "passage", "room-behind"],
             option("open-rack", "Open, by the air of the hall", "Costs nothing extra.", "The hall's air conditioner sets the limit, here two servers."),
             option("ordinary-door", "An ordinary door with a cooler", "Lets the air out into the hall.", "Needs cold water, about 20 °C."),
             option("closed-rack", "Closed, the eRDHx", "The air stays inside.", "Warm water is enough. Nothing helps out when the fans stop.")),
    category("source", "Where the water comes from", "It decides the electricity bill.", "The warmer the water, the cheaper it is to make", ["chiller", "tower", "water"],
             option("with-chiller", "A chiller", "Cold water on any day.", "Uses a lot of electricity."),
             option("with-tower", "A cooling tower", "Water of 32 to 36 °C, by Dell's account.", "Some of the water evaporates, and hot damp weeks bring it to the limit."),
             option("both", "A tower, with a chiller for hot days", "For places with very hot summers.", "Two plants to keep, and the chiller stands still most of the year.")),
    category("inlet", "What the servers may breathe", "Every model has a class.", "The closed rack counts on class A3", ["servers", "front-air"],
             option("class-a3", "Class A3, up to 40 °C", "What Dell's 80 kW are based on.", "Check every server and every card in it. One part of a lower class sets the limit."),
             option("class-a2", "Class A2, up to 35 °C", "Many servers with strong graphics cards.", "The water then has to be about 5 degrees colder.")),
    category("chips", "Liquid straight to the chips", "For servers that make more heat than air can carry.", "The door takes what is left in the air", ["cooler", "servers"],
             option("air-only", "Air for everything", "The case in this twin.", "Up to 80 kW in one rack."),
             option("plates-too", "Cold plates on the chips", "They take most of the heat.", "The door catches the rest, so the hall gets nothing.")),
    category("watching", "Who keeps an eye on it", "A closed rack can't be judged by hand.", "Leaks and fans have to be watched", ["fans", "water"],
             option("controller", "Dell's Integrated Rack Controller", "Looks after the door and looks for leaks.", "One screen for the rack."),
             option("own-system", "The building's own system", "Where one is in place already.", "Somebody has to connect the alarms and test them.")),
    category("failure", "When the fans stop", "The question to ask before buying.", "Dell's pages don't mention spare fans", ["fans", "passage"],
             option("switch-off", "The servers switch themselves off", "Safe, and the work is lost.", "Test it once before the rack goes into use."),
             option("second-rack", "The work moves to another rack", "For services that must not stop.", "Half of each rack has to be kept free for it.")),
]
