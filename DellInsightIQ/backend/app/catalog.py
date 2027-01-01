"""What there is to choose when a history has to be kept and questions come late."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("window", "How far back to look", "The first choice in every chart.", "Fine readings for 24 hours only", ["fine", "entry"],
             option("one-day", "The last day", "Every reading.", "The only view that shows how long something took."),
             option("two-days", "Two days", "Half fine, half pressed.", "Dell's guide advises 24 or 48 hours for close work."),
             option("one-week", "A week or more", "Pressed entries.", "For the general view, and for finding the hour to ask about.")),
    category("figure", "Which figure to draw", "An entry has three.", "The mean alone hides short trouble", ["lowest", "highest", "mean"],
             option("draw-mean", "The mean", "Smooth and calm.", "Right for planning how much storage to buy."),
             option("draw-highest", "The highest", "Shows every bad moment.", "It makes each one look ten minutes long."),
             option("draw-both", "Both in one chart", "The gap between them is the message.", "A wide gap says that something short and sharp happened.")),
    category("object", "What to look at", "The same trap in space as in time.", "A mean over all drives hides the one that is stuck", ["fine"],
             option("whole-cluster", "The whole system", "One line.", "In the guide's example the average was low while one drive had 42.9 requests waiting."),
             option("per-node", "Machine by machine", "Shows an uneven load.", "The machines of a cluster are called nodes."),
             option("per-drive", "Drive by drive", "Finds the one bad drive.", "Hundreds of lines, so look at a short time.")),
    category("rescue", "Saving the fine readings", "Has to be done before a day has passed.", "By hand", ["saved"],
             option("save-on-call", "When somebody complains", "One export on the same day.", "Only works if people complain quickly."),
             option("save-nightly", "Every night, by a script", "Nothing is ever lost.", "Needs a place for it, and somebody who throws the old files away."),
             option("save-never", "Not at all", "Three figures have to do.", "Good enough if the question is only whether to buy more.")),
    category("shelf", "How long the history is", "It ends where the store ends.", "The oldest goes first", ["bin"],
             option("small-store", "A small store", "Months perhaps.", "Check how far back the oldest entry is, before you need it."),
             option("large-store", "A large store", "A longer look back.", "It keeps more entries, and each is as coarse as before.")),
]
