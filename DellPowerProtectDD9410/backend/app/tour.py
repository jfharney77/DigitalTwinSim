"""The DD9410's tour: ten minutes, and the job they do not save."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "ten-minutes-not-the-night"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk round a store for backups, to see what a second controller is for and when it is no help.",
            standard="Seven stops round a DD9410, with one controller and with two, on a good night and on a bad one.", expert="DD9410 HA: failover against client retry."),
    beats=[
        beat("the-store", "A store for backups", "One store for everybody's backups", ["first", "shelves"], dict(
            novice="In the middle is a server that receives all of a company's backups. It is called the controller. On the right are the disks they are kept on. On the left "
                   "are the computers that send.",
            standard="A backup store: the controller in the middle, its shelves on the right, the servers that send on the left. Every backup goes through the controller.",
            expert="DD9410 head, shelves right, clients left."), ms=20_000),
        beat("some-can-wait", "Some can wait and some can't", "Two ways to send a backup", ["waits", "stops"], dict(
            novice="What does a backup program do when the store stops answering? One kind waits and tries again. The other kind breaks off, and somebody has to start it "
                   "again. Remember these two.",
            standard="When the store goes silent, programs that use Dell's Boost can wait and go on. Jobs over NDMP, CIFS or virtual tape have to be started again by hand.",
            expert="Boost retries. NDMP, CIFS, VTL do not."), ms=20_000),
        beat("one-dies", "It dies at two in the morning", "One controller, and it dies", ["first", "night", "person"], dict(
            novice="The strip below is one night, from midnight to eight. The controller dies at two. The disks are unharmed, but nothing can reach them. The rest of "
                   "the strip is dark: six hours without a backup, until somebody comes in.",
            standard="One controller, failing at 02:00. Its shelves are fine and out of reach. 360 of the night's 480 minutes are lost.",
            expert="Single node down at +120: 360 minutes lost."), whole=True),
        beat("the-idle-one", "Paid for, and doing nothing", "Two controllers, a good night", ["first", "second", "night"], dict(
            novice="Here is the store with a second controller, in blue. It gets a copy of everything new, and it does no work. The strip is green, exactly as it was with one. "
                   "On a good night you can't tell what the money was for.",
            standard="The pair. The second controller, in blue, mirrors each new write and serves nobody. A good night looks the same with one controller as with two.",
            expert="Standby mirrors SDPM, serves nothing. Clean night: no gain."), whole=True, ms=24_000,
             question=question(L, dict(novice="Suppose the first controller of this pair dies at two in the morning. Which backups are running again at half past two, "
                                              "without anybody getting up?",
                                       standard="The pair changes over at 02:00. Which backups are running at 02:30 with nobody there?",
                                       expert="HA failover at 02:00. What is running at 02:30 unattended?"),
                               [(dict(novice="All of them, because the second controller has everything", standard="All of them", expert="Everything"), False),
                                (dict(novice="Only those whose program can wait", standard="Those whose program can wait", expert="Boost with enough retry"), True),
                                (dict(novice="None, because a technician has to switch it over", standard="None", expert="Nothing"), False)],
                               dict(novice="The second controller takes over by itself, in about ten minutes. A program that waits that long carries on. One that can't wait "
                                           "has stopped.",
                                    standard="The takeover needs nobody and takes about ten minutes. Whether a job goes on is up to the program that sends it.",
                                    expert="Failover is automatic; job survival is a client property."))),
        beat(SIGNATURE_STEP_ID, "Ten minutes and not the night", "Ten minutes and not the night", ["second", "waits", "night"], dict(
            novice="The first controller is dead. The second has taken over its name and its shelves. Find the one orange square in the strip: those are the ten minutes that "
                   "took. The program waited, and then it went on with the same job. Nothing it had been told was safe is missing, because the second "
                   "controller had a copy. The rest of the night is green.",
            standard="One orange square, ten minutes, and the strip goes on in green. The second controller holds every confirmed write, so the program resumes the same "
                     "job. 470 of 480 minutes are saved, against 120 with one controller. Dell warns that some Boost programs take longer than ten minutes.",
            expert="~10 min gap, resume in place: 470 of 480 against 120 single-node. Dell notes Boost apps may exceed 10 min."), whole=True, ms=36_000),
        beat("the-job-it-misses", "The job it can't save", "A job that can't wait", ["stops", "second", "night"], dict(
            novice="The same failure while the old file server was sending. The store is back just as quickly. After the orange square the strip is dark all the same, "
                   "because nothing starts that job again. For this server the second controller did nothing.",
            standard="The same takeover with an NDMP job. The store is back at 02:10 and the job stands still until eight. A pair protects the store. It does not protect "
                     "a job that can't wait.",
            expert="NDMP: 120 + 10 + 350. Target HA, no job HA."), whole=True, ms=26_000),
        beat("ask-first", "What to ask before buying", "A job that can't wait", ["waits", "stops", "second"], dict(
            novice="So before you pay for a second controller, ask of every backup program: how long does it wait? If the answer is less than a takeover, change that "
                   "setting first. It costs nothing. You can try it under the map on the first page.",
            standard="Before buying the pair, find out how long each backup program waits. If that is shorter than the takeover, the pair won't save its jobs. Try "
                     "it under the map on the first page.",
            expert="Check client retry windows against ~10 to 20 min before buying HA."), whole=True, ms=20_000),
    ],
)
