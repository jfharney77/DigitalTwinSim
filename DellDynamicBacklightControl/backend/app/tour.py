"""The tour of the lamp: up to the picture that stays the same with half the light, and the window that spoils it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "same-picture-half-the-lamp"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A look behind a laptop's screen, to find out why it sometimes grows darker by itself.",
            standard="Seven stops behind a screen: a lamp, its shutters, a dark film and a white window.", expert="Backlight dimming on dark content, and its failure mode."),
    beats=[
        beat("lamp-and-shutters", "A lamp and a field of shutters", "A lamp behind, shutters in front", ["lamp", "shutters", "picture"], dict(
            novice="We are behind the screen of a laptop. On the left is its lamp. In front of it is a field of tiny shutters, a hundred of them here. What comes through makes the picture on the right.",
            standard="A lamp on the left, shutters in front of it, and the picture that comes of it. The lamp is one for the whole screen, and each point has its own shutter.",
            expert="Backlight, LC layer, image."), ms=20_000),
        beat("white-page", "Everything open", "A white page", ["shutters", "picture", "light"], dict(
            novice="A white page. All the shutters are wide open, and all of the light reaches you. The bar on the far right counts it: a hundred parts of a hundred.",
            standard="On a white page every shutter is wide open, and all 100 parts of the light arrive, as the bar on the right shows.",
            expert="Full white: 100 of 100 delivered."), whole=True, ms=18_000),
        beat("light-for-nothing", "Light for nothing", "A dark film, without the control", ["lamp", "shutters", "light"], dict(
            novice="Now a dark film, a moon over a mountain. The lamp burns as before. Most shutters are shut, and the blue ones are half open. The orange part of the bar is light that was made and swallowed again: eighty parts of a hundred. The battery paid "
                   "for all of it.",
            standard="A dark film. The lamp is at full, most shutters are closed, and the brightest are half open. 20 parts arrive, and 80 are swallowed.",
            expert="Dark content: 80% absorbed in the panel."), whole=True, ms=28_000,
             question=question(L, dict(novice="On your own laptop you go from a white page to a dark film, and the light of the screen sinks by itself. What is the most likely reason?",
                                       standard="Your screen's light sinks by itself whenever you go from a white page to a dark film. Why?", expert="Backlight drops on white-to-dark transitions. Likely cause?"),
                               [(dict(novice="A loose cable between the lid and the laptop", standard="A loose cable in the hinge", expert="Loose panel cable"), False),
                                (dict(novice="A worn lamp that no longer manages", standard="A worn lamp", expert="Aging backlight"), False),
                                (dict(novice="A function that saves power", standard="A power-saving function", expert="Content-adaptive dimming"), True)],
                               dict(novice="A loose cable or a worn lamp wouldn't care what is on the screen. This follows the picture, so something must be looking at the picture.",
                                    standard="A fault in a cable or lamp wouldn't follow the picture. This does.", expert="Content correlation rules out hardware faults."))),
        beat(SIGNATURE_STEP_ID, "The same picture with half the lamp", "The same film, with the control", ["lamp", "shutters", "picture", "light"], dict(
            novice="The same film, with the control on. Nothing in the picture is brighter than half, so the lamp has gone down to half. In the same moment the blue shutters opened wide and turned yellow. Two things changed, one against the other, and "
                   "the picture on the right is the same as before. The green part of the bar was never made. Your battery still has it.",
            standard="The lamp is at half, and the shutters in the bright places have opened from half to wide. The picture hasn't changed: 20 parts arrive, as before. 50 parts, in green, were never made.",
            expert="Backlight 50%, transmission doubled, same luminance, 50% of backlight power saved."), whole=True, ms=36_000),
        beat("gray-white", "White that comes out gray", "A small white window opens", ["picture", "brightest", "lamp"], dict(
            novice="A message pops up in the corner. It should be white. Its shutters are wide open, and more than open they can't be. With the lamp at half, it is only gray. The control has seen it and is about to act.",
            standard="A small window should be white and is gray. Its shutters are open as far as they go, and the lamp is still at half.",
            expert="White clipped at 50% until the backlight follows."), whole=True),
        beat("all-of-it-gone", "All of it gone for one small window", "The lamp has caught up", ["lamp", "picture", "light", "brightest"], dict(
            novice="The lamp is back at full, and the window is white. But there is only one lamp, so it had to rise for the whole screen, and the green part of the bar is gone. When this happens again and again, the screen seems to breathe. It isn't broken. "
                   "On an evening of dark films leave the control on. If you work with black and white side by side, look for the switch.",
            standard="White is white again, and nothing is saved any more, for 5% of the screen. White beside black makes the lamp go up and down, and people take it for a fault. Dell advises leaving the control on. Some models have a switch in the "
                     "BIOS for those who can't stand it.",
            expert="Any white pixel costs the full backlight. Mixed content pumps; disable in BIOS where offered."), whole=True, ms=30_000),
    ],
)
