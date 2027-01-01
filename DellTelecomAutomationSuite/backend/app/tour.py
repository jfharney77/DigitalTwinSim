"""The suite's tour: a repair in the night, the round in the morning, and where the repair belongs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "mend-the-plan"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about a repair that was right, a program that undid it, and what has to be done so that it lasts.",
            standard="Seven stops: ten thousand servers, one plan, and a repair that has to be made in two places.", expert="Drift remediation against an out-of-band fix."),
    beats=[
        beat("the-network", "Ten thousand masts, one plan", "One plan above ten thousand servers", ["plan", "others", "odd", "night-server"], dict(
            novice="At the foot of every telephone mast stands a small server. There are ten thousand, and they all should be set up alike. So there is one written plan, at the top. The servers are at the bottom, forty of them drawn "
                   "one by one.",
            standard="Servers at 10,000 masts, and one plan that says how each should be. The forty that matter in this story are drawn singly.", expert="10,000 hosts, one declared state."), ms=22_000),
        beat("the-program", "A program compares and puts back", "A program goes round and compares", ["plan", "compare", "put-back"], dict(
            novice="In the middle is the program. Once a month here, it holds every server against the plan. Whatever is different, it changes back. It doesn't ask who changed it or what for.",
            standard="The program compares every server with the plan and puts back what differs. It has no way of knowing the reason for a difference.", expert="Diff and remediate. No intent."), whole=True),
        beat("dark-mast", "A mast goes dark", "A mast goes dark in the night", ["wait", "night-server", "mast"], dict(
            novice="At two in the morning one mast stops. Its server waits two seconds for an answer, just as the plan says, and on this long line that is too short. Nothing is wrong with the server. The plan doesn't suit this valley.",
            standard="One mast fails although its server is exactly as planned. Two seconds of waiting are too few on this line.", expert="Outage on a compliant host."), whole=True, ms=22_000),
        beat("mended", "Mended on the spot", "Somebody mends it on the spot", ["night-shift", "night-server", "mast"], dict(
            novice="Somebody gets up, sets the waiting time on this server to five seconds, and the mast works. They go back to bed. On the map the server has turned orange, because five is not what the plan says.",
            standard="The night shift sets five seconds on this one server. The mast works, and the server now counts as different.", expert="Host fixed, drift created."), whole=True, ms=20_000),
        beat("put-back-again", "In the morning it is dark again", "The round puts all forty back", ["put-back", "odd", "night-server", "mast"], dict(
            novice="At six the program goes round. Forty servers are different, and it puts back all forty. For thirty-nine that is a good thing. The fortieth was the repair. Look at the bottom right: the server is green, as it should "
                   "be, and its mast is dark.",
            standard="Forty differ and forty are put back, the repair among them. The server is as planned, and the mast is down again.", expert="40 reverted, one of them the fix."), whole=True, ms=26_000,
             question=question(L, dict(novice="The mast needs five seconds. What has to be changed so that it still works after the next round?",
                                       standard="What has to change for the repair to outlast the next round?", expert="Where does the fix belong?"),
                               [(dict(novice="The server again, but this time after the program has finished its round", standard="The server again, after the round", expert="The host, post-sync"), False),
                                (dict(novice="The plan, so that five seconds is what the program wants to see", standard="The plan", expert="The declared state"), True),
                                (dict(novice="Nothing, because the program will learn that this server needs another value", standard="Nothing, the program learns", expert="Nothing"), False)],
                               dict(novice="A change on the server lasts until the next round, however late it is made. Only the plan decides what the program puts back.",
                                    standard="The program always goes back to the plan. So the plan is the only place where a repair can last.", expert="Remediation converges on the source."))),
        beat(SIGNATURE_STEP_ID, "Mend the plan", "The value is changed in the plan", ["night-shift", "plan", "put-back", "night-server", "mast"], dict(
            novice="One line of the plan is changed to five seconds. The program takes it to every server in the network. The mast in the valley works. And now the same program that undid the repair looks after it: if anybody set this server "
                   "back to two seconds, it would become five again. The person in the night had mended the server. That was half of the work. The plan was the other half.",
            standard="One line of the plan now says five seconds, and all 10,000 servers follow. The program that undid the repair now defends it. The night shift had mended the server and not the plan, and that was half of the work.",
            expert="Change the source: 10,000 hosts converge, and remediation now protects the fix."), whole=True, ms=38_000),
        beat("only-report", "The other way, and its price", "The other way: report and put nothing back", ["compare", "put-back", "odd"], dict(
            novice="The program can be told to look and only report. Then it never undoes a repair. It doesn't put back mistakes either. After a month twelve servers are different, and somebody has to find out why, one by one. In a network with "
                   "thirty masts that is fine. With ten thousand it is not. Try both under the map on the first page.",
            standard="Told to report only, it undoes no repair and corrects no accident. Twelve differences wait for a person. That suits a small network that knows its servers.",
            expert="Detect-only trades reverted fixes for manual triage."), whole=True, ms=28_000),
    ],
)
