"""The huddle monitor's tour: up to the moment the picture gets larger and the sound doesn't."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "larger-is-not-louder"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A meeting with eight people in the room and others far away. Watch what reaches the others.", standard="Seven stops in a meeting room, to compare how far a camera and a microphone reach.",
            expert="P4326QEB: camera coverage against mic range."),
    beats=[
        beat("the-room", "A room from above", "A screen with eyes and ears", ["monitor", "camera", "mics"], dict(
            novice="You are looking down into a small meeting room. The tall block is a large screen at the end of the table. It has a camera, four microphones and two loudspeakers inside. On the left is what the people at the other end of the call get.",
            standard="A meeting room from above, with the P4326QEB at the end of the table. Camera, microphones and loudspeakers are inside it. On the left is what the far end gets.", expert="Plan view, P4326QEB at the table end, far end on the left."), ms=22_000),
        beat("two-reaches", "Two bars, two lengths", "How far each of them reaches", ["camera-reach", "mic-reach"], dict(
            novice="These two bars show how far the camera and the microphones reach, on the same scale as the chairs. The camera sees to the back wall. The microphones were tested to three metres.",
            standard="The camera covers every chair. The microphones were tested to 3 m, and the bar ends a little before the last chairs.", expert="Camera: whole room. Mics: 3 m tested."), whole=True, ms=21_000),
        beat("five-people", "Five people, and all is well", "Three more, all within three metres", ["left-2", "right-2", "left-3", "right-3", "left-4", "picture", "sound"], dict(
            novice="Five people are here. All of them sit within three metres of the screen. The others see five people and hear five people. For a group like this the screen was made.",
            standard="Five people within 3 m. The far end sees five and hears five.", expert="Five in frame, five in range."), whole=True, ms=20_000),
        beat("three-at-the-back", "Three at the far end", "The last three take the far end", ["left-5", "right-5", "head", "picture", "sound"], dict(
            novice="Now three more sit at the far end of the table. They are in the picture, but small, and they are farther from the microphones than Dell has tested. In a moment the camera's program will make the picture twice as large.",
            standard="Three people sit beyond 3 m. The far end sees them small. The camera's framing program is about to enlarge the picture to twice the size.", expert="Three beyond range. Framing about to go to 2x."), whole=True, ms=26_000,
             question=question(L, dict(novice="The picture is made twice as large, so the three at the back can be seen well. What happens to their voices?",
                                       standard="The picture is enlarged 2 times. What becomes of the voices of the three at the back?", expert="2x framing. Effect on the far talkers' audio?"),
                               [(dict(novice="They get louder too, because the three are now closer", standard="They get louder with it", expert="Gain follows zoom"), False),
                                (dict(novice="They stay just as they were", standard="They stay as they were", expert="No change"), True),
                                (dict(novice="They get weaker, because the picture needs more of the cable", standard="They get weaker", expert="Audio loses bandwidth"), False)],
                               dict(novice="Only the picture was made larger. The people and the microphones are where they were.", standard="Zooming cuts out and enlarges a part of the picture. The distance to the microphones is the same.",
                                    expert="Digital crop only; acoustic path unchanged."))),
        beat(SIGNATURE_STEP_ID, "Larger is not louder", "The picture gets larger", ["picture", "sound", "zoom", "left-5", "right-5", "head"], dict(
            novice="Look at the two boxes on the left. The picture is twice as large, and all eight faces are in it. Below, the sound is the same as before: five people close enough and three too far away. The people on the other side now see eight faces "
                   "well. Nothing tells them why three of these are hard to follow.",
            standard="The picture is enlarged 2 times and shows all eight. The sound box has not changed: five within 3 m, three beyond. The three at the back now look about 2 m away, and the microphones still have 3.7 to 4.2 m to bridge. The picture "
                     "hides the problem.",
            expert="Apparent distance halves, mic distance doesn't: 8 in frame, 5 in range, as before. The better the framing, the less visible the fault."), whole=True, ms=36_000),
        beat("chairs-forward", "What does help", "The chairs move forward", ["left-1", "right-1", "right-4", "camera-reach"], dict(
            novice="The three come forward to the empty chairs. Now all eight are close enough. Two of them sit right in front of the screen, near the edge of the picture.",
            standard="Moving three people brings all eight within 3 m. Two sit about 50 degrees to the side, near the edge of the picture at its full width.", expert="Reseated: eight in range, front pair at 50°."), whole=True, ms=22_000),
        beat("the-price", "And what it costs", "Now nobody may zoom", ["left-1", "right-1", "zoom"], dict(
            novice="Now somebody zooms in, and the two in front are gone from the picture. So a long table with eight people is more than this screen is made for. A small microphone in the middle of the table solves it, and then everybody can sit where they like.",
            standard="With the front chairs taken, zooming cuts off two people. For eight at a long table, put a speakerphone on the table and leave the zoom to the camera. For four or five people the monitor is enough.",
            expert="Zoom now costs two heads. Eight at 3.4 m of table: add a table mic."), whole=True, ms=27_000),
    ],
)
