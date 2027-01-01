"""The monitor's tour: up to the step where a guess two beats too long draws two bands on the screen."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "where-a-pixel-begins"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through an ordinary monitor, to find out what is missing on the old blue cable.",
            standard="Seven stops through the E2426H and its VGA socket, where the monitor has to find out for itself where a point begins.", expert="E2426H: sampling an analog input."),
    beats=[
        beat("three-sockets", "Three sockets, two centuries", "Three sockets on the back", ["displayport", "hdmi", "vga"], dict(
            novice="This is a monitor seen from behind and from the front at once. On the left are its sockets, on the right is the screen. Two sockets are modern. The blue one is from the last "
                   "century, and many machines in workshops and hospitals still depend on it.",
            standard="The E2426H, with its three inputs on the left and the screen on the right. DisplayPort and HDMI are digital. VGA dates from 1987 and is still there for machines that have "
                     "nothing else.",
            expert="E2426H inputs: two digital, one analog."), ms=22_000),
        beat("one-line", "One line, 1,920 points", "A picture is sent line by line", ["glass", "screen"], dict(
            novice="Pictures travel line by line. The strip at the bottom is a magnifying glass over twelve points of one line. Blue means that the signal holds still. The dark slits are the short "
                   "moments in which it changes from one point to the next.",
            standard="Each line carries 1,920 points in 2,200 beats of a clock. The strip enlarges twelve of them: settled in blue, changing in the dark slits.",
            expert="2,200 clocks a line, 1,920 active. Strip: settled against transition."), whole=True),
        beat("numbers", "With a number for each point", "DisplayPort: every point has a number", ["pc", "displayport", "screen"], dict(
            novice="Over a modern cable each point comes as a number, and the picture is perfect. Now someone takes the blue cable instead. It carries only the wave, and the monitor has to count the "
                   "beats in a line by itself. There are 2,200. It counts 2,202.",
            standard="Over DisplayPort nothing has to be guessed. Next comes the blue cable, which says nothing about points. The monitor has to count the beats itself. A line has 2,200, and it "
                     "decides on 2,202.",
            expert="Digital is framed. Next: VGA, with a sampling clock of 2,202 against 2,200."), whole=True, ms=28_000,
             question=question(L, dict(novice="The monitor counts 2,202 beats where there are 2,200. What will you see?", standard="A count of 2,202 for 2,200: what does the picture look like?",
                                       expert="Clock at +2: which artefact?"),
                               [(dict(novice="The whole picture is a little blurred, the same everywhere", standard="A little blurred everywhere", expert="Uniform softness"), False),
                                (dict(novice="Sharp in most places, with two upright bands of blur", standard="Sharp, with two upright bands of blur", expert="Two vertical bands"), True),
                                (dict(novice="Perfectly sharp, and two points narrower than it should be", standard="Sharp, and two points narrower", expert="Two pixels narrower, sharp"), False)],
                               dict(novice="Each cut comes a hair too early compared with the last. It drifts into the change between two points and out again, twice across the screen.",
                                    standard="The cut drifts by one point in every 1,101, so it passes through the change between points about twice on the way across.",
                                    expert="Two slips a line, each crossing one transition."))),
        beat(SIGNATURE_STEP_ID, "Where does a point begin?", "The blue cable, and a guess two too long", ["vga", "clock", "glass", "screen"], dict(
            novice="Follow the small marks in the lower row of the glass. At first they sit in the blue. A little further right they have slipped into the dark, and turn orange. Then they come out again "
                   "and later slip in once more. Above, on the screen, those are the two orange bands. Nobody told the monitor where a point begins, and a mistake of one in a thousand is "
                   "enough.",
            standard="Look at the marks in the lower row. They drift from the settled part into the change, out again and in again. Each time a band of the screen goes soft: 552 of 1,920 points. The "
                     "cable never said where a point begins, and an error of one in 1,100 shows.",
            expert="Sample instants walk through the transition twice: 552 soft pixels from a 0.09% clock error."), whole=True, ms=38_000),
        beat("wrong-moment", "The other mistake", "The count is right, the moment is wrong", ["clock", "moment", "glass", "screen"], dict(
            novice="Here the count is right, and nothing drifts. But every mark sits in the dark, because the cut comes half a point late. That is the second mistake one can make, and it looks "
                   "different: no bands, and nothing sharp at all.",
            standard="With the count right, all cuts fall at the same place in their points. Here that place is wrong. The blur is even, so bands mean the clock and even blur means the phase.",
            expert="Clock right, phase off: uniform. Bands: clock. Even blur: phase."), whole=True),
        beat("a-dark-photo", "A button that needs help", "Auto Adjust over a dark photograph", ["pc", "auto", "screen"], dict(
            novice="The monitor can look for the right cut by itself. It has to have something sharp to look at, though. Over a dark photograph it finds nothing, and people conclude that the "
                   "button is broken.",
            standard="Auto Adjust looks for the sharpest edges. A dark photograph has none, so the picture stays as it is.",
            expert="Auto-tune fails without edges."), whole=True, ms=20_000),
        beat("black-on-white", "Clean, until the next change", "Auto Adjust over black text", ["pc", "auto", "screen"], dict(
            novice="Over a page of black text it works at once. That is the price of the blue cable: this has to be done again for every new computer and every new picture size, and it runs at half "
                   "the speed. If your computer has a modern socket, use that one.",
            standard="Over black text it finds the cut, and every point is clean. It has to be done again for each source and each resolution, and VGA stops at 60 pictures a second where the "
                     "digital sockets reach 120. Use it when nothing else fits.",
            expert="Locks on text. Redo per source and mode; 60 Hz cap. VGA is the last resort."), whole=True),
    ],
)
