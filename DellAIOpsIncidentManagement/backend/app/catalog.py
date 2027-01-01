"""What there is to decide around an incident management service, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("sources", "Which tools report to it", "The service hears only what it is sent.", "Every source has its own names for the same thing", ["source-1", "source-2", "source-3"],
             option("all-tools", "All watching tools", "One list for everything.", "Agree on names first, or allow for different spellings in the rule."),
             option("one-tool", "One tool to begin with", "Quick to set up.", "Little to put together, and so little to gain.")),
    category("sameness", "What counts as the same message", "The first fold.", "A complete match, so it never joins two different things", ["gate-1", "messages", "alerts"],
             option("three-fields", "Source, class and check", "As delivered.", "The service name is added if the message carries one."),
             option("own-key", "Fields you choose", "For tools that put a time or a number into every message.", "A field that always changes makes every message look new.")),
    category("likeness", "How alike is alike", "The second fold, and the choice this twin is about.", "The rule can't see what is really wrong", ["rule", "rule-region", "rule-service", "gate-2"],
             option("strict", "Strict", "Everything has to match completely.", "Double tickets, and nothing hidden."),
             option("balanced", "Region nearly, service completely", "The makers' example, 75% and 100%.", "Check it against a night that you know."),
             option("loose", "Loose", "Few fields, or low percentages.", "The fewest tickets. Two troubles can share one.")),
    category("window", "How long alerts can join", "The time side of the rule.", "Up to 24 hours when it keeps being prolonged", ["rule-window"],
             option("default-window", "65 minutes", "As delivered.", "A trouble that comes back after two hours opens a new ticket."),
             option("short-window", "15 minutes", "For systems that fail and recover quickly.", "A trouble with a quiet spell in the middle gets two tickets.")),
    category("routing", "Who gets the ticket", "A ticket has to reach somebody.", "Closing it closes everything inside", ["ticket-1", "ticket-2", "ticket-3", "ticket-4", "on-duty"],
             option("by-service", "The team of the service", "The people who can mend it.", "A mixed ticket goes to the wrong team for half of its content."),
             option("one-desk", "One person for all", "Usual at night.", "That person has to read the alerts in a ticket before closing it.")),
    category("review", "How the rule is judged", "Somebody has to look at whether it is right.", "The number of tickets alone says nothing", ["troubles"],
             option("known-nights", "Against nights you know", "Compare tickets with what was really broken.", "An hour of work after each change, and the only way to see a hidden trouble."),
             option("ticket-count", "By the number of tickets", "Easy to put on a chart.", "Rewards the rule that hides the most.")),
]
