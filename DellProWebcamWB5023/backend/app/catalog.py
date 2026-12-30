"""What there is to choose around a WB5023, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "Size of the picture", "What the camera is asked for, or what the call sends.", "The larger the frame, the less room there is to zoom", ["frame", "sensor"],
             option("full-hd", "1,920 × 1,080", "What most calls send at best.", "Free zoom up to 1.33 times. Also comes at 60 a second."),
             option("two-k", "2,560 × 1,440", "All the camera has, at up to 30 a second.", "Any zoom at all makes pixels up."),
             option("small-hd", "1,280 × 720", "What a call falls back to on a weak line.", "Free zoom up to 2 times, because so little is sent.")),
    category("framing", "Who keeps you in the picture", "The setting this twin is about.", "One person, within 2 m, and a few seconds behind", ["zoom", "cut", "software"],
             option("auto", "Auto framing", "The camera follows your face.", "It may drift when you look down or sit too far away."),
             option("by-hand", "Zoom by hand", "Up to 4 times in Dell's program.", "Stays where you put it, and gets soft past 1.33."),
             option("no-zoom", "No zoom, move the camera", "The clip tilts and there is a tripod thread.", "Every pixel is real at any distance.")),
    category("view", "Field of view", "How much of the room is in the picture.", "78 or 65 degrees", ["lens", "sensor"],
             option("wide", "78 degrees", "The whole of what the lens sees.", "Shows the shelf and the door as well."),
             option("narrow", "65 degrees", "Closer around one person.", "1.27 times narrower. If this is done by cutting, it uses up most of the free zoom.")),
    category("light", "Light", "A dark room makes any cut look worse.", "HDR only at 24 or 30 a second", ["sensor", "lens"],
             option("hdr", "HDR on", "Helps when there is a window behind you.", "Not available at 60 a second."),
             option("lamp", "A lamp in front of you", "The cheapest improvement there is.", "It also helps the camera find your eyes.")),
    category("mounting", "Where it sits", "Distance does what zoom only pretends to do.", "The cable is 1.5 m long", ["clip", "cable"],
             option("on-screen", "On top of the screen", "The usual place.", "At a normal desk your face takes up a small part of the picture."),
             option("on-tripod", "On a tripod, closer", "Half the distance is as good as a real 2 times zoom.", "The tripod is not included.")),
    category("model", "This camera or a larger picture", "More points mean more room for cutting.", "Free zoom is the camera's height over the call's height", ["sensor"],
             option("wb5023", "WB5023", "2,560 × 1,440 for $119.99.", "1.33 times free on a Full HD call."),
             option("four-k", "A 4K webcam", "3,840 × 2,160, such as Dell's WB7022.", "2 times free on a Full HD call. It needs a faster USB socket.")),
]
