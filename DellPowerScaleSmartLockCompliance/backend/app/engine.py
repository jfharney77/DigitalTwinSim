"""A cluster of 300 TB that has given up its master key, and those who would like it back.

The ledger splits the cluster into locked files, files that can be deleted and free
room. Nobody makes the locked part smaller before its time.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CLUSTER_TB, LOCK_YEARS, ORDINARY_TB, RECORDS_TB
from .leveling import L

ACT_PHASE = "keyless"
ACT_TITLE = "Throw the master key away, and see who misses it"
INTRO = L(
    novice="Nearly every computer has one account that may do everything. It is called root, and it is the master key. A lock on a file is worth little if somebody holds that key. This file store can throw its "
           "master key away on the first day, for good. Watch a thief fail because of it. Then watch the owner fail as well.",
    standard="In SmartLock's compliance mode a PowerScale cluster gives up its root account while it is being set up. Locked files can then be deleted by nobody before their time. There is no way back to an "
             "ordinary cluster.",
    expert="SmartLock compliance mode: root disabled at cluster creation, compadmin with a sudo list, one-way.")

TB_PER_SQUARE = 10


@dataclass(frozen=True)
class Cluster:
    strict: bool = True
    locked: int = 0
    ordinary: int = 0

    @property
    def free(self) -> int:
        return CLUSTER_TB - self.locked - self.ordinary


def root_works(c: Cluster) -> bool:
    return not c.strict


def ask_for_ordinary_mode(c: Cluster) -> Cluster:
    """Asking a strict cluster to become an ordinary one changes nothing."""
    return c


def steal_password(c: Cluster, expired: bool = False) -> Cluster:
    """What is left after someone with the administrator's password has deleted all they can.

    On an ordinary cluster that password is root's, and root can allow the early deletion of locked files."""
    return replace(c, ordinary=0, locked=0 if expired or root_works(c) else c.locked)


def book(c: Cluster):
    return ledger("The cluster's 300 TB", "TB", [("Locked", c.locked), ("Can be deleted", c.ordinary), ("Free", c.free)], "The whole cluster", "arithmetic")


EMPTY = Cluster()
FILLED = Cluster(locked=RECORDS_TB, ordinary=ORDINARY_TB)
ROBBED = steal_password(FILLED)
MOVED = replace(FILLED, ordinary=0)


