"""What there is to choose around a call at a desk, and who pays for each choice."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("device", "What you talk into", "Decides who hears the caller.", "A loudspeaker is heard by everybody near it", ["speaker", "microphone"],
             option("sb725", "The SB725 bar", "Nothing to wear.", "The caller hears only voices. So does the room, and it hears both of them."),
             option("plain-headset", "A plain headset", "The caller's voice stays in your ears.", "The caller may hear the radio."),
             option("quiet-headset", "A headset that also cancels noise", "Both sides are looked after.", "You have to wear it.")),
    category("room", "Where you sit", "Matters more than the device.", "A door does what no program can", ["door", "near", "far"],
             option("own-room", "A room with a door", "What a reviewer recommends for the bar.", "It costs a room."),
             option("open-plan", "An open office", "Speech loses about 5 dB with each doubling of the distance.", "Four of twelve colleagues follow both sides in this story.")),
    category("loudness", "How loud the bar is", "At your ear, half a meter away.", "It can go to 90 dB", ["speaker", "middle"],
             option("conversation", "As loud as a conversation", "About 65 dB.", "Carries as far as your own voice."),
             option("turned-up", "Turned up", "For a caller with a soft voice.", "6 dB more carries more than twice as far."),
             option("turned-down", "Turned down, chair closer", "Half the distance is worth 6 dB.", "The cheapest thing you can do for your neighbors.")),
    category("monitor", "What it hangs on", "It holds by magnets.", "Only on monitors that Dell lists", ["desk"],
             option("listed-monitor", "A Dell monitor on the list", "The bar clicks on under the screen.", "More than 50 models, says Dell."),
             option("other-monitor", "Another monitor", "Nothing for the magnets to hold.", "Look for a place on the desk, or for another speaker.")),
    category("talk", "What is said", "A program can't make it private.", "Everybody in reach hears it", ["desk", "near"],
             option("ordinary-talk", "Ordinary work talk", "At worst it is annoying.", "Neighbors lose their train of thought."),
             option("private-talk", "Salaries, health, a customer's name", "Must not leave the desk.", "Take a room, whatever the device.")),
    category("sorting", "What the program holds back", "Noise, and not voices.", "A colleague's voice is a voice too", ["program", "radio"],
             option("noise-only", "Music, keys, fans", "Gone from the call in a reviewer's test.", "In both directions, says Dell."),
             option("other-voices", "A colleague talking beside you", "Not heard in the same test.", "One test with one caller. Try it at your own desk.")),
]
