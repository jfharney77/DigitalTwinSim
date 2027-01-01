"""The configuration profile's tour: up to the morning on which the good file does harm."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-file-does-not-ask"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about a file that saves nineteen hours of work, and about the morning on which somebody uses it a second time.",
            standard="Seven stops with a Server Configuration Profile, up to its second use.", expert="SCP clone: bare metal against in service."),
    beats=[
        beat("many-switches", "Four groups of settings", "Hundreds of small switches", ["model", "model-bios", "model-network", "model-idrac", "model-disks"], dict(
            novice="This is one server and its settings, in four groups: how it starts, its network, how it is managed from afar, and how its disks are joined. There are hundreds of them.",
            standard="One server and its four groups of settings: BIOS, network cards, iDRAC and the RAID, which joins the disks.",
            expert="BIOS, NIC, iDRAC, RAID attributes."), ms=20_000),
        beat("twenty-twice", "Twenty servers, drawn twice", "A file, and two rows of squares", ["file", "settings", "data"], dict(
            novice="In the middle is the file that will carry the settings. On the right are twenty servers, drawn twice: above their settings, below what is on their disks. They are new, so there is nothing below yet.",
            standard="The file has the same four parts. The twenty servers on the right appear twice, with their settings above and their data below.",
            expert="SCP in the middle; fleet config and fleet data at the right."), whole=True, ms=20_000),
        beat("one-writes", "One server writes it all down", "One is set by hand and writes the file", ["model", "file", "settings"], dict(
            novice="Somebody sets one server with care, and it writes everything into the file by itself. One square turns green.",
            standard="One server is set by hand and exports its settings as a clone.",
            expert="Clone export from the golden server."), whole=True, ms=18_000),
        beat("nineteen-follow", "Nineteen follow in an afternoon", "The file goes to the nineteen", ["file", "settings", "restart"], dict(
            novice="The file goes to the other nineteen. They restart and are just like the first, down to the way their disks are joined. One hour of work has set up twenty servers.",
            standard="The whole file is applied to the other nineteen. After a restart all twenty are alike, disks included, for one hour of work.",
            expert="19 imports, 20 of 20 compliant, RAID built."), whole=True, ms=24_000),
        beat("four-drift", "Half a year later", "Half a year later, four are different", ["settings", "data"], dict(
            novice="The servers have been working for half a year, and their disks are full. Four have been changed in a hurry one night. Somebody takes out the file that worked so well.",
            standard="Six months on, all twenty are full of data. Four have been changed by hand and differ from the model. The same file is about to be sent to them.",
            expert="20 in service, 4 drifted, same clone template queued."), whole=True, ms=26_000,
             question=question(L, dict(novice="The same file is sent to the four servers. What happens to the data on them?",
                                       standard="The file that set up the new servers is applied to four at work. What happens to their data?", expert="Full clone import on four in-service hosts: what about the data?"),
                               [(dict(novice="Nothing, because the file only holds settings", standard="Nothing; the file holds only settings", expert="Nothing; config only"), False),
                                (dict(novice="They are gone, because the disks are put together anew", standard="They are gone, since the disks are joined anew", expert="Gone; the RAID is reset"), True),
                                (dict(novice="They are copied to a safe place first and then put back", standard="They are copied first and put back afterwards", expert="Preserved by a copy first"), False)],
                               dict(novice="How the disks are joined is a setting too, and joining them anew begins with wiping them.",
                                    standard="The layout of the disks is one of the settings. In a clone file that part begins with a reset, and a reset erases.", expert="RAIDresetConfig=True deletes all virtual disks."))),
        beat(SIGNATURE_STEP_ID, "The file does not ask", "The same file, on the four", ["part-disks", "settings", "data"], dict(
            novice="Above, all twenty squares are green. By the file's own measure, everything has worked. Below, four squares are orange. Those four servers are empty. On the first day the same line in the same file did good work, because there was nothing to "
                   "wipe. The file says how a server should be. It doesn't ask what is on it.",
            standard="The settings are right on all twenty, and by the file's own measure everything has worked. On four of them the disks have been wiped and joined anew. On the first day the same line of the same file was harmless, because the disks were empty. The file says what a "
                     "server should be and doesn't look at what is on it.",
            expert="Config 20 of 20, data 16 of 20. Same RAID section, different target state. The import has no notion of data."), whole=True, ms=36_000),
        beat("two-files", "Two files from now on", "Back from the backup, and a second file", ["part-disks", "backup", "data"], dict(
            novice="The data come back from the backup, because there was one. From now on there are two files. The full one is for new servers, and one without the disks is for those at work. That is a little more to look after, and it is the only way to keep the "
                   "two apart.",
            standard="The backup brings the data back. From now on there are two files: the full one for new servers, and one without the RAID part for those at work. Both have to be kept up to date.",
            expert="Restore. Then two templates: full clone for bare metal, RAID-free for in-service drift."), whole=True, ms=28_000),
    ],
)
