"""One night of 720 minutes, and where a contract's four hours lie in it.

The ledger splits the night into finding out what is wrong, waiting for the repair and
having it done, and working again. The night never gets longer.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALL_MIN, EARLY_VAN_MIN, FIT_MIN, FOUR_HOURS_MIN, NIGHT_MIN, NOTICE_MIN, PART_LATE_MIN, SHORT_CALL_MIN, START_CLOCK
from .leveling import L

ACT_PHASE = "night"
ACT_TITLE = "Live through the same night five times"
INTRO = L(
    novice="A company pays Dell so that somebody comes when a server breaks. The contract says four hours. One night at ten a server stops, and the manager looks at the clock and thinks: two in the morning. This page is about the word after \"four hours\", and about which "
           "part of the night you can make shorter.",
    standard="ProSupport for Infrastructure can be bought with a four-hour response. The four hours begin when the fault has been found, and that is done by telephone. The time before that isn't promised by anyone, and it is the part a customer can shorten.",
    expert="4-hour onsite SLA counted from completed isolation, not from failure. Alerting and logs shorten the unpromised part; Rapid Dispatch overlaps it.")

CELL = 30  # minutes to one cell of the bars


def night(finding: int, travel: int = FOUR_HOURS_MIN, late: int = 0, fit: int = FIT_MIN) -> tuple[int, int, int]:
    """Minutes spent finding out, waiting and fitting, and working again."""
    finding = min(finding, NIGHT_MIN)
    waiting = min(travel + late + fit, NIGHT_MIN - finding)
    return finding, waiting, NIGHT_MIN - finding - waiting


def finding(notice: int, call: int, parallel: bool = False) -> int:
    """Minutes until the van is sent. Sent in parallel, it doesn't wait for the end of the call."""
    return notice + (min(call, EARLY_VAN_MIN) if parallel else call)


def clock(minutes: int) -> str:
    h, m = divmod((START_CLOCK + minutes) % 1440, 60)
    return f"{h:02d}:{m:02d}"


def book(found: int, waiting: int, working: int):
    return ledger("The 720 minutes from ten to ten", "minutes", [("Finding out", found), ("Waiting and fitting", waiting), ("Working again", working)], "The whole night", "arithmetic")


def _hours(minutes: int) -> str:
    h = f"{minutes / 60:g}"
    return f"{h} hour" if h == "1" else f"{h} hours"


