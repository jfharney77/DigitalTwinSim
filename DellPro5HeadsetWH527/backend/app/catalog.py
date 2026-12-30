"""What there is to choose around a WH527, and what each choice does about noise."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("headset", "Which headset", "Dell's office headsets announced together.", "Prices from Dell's announcement", ["cup", "cable"],
             option("wh527", "Pro 5 Wired ANC (WH527)", "$99.99, cancels noise, no battery.", "For a desk. Never needs charging and can't leave the cable."),
             option("wh327", "Pro 3 Wired (WH327)", "$64.99, with no cancelling mentioned.", "Enough where the room is quiet or only high sounds disturb."),
             option("wl527", "Pro 5 Wireless ANC (WL527)", "$229.99, up to 95 hours on a charge.", "Cancelling that adapts, and no cable.")),
    category("cancelling", "Noise cancelling", "The button on the cable.", "Works on low, steady sounds", ["mic-outside", "mic-inside", "chip", "speaker"],
             option("anc-on", "On", "Quiets the four lowest bands.", "The voice next to you then stands out more, because the hum that covered it is gone."),
             option("anc-off", "Off", "Only the cushion works.", "Useful when you want to hear the room.")),
    category("cushion-fit", "Cushions", "The part that blocks high sounds.", "A gap at the edge lets everything in", ["cushion"],
             option("cushion-good", "Fresh and snug", "Keeps the two highest bands out.", "Glasses and hair open small gaps."),
             option("cushion-worn", "Worn", "Blocks less.", "Dell says the cushions can be replaced.")),
    category("cover", "Something to fill the gap", "What helps against a voice.", "Uses the speaker you already have", ["sound-in", "speaker"],
             option("music", "Quiet music without words", "Covers 1 and 2 kHz.", "Often works better against talk than any cancelling."),
             option("silence", "Nothing", "The gap stays open.", "Fine beside a fan. Poor beside a phone.")),
    category("room", "The room itself", "Sometimes the better place to spend the money.", "Needs somebody else to agree", ["sound-out"],
             option("closed-door", "A closed door or a booth", "Takes off speech bands too.", "The only thing here that does so without adding sound."),
             option("open-plan", "An open office", "Voices all day.", "The hardest case for this headset.")),
    category("your-voice", "The microphone for the other side", "Noise removed for the person you talk to.", "Has no effect on what you hear", ["arm-mic", "buttons"],
             option("arm-down", "Arm down", "Your voice, without most of the office.", "Works by other means than the quiet at your ear."),
             option("arm-up", "Arm up", "Mutes the microphone.", "Quicker than looking for the button.")),
]
