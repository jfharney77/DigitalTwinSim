"""What there is to choose around a WB526, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("direction", "Where it looks", "The choice this twin is about.", "One lens, so one place at a time", ["camera", "tilt", "person", "paper"],
             option("level", "Level, at you", "The ordinary call.", "Nobody sees what is on the desk."),
             option("tipped", "Tipped down, at the desk", "From about 60 degrees.", "The paper lies still and is easy to point at. You are out of the picture.")),
    category("straightening", "Pulling the sheet straight", "Done by Dell's program.", "It needs the program on the PC, and new corners each time the sheet moves", ["software", "others-see"],
             option("four-corners", "Mark the four corners", "Set once, then it holds.", "Move the sheet and it has to be done again."),
             option("as-it-is", "Send it slanted", "No program needed.", "Perfectly good for a quick look. The others read it at a slant.")),
    category("closeness", "How much of the picture the sheet fills", "The only thing that makes print clearer.", "Whatever isn't measured can't be put back", ["measured", "camera-sees"],
             option("move-closer", "Bring the sheet towards the monitor", "More of the 3.7 million points fall on it.", "Do this before you set the corners."),
             option("turn-round", "Put the small print at the near edge", "Twice the points of the far edge.", "The near edge is where the camera sees most."),
             option("send-the-file", "Share the file", "If the sheet exists on a computer.", "Sharper than any camera, and nobody has to tip anything.")),
    category("second-eye", "A second camera", "For showing yourself and the paper.", "Most call programs show one camera at a time from each person", ["person"],
             option("laptop-camera", "The one in the laptop's lid", "It costs nothing.", "Join the call twice, or change cameras as you go."),
             option("no-second", "None", "One camera does both in turn.", "The others see you or the paper.")),
    category("model", "Which webcam", "Two new ones can do this.", "Both need Dell's program for it", ["camera"],
             option("pro-5", "Pro 5 Webcam 2K, WB526", "$119.99.", "3.7 million points in the picture."),
             option("pro-7", "Pro 7 Webcam 4K", "Document View as well.", "More than twice the points, and so more of the far edge.")),
    category("cable", "The cable", "It is fixed to the camera.", "A tug can move the picture and spoil the corners", ["camera", "tilt"],
             option("tie-it", "Tie it to the monitor", "One minute of work.", "Reviewers found that the stiff cable moves the camera."),
             option("leave-it", "Let it hang", "Nothing to do.", "Check the picture before each sheet.")),
]