def _step(label: str, when: str, prose: dict[str, str], *, notice: int, call: int, parallel: bool = False, next_day: bool = False, late: int = 0, hold: int = 3) -> dict:
    found = finding(notice, call, parallel)
    f, w, ok = night(found, NIGHT_MIN if next_day else FOUR_HOURS_MIN, late)
    itself = notice == 0
    arrives = found + FOUR_HOURS_MIN
    looks = [
        look("server", "dark at 22:00", tone="warn"),
        look("noticing", "not needed" if itself else _hours(notice), tone="off" if itself else "on"),
        look("gateway", "reported at 22:00" if itself else "switched off", tone="on" if itself else "off"),
        look("telephone", "still talking" if parallel else _hours(call), tone="on"),
        look("gate", "still shut" if parallel else clock(found), tone="off" if parallel else "on"),
        look("early-road", f"sent at {clock(found)}" if parallel else "not in this contract", tone="second" if parallel else "off"),
        look("van", "next day" if next_day else "4 hours", tone="warn" if next_day else "second"),
        look("limit", "near enough", tone="off" if next_day else "second"),
        look("part", f"{_hours(late)} late" if late else "next day" if next_day else "in time", tone="warn" if late or next_day else "second"),
        look("fitting", "after 10:00" if next_day else _hours(FIT_MIN), tone="warn" if next_day else "second"),
        look("night-strip", "still dark at 10:00" if ok == 0 else f"works again at {clock(f + w)}", tone="warn" if ok == 0 else "good", cells=[("on", f // CELL), ("second", w // CELL), ("good", ok // CELL)]),
        look("contract-strip", "a technician on the next business day" if next_day else f"from {clock(found)} to {clock(arrives)}", tone="second",
             cells=[("off", found // CELL), ("second", (NIGHT_MIN - found if next_day else FOUR_HOURS_MIN) // CELL)]),
        look("hope-strip", "from 22:00 to 02:00", tone="off", cells=[("second", FOUR_HOURS_MIN // CELL)]),
    ]
    lines = [line("server", "gateway"), line("gateway", "telephone")] if itself else [line("server", "noticing"), line("noticing", "telephone")]
    if parallel:
        lines += [line("telephone", "early-road", tone="second"), line("early-road", "van", tone="second")]
    else:
        lines += [line("telephone", "gate"), line("gate", "van", tone="second")]
    lines += [line("van", "fitting", tone="warn" if next_day else "second"), line("part", "fitting", tone="warn" if late or next_day else "second")]
    lit = ["server", "telephone", "van", "part", "fitting", "night-strip", "contract-strip", "hope-strip", *(["gateway"] if itself else ["noticing"]), *(["early-road"] if parallel else ["gate"])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(f, w, ok),
                readouts=[readout("van is sent", clock(found)), readout("works again", "after 10:00" if ok == 0 else clock(f + w)), readout("hours dark", "over 12" if ok == 0 else f"{(f + w) / 60:g}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Ten in the evening", dict(
            novice="At ten in the evening a server in a company's machine room stops. Nobody is in the building. The long bar below is the night, from ten to ten. Each piece of it is half an hour. We will colour it to see where the time goes.",
            standard="A server stops at 22:00. The bar below is the night until ten in the morning, half an hour to a cell, and the colours will show what each half hour was spent on.", expert="Failure at 22:00. Timeline 22:00 to 10:00, 30-minute bins."),
             when="22:00", lit=["server", "night-strip"], looks=[look("server", "dark at 22:00", tone="warn"), look("night-strip", "720 minutes")]),
        step(L, SETUP, "The contract says four hours", dict(
            novice="The company has a contract with Dell. It says that somebody comes within four hours, at any time of day or night. The manager counts from ten and expects a van at two in the morning, as the bottom bar shows.",
            standard="The company bought ProSupport with a four-hour response, day and night. The manager counts from ten o'clock and expects somebody at 02:00.", expert="ProSupport, 4-hour onsite, 24x7. The customer's reading: 02:00."),
             when="on paper", lit=["hope-strip", "van", "limit"], looks=[look("hope-strip", "from 22:00 to 02:00", tone="second", cells=[("second", FOUR_HOURS_MIN // CELL)]), look("van", "4 hours", tone="second"), look("limit", "under 160 km", tone="second")]),
        _step("Four hours that begin at half past one", "first night", dict(
            novice="Nobody notices for an hour. Then someone rings Dell, and the two of them look for the fault together: read the number on the machine, send a file, pull a cable, put it back. That takes two and a half hours. Only now is the fault found, and only now do the four hours begin. The van comes "
                   "at half past five, and the server works at half past six.",
            standard="An hour until somebody notices, and two and a half on the telephone. The contract counts its four hours from the moment the fault has been found, which is 01:30. The van comes at 05:30 and the server works again at 06:30, eight and a half hours after it stopped.",
            expert="60 min detection, 150 min isolation: the SLA clock starts at 01:30. Onsite 05:30, restored 06:30. 8.5 h on a 4 h contract."),
              notice=NOTICE_MIN, call=CALL_MIN, hold=5),
        _step("The server rings by itself", "second night", dict(
            novice="The same contract, on another night. This time a small helper program from Dell, called a gateway, is switched on. The server tells it at once that something is wrong, and the technical details are at Dell before anybody picks up a telephone. Now one hour of talking is enough. "
                   "The van is as slow as before, and yet the server works at four in the morning.",
            standard="The same contract with Dell's gateway switched on. The server opens its own case at 22:00 and its logs are there before the call, so in the example an hour of talking is enough. The four hours are as long as before and begin two and a half hours earlier.",
            expert="Automatic case via SCG, logs attached: isolation done at 23:00. Restored 04:00, 2.5 h saved on the same contract."),
              notice=0, call=SHORT_CALL_MIN, hold=4),
        _step("The van leaves during the call", "third night", dict(
            novice="The dearest contract does something else. When the failure is serious enough, Dell can send the van while the talking is still going on. The road goes round the gate in the middle. That gains another half hour here. It is Dell that decides whether a failure is serious enough.",
            standard="With ProSupport Plus Dell can send an engineer in parallel with the telephone call, for the most serious failures and when Dell thinks it necessary. In the example the van leaves at 22:30, and the server works at 03:30. Against the second night that is half an hour more.",
            expert="ProSupport Plus Rapid Dispatch, severity 1, at Dell's discretion: dispatch 22:30, restored 03:30."),
              notice=0, call=SHORT_CALL_MIN, parallel=True),
        _step("The cheaper contract", "fourth night", dict(
            novice="The same quick start as on the second night, with a cheaper contract that says next business day. The fault is found at eleven, and then the night is over for everybody but the server. At ten in the morning it is still dark. For a server that nobody misses until noon, that may be fine.",
            standard="As on the second night, but with next business day in the contract. The fault is known at 23:00 and nobody comes before morning. At ten the server is still dark. Here a dearer contract would really have bought something.", expert="Isolation at 23:00, NBD onsite: nothing restored by 10:00."),
              notice=0, call=SHORT_CALL_MIN, next_day=True),
        _step("The person is there and the part isn't", "fifth night", dict(
            novice="The second night once more. The technician is at the door at three, as promised. The part that is needed wasn't in the depot nearby, and it comes four hours later. The four hours in the contract are about a person at the door. Nobody promised that the server would be working.",
            standard="As on the second night, and the technician arrives in time at 03:00. The part comes from further away and is there at 07:00. The four hours are for a person, and only for parts that Dell counts as essential does a depot nearby keep stock. The contract even says \"typically\".",
            expert="Onsite 03:00, SLA met. Non-stocked part 07:00, restored 08:00. Response is not restoration."),
              notice=0, call=SHORT_CALL_MIN, late=PART_LATE_MIN, hold=4),
    ])


def _answer(notice: int, call: int, contract: str):
    parallel = contract == "plus"
    found = finding(notice, call, parallel)
    f, w, ok = night(found, NIGHT_MIN if contract == "nbd" else FOUR_HOURS_MIN)
    if ok == 0:
        said, tone = f"The van is ordered at {clock(found)}, and at ten in the morning the server is still dark.", "warn"
    else:
        saved = "" if parallel else f" The four hours began {_hours(found)} after it stopped."
        said, tone = f"The server works again at {clock(f + w)}, after {_hours(f + w)}.{saved}", "good" if f + w <= 360 else "on"
    return book(f, w, ok), said, tone


WHAT_IF = what_if(
    "Plan a night of your own",
    L(novice="Choose how long nobody notices, how long the call takes, and which contract you have. Try to beat the dearest contract by doing nothing but noticing sooner.",
      standard="Choose the time until somebody notices, the length of the call and the contract. An ordinary four-hour contract with a quick start beats the dearest one with a slow start.",
      expert="Detection, isolation, contract level. Early detection plus logs on 4-hour beats Rapid Dispatch with late detection."),
    [("notice", "Until somebody notices", [("at once, by itself", 0), ("30 minutes", 30), ("1 hour", 60), ("2 hours", 120), ("4 hours", 240)], 2),
     ("call", "On the telephone", [("30 minutes", 30), ("1 hour", 60), ("2.5 hours", 150), ("4 hours", 240)], 2),
     ("contract", "Contract", [("next business day", "nbd"), ("four hours", "four"), ("Plus, van sent early", "plus")], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Noticing the fault, and finding it",
    second="The promised hours, the van and the repair",
    good="The server works again",
    warn="Dark, too late or not coming",
    ledger={"Finding out": "on", "Waiting and fitting": "second", "Working again": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
