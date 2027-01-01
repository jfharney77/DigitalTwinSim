"""What there is to decide around the suite, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("putting-back", "What happens to a difference", "The choice this twin is about.", "Putting back by itself needs Argo CD, with a switch turned on", ["put-back"],
             option("puts-back", "It is put back", "Ten thousand servers stay alike with no work.", "Undoes repairs too, unless they are in the plan."),
             option("reports", "It is only reported", "A person looks at each one.", "Nothing is undone, and nothing gets better by itself. This is how Argo CD starts out.")),
    category("rounds", "How often it looks", "The time a change by hand can last.", "The shorter, the sooner a repair is undone", ["compare"],
             option("all-the-time", "All the time", "A difference lasts moments.", "The night shift notices at once that its repair doesn't hold."),
             option("monthly", "At fixed times", "As in this story, once a month.", "A repair looks finished for a while and then vanishes.")),
    category("night-rule", "What the night shift may do", "Who is allowed to touch the plan.", "Not a setting of the product but a rule of the house", ["night-shift", "plan"],
             option("server-and-plan", "Change the plan as well", "The repair lasts.", "Needs a person at 3 in the morning who may change something for 10,000 servers."),
             option("server-then-note", "Change the server and leave a note", "Fast.", "The note has to reach the plan before the next round does.")),
    category("plan-store", "Where the plan is kept", "One place, with a history.", "Everybody has to use the same one", ["plan"],
             option("git", "In Git", "Every change has a name, a date and a reason.", "What Argo CD reads from. An old plan can be brought back."),
             option("portal", "In the suite's own pages", "Nothing more to learn.", "Whoever changes it should still say why.")),
    category("makers", "Whose servers", "What the plan is carried out on.", "Dell's brief speaks of plug-ins for servers of several makers", ["others", "odd", "night-server"],
             option("dell-only", "Dell only", "One kind of server, one kind of plan.", "The simplest plan to keep right."),
             option("mixed", "Several makers", "Networks grow that way.", "Settings have other names on each make. Check which models have a plug-in.")),
    category("size", "Size of the network", "Decides whether a program is worth it.", "The forerunner went up to 75,000 servers", ["others", "odd"],
             option("ten-thousand", "Ten thousand masts", "833 hours for one look by hand.", "Nothing but a program can do it."),
             option("thirty", "Thirty sites", "Two and a half hours by hand.", "A list on the wall and a careful person will do.")),
]
