"""What has to be decided when the loop is set up, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("gate", "What people get to see", "The choice this twin is about.", "The guide gives no figure for the threshold; you find your own", ["sure", "unsure"],
             option("see-all", "Every picture, already marked", "How the ready-made loop seems to work.", "Safe. People check instead of marking, which is quicker, and they still see all 10,000."),
             option("see-unsure", "Only what is below a threshold", "A fifth of the work.", "Mistakes made with confidence reach nobody.")),
    category("lottery", "A check by lot", "The way to see behind the threshold.", "Has to be done every week, also when it finds nothing", ["lot", "store"],
             option("no-lot", "None", "Costs nothing.", "You learn about a new camera from a customer."),
             option("lot-small", "250 a week", "42 minutes in the example.", "Enough to notice a change. Too few to correct all the mistakes."),
             option("lot-large", "1,000 a week", "Nearly three hours in the example.", "For work where a wrong answer is dangerous.")),
    category("reviewers", "How people work", "Who decides at the table.", "Two opinions cost twice the hours", ["people"],
             option("one-look", "One person for each picture", "Quick.", "One person's habit becomes the program's habit."),
             option("second-look", "A second person checks", "The ready-made loop has a review step.", "Slower, and better lessons.")),
    category("promotion", "When a new version takes over", "Decided on the scales.", "The test pictures are old ones and don't know what has changed since", ["scales", "lesson"],
             option("only-if-better", "Only if it wins", "The way the guide builds it.", "Keep adding new pictures to the test, or it goes stale."),
             option("by-hand", "A person decides", "Good for the first months.", "Somebody has to be there.")),
    category("material", "What is being taught", "The engine takes more than pictures.", "Each kind needs people who know it", ["raw"],
             option("pictures-video", "Pictures and video", "Seconds for each.", "A new camera or a new lamp changes everything."),
             option("documents", "Documents", "Minutes for each.", "New forms turn up all the time.")),
    category("alternative", "Without the engine", "The loop can also be built by hand.", "Worth it only for a small or single job", ["engine"],
             option("with-engine", "Dell's engine", "Links the steps and remembers the versions.", "One more system to buy and run."),
             option("own-scripts", "Scripts of your own", "Enough for one program and one team.", "Nobody remembers later which version had learned what.")),
]
