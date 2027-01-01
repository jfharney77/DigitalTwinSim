"""1,000 certificates with an end date, and an office that issues new ones while it is open.

Everything follows from one rule: a server asks when a set number of days is left.
Close the office, and for that many days nothing seems to happen.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ASK_LEFT_DAYS, BY_HAND_SECONDS, CLOSED_DAYS, LIFE_DAYS, NOTICED_DAYS, OLD_LIFE_DAYS, PER_CELL, SERVERS
from .leveling import L

ACT_PHASE = "papers"
ACT_TITLE = "A thousand certificates, and who renews them"

INTRO = L(
    novice="Each server has a small computer inside through which it is managed, and that one carries a certificate, a kind of passport with an end date. Renewing one takes two minutes. For a thousand servers that is a week of dull "
           "work, and passports are being made for ever shorter times. So the servers do it themselves. Watch what happens then, and what happens when the passport office closes and nobody looks.",
    standard="iDRAC Automatic Certificate Enrollment lets a Dell server renew its own certificate at an issuing office. That takes eight rounds of work a year off somebody's desk. It also takes away the person who would have noticed "
             "that the office has stopped answering.",
    expert="iDRAC certificate auto-enrollment over SCEP: labor by certificate life, and the failure mode of an unreachable CA.")


def standing(closed: int, life: int = LIFE_DAYS, left: int = ASK_LEFT_DAYS) -> tuple[int, int, int]:
    """Certificates that are good, overdue but valid, and run out, after the office has been closed for so many days.

    Each server asks when ``left`` days remain, and the servers' dates are spread evenly
    over the days between two requests."""
    cycle = life - left
    should = round(SERVERS * min(1, closed / cycle))
    out = round(SERVERS * min(1, max(0, closed - left) / cycle))
    return SERVERS - should, should - out, out


def hours_by_hand(life: int) -> float:
    """Hours of work a year if somebody renews every certificate before its end."""
    return ceil(365 / life) * SERVERS * BY_HAND_SECONDS / 3600


def book(parts: tuple[int, int, int]):
    return ledger("The 1,000 certificates", "servers", list(zip(("Good", "Overdue, still valid", "Run out"), parts)), "All servers", "arithmetic")


def _cells(parts: tuple[int, int, int]) -> list[tuple[str, int]]:
    good, late, out = parts
    total = SERVERS // PER_CELL
    gone = round(out / PER_CELL)
    late_cells = round(late / PER_CELL)
    return [("good", total - late_cells - gone), ("on", late_cells), ("warn", gone)]


def _step(label: str, when: str, parts: tuple[int, int, int], prose: dict[str, str], *, office: tuple[str, str], status: tuple[str, str], alarm: tuple[str, str], person: tuple[str, str], lasts: str, closed: int = 0, work: float = 0,
          asks: str = "", hold: int = 3) -> dict:
    """``asks`` is how the servers stand to the office: "served", "refused" or nothing at all."""
    good, late, out = parts
    lines = []
    if asks == "served":
        lines.append(line("servers", "office", tone="good", weight=0.4))
    elif asks == "refused":
        lines.append(line("servers", "office", tone="warn", weight=0.5, moving=False))
    if work:
        lines.append(line("person", "servers", tone="second", weight=0.5))
    if alarm[1] == "second":
        lines += [line("status", "alarm", tone="second", weight=0.3), line("alarm", "person", tone="second", weight=0.3)]
    says = f"{out:,} run out" if out else f"all {SERVERS:,} good" if not late else f"{late} overdue, none run out"
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(parts), lines=lines, lit=["servers", "office", "person", "status", "alarm", "closed", "life"],
                looks=[look("servers", says, tone="warn" if out else "on" if late else "good", cells=_cells(parts)), look("office", office[0], tone=office[1]), look("status", status[0], tone=status[1]),
                       look("alarm", alarm[0], tone=alarm[1]), look("person", person[0], tone=person[1]), look("life", lasts, tone="good"),
                       look("closed", f"{closed} days", tone="warn" if closed else "off", fill=closed / LIFE_DAYS)],
                readouts=[readout("work a year", f"{work:g} hours"), readout("run out", str(out))])


def simulate() -> list[IdeaState]:
    everything = (SERVERS, 0, 0)
    asked = SERVERS - standing(CLOSED_DAYS)[0]
    not_set, nobody = ("not set up", "off"), ("nobody looks", "off")
    return number([
        step(L, SETUP, "A passport for every server", dict(
            novice="In each Dell server sits a second, small computer called the iDRAC. Through it one can look after the server from far away, even when the server itself is off. So that one can be sure to talk to the right one, it shows a "
                   "certificate. That is like a passport, issued by an office that everybody in the company trusts.",
            standard="Each server has an iDRAC, a small computer through which it is managed from afar. It shows a certificate, so that one knows whom one is talking to. The certificate comes from an issuing office that the company trusts.",
            expert="iDRAC web server certificates from an internal CA, 1,000 nodes."),
             when="in the server room", lit=["servers", "office"], looks=[look("servers", "a certificate in each", tone="good", cells=[("good", SERVERS // PER_CELL)]), look("office", "open", tone="good")]),
        step(L, SETUP, "And every passport has an end date", dict(
            novice="A passport runs out one day, and then the browser shows a warning to everybody who opens the page. The server itself goes on working. On the public web these passports used to last for more than a year. By 2029 it will be 47 "
                   "days at most, and a company may copy that rule inside the house.",
            standard="When a certificate has run out, browsers warn, though the server works as before. On the public web the longest life goes down from 398 days to 47 by March 2029. Inside a company the rule doesn't apply, but some copy it.",
            expert="Public TLS maximum: 398 down to 47 days by March 2029. Internal CAs are free, and often follow."),
             when="in the calendar", lit=["life", "servers"], looks=[look("life", "398 days, later 47", tone="good")]),
        _step("Once a year, by hand", "the old way", everything, dict(
            novice="Once a year somebody goes from server to server and puts in a new certificate. It takes one minute and 48 seconds each. That makes 30 hours, a long and dull week in spring. But whoever does it knows every one of them.",
            standard="Somebody renews all certificates once a year. At 1 minute and 48 seconds each that is 30 hours. It is dull, and that person sees every server once.",
            expert="Annual manual renewal: 1,000 × 1:48 = 30 h."),
              office=("open", "good"), status=not_set, alarm=nobody, person=("30 hours a year", "second"), lasts=f"{OLD_LIFE_DAYS} days", work=hours_by_hand(OLD_LIFE_DAYS)),
        _step("Every 47 days, and one round is forgotten", "with short certificates", (0, 0, SERVERS), dict(
            novice="Now the certificates last 47 days. The same round has to be made eight times a year, 240 hours of it. In one summer that person is ill, and the round is left out. All the certificates were made in the same week, so all of "
                   "them run out in the same week. Every page shows a warning.",
            standard="With 47 days there are eight rounds a year, 240 hours of work. One is forgotten. Since all were renewed in the same week, all 1,000 run out together.",
            expert="8 rounds, 240 h a year. Miss one, and the whole batch expires."),
              office=("open", "good"), status=not_set, alarm=nobody, person=("240 hours a year", "second"), lasts=f"{LIFE_DAYS} days", work=hours_by_hand(LIFE_DAYS)),
        _step("The servers do it themselves", "two years long", everything, dict(
            novice="Now the function is switched on. That took about 21 hours, once. From then on each server looks at its own date and asks the office for a new passport when 14 days are left. It happens day and night, one here and one "
                   "there. Nobody has to do anything. All one notices is that an open page of an iDRAC is sometimes logged out, because its web server restarts.",
            standard="Each iDRAC watches its own end date and asks the office in good time, here with 14 days left. Setting it up took about 21 hours once, and now it takes none. At each renewal the iDRAC's web server restarts and logs "
                     "its users out.",
            expert="Auto-enrollment over SCEP: about 21 h setup, then 0 h. Web server restart per renewal."),
              office=("about 30 a day", "good"), status=("Enrolled", "good"), alarm=nobody, person=("reads the paper", "off"), lasts=f"{LIFE_DAYS} days", asks="served"),
        _step("The office has been closed for 20 days", "a quiet month", standing(CLOSED_DAYS), dict(
            novice="One night the office's computer stops. Nobody notices, for nothing happens. Each day some servers ask and get no answer, and their certificates are still good for two weeks. Then the first ones run out. Today, after 20 "
                   "days, it is 182, and 424 more are close to it. Each of these servers has written Error on its own page. Nobody has read it, because for two years there was nothing to read.",
            standard="The issuing office stops answering, and for 14 days nothing is to be seen, because every server still has a valid certificate. After 20 days 606 servers have asked in vain. 182 certificates have run out, and 424 are "
                     "overdue. The iDRACs show the status Error, and nobody looks at it.",
            expert="CA down for 20 days: 606 failed renewals, 182 expired, 424 inside the 14-day margin. Status Error, unread."),
              office=("closed", "off"), status=(f"Error on {asked}", "warn"), alarm=nobody, person=("reads the paper", "off"), lasts=f"{LIFE_DAYS} days", closed=CLOSED_DAYS, asks="refused", hold=5),
        _step("It is open again, and all ask at once", "a day later", everything, dict(
            novice="Somebody has opened a page, seen a warning and found the computer that had stopped. It is started again, and 606 servers ask on the same day. By evening all have a new certificate. Nothing was broken except trust, and some "
                   "people have learned to click warnings away.",
            standard="The office is started again, and all 606 servers ask on the same day. In this story they do so by themselves, and by evening everything is good. What stays is that people have got used to clicking past a warning.",
            expert="CA restored, 606 requests in one burst, all valid again. Retry behavior assumed."),
              office=(f"issues {asked}", "good"), status=("Enrolled", "good"), alarm=nobody, person=("looks for the cause", "second"), lasts=f"{LIFE_DAYS} days", asks="served"),
        _step("Somebody looks at the office", "the next time", standing(NOTICED_DAYS), dict(
            novice="The next time it stops, somebody notices, because one short question is now asked every morning: is any server showing Error? On the third day the office is running again. 91 servers were late, and not one certificate has "
                   "run out. The 14 days are there for exactly this. They help only if somebody uses them.",
            standard="Now somebody checks the status of all iDRACs each morning. When the office stops again, it is found on the third day. 91 servers are overdue and none has run out. The 14 days of reserve are worth something only if somebody "
                     "looks within them.",
            expert="Status polled daily: outage found on day 3, 91 overdue, 0 expired."),
              office=("closed", "off"), status=(f"Error on {SERVERS - standing(NOTICED_DAYS)[0]}", "warn"), alarm=("seen on day 3", "second"), person=("calls the office", "second"), lasts=f"{LIFE_DAYS} days", closed=NOTICED_DAYS,
              asks="refused", hold=4),
    ])


def _answer(closed: int, life: int, left: int):
    parts = standing(closed, life, left)
    _, late, out = parts
    saved = f"By hand these certificates would be {hours_by_hand(life):g} hours of work a year."
    if not closed:
        said, tone = f"All are good, and nobody does anything. {saved}", "good"
    elif out:
        said, tone = f"{'All' if out == SERVERS else out} have run out{f', and {late} are overdue' if late else ''}. The {left} days of reserve were over before the office opened again.", "warn"
    else:
        said, tone = f"None has run out, and {late} {'is' if late == 1 else 'are'} overdue. The {left} days of reserve were enough.", "on"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Close the office",
    L(novice="Choose how long the office stays closed, how long a certificate lasts, and how early the servers ask for a new one. Look for the number of days that nobody notices anything.",
      standard="Choose the length of the closure, the certificates' life and the days left when a server asks. The turning point is always the same: the closure is longer than the days left.",
      expert="CA outage × validity × renewal margin. Expiry starts when the outage exceeds the margin."),
    [("closed", "The office is closed for", [("0 days", 0), ("3 days", 3), ("7 days", 7), ("14 days", 14), ("20 days", 20), ("33 days", 33), ("47 days", 47)], 3),
     ("life", "A certificate lasts", [(f"{n} days", n) for n in (47, 100, 200, 398)], 0),
     ("left", "A server asks when", [(f"{n} days are left", n) for n in (7, 14, 30)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Overdue, and still valid",
    second="Somebody at work on it",
    good="Good, or open",
    warn="Run out, or asked in vain",
    off="Closed, not set up, or nobody looks",
    ledger={"Good": "good", "Overdue, still valid": "on", "Run out": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
