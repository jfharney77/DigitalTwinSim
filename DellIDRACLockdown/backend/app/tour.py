"""The lock's tour: a wrong command, a right one, the same answer, and the evening after."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-lock-does-not-ask-why"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="Fifty servers get a lock against careless hands. Follow it from the first evening to the first urgent repair.", standard="Seven stops with one lock: a mistake, an update, and an evening of maintenance.",
            expert="iDRAC lockdown against a bad push and a good one."),
    beats=[
        beat("fifty-servers", "Fifty servers, looked after from afar", "Fifty servers and a small computer in each", ["servers", "admin"], dict(
            novice="Each square is a server. Inside each sits a small second computer, called iDRAC, through which an administrator can change the server from afar. On the left stand those who send commands.",
            standard="Fifty servers, each with an iDRAC, the small computer that manages it over the network. On the left are those who send commands to it.", expert="50 hosts behind iDRAC; senders on the left."), ms=20_000),
        beat("what-it-covers", "What the lock covers", "What the lock covers, and what goes past it", ["lock", "always", "past"], dict(
            novice="The tall block is the lock. It covers settings and built-in software. Below are two things that go past it. Daily work, such as a restart, is allowed on purpose. Tools that run on the server itself are simply out of its reach.",
            standard="The lock covers settings, firmware and accounts. Restarts, power limits and new parts are allowed. Tools of the part makers in the operating system don't pass through iDRAC, so the lock can't stop them.",
            expert="Covers out-of-band writes. Power ops allowed, in-band vendor tools out of reach."), whole=True, ms=25_000),
        beat("locked", "The lock goes on", "The lock goes on", ["lock", "servers", "admin"], dict(
            novice="On the first evening the administrator locks all fifty. Now they are green: locked, and with the newest software. The administrator has locked themselves out as well, and that is the point.",
            standard="All fifty are locked and up to date. From now on every account can only read, the administrator's own too.", expert="50 locked and current, all roles read-only."), whole=True, ms=20_000),
        beat("two-in-the-morning", "A mistake at two in the morning", "The wrong command, at two in the morning", ["script", "lock", "errors"], dict(
            novice="In the middle of the night a script with the right password tries to put old software on all the servers. It was meant for another hall. It gets fifty errors, and in the morning nothing is broken.",
            standard="A script with full rights tries to put old firmware on all fifty servers and gets fifty errors. The lock has done its work.", expert="Bad downgrade push: 50 refusals."), whole=True, ms=25_000,
             question=question(L, dict(novice="Four weeks later an urgent security update comes out. The administrator, with every right, sends it to the locked servers. What happens?",
                                       standard="An administrator with full rights sends a security update to a locked server. What happens?", expert="Admin pushes a critical update to a locked host. Result?"),
                               [(dict(novice="It goes through, because it is an update and comes from the right person", standard="It goes through, since it is an update", expert="Applied"), False),
                                (dict(novice="An error, until the administrator takes the lock off", standard="An error, until the lock is taken off", expert="Refused until unlocked"), True),
                                (dict(novice="The server waits and installs it at the next restart", standard="It is installed at the next restart", expert="Staged for reboot"), False)],
                               dict(novice="The lock refuses every change, whoever asks and whatever for. It has to come off first.", standard="Dell says that firmware can't be updated while the lock is on, and that even full rights only allow reading.",
                                    expert="Firmware writes are refused for every role."))),
        beat(SIGNATURE_STEP_ID, "The lock doesn't ask why", "The right command gets the same answer", ["admin", "update", "lock", "servers", "errors"], dict(
            novice="The answer is the same as in the night with the script: fifty errors. All the servers are orange now. They have a hole, the repair is at hand, and the lock keeps it out. It hasn't failed. It does what it did in May. It refuses changes, and it can't know "
                   "that this one is good.",
            standard="Fifty errors, just as for the script. In one minute all fifty servers have gone from up to date to out of date, and the lock holds them there. It looks at whether something is to be changed, and never at why. What was protection in May is an "
                     "obstacle in June, and nothing about it has changed.",
            expert="Same 50 refusals for the good push. The control is write-blocking, not intent-aware: 50 stale until a human unlocks."), whole=True, ms=36_000),
        beat("the-evening", "The work has moved", "An evening of unlocking", ["servers", "admin", "open-locks", "to-update"], dict(
            novice="Now somebody goes from server to server: lock off, update on, lock on again. At midnight thirty-two are done and sixteen have to wait. Two blue ones have the update, but their lock is still off.",
            standard="Lock off, update, lock on. By midnight 32 are done, 16 are waiting, and two have been left open. A forgotten lock gives no error, so nobody notices.", expert="32 done, 16 deferred, 2 left unlocked, silently."), whole=True, ms=23_000),
        beat("count-the-locks", "Count the locks", "The script comes back", ["script", "servers", "open-locks"], dict(
            novice="The next night the wrong script runs again. Forty-eight servers refuse, and the two open ones obey. So this lock suits a hall that seldom changes, with somebody who counts the locks after every evening. Where something changes every day, it would only be in the "
                   "way.",
            standard="The script returns, 48 servers refuse, and the two open ones take the old firmware. The lock is worth having where servers change a few times a year and somebody checks the list afterward. In a laboratory it would be off most of the time.",
            expert="48 refusals, 2 downgrades. Good for stable fleets with a post-window audit, poor for labs."), whole=True, ms=28_000),
    ],
)
