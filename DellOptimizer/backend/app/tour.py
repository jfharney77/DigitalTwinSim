"""Dell Optimizer's tour: up to the minute in which it locks somebody who is still there."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "no-face-is-not-gone"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look at one desk through one working day, to see how a laptop can tell that you have left.",
            standard="Seven stops at one desk: how a laptop guesses that nobody is there, and where the guess goes wrong.", expert="Presence-based locking: gains and false locks."),
    beats=[
        beat("empty-chair", "A desk from above", "An open laptop and an empty chair", ["laptop", "chair", "door"], dict(
            novice="This is a desk, seen from above. The laptop is in the middle, the door on the right. The chair is empty, because somebody has gone for coffee. The laptop is still open, and anybody could sit down "
                   "at it.",
            standard="A desk from above, with an empty chair and an open laptop. Until it locks, it belongs to whoever comes through the door.", expert="Unattended open session."), ms=20_000),
        beat("two-guesses", "How could it know?", "Two ways to guess", ["keys", "clock", "camera", "optimizer", "lock"], dict(
            novice="Inside the laptop there are two ways to find out. The upper one listens to the keys and waits until they have long been still. The lower one is Dell's: it looks for a face. Both lead to the same "
                   "lock.",
            standard="Two chains end at the lock. Windows counts the minutes since the last key. Dell Optimizer counts the time since the last face.", expert="Input idle timer and face-absence timer."), ms=22_000),
        beat("the-clock", "With the clock alone", "Only the clock of Windows", ["morning", "afternoon", "clock"], dict(
            novice="This is a day with the clock alone. Each cell is a minute, and orange is open with nobody there. Ten minutes at the start of every break. An hour in the day.",
            standard="With Windows' ten minutes, every break begins with ten orange cells. 60 minutes of the day the laptop is open and alone.", expert="60 min exposed."), whole=True, ms=20_000),
        beat("the-camera", "With the camera", "One minute after the face has gone", ["camera", "optimizer", "lock", "morning"], dict(
            novice="Now the camera watches. The face is gone, a minute passes, and the laptop locks. The orange has shrunk to one cell in each break. It looks as if the laptop knew what you do.",
            standard="Dell Optimizer locks a minute after the last face. One orange cell is left in each break, six in the day.", expert="WAL: 6 min exposed."), whole=True, ms=26_000,
             question=question(L, dict(novice="You sit at your desk and read on a screen far to your left for two minutes, without touching a key. What does the laptop do?",
                                       standard="You sit at your desk and look at a screen far to your left for two minutes. What does the laptop do?", expert="Two minutes at 100° yaw, no input: result?"),
                               [(dict(novice="It stays open, because you are still there", standard="It stays open", expert="Stays unlocked"), False),
                                (dict(novice="It may lock, because the camera sees no face", standard="It may lock", expert="Locks at 60 s"), True),
                                (dict(novice="It makes the other screen dark, so that only one is on", standard="It dims the other screen", expert="Dims the monitor"), False)],
                               dict(novice="The camera cannot see you turn. It sees a face, or it sees none, and none for a minute means that it locks.",
                                    standard="The lock is told one thing only: whether a face was seen in the last minute.", expert="Detection fails beyond about 90°."))),
        beat(SIGNATURE_STEP_ID, "No face is not the same as gone", "Turned to the big screen", ["chair", "camera", "lock", "morning"], dict(
            novice="Look at the chair: somebody is sitting there, reading on the big screen. Look at the camera: it sees no face, only the back of a head. So it does what it was told, and the laptop locks in front of "
                   "its owner. Two whole rows of the morning are yellow. The camera was never able to see that you have gone. All it can see is a face or no face. A mask, dark glasses or a bright window behind you can "
                   "do the same.",
            standard="The person is there and reads on the big screen. The camera has no face in view, and after a minute the laptop locks. In the worst case that is 59 minutes of the hour, in yellow. The program did not "
                     "make a mistake. It was asked whether it sees a face, and that is another question than whether you have left.",
            expert="Present but off-axis: false lock, 59 of 60 min worst case. The sensor measures face, not presence."), whole=True, ms=40_000),
        beat("move-the-laptop", "The cure is on the desk", "The laptop is moved", ["laptop", "chair", "big-screen"], dict(
            novice="The cure costs nothing. Put the laptop where it can see at least the side of your face, and the yellow is gone. Or tell the program to stop watching while a big screen is connected.",
            standard="Moved next to the big screen, the camera sees the face from the side, and that is enough. There is also a setting that stops the detection while a monitor is connected.",
            expert="Reposition under 90°, or disable with external displays."), whole=True, ms=20_000),
        beat("switched-off", "What a nuisance costs", "Somebody has switched it off", ["optimizer", "lock", "morning", "afternoon"], dict(
            novice="At the next desk nobody moved anything. Somebody was locked out all morning and switched the thing off. The orange is back, all sixty minutes of it. On the first page you can choose your own wait and "
                   "see what it does to you and for you.",
            standard="The colleague at the next desk switched it off after one such morning, and all 60 open minutes are back. Under the map on the first page you can look for a wait that protects without being a "
                     "nuisance.",
            expert="False locks lead to opt-out; exposure returns to 60 min."), whole=True, ms=24_000),
    ],
)
