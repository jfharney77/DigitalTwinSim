"""The MP-7850B's tour: up to the step where a question no longer leaves the building, and what that does not promise."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-question-stays-home"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short trip between two cities, to find out why saving something far away is slow and which half of the wait can be removed.",
            standard="Seven stops along a 1,000 km line, up to the point where one of a write's two journeys goes away.", expert="FastWrite over FCIP, one write at a time."),
    beats=[
        beat("two-cities", "Two cities and a line", "A box at each end of the line", ["near-switch", "far-switch"], dict(
            novice="On the left is one city, on the right another, 1,000 km away. In the middle are two lines of glass fibre. The box in the large frame is the MP-7850B. It puts "
                   "storage traffic onto the long line, and a second one at the far end takes it off.",
            standard="A sender on the left, a storage array on the right, and two circuits of 1,000 km between them. An MP-7850B stands at each end of the line. The near one is "
                     "drawn large.",
            expert="Initiator, 7850, two circuits, 7850, target."), ms=20_000),
        beat("light-is-slow", "A journey takes 10 ms", "How long light takes", ["circuit-1", "circuit-2", "time-bar"], dict(
            novice="Even light needs time. There and back over this distance takes 10 thousandths of a second, shown in blue at the bottom. Each small cell is half a "
                   "thousandth.",
            standard="Light in fibre needs about 5 microseconds a kilometre, so one journey there and back is 10 ms. The bar at the bottom counts in cells of half a millisecond.",
            expert="10 ms RTT. Bar in 0.5 ms cells."), whole=True, ms=20_000),
        beat("two-journeys", "One write makes two journeys", "Ask, wait, send, wait", ["sender", "far-array", "time-bar"], dict(
            novice="Follow the lines from top to bottom. The question goes out and the yes comes back, both yellow. Then the data goes out in blue, and the word that it is safe "
                   "comes back in green. The bar at the bottom fills up twice over. The bank that owns this line would like it to be quicker.",
            standard="Read the lines from the top: question, ready, data, done. Two journeys of 10 ms and half a millisecond in the array make 20.5 ms. The owner thinks of renting "
                     "a faster line.",
            expert="Command, XFER_RDY, data, status: 2 RTT + 0.5 ms."), whole=True, ms=28_000,
             question=question(L, dict(novice="The owner rents a line that is ten times faster. How long does one small write take now?",
                                       standard="The 1,000 km line is made ten times faster. How long does one small write take?", expert="Ten times the bandwidth: latency of one 8 KB write?"),
                               [(dict(novice="A tenth of the time, because the line is ten times faster", standard="A tenth", expert="0.1×"), False),
                                (dict(novice="Half the time, because only one of the two trips gets quicker", standard="Half", expert="0.5×"), False),
                                (dict(novice="About as long as before, because the trip is as long as before", standard="About the same", expert="Unchanged"), True)],
                               dict(novice="A faster line carries more data side by side. It does not bring the cities closer, and light does not hurry.",
                                    standard="Putting 8 KB on the line takes less than a hundredth of a millisecond either way. The other 20 ms are distance, and speed does not shorten it.",
                                    expert="Serialization is microseconds; propagation dominates."))),
        beat(SIGNATURE_STEP_ID, "The question stays at home", "The question stays at home", ["near-switch", "answer-desk", "time-bar"], dict(
            novice="A faster line does not help, so the box takes a trip away. Look at the answer desk. The yes now comes from there, from the same room, and only two lines cross to the "
                   "other city where there were four: the data going out and the word that it is safe coming back. The yellow part of the bar is gone. The write takes about half as "
                   "long.",
            standard="Distance can't be shortened, so the switch removes a journey. The ready signal comes from the near switch, and command and data cross together. Two lines cross the "
                     "distance where there were four. 20.5 ms become 10.5, on the same fibre.",
            expert="XFER_RDY answered at the near VE_Port. One RTT gone: 20.5 to 10.5 ms, same bandwidth."), whole=True, ms=36_000),
        beat("a-line-is-cut", "A cut line loses no write", "One of the two circuits is cut", ["circuit-1", "circuit-2"], dict(
            novice="One line has been cut. The two boxes send what was on it again over the other line. Whoever wrote the data notices a short delay and no error.",
            standard="Circuit 1 is gone and circuit 2 carries on. What was on its way is sent again, so the server sees a delay and no error.",
            expert="In-flight recovery on the second circuit."), whole=True),
        beat("yes-is-no-promise", "A yes is no promise", "The far array goes dark", ["answer-desk", "far-array", "sender"], dict(
            novice="Here the far array has lost its power, and the desk on the near side still says yes. That yes only means: you may send. The sender is right to wait for the green "
                   "word, and it never comes. This is why the second trip can't be saved as well.",
            standard="The far array is off and the near switch still says yes. The ready signal says nothing about the far side. Only the done does, and it has to make the journey, so "
                     "the second 10 ms are the price of being sure.",
            expert="Local XFER_RDY carries no guarantee; only end-to-end status does. Hence one RTT is the floor."), whole=True, ms=28_000),
        beat("some-need-no-help", "Some senders need no help", "A sender that needs no help", ["sender", "answer-desk"], dict(
            novice="The last sender is a storage array that knows the trick already. For it the desk stays closed. Before anyone pays for this feature, they should ask what their own "
                   "equipment does. Try other distances under the map on the first page.",
            standard="SRDF/S on a PowerMax saves the journey itself, so FastWrite is left off for it. Ask what your own copying software does first. Other distances can be tried under "
                     "the map on the first page.",
            expert="SRDF/S: SiRT, FastWrite off. SRDF/A, adaptive copy, tape: on."), whole=True, ms=24_000),
    ],
)