def _step(label: str, when: str, prose: dict[str, str], c: Cluster, *, says: dict[str, tuple[str, str]], lines=(), lit=(), hold: int = 3) -> dict:
    """``says`` gives the reading and tone of the blocks that differ from their everyday state."""
    usual = {
        "tool": ("", "off"), "thief": ("not here", "off"), "owner": ("at work", "second"),
        "root": ("gone", "off"), "compadmin": ("a fixed list", "second"), "clock": ("can't be set", "on"),
        "archive": (f"{c.locked} TB, shut" if c.locked else "empty", "on" if c.locked else "off"),
        "ordinary": (f"{c.ordinary} TB" if c.ordinary else "empty", "second" if c.ordinary else "off"),
        "store": (f"{c.locked} TB locked" if c.locked else "all free", "on" if c.locked else "off"),
        "license": ("in place", "second"), "mode": ("strict", "on"), "backup": (f"{ORDINARY_TB} TB" if c.locked else "empty", "second" if c.locked else "off"),
        "second-cluster": ("not there", "off"),
    }
    usual.update(says)
    squares = [("on", c.locked // TB_PER_SQUARE), ("second", c.ordinary // TB_PER_SQUARE), ("off", c.free // TB_PER_SQUARE)]
    looks = [look(k, text, tone=tone, cells=squares if k == "store" else ()) for k, (text, tone) in usual.items() if text or tone != "off"]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["store", "mode", *says, *lit], looks=looks, lines=lines, hold=hold, book=book(c),
                readouts=[readout("who can delete a locked file", "nobody" if c.locked else "there is none yet"), readout("the administrator can delete", f"{c.ordinary} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One account that may do everything", dict(
            novice="This is a store for files that many people share. It is made of several computers that work as one, called a cluster. Like almost every computer it has an account called root. Whoever has it can "
                   "delete anything, set the clock, or take a lock apart.",
            standard="A PowerScale cluster stores files for a whole company. Its root account can do everything: delete any file, change the clock, remove a lock.",
            expert="OneFS with root enabled."),
             when="before the choice", lit=["root", "archive", "ordinary", "clock"],
             looks=[look("root", "opens all", tone="warn"), look("clock", "can be set", tone="warn")],
             lines=[line("root", "clock", tone="warn"), line("root", "archive", tone="warn")]),
        step(L, SETUP, "A question on the first day", dict(
            novice="Stockbrokers in America must keep some records so that nobody can remove them, not even they themselves. For them there is a strict mode. The cluster asks about it while it is being set up, before "
                   "the first file is on it. The answer holds for as long as the cluster lives.",
            standard="Some laws ask for storage from which not even its owner can remove a record. SmartLock's compliance mode is made for that. It is chosen during the first setup, with the license in "
                     "place, and it can't be changed back.",
            expert="SEC 17a-4(f). Compliance mode is set at initial configuration, license required, irreversible."),
             when="the first day, 9:00", lit=["license", "mode", "owner"], looks=[look("license", "in place", tone="second"), look("mode", "which one?"), look("owner", "decides", tone="second")],
             lines=[line("owner", "license", tone="second"), line("license", "mode", tone="second")]),
        _step("The strict mode is chosen", "the first day, 9:05", dict(
            novice="The owner says yes. At that moment root is switched off. Nobody can sign in with it again. In its place comes an account called compadmin, a small bunch of keys with a list. It opens the kitchen and "
                   "the cellar. The archive isn't on the list. And the archive gets a clock that nobody can set.",
            standard="Root is switched off for good. An account named compadmin takes its place, with a fixed list of things it may do. The lock gets a clock of its own, which neither of them can set.",
            expert="Root login disabled. compadmin via sudo. Compliance clock immutable."),
              EMPTY, says={"root": ("gone", "warn"), "compadmin": ("a fixed list", "second"), "clock": ("can't be set", "on")}, lines=[line("license", "mode", tone="second")]),
        _step("Records in, and locked for six years", "the first month", dict(
            novice="The files arrive. One square is ten terabytes. Yellow squares are records, locked for six years. Blue squares are ordinary files, which people change and delete every day. From now on nobody can delete "
                   "a yellow one before its time.",
            standard="120 TB of records are locked for six years, yellow. 60 TB of ordinary files, blue, can be changed and deleted as usual. 120 TB are free.",
            expert="120 TB committed for six years, 60 TB regular, 120 TB free."),
              FILLED, says={"archive": (f"{RECORDS_TB} TB, shut", "on"), "ordinary": (f"{ORDINARY_TB} TB", "second")}, lines=[line("clock", "archive"), line("ordinary", "backup", tone="second")]),
        _step("A thief has the administrator's password", "the second year", dict(
            novice="A thief has compadmin's password, the best one there is, and orders everything deleted. The blue squares vanish. The yellow ones stay, all twelve. The thief would need root, and there is no root "
                   "to steal. Setting the clock forward doesn't work either.",
            standard="A thief signs in as compadmin and deletes all that can be deleted: 60 TB of ordinary files. The 120 TB of records don't move. There is no root password to steal and no clock to turn.",
            expert="compadmin compromised: 60 TB of regular data lost, 120 TB of WORM intact."),
              ROBBED, says={"thief": ("signs in", "warn"), "compadmin": ("stolen", "warn"), "archive": (f"{RECORDS_TB} TB, shut", "on"), "ordinary": ("deleted", "warn")},
              lines=[line("thief", "compadmin", tone="warn", weight=0.6), line("compadmin", "ordinary", tone="warn", weight=0.6), line("compadmin", "archive", tone="warn", weight=0.6, moving=False)], hold=5),
        _step("A helpful tool is turned away", "the week after", dict(
            novice="The ordinary files come back from a copy kept elsewhere. To tidy up, the IT team wants to use a tool that only runs as root. It is refused. It would have been useful, and it means no harm. The cluster "
                   "can't tell. This is a nuisance that one can live with.",
            standard="The 60 TB are restored from the backup. A tool that needs root is supposed to clean up after the break-in, and it can't sign in. That costs an afternoon, and one can live with it.",
            expert="Regular data restored. Root-only tooling fails; use RBAC or the sudo list."),
              FILLED, says={"tool": ("refused", "warn"), "backup": ("brings back", "good"), "ordinary": (f"{ORDINARY_TB} TB", "second")},
              lines=[line("tool", "root", tone="warn", weight=0.6, moving=False), line("backup", "ordinary", tone="good", weight=0.6)]),
        _step("The owner wants the key back", "the third year", dict(
            novice="The company has given up the business that needed the strict mode. The owner asks to have it switched off. Taking the license away changes nothing. Root stays gone. Dell built it so on purpose. No thief is "
                   "in sight today, and the owner stands outside like one.",
            standard="The company no longer needs the strict mode and wants an ordinary cluster. Removing the license doesn't bring root back, and Dell states that the mode can't be changed. The rule that "
                     "stopped the thief now stops the owner.",
            expert="Compliance to enterprise: not supported. License removal doesn't restore root."),
              ask_for_ordinary_mode(FILLED), says={"owner": ("asks", "second"), "license": ("removed", "warn"), "mode": ("still strict", "warn"), "root": ("still gone", "warn")},
              lines=[line("owner", "license", tone="second"), line("license", "mode", tone="warn", weight=0.6, moving=False)], hold=4),
        _step("A second cluster, and the first one stays", "the fourth year", dict(
            novice="So the owner buys a second, ordinary cluster and moves the blue files there. The first one has to go on running with its yellow squares until the six years are over. Whoever takes the strict mode "
                   "because it sounds safer may end up paying for two.",
            standard="The way out is a second cluster. The 60 TB of ordinary files move there, and the first cluster keeps running for its 120 TB of records until they run out. Wiping the "
                     "whole cluster would be the other way, and it would destroy records that the law wants kept.",
            expert="Migrate 60 TB to an enterprise-mode cluster; keep the compliance cluster to end of retention."),
              MOVED, says={"second-cluster": (f"{ORDINARY_TB} TB moved in", "good"), "ordinary": ("moved", "off"), "license": ("removed", "off")}, lines=[line("store", "second-cluster", tone="good", weight=0.6)]),
    ])


def _answer(strict: bool, years: int, day: int):
    expired = day > years
    left = steal_password(replace(FILLED, strict=strict), expired)
    said_year = f"In year {day}"
    if expired:
        return book(left), f"{said_year} the thief deletes everything. The records were locked for {years} years, and that time is over.", "warn"
    if not strict:
        return book(left), f"{said_year} the thief has root, allows early deletion and removes the locked records too. All {RECORDS_TB + ORDINARY_TB} TB are gone.", "warn"
    return book(left), f"{said_year} the thief deletes {ORDINARY_TB} TB of ordinary files, and the {RECORDS_TB} TB of records stay.", "good"


WHAT_IF = what_if(
    "Let the thief in yourself",
    L(novice="Choose the mode, how long the records are locked and the year in which the thief comes with the administrator's password. The bars show what is left. Look for the two ways in which the records are lost.",
      standard="Choose the mode, the length of the lock and the year of the theft. In the ordinary mode the thief is taken to have root's password. The ledger shows the cluster afterward.",
      expert="Post-compromise state by mode, retention and time."),
    [("strict", "Mode", [("Strict (compliance)", True), ("Ordinary (enterprise)", False)], 0),
     ("years", "Records locked for", [(f"{n} years", n) for n in (3, LOCK_YEARS, 10)], 1),
     ("day", "The thief comes in", [(f"year {n}", n) for n in (2, 5, 8, 11)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Locked, and the strict mode",
    second="Can be changed or deleted, by its owner",
    good="The way out: a copy, or a second cluster",
    warn="The master key, a theft or a refusal",
    off="Free, or not there",
    ledger={"Locked": "on", "Can be deleted": "second", "Free": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
