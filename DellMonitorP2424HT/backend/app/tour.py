"""The monitor's tour: two roads, one of them forgotten, and the day they end at different computers."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-way-out"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along the two roads of a touch monitor, one for the picture and one for your finger.", standard="Six stops with a touch monitor and two computers, asking after each tap who felt it.", expert="P2424HT: video source against USB host."),
    beats=[
        beat("two-sheets", "Two sheets", "Two sheets behind one glass", ["panel", "glass"], dict(
            novice="This is a monitor that you can touch, taken apart. The left sheet makes the picture. The right sheet feels your finger. In the real monitor they lie on top of each other, and neither knows that the other one is there.",
            standard="The P2424HT, with its two layers side by side. The left one makes the picture, and the right one feels the finger. Nothing connects them inside the monitor.", expert="Panel and digitiser, no internal link."), ms=20_000),
        beat("a-perfect-picture", "A perfect picture and no reaction", "The PC on HDMI alone", ["pc", "hdmi", "panel", "nobody"], dict(
            novice="The computer on the left is connected by HDMI. Follow the yellow line: the picture arrives. Now look for a blue line that leaves the glass. There is none, so twenty taps end up at the top left, felt by nobody.",
            standard="With HDMI alone the yellow road is complete. No blue one leaves the glass, so all twenty taps are lost. The monitor is fine, and a cable is missing.", expert="HDMI only: video yes, HID no."), whole=True, ms=22_000),
        beat("the-second-cable", "The cable that was in the box", "A second cable from the same PC", ["cable", "usb-c", "pc"], dict(
            novice="The second cable is plugged in, and the blue road is there: out of the glass, through the USB-C port and back to the same computer. The picture hasn't changed at all, and now every tap arrives.",
            standard="A USB cable to the same PC completes the blue road. The picture is the same as before, and the PC feels every tap.", expert="Upstream USB added: 20 of 20."), whole=True, ms=20_000),
        beat("one-cable", "One cable hides it", "A laptop on one cable", ["right", "usb-c"], dict(
            novice="A laptop needs only one cable. Yellow goes in and blue comes out beside it, and the laptop is charged as well. Tomorrow the computer on the left will be back on the screen by HDMI, and the laptop will stay plugged in, just to be charged.",
            standard="One USB-C cable carries both roads and up to 90 W for the laptop. Tomorrow the PC is back on the screen by HDMI, and the laptop stays on this port to charge.", expert="Alt Mode, USB and PD on one cable. Next: HDMI video with the laptop still on USB-C."), whole=True, ms=24_000,
             question=question(L, dict(novice="The screen shows the PC, and the laptop is only charging from the monitor. You tap a button on the screen. Which one feels it?", standard="The PC is on the screen by HDMI and the laptop charges on the USB-C port. Who feels a tap?", expert="HDMI video, laptop on upstream: HID host?"),
                               [(dict(novice="The PC, because that is what you see", standard="The PC", expert="PC"), False),
                                (dict(novice="The laptop, although you can't see it", standard="The laptop", expert="Laptop"), True),
                                (dict(novice="Both of them at the same time", standard="Both of them", expert="Both"), False)],
                               dict(novice="Your finger can leave the monitor only through the USB-C port, and the laptop is plugged in there.", standard="Touch leaves by the USB-C port, whatever the screen shows. The laptop is on that port.", expert="HID follows the upstream port."))),
        beat(SIGNATURE_STEP_ID, "One way out", "The PC shows and the laptop charges", ["pc", "right", "usb-c", "glass"], dict(
            novice="Follow the two colours. Yellow comes from the left: you see the PC. Blue goes to the right: the laptop feels your finger. There are three sockets for a picture to come in and only one for a finger to go out, and the laptop has taken that one for its power. You press a button on one computer, and the other one gets the tap. "
                   "We worked this out from the sockets. Dell's guide doesn't mention it, so try it yourself before you rely on it.",
            standard="The yellow road starts at the PC and the blue one ends at the laptop. Three ports take a picture in, one lets a finger out, and the laptop holds that one for its 90 W. All twenty taps go to a computer that isn't on the screen. This is worked out from the ports and not described by Dell, so try it before you rely on it.",
            expert="Three video inputs, one upstream. The charging laptop owns the upstream, so it owns touch. Inferred from the port map."), whole=True, ms=38_000),
        beat("nobody-listens", "The right cable, and nobody listens", "An Android tablet on the good cable", ["right", "nobody"], dict(
            novice="Even one complete cable isn't always enough. An Android tablet doesn't listen to this monitor, and neither does an iPad. So before you buy, ask two things: where does the USB-C cable end, and does that machine run Windows, macOS or Linux?",
            standard="The cable is complete, and Android isn't on Dell's list, nor are iOS and iPadOS. Two questions decide everything: which computer is on the USB-C port, and does its system understand touch. Try other pairs under the map on the first page.",
            expert="Unsupported OS: 0 of 20. Check the upstream host and its OS."), whole=True, ms=26_000),
    ],
)
