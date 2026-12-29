"""What there is to choose around a DD9410 pair, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("controllers", "One controller or two", "The choice this twin is about.", "The second one does no work and makes no backup faster", ["first", "second"],
             option("single", "One", "Cheaper, and every good night is the same.", "A dead controller costs the rest of the night and the time until a new one is in."),
             option("pair", "One working, one waiting", "About ten minutes when the first one dies.", "A second server and an outside shelf for the cache drives.")),
    category("sending", "How the servers send", "What happens to a running job when the store goes silent.", "Dell lists CIFS, virtual tape and NDMP as jobs to restart by hand",
             ["waits", "stops"],
             option("boost", "DD Boost", "Can wait and go on.", "Only if the program waits longer than the takeover."),
             option("ndmp", "NDMP, from a file server", "Has to be started again.", "At night that means in the morning."),
             option("tape", "Virtual tape", "Has to be started again.", "For programs that only know tapes.")),
    category("patience", "How long the program waits", "A setting in the backup program, free of charge.", "It must be longer than the takeover, about ten minutes or somewhat more",
             ["waits"],
             option("wait-default", "Leave it as it is", "Whatever the program came with.", "If that is five minutes, the pair does not save the job."),
             option("wait-30", "Half an hour", "Longer than a takeover.", "A real failure is noticed half an hour later.")),
    category("upgrade", "New software on the store", "Both controllers need it.", "Each change of controller is about ten minutes of silence", ["first", "second"],
             option("one-at-a-time", "One controller after the other", "The store stays up, apart from the change.", "About ten minutes, and ten more to change back."),
             option("both-down", "Everything off", "Simple.", "The store is away for as long as it takes.")),
    category("watch", "Who is there at night", "The person who can start a job again.", "Costs more than a controller if it is only for this", ["person"],
             option("nobody", "Nobody", "The usual case.", "Jobs that can't wait stand still until morning."),
             option("on-call", "Somebody on call", "Restarts what stopped.", "An alert has to reach them, and they have to know which jobs.")),
    category("beyond", "What a pair does not cover", "Both controllers share one room and one set of shelves.", "The second controller sees the same disks", ["shelves", "disks"],
             option("second-store", "A second store elsewhere", "For fire, flood and power cuts.", "Copies are sent to it after each night."),
             option("locked-copies", "Copies nobody can delete", "For mistakes and for attackers.", "They take up room until their time is over.")),
]
