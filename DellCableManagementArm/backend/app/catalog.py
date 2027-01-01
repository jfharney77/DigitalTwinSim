"""What there is to choose around the arm, and where each choice hurts later."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("rails", "Rails", "What the server rests on.", "The arm fits sliding rails only", ["rack-a", "rack-b", "aisle-a", "aisle-b"],
             option("sliding", "Sliding rails", "The server comes out like a drawer.", "$119 for the kit of an R760. The arm is a separate part."),
             option("fixed-rails", "Fixed rails", "Cheaper, and they fit more racks.", "The server can't be opened in the rack, and no arm fits.")),
    category("arm", "The arm", "One for each server.", "Adds 129 mm on an R760", ["cables-a", "pieces"],
             option("arm-left", "On the left", "The side Dell's paper recommends.", "On that server it is the side away from the power supplies."),
             option("arm-right", "On the right", "When the rack leaves no room on the left.", "Four pieces come off before the outer supply does."),
             option("no-arm", "None", "Cables strapped to the rack.", "Everything at the back is easy to reach, and nothing at the top.")),
    category("supply", "Power supplies at the back", "Where they are depends on the server.", "The outer one on the arm's side is behind it", ["supply-a", "supply-b"],
             option("both-one-side", "Both on one side", "As on the R730 of the paper.", "Put the arm on the other side."),
             option("one-each-side", "One at each edge", "As Dell built them from the 15th generation on.", "One of them is behind the arm on either side.")),
    category("cables", "Cables", "What the arm has to carry.", "Dell gives no number for how many fit", ["cables-a", "cables-b"],
             option("short-loop", "A little slack at the server's end", "Enough to let it move.", "Dell warns against keeping spare length inside the arm. It jams."),
             option("labels", "A label on both ends", "For servers without the arm.", "Ten cables go back into ten holes faster."),
             option("thick-bundle", "Many cables, or stiff ones", "Try it before you rely on it.", "Pull the server out once, slowly, on the day it is fitted.")),
    category("rack", "The rack", "Depth decides whether the arm fits.", "Look the rack up in Dell's table", ["strip-a", "strip-b"],
             option("deep-rack", "A deep rack", "Room for the arm and the door.", "Power strips at the side stay free."),
             option("shallow-rack", "A shallow rack", "The door may not close over the arm.", "The arm can also cover a power strip at the back.")),
    category("stop", "Can the server stop", "The question that decides.", "A stop costs nothing on some servers", ["running"],
             option("must-run", "It has to go on working", "Take the arm.", "For some models Dell's steps for a fan still begin by switching off. Look yours up."),
             option("may-stop", "Its work can move elsewhere", "Then the arm only saves cable work.", "Many firms move the work away before they touch a server anyway.")),
]
