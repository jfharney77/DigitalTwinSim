"""What there is to choose around the retainer, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "How many hours", "Bought once for the year.", "Dell's page names no price", ["glass"],
             option("h60", "60 hours", "About a week and a half of one person's work.", "The smallest. It has no project manager."),
             option("h120", "120 hours", "The size in this twin.", "A project manager comes with it."),
             option("h240", "240 hours", "For many places or a large network.", "The most to lose in a quiet year.")),
    category("place", "Where the helpers work", "From afar or on the spot.", "On the spot costs extra and Dell has to agree", ["helper", "attack"],
             option("remote", "From afar", "Six hours after the first meeting, as a target.", "Counted in blocks of four hours."),
             option("onsite", "On the spot", "Twenty-four hours after the first meeting, as a target.", "Counted in blocks of forty, so one visit takes a third of 120 hours.")),
    category("rest", "What to do with hours that are left", "Has to be decided before the year ends.", "Left-over hours are not for a separate attack, unless Dell agrees", ["advice", "drain"],
             option("test-backups", "Test the backups", "Find out whether they can be read back.", "The most useful surprise is one that comes early."),
             option("close-gaps", "Close gaps from the report", "Work down the list from the first week.", "Needs time from the company's own people too."),
             option("keep-back", "Keep them for the last month", "Something may still happen.", "Whatever is left on the last day is gone.")),
    category("reminder", "Who watches the calendar", "A small thing that decides about the rest.", "Dell counts the hours. Nothing was read about a warning", ["calendar"],
             option("date-in-month-nine", "A date in month nine", "Time enough to plan forty hours of work.", "Costs a line in a diary."),
             option("nobody", "Nobody in particular", "Everyone thinks that someone else does it.", "In a quiet year this costs the whole amount.")),
    category("prepared", "What has to be ready", "The team can't start without it.", "The customer has to give access", ["plan"],
             option("contacts", "A list of people to call", "Kept up to date, and also on paper.", "The attack may have locked the file with the numbers."),
             option("access", "Ways into the network for the team", "Agreed in the first week.", "The six hours assume that someone opens the door.")),
    category("instead", "Doing without", "What the company next door does.", "No guarantee either way that attacks are prevented", ["other-company"],
             option("find-then", "Find a team when it happens", "Costs nothing until then.", "Hours to days before anybody starts, at whatever price is asked that day."),
             option("insurer", "Ask the insurer first", "Some policies name a team that must be used.", "Then a second contract may be of little use. Read the policy before buying.")),
]
