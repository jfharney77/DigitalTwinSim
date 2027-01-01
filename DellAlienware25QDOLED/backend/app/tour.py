"""The tour of the stretching button: what grows, what is gone, and why a runner is no easier to hit."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "wider-target-narrower-world"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short look at a button that makes everybody on the screen a third too fat, and at what goes missing.",
            standard="Eight stops with one button: what it makes wider, what it cuts off, and for whom that is a good trade.", expert="4:3 stretched on 16:9, with the FOV bill."),
    beats=[
        beat("a-screen-for-players", "A screen for one kind of game", "A small, very fast screen", ["panel", "card"], dict(
            novice="At the bottom is a screen for shooting games. It is small and draws 560 pictures every second. It is not in the shops yet. Above it is what the player could see in the game.",
            standard="The Alienware 25, a 24.5-inch monitor with 560 pictures a second, announced for early 2027. Below is its screen, above it the world of the game.",
            expert="AW2527HX: FHD, 560 Hz, announced."), ms=20_000),
        beat("the-strip", "The world as a strip", "The world, one square to a degree", ["world", "ahead"], dict(
            novice="The strip shows the world from left to right, one square for each degree. An opponent stands in the middle, in yellow.",
            standard="Each square of the strip is a degree. 106 of them fit on the screen in the normal shape. The opponent ahead is yellow.",
            expert="Strip: 106° horizontal, 1° cells."), whole=True, ms=20_000),
        beat("normal", "How it looks without the button", "The normal wide picture", ["world", "panel", "close"], dict(
            novice="This is the normal picture. Everything is on the screen. Up close, on the right, the opponent is six squares wide across the shoulders. Keep that number in mind.",
            standard="The normal picture shows all 106 degrees, and the opponent ahead is 60 dots wide: six squares in the close-up.",
            expert="16:9: 106°, 60 px target."), whole=True, ms=20_000),
        beat("black-bars", "Less world, and nothing for it", "The square shape, with black bars", ["world", "panel", "cut"], dict(
            novice="In the almost square shape the screen has black bars, and the strip has lost eight squares at each end. The opponent has not changed. Now there is a button that pulls this picture wide until the bars are gone.",
            standard="The 4:3 shape loses eight degrees at each side and gains nothing yet. The button will pull this picture over the bars.",
            expert="4:3 letterboxed: 90°, same px width. Next: stretch."), whole=True, ms=28_000,
             question=question(L, dict(novice="Pulling the picture wide makes an opponent a third wider. Now one of them runs across the screen. How much easier are they to hit than in the normal picture?",
                                       standard="Stretching makes a target a third wider. What does it do for one that runs across the screen?", expert="×1.33 width. Effect on a strafing target?"),
                               [(dict(novice="A third easier, because there is a third more to aim at", standard="A third easier to hit", expert="33% more dwell"), False),
                                (dict(novice="About the same, because they also cross the screen faster", standard="About the same as before", expert="Same dwell"), True),
                                (dict(novice="Harder, because the picture is blurred by the pulling", standard="Harder, because the picture is less sharp", expert="Worse, from scaling blur"), False)],
                               dict(novice="The whole picture was pulled, so the running was pulled too. A third wider and a third faster come to the same time.",
                                    standard="Width and speed grow by the same third, so the time over the aiming point stays the same.", expert="Both scale by 1.33; dwell is invariant."))),
        beat(SIGNATURE_STEP_ID, "A wider target in a narrower world", "The button: a third wider", ["button", "panel", "close", "world"], dict(
            novice="Here is the button. The bars are gone, and up close the opponent is now eight squares wide in place of six. For somebody who stands still, that is a third more to see. Now look at the strip at the top. The dark squares at both "
                   "ends are still dark. The picture was pulled wide, and the world was not. Both things come from the same press.",
            standard="The button fills the panel, and the target goes from six squares to eight. That is a real gain for the eye when somebody stands still or comes closer. The strip has not changed: eight degrees at each end are still dark. A wider "
                     "target and a narrower world are the same choice.",
            expert="60 to 80 px, 106° to 90°. One key, both effects."), whole=True, ms=36_000),
        beat("the-runner", "A runner takes the gain away", "The target runs, and the gain is gone", ["close", "speed", "under"], dict(
            novice="Now the opponent runs. A third wider, but also a third faster. The last block counts how long they cover one point: a fifth of a second, as without the button.",
            standard="The runner covers the aiming point for 0.20 seconds, exactly as in the normal picture. Here the extra width is only for the eye.",
            expert="0.20 s dwell, unchanged."), whole=True, ms=24_000),
        beat("at-the-door", "Who is not on the screen", "An opponent at the door", ["door", "world", "panel"], dict(
            novice="This is the price. Somebody stands at the door on the left, in orange on the strip. That spot is in the dark part. On the screen below there is nobody.",
            standard="The price is at the door: an opponent at 47 degrees, and a picture that ends at 45. The screen shows an empty room.",
            expert="47° against a 45° half-FOV: culled."), whole=True, ms=26_000),
        beat("the-choice", "One or the other", "The same door in the wide picture", ["door", "world", "panel"], dict(
            novice="Without the button the figure at the door is on the screen, in green, near the left edge. So it depends on the job. Who watches one spot may want the button. Who goes through doors should leave it alone.",
            standard="In the normal picture the same opponent is there, near the left edge. A player who holds one spot may take the wider target. One who goes in first needs the wider world.",
            expert="16:9 shows them. Pick by role."), whole=True, ms=24_000),
    ],
)
