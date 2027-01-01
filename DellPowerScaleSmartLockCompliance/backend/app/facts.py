"""What the SmartLock compliance mode twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The cluster of the story, in TB, and how long its records are locked. Illustrative.
CLUSTER_TB = 300
RECORDS_TB = 120
ORDINARY_TB = 60
LOCK_YEARS = 6

_READ = "2026-12-30"
_ARTICLE = ("Dell support article 000016960, OneFS 7.0 and later: SmartLock compliance mode",
            "https://www.dell.com/support/kbdoc/en-us/000016960/emc14003804-new-feature-in-7-0-smartlock-compliance-mode")
_PAPER = ("Dell Info Hub, PowerScale: SmartLock Best Practices", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-smartlock-best-practices")
_FORUM = ("Dell Community, Isilon question regarding compliance mode", "https://www.dell.com/community/Isilon/Isilon-question-regarding-compliance-mode/td-p/7152679")

FACTS = [
    from_dell("The mode \"must be set during the initial cluster configuration process\", and a SmartLock license has to be there at that moment. The article is for OneFS 7.0 and later and was last "
              "changed in January 2026.", *_ARTICLE, _READ),
    from_dell("\"Once a cluster is set to SmartLock compliance mode, the root user account cannot be used to log in to the cluster.\" If the license is removed later, \"root access to the cluster is not restored\".",
              *_ARTICLE, _READ),
    from_dell("\"Once a cluster is set to compliance mode, it cannot be changed to enterprise mode.\" Enterprise is Dell's name for the ordinary mode.", *_ARTICLE, _READ),
    from_dell("\"Committed files cannot be deleted, even by the compliance administrator account.\" That account is called compadmin. Committed means locked.", *_ARTICLE, _READ),
    from_dell("The lock has a clock of its own, which \"cannot be manually modified by the root or compadmin user\". compadmin may run some commands with root's rights, from a fixed list.", *_PAPER, _READ),
    from_dell("In the ordinary mode the cluster keeps \"superuser root access and full administrative control\". It has a way to delete locked files early, which is off at first.", *_PAPER, _READ),
    from_dell("Dell's advice: \"Implement Compliance mode only if your organization is legally obligated to do so under SEC rule 17a-4(f).\" And try everything on a test cluster first.", *_PAPER, _READ),
    from_dell("The same paper, of November 2026, also speaks of a \"Compliance mode installation or upgrade\", to be done with Dell's support. It gives no steps for turning an ordinary cluster into a strict one.",
              *_PAPER, _READ),
    from_other("A forum member's answer on Dell's site: whoever wants the other mode must \"reformat the cluster (erasing all data)\" or buy a new one. It is old, and it is about going from ordinary to strict.",
               *_FORUM, _READ),
    worked_out("120 TB of locked records, 60 TB of ordinary files and 120 TB free are 300. A thief with the administrator's password can delete the 60 and not the 120."),
    illustrative("The cluster of 300 TB and all that lies in it, the six years, the thief, and the two buyers."),
]

#: What was built differently from product_specs/DellPowerScaleSmartLockCompliance.md, and why.
CHANGES = [
    "A sixth step was added: the ordinary files move to a second cluster and the strict one stays until the records run out. It shows what the owner's change of mind costs.",
    "The question of the tour is about the thief, so that the next beat answers it. The spec's question, how to get rid of the mode, is answered in the last two beats.",
    "The spec asked whether an ordinary cluster can be made strict later. Dell's article says only at the first setup, and Dell's paper mentions an upgrade with the help of its support. The twin tells the "
    "first and lists the second among its facts.",
    "The spec asked whether the whole cluster can be wiped. A forum answer on Dell's site says that reformatting is possible and erases everything. Who may do it on a strict cluster, and with which account, "
    "was not found, so the twin doesn't claim that nobody can destroy the records with the machine.",
    "What Dell's support can still do on such a cluster was not found.",
]
