"""100 TB of films: whole on the cluster, reachable in the cloud, or out of reach.

The ledger follows the content. The number of names in the folder is kept beside
it, and it is the same on every step, which is the comfort and the danger.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FETCHED_HOME, FILM_GB, FILMS, IDLE_DAYS, OLD_FILMS, SMALLEST_KB, TOTAL_TB
from .leveling import L

ACT_PHASE = "archive"
ACT_TITLE = "Send the old films away, and watch the folder"
INTRO = L(
    novice="A company keeps 10,000 films on its own storage, and most of them have not been watched for a year. CloudPools moves those to rented storage far away and "
           "leaves a small slip of paper, so to speak, under each name. Watch two things: where the films are, and what the folder shows.",
    standard="CloudPools is a function of Dell's PowerScale storage clusters. It sends files that nobody opens to cheaper storage in the cloud and leaves an 8 KB slip under "
             "the same name. The folder looks the same afterwards, and it also looks the same when the cloud account is gone.",
    expert="CloudPools archive: SmartLink stubs keep the namespace intact, including after the cloud account is deleted.")


def may_archive(size_kb: float, idle_days: int) -> bool:
    """The rule of this twin: old enough, and not smaller than Dell advises."""
    return size_kb >= SMALLEST_KB and idle_days >= IDLE_DAYS


def tb(films: int) -> float:
    return films * FILM_GB / 1000


def where(sent: int, fetched: int, account_open: bool) -> tuple[float, float, float]:
    """Terabytes whole on the cluster, reachable in the cloud and out of reach."""
    assert sent == 0 or may_archive(FILM_GB * 1_000_000, IDLE_DAYS)
    away = max(0, sent - fetched)
    return tb(FILMS - away), tb(away) if account_open else 0.0, 0.0 if account_open else tb(away)


def names(sent: int, fetched: int) -> int:
    """What the folder lists: whole films and slips alike."""
    away = max(0, sent - fetched)
    return (FILMS - away) + away


def book(home: float, cloud: float, lost: float):
    return ledger("Where the content of the films is", "TB",
                  [("Whole on the cluster", home), ("In the cloud, can be fetched", cloud), ("Out of reach", lost)],
                  "All films in the archive", "arithmetic")


def _step(label: str, when: str, sent: int, fetched: int, prose: dict[str, str], *, account_open: bool = True, opened: str = "", moving: str = "",
          extra: tuple = (), extra_lines: tuple = (), hold: int = 3) -> dict:
    home, cloud, lost = where(sent, fetched, account_open)
    h, away = int(home), int(cloud + lost)
    n = names(sent, fetched)
    failed = opened == "fails"
    lit = ["folder", "cluster", *(["cloud"] if away else []), *(["account"] if away else []), *(k.region_id for k in extra)]
    looks = [
        look("folder", "won't open" if failed else f"{n:,} names", tone="warn" if failed else "good"),
        look("cluster", f"{h} TB of films, {away * 1000 // FILM_GB:,} slips" if away else f"{h} TB of films", tone="on", cells=[("on", h), ("second", away)]),
        look("cloud", (f"{away} TB out of reach" if lost else f"{away} TB in pieces") if away else "empty", tone="warn" if lost else "second" if away else "off",
             cells=[("warn" if lost else "second", away)]),
        look("account", ("open" if account_open else "ended") if away else "no films yet", tone="off" if not away else "second" if account_open else "warn"),
        *extra,
    ]
    lines = [line("cluster", "folder", "names", tone="good", weight=0.4)] if not failed else []
    if moving == "up":
        lines.append(line("cluster", "cloud", f"{away} TB go up", tone="second", weight=away / TOTAL_TB))
    lines += extra_lines
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(home, cloud, lost),
                readouts=[readout("names in the folder", f"{n:,}"), readout("terabytes that can be reached", f"{home + cloud:.0f} of {TOTAL_TB}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A shelf with 100 places", dict(
            novice="The big grid below is a shelf. It stands for a cluster, which is a group of storage machines that work as one. Each square is a terabyte and holds a hundred "
                   "films. All 100 squares are full, and buying more shelf is expensive.",
            standard="The grid is a PowerScale cluster holding 100 TB, one terabyte to a square and 100 films in each. It is full of films, and four fifths of them have not been "
                     "opened for a year.",
            expert="PowerScale cluster, 100 TB: 10,000 × 10 GB, 80% cold for a year."),
             when="January", lit=["cluster", "folder"],
             looks=[look("cluster", "100 TB of films", cells=[("on", TOTAL_TB)]), look("folder", "10,000 names", tone="good")],
             lines=[line("cluster", "folder", "names", tone="good")]),
        step(L, SETUP, "A rule and a rented place", dict(
            novice="Two things are prepared. A rule says which films may leave: those that nobody has opened for a year. And space is rented from a cloud provider, which is a "
                   "company that keeps other people's files in its own buildings. The account there has a contract, and somebody pays for it each month.",
            standard="A rule picks files that have not been opened for a year. Files under 32 KB should stay, since the slip alone takes 8 KB. An account with a cloud provider is "
                     "entered on the cluster.",
            expert="File pool policy: atime over 365 d, at least 32 KB. Cloud storage account configured."),
             when="February", lit=["rule", "account"], looks=[look("rule", "after 1 year"), look("account", "open", tone="second")]),
        _step("Every film is at home", "1 March", 0, 0, dict(
            novice="Nothing has moved yet. The person on the left opens the folder and sees 10,000 names. Behind each name is a whole film, drawn yellow.",
            standard="All 100 TB are on the cluster, in yellow. The folder shows 10,000 names.",
            expert="Baseline: 100 TB local, 10,000 dirents.")),
        _step("Four fifths leave, and the folder stays the same", "2 March", OLD_FILMS, 0, dict(
            novice="In the night, 8,000 old films are cut into small pieces and sent to the cloud. On the shelf a tiny slip is left for each one, drawn blue, that says where its "
                   "pieces are. All the slips together take less room than one minute of film. In the morning the folder shows 10,000 names, the same as yesterday.",
            standard="The nightly job sends 8,000 films, 80 TB, to the cloud. Each leaves an 8 KB slip, drawn blue, and all the slips together take 64 MB. The folder still shows "
                     "10,000 names in the same places.",
            expert="80 TB archived as 2 MB objects; 8,000 stubs, 64 MB. Namespace unchanged."),
              moving="up", extra=(look("slip", "8 KB", tone="second"), look("pieces", "5,000 pieces", tone="second"), look("rule", "8,000 films")), hold=5),
        _step("Somebody watches an old film", "20 May", OLD_FILMS, 0, dict(
            novice="Someone opens a film that left in March. They wait a little longer than usual while its 5,000 pieces come down, and then it plays. The pieces are kept at "
                   "home for a day in case somebody else wants them. The film itself still lives in the cloud.",
            standard="One old film is opened. Its 5,000 pieces of 2 MB come down and stay in a cache for a day by default. The film still belongs to the cloud, so the ledger "
                     "doesn't move.",
            expert="Read-through: 5,000 × 2 MB into cache, 1 d expiry. Placement unchanged."),
              extra=(look("pieces", "5,000 pieces", tone="second"), look("cache", "for 1 day", tone="second")), extra_lines=(line("cloud", "cache", tone="second", weight=0.15),)),
        _step("A thousand films come home for good", "9 September", OLD_FILMS, FETCHED_HOME, dict(
            novice="A project starts again and needs 1,000 of the old films every day. An administrator types a command, and they come back whole. Ten squares on the shelf turn "
                   "yellow. The shelf must have room for them, and the cloud provider may charge for what comes down.",
            standard="An administrator recalls 1,000 films from the command line. 10 TB come home and need room on the cluster. Their copies in the cloud are kept one more week "
                     "by default.",
            expert="CLI recall, 10 TB rehydrated. Cloud objects expire after 1 week."),
              extra=(look("recall", "1,000 films"),), extra_lines=(line("cloud", "cluster", "10 TB come home", tone="on", weight=0.25),)),
        _step("A contract is ended that nobody claimed", "4 November", OLD_FILMS, FETCHED_HOME, dict(
            novice="In another department someone tidies up old contracts. One account seems to belong to nobody, and they end it. The 7,000 films in the cloud can no longer be "
                   "reached. Now look at the folder on the left. It still shows 10,000 names. The slips are all there, and nothing looks wrong.",
            standard="The account is deleted from the provider's side. 70 TB are out of reach, and Dell's paper says that every attempt to open such a file fails. The folder shows "
                     "10,000 names, exactly as before.",
            expert="Account deleted: 70 TB orphaned. Stubs intact, listing unchanged."), account_open=False, hold=4),
        _step("The first person to open one finds out", "17 January", OLD_FILMS, FETCHED_HOME, dict(
            novice="Weeks later someone opens one of those films, and it does not open. That is the first sign anybody has seen. The slip was never a copy. It only said where the "
                   "film was. Whether the films can be saved now depends on the provider, or on a real backup made earlier.",
            standard="A read fails ten weeks later. The cluster has been able to write errors into its log since November, but Dell's page on those messages names no alarm. Without "
                     "a backup that holds the content, the slips lead nowhere.",
            expert="First failed read surfaces it. Errors land in isi_cpool logs. Only a deep or combo NDMP copy helps."), account_open=False, opened="fails", hold=4),
    ])


def _answer(sent: int, fetched: int, account_open: bool):
    home, cloud, lost = where(sent, fetched, account_open)
    n = f"{names(sent, fetched):,}"
    if lost:
        said, tone = f"{lost:.0f} TB of films can't be opened any more, and the folder still shows {n} names.", "warn"
    elif cloud:
        said, tone = f"{cloud:.0f} TB of room are free on the cluster, every film can still be opened, and the folder shows {n} names.", "good"
    else:
        said, tone = f"Every film is on the cluster, so nothing depends on the account and no room is saved. The folder shows {n} names.", "second"
    return book(home, cloud, lost), said, tone


WHAT_IF = what_if(
    "Send your own share away",
    L(novice="Choose how many films leave, how many come home again, and whether the account with the cloud provider is still open. Try to find a choice that changes the number of "
             "names in the folder.",
      standard="Choose how much leaves, how much is recalled and whether the account still exists. No choice changes the number of names in the folder, so that number can't warn "
               "anybody.",
      expert="Archive share, recall and account state. The listing is invariant."),
    [("sent", "Films sent to the cloud", [(f"{n:,}", n) for n in (0, 2000, 4000, 6000, 8000, 10000)], 4),
     ("fetched", "Of those, fetched home again", [(f"{n:,}", n) for n in (0, 1000, 4000, 8000)], 0),
     ("account", "The cloud account", [("still open", True), ("ended", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Whole films at home, and the rules for them",
    second="In the cloud, with only a slip at home",
    good="What a person sees in the folder",
    warn="Out of reach",
    ledger={"Whole on the cluster": "on", "In the cloud, can be fetched": "second", "Out of reach": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
