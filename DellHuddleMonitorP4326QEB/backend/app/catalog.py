"""What there is to choose around a huddle monitor, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("seats", "Where people sit", "The choice that decides who is heard.", "3 m to the microphones, 1.5 m is best", ["left-1", "right-1", "left-5", "right-5", "head"],
             option("within-three", "Everybody within 3 m", "What the monitor is made for.", "Someone has to sit in the front chairs, close to the edge of the picture."),
             option("far-end", "Some at the far end", "As people like to sit.", "They are seen, and Dell promises nothing about how they are heard.")),
    category("framing", "Who chooses the picture", "The camera can enlarge up to 4 times.", "A larger picture is a narrower one", ["camera", "zoom"],
             option("group-framing", "The framing program", "Keeps the group in the middle.", "Finds up to 10 people, up to 3 m away."),
             option("by-hand", "Zoom by hand", "Any size up to 4 times.", "People in the front chairs can fall out of the picture."),
             option("full-view", "The full view", "Shows every chair.", "People at the back stay small.")),
    category("microphone", "Which microphone", "A meeting program uses one at a time.", "The built-in ones need a USB cable to the laptop", ["mics", "sound"],
             option("built-in", "The four in the monitor", "Nothing on the table.", "Tested to 3 m."),
             option("table-speakerphone", "A speakerphone on the table", "Close to everybody at a long table.", "One more device to charge or to plug in, and to choose in the meeting program.")),
    category("cable", "Cable to the laptop", "What the room needs plugged in.", "The microphones need USB", ["usb"],
             option("usb-c", "One USB-C cable", "Picture, sound, microphones, network and up to 100 W.", "The laptop's USB-C socket has to carry a picture."),
             option("hdmi-usb", "HDMI and a USB cable", "For older laptops.", "Without the USB cable there is no camera and no microphone.")),
    category("shutter", "Camera shutter", "A small slider at the camera.", "It covers the camera only", ["camera", "mics"],
             option("shutter-open", "Open", "For calls.", "A light shows when the camera is in use."),
             option("shutter-closed", "Closed", "Between meetings.", "The microphones have a mute of their own.")),
    category("room", "Size of the room", "The monitor is sold for small rooms.", "Dell gives no number of people", ["table"],
             option("room-for-four", "A room for four or five", "Everybody sits within 3 m anyway.", "Nothing to think about."),
             option("room-for-eight", "A room for eight, long table", "The far end lies beyond 3 m.", "Plan a microphone for the table, or a shorter table.")),
]
