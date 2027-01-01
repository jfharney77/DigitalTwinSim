"""What there is to choose before a line is typed."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("setting", "The setting", "The choice this twin is about.", "One at a time on a server, and the texts decide", ["set-balanced", "set-many", "set-long"],
             option("balanced", "Balanced", "Middling texts, 256 people on H100.", "The one to start with if you don't know what people will ask."),
             option("many-people", "High concurrency", "Short questions, 1,024 people on H100.", "Question and answer together have to fit into 2,048 tokens."),
             option("long-texts", "Long context", "Contracts and folders, 128 people on H100.", "The number is the smallest because each text fills a lot of memory.")),
    category("machine", "The machine", "The number belongs to the pair and not to the model.", "Five accelerators have a published table", ["server"],
             option("l40s", "Servers with NVIDIA L40s", "128, 1,024 or 64 people.", "The smaller of the server cards in the table, by the number of people."),
             option("h100", "Servers with NVIDIA H100", "256, 1,024 or 128 people.", "The machine of this story."),
             option("h200", "Servers with NVIDIA H200 or B300", "512, 2,048 or 128 people.", "The number for long texts is no larger than on H100, but the texts may be up to 32,000 tokens long."),
             option("gb10", "Dell Pro Max with GB10", "4 people.", "A small box for a desk, with a single setting.")),
    category("model", "The model", "What writes the answers.", "Look at the tag before you fall in love with one", ["models"],
             option("tuned-model", "A model with a star for your machine", "Its settings were tuned for the pair.", "This is where the numbers are worth something."),
             option("listed-model", "A model that was tested without a star", "It runs.", "How many people it is good for has to be measured."),
             option("own-model", "Your own model", "Nobody has tried it.", "No number at all. The twin shows none for such a pair.")),
    category("limit", "The limit", "What counts as in time.", "Decide it before you count", ["in-time", "glass"],
             option("reading-pace", "Fast enough to read along", "50 ms a word in Dell's example.", "For people who sit in front of the screen."),
             option("by-morning", "Finished by tomorrow", "Any speed will do.", "For work at night. Then the usual count is the right one.")),
    category("queue", "The gate", "How many are let in.", "The number of the setting, and not more", ["gate"],
             option("gate-rated", "As many as the setting was tried with", "Everybody inside is served in time.", "The others wait their turn."),
             option("gate-open", "No gate", "Everybody gets in.", "And everybody may be late.")),
    category("count", "How many servers", "The last thing to choose.", "People divided by the number of the setting", ["command", "server"],
             option("one-server", "One", "Enough for the crowd here with short questions.", "Nothing is left if it fails."),
             option("four-servers", "Four", "For the same crowd with contracts.", "They needn't all run the same setting. One could take the short questions.")),
]
