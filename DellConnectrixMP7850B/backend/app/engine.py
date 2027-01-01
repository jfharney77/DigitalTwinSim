"""Where the time of one far write goes: asking, carrying the data, storing it, or not spent.

The total is what the write takes with nobody's help. FastWrite moves one of its
two journeys into the last row; nothing can move the other.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DISTANCE_KM, FC_PORTS, STORE_MS, round_trip_ms
from .leveling import L

ACT_PHASE = "distance"
ACT_TITLE = "One write to a city 1,000 km away"
INTRO = L(
    novice="Saving something on a storage machine in another city takes two trips there and back: one to ask whether it may be sent, and one to send it. The trips take "
           "time even at the speed of light. This box stands at the near end and answers the first question itself. Watch which trip disappears and which one can't.",
    standard="A write to far storage makes two journeys: first the question whether the array is ready, then the data. The MP-7850B answers the question on the near side, "
             "so one journey of 10 ms goes away. The second stays, because only the far array can say that the data is safe.",
    expert="FastWrite: XFER_RDY spoofed locally, one RTT saved per SCSI write. FCP_RSP still crosses the WAN.")

PLAIN, FASTWRITE, ARRAY = "plain", "fastwrite", "array"
#: Cells of the time bar at the bottom of the map, half a millisecond each.
CELL_MS = 0.5
CELLS = round((2 * round_trip_ms(DISTANCE_KM) + STORE_MS) / CELL_MS)


def one_write(km: float, helper: str, far_up: bool = True) -> tuple[float, float, float, float]:
    """Milliseconds spent asking, carrying data and storing it, and those not spent.

    A far array that is off never reports, so no write is done and nothing counts as spent.
    """
    trip = round_trip_ms(km)
    alone = 2 * trip + STORE_MS
    if not far_up:
        return 0.0, 0.0, 0.0, round(alone, 4)
    ask = trip if helper == PLAIN else 0.0
    return ask, trip, STORE_MS, round(alone - ask - trip - STORE_MS, 4)


def is_done(km: float, helper: str, far_up: bool = True) -> bool:
    """Done only when the array has stored the data, whoever answered the question."""
    return one_write(km, helper, far_up)[2] > 0


def writes_a_second(km: float, helper: str, far_up: bool = True) -> int:
    """Whole writes a second for a program that waits for each before it starts the next."""
    spent = sum(one_write(km, helper, far_up)[:3])
    return int(1000 / spent) if spent else 0


def book(km: float, helper: str, far_up: bool = True):
    ask, carry, store, rest = one_write(km, helper, far_up)
    return ledger("Where the time of one write goes", "ms",
                  [("The journey to ask", ask), ("The journey with the data", carry), ("The array stores it", store), ("Not spent", rest)],
                  "What the write takes with no help", "arithmetic")


def _hops(path: list[str], signs: list[tuple[str, bool]]) -> list:
    """Every hop of ``path`` with one line for each sign: its tone, and whether it goes outward."""
    return [line(a if out else b, b if out else a, tone=tone, weight=0.15)
            for a, b in zip(path, path[1:]) for tone, out in signs]


ASK, READY, DATA, DONE = ("on", True), ("on", False), ("second", True), ("good", False)
LONG = ["near-switch", "circuit-1", "far-switch", "far-array"]


def _bar(helper: str, far_up: bool = True):
    ask, carry, store, rest = (round(v / CELL_MS) for v in one_write(DISTANCE_KM, helper, far_up))
    spent = sum(one_write(DISTANCE_KM, helper, far_up)[:3])
    return look("time-bar", f"{spent:g} ms" if spent else "no answer comes", tone="on" if spent else "warn",
                cells=[("on", ask), ("second", carry), ("good", store), ("off", rest)])


def _step(label: str, when: str, helper: str, prose: dict[str, str], *, looks: list, lines: list, lit: list[str], far_up: bool = True, hold: int = 4) -> dict:
    spent = sum(one_write(DISTANCE_KM, helper, far_up)[:3])
    return step(L, ACT_PHASE, label, prose, when=when, lit=["sender", "time-bar", "far-array", *lit], hold=hold, looks=[*looks, _bar(helper, far_up)], lines=lines,
                book=book(DISTANCE_KM, helper, far_up),
                readouts=[readout("one write takes", f"{spent:g} ms" if spent else "no end in sight"),
                          readout("writes a second, one at a time", str(writes_a_second(DISTANCE_KM, helper, far_up)))])


def _ports(used: int = 1):
    return [look("near-fc", tone="good", cells=[("good", used), ("off", FC_PORTS - used)]), look("near-ip", tone="good", cells=[("good", 2), ("off", 16)])]


def simulate() -> list[IdeaState]:
    def rate(helper):
        return f"{writes_a_second(DISTANCE_KM, helper)} a second"

    return number([
        step(L, SETUP, "A box at each end of the line", dict(
            novice="There is a sender in one city, usually a server, and a storage array in another. A storage array is a large cabinet of disks. Between the cities run two "
                   "rented lines of glass fibre. At each end stands a box like this one, which puts storage traffic onto the long line and takes it off again.",
            standard="An MP-7850B stands at each end. The sender plugs into its Fibre Channel ports, the storage network inside a building. The long line leaves from its network "
                     "ports, over two circuits that belong together.",
            expert="MP-7850B pair, FC in, one FCIP tunnel out, two circuits."),
             when="the day it is installed", lit=["near-switch", "far-switch", "near-fc", "near-ip", "circuit-1", "circuit-2"],
             looks=[*_ports(), look("far-switch", "up", tone="good"), look("circuit-1", "up", tone="good"), look("circuit-2", "up", tone="good")]),
        step(L, SETUP, "How long light takes", dict(
            novice="Light in glass needs about five millionths of a second for each kilometre. Over 1,000 km and back that is ten thousandths of a second, written 10 ms. It sounds "
                   "like nothing. A program that saves something a thousand times has waited ten seconds. A wider line carries more at once, and each trip takes as long as before.",
            standard="Light covers a kilometre of fibre in about 5 microseconds, so 1,000 km there and back is 10 ms. A line of ten times the speed carries more side by side. The "
                     "journey itself takes just as long.",
            expert="5 µs/km: 10 ms RTT at 1,000 km. Bandwidth does not change it."),
             when="before the first write", lit=["circuit-1", "circuit-2", "time-bar"],
             looks=[look("circuit-1", "10 ms, both ways", tone="second"), look("circuit-2", "10 ms, both ways", tone="second"),
                    look("time-bar", "one journey: 10 ms", tone="second", cells=[("second", round(round_trip_ms(DISTANCE_KM) / CELL_MS))])]),
        _step("Ask, wait, send, wait", "first write, FastWrite off", PLAIN, dict(
            novice="The sender may not simply send. First it asks: may I write? The question, in yellow, goes to the other city, and the yes comes back. That is one trip. Then the "
                   "data goes over, in blue, and the word that it is safely stored comes back in green. That is the second. The write has taken 20.5 ms, and nearly all of it was "
                   "travel.",
            standard="The question (yellow) crosses to the far array and the ready signal comes back: 10 ms. The data (blue) crosses and the done (green) comes back: another 10. "
                     "The array itself needs half a millisecond.",
            expert="Command and XFER_RDY, one RTT; data and status, a second RTT. 20.5 ms."),
              looks=[*_ports(), look("sender", rate(PLAIN), tone="on"), look("answer-desk", "closed", tone="off"), look("circuit-1", "crossed 4 times", tone="on"),
                     look("circuit-2", "other traffic", tone="off"), look("far-switch", "relays", tone="off"), look("far-array", "stored", tone="good")],
              lines=_hops(["sender", *LONG], [ASK, READY, DATA, DONE]), lit=["near-switch", "circuit-1", "far-switch"]),
        _step("The question stays at home", "second write, FastWrite on", FASTWRITE, dict(
            novice="Now the near box has its answer desk open. When the sender asks, the box says yes at once, from the same room. It takes the data and sends the question and the "
                   "data across together. The first trip is gone. The green word that the data is safe still comes all the way from the far array. The write takes 10.5 ms, about "
                   "half.",
            standard="With FastWrite on, the near switch gives the ready signal itself, takes the data and sends command and data across together. One journey of 10 ms is not made. "
                     "The done still comes from the far array, so the write takes 10.5 ms.",
            expert="Local XFER_RDY; command plus data in one crossing; status end to end. 10.5 ms, 95 IOPS at queue depth 1."),
              looks=[*_ports(), look("sender", rate(FASTWRITE), tone="good"), look("answer-desk", "says yes", tone="on"), look("circuit-1", "crossed twice", tone="second"),
                     look("circuit-2", "other traffic", tone="off"), look("far-switch", "relays", tone="off"), look("far-array", "stored", tone="good")],
              lines=[*_hops(["sender", "near-switch"], [ASK, READY, DATA, DONE]), *_hops(LONG, [DATA, DONE])], lit=["near-switch", "answer-desk", "circuit-1", "far-switch"], hold=6),
        _step("One of the two circuits is cut", "a digger, that afternoon", FASTWRITE, dict(
            novice="A digger cuts one of the two lines while data is on it. The boxes notice that something is missing and send it again over the other line. The sender sees no "
                   "error. The write that was caught is late, by however long it took to notice. The writes after it take 10.5 ms as before.",
            standard="Circuit 1 is cut with data on it. The two switches treat both circuits as one trunk and send the missing part again over circuit 2. The interrupted write "
                     "is late by the time it took to notice. The ledger shows the next one: 10.5 ms, with no error on the server.",
            expert="Extension Trunking: in-flight data retransmitted on the surviving circuit. No I/O error; that exchange is delayed."),
              looks=[*_ports(), look("sender", rate(FASTWRITE), tone="good"), look("answer-desk", "says yes", tone="on"), look("circuit-1", "cut", tone="warn"),
                     look("circuit-2", "takes over", tone="second"), look("far-switch", "relays", tone="off"), look("far-array", "stored", tone="good")],
              lines=[*_hops(["sender", "near-switch"], [ASK, READY, DATA, DONE]), line("near-switch", "circuit-1", tone="warn", weight=0.15, moving=False),
                     *_hops(["near-switch", "circuit-2", "far-switch", "far-array"], [DATA, DONE])], lit=["near-switch", "circuit-1", "circuit-2", "far-switch"]),
        _step("The far array goes dark", "that night", FASTWRITE, dict(
            novice="The power fails at the far array, and nobody on the near side knows it yet. The box still says yes to the question, because it always does. The data leaves. The "
                   "green word never comes, so this write is not done, and the sender must treat it as lost. The bar at the bottom is empty because nothing was finished. No time was "
                   "saved here.",
            standard="The far array loses power in the middle of a write. The near switch still says yes, the data still leaves, and the done never comes. The sender counts the write "
                     "as failed and tries again. The 20.5 ms under \"not spent\" are no saving: nothing was written.",
            expert="Target down: local XFER_RDY still sent, no FCP_RSP. The host times out and retries; no false status."),
              looks=[*_ports(), look("sender", "waiting", tone="warn"), look("answer-desk", "says yes", tone="on"), look("circuit-1", "data on its way", tone="second"),
                     look("circuit-2", "up", tone="off"), look("far-switch", "no array", tone="warn"), look("far-array", "no power", tone="warn")],
              lines=[*_hops(["sender", "near-switch"], [ASK, READY, DATA]), *_hops(["near-switch", "circuit-1", "far-switch"], [DATA]),
                     line("far-switch", "far-array", tone="warn", weight=0.15, moving=False)],
              lit=["near-switch", "answer-desk", "circuit-1", "far-switch"], far_up=False),
        _step("A sender that needs no help", "a year later", ARRAY, dict(
            novice="The server is replaced by a storage array that copies itself to the other city. This one, a Dell PowerMax copying write by write, already knows the trick: it sends "
                   "its question and its data together. The write takes 10.5 ms with the answer desk closed. The box is still needed for the long line. For the trick it isn't. "
                   "Copying like this is done over much shorter lines in life; the distance is kept here so that the numbers can be compared.",
            standard="A PowerMax that copies write by write (SRDF/S) saves the journey by itself, so FastWrite has nothing left to save and is switched off for it. The time is the "
                     "same 10.5 ms. In life SRDF/S runs over much shorter lines; 1,000 km is kept so that the ledger can be compared.",
            expert="SRDF/S with SiRT: single round trip natively. Leave FastWrite off. SRDF/A and Adaptive Copy do gain from it."),
              looks=[*_ports(), look("sender", f"SRDF/S: {writes_a_second(DISTANCE_KM, ARRAY)} a second", tone="good"), look("answer-desk", "closed", tone="off"),
                     look("circuit-1", "crossed twice", tone="second"), look("circuit-2", "up", tone="off"), look("far-switch", "relays", tone="off"),
                     look("far-array", "stored", tone="good")],
              lines=_hops(["sender", *LONG], [DATA, DONE]), lit=["near-switch", "circuit-1", "far-switch"]),
    ])


def _answer(km: int, helper: str, far_up: bool):
    made = book(km, helper, far_up)
    spent = sum(one_write(km, helper, far_up)[:3])
    trip = round_trip_ms(km)
    if not far_up:
        said, tone = ("The far array never says that the data is safe, so the write is not done, "
                      + ("although the near switch said yes at once." if helper == FASTWRITE else "whatever helped it on the near side.")), "warn"
    elif helper == PLAIN:
        said, tone = (f"One write takes {spent:g} ms, and {trip:g} of them go on asking. One at a time, that is {writes_a_second(km, helper):,} writes a second.",
                      "off" if trip > STORE_MS else "on")
    elif trip <= STORE_MS:
        said, tone = f"One write takes {spent:g} ms. The journey saved is only {trip:g} ms, no more than the array needs to store it.", "on"
    else:
        who = "The near switch" if helper == FASTWRITE else "The sending array"
        said, tone = (f"One write takes {spent:g} ms. {who} saves {trip:g} ms, and the other {trip:g} ms of travel stay. That is {writes_a_second(km, helper):,} "
                      "writes a second."), "good"
    return made, said, tone


WHAT_IF = what_if(
    "Move the second city",
    L(novice="Choose how far away the far array is and who answers the question. Look for the distance where the trick stops mattering, and see what happens when the far array "
             "is off.",
      standard="Choose the distance, who saves the journey, and whether the far array is there. Below about 50 km the array's own half millisecond outweighs the journey.",
      expert="RTT by distance, FastWrite against native single round trip, target up or down."),
    [("distance", "Distance to the far array", [(f"{km:,} km", km) for km in (10, 50, 100, 250, 500, 1000, 2500, 5000, 10000)], 5),
     ("helper", "Who saves the first journey", [("Nobody", PLAIN), ("The switch, with FastWrite", FASTWRITE), ("The sending array itself", ARRAY)], 0),
     ("far", "The far array", [("Running", True), ("Without power", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The journey to ask, and who answers it",
    second="The journey with the data",
    good="Stored, reported back, or up",
    warn="Cut, or no answer",
    ledger={"The journey to ask": "on", "The journey with the data": "second", "The array stores it": "good", "Not spent": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
