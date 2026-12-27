"""Use-case sheets for the EB525 earbuds twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The four people are representative, not reported
deployments. Every outcome is Dell's stated figure, a count from the twin's
trace, or a labelled estimate from ``radio.py``."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem
from .radio_page import CALL_TURN, HOP_CALL_TURN, MUSIC_TURN

USE_CASES: list[UseCase] = [
    UseCase(
        id="open-plan-calls",
        title="Calls from an open-plan desk",
        summary=(
            "Someone who spends the day on Teams calls with colleagues "
            "talking on every side. The certification the product leads with."
        ),
        narrative=[
            L(
                novice=(
                    "In an open office the hard part of a call is not what "
                    "you hear. It is what the other person hears: your "
                    "voice mixed with everyone talking around you. Dell "
                    "says these are the first earbuds certified by "
                    "Microsoft for Teams in an open office, and describes "
                    "that test as the strictest one for how well the "
                    "microphone removes nearby conversation. In the twin, "
                    "that work is the block on the way out, from the "
                    "microphones to the laptop, and it is lit only while a "
                    "call is live."
                ),
                standard=(
                    "In an open office the call's problem is the uplink: "
                    "the far end hears the room. Dell calls these the "
                    "first Microsoft Teams Open Office certified earbuds "
                    "and describes that qualification as the strictest "
                    "test of how the microphone suppresses surrounding "
                    "conversation. The twin draws that as the uplink "
                    "block, lit only while a call is live."
                ),
                expert=(
                    "Open office: the uplink is the problem. Teams Open "
                    "Office certified (Dell). Uplink block lit only in a "
                    "call."
                ),
            ),
            L(
                novice=(
                    "The call reaches the earbuds through the USB-C "
                    "receiver in the laptop. Dell's guide recommends that "
                    "for a computer, and gives a reason anyone on calls "
                    "will recognise: over ordinary Bluetooth the mute "
                    "control on the earbuds and the mute button in the "
                    "computer can disagree. Noise cancelling keeps the "
                    "room out of the wearer's ears, and a two second pinch "
                    "switches to transparency when a colleague needs a "
                    "word."
                ),
                standard=(
                    "The call runs through the USB-C receiver, the mode "
                    "Dell's guide recommends on a computer; the guide "
                    "notes that the earbuds' mute button does not sync "
                    "with the system over Bluetooth. Adaptive ANC handles "
                    "the downlink side, and a two-second pinch and hold "
                    "moves to transparency for a colleague at the desk."
                ),
                expert=(
                    "Receiver path for calls (mute sync). ANC for the "
                    "downlink; pinch and hold for transparency."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="certifications", option_id="teams-open-office", qty=1,
                        rationale="The certification is about the microphone in exactly this room."),
            UseCaseItem(category_id="microphone", option_id="ai-microphone", qty=1,
                        rationale="Filters what the far end hears."),
            UseCaseItem(category_id="radio", option_id="usb-c-receiver", qty=1,
                        rationale="Dell's recommended mode on a computer; the mute button stays in sync."),
            UseCaseItem(category_id="listening", option_id="adaptive-anc", qty=1,
                        rationale="Keeps the room out of the wearer's ears."),
            UseCaseItem(category_id="listening", option_id="transparency", qty=1,
                        rationale="A colleague at the desk, without taking an earbud out."),
        ],
        outcomes=[
            Stat(label="Call path in the trace", value="Laptop, through the receiver"),
            Stat(label="Uplink open", value="Only while the call is live"),
            Stat(label="Talk time, earbuds alone (Dell)", value="Up to 5 h"),
        ],
    ),
    UseCase(
        id="phone-and-laptop",
        title="A hybrid worker between phone and laptop",
        summary=(
            "Music on the phone, meetings on the laptop, one pair of "
            "earbuds. The day this twin plays."
        ),
        narrative=[
            L(
                novice=(
                    "This person listens to music from a phone and takes "
                    "meetings on a laptop, and does not want to reconnect "
                    "the earbuds each time. Dell says the earbuds can be "
                    "connected to two devices at once, so both stay linked "
                    "all day: the laptop through the receiver and the "
                    "phone over Bluetooth. Other devices, such as a desk "
                    "PC or a tablet at home, can stay on the remembered "
                    "list, which Dell says holds up to eight, without "
                    "being connected."
                ),
                standard=(
                    "Music from the phone, meetings on the laptop, no "
                    "reconnecting. Dell states two simultaneous "
                    "connections, which the trace fills with the laptop on "
                    "the receiver and the phone on Bluetooth. A desk PC "
                    "and two devices at home stay in the pairing list, "
                    "which Dell says holds up to eight, with no link."
                ),
                expert=(
                    "Two links held all day (Dell's limit): receiver and "
                    "Bluetooth. Three more hosts paired, unlinked."
                ),
            ),
            L(
                novice=(
                    "The moment that matters is when a call rings on the "
                    "laptop during a song. The earbuds cannot play both. "
                    "In this twin the call takes over, the song is paused, "
                    "and when the call ends the song comes back. That "
                    "order is the twin's own rule. Dell does not publish "
                    "how the earbuds decide, so treat it as a clear "
                    "example of the problem, not a promise about the "
                    "product."
                ),
                standard=(
                    "The moment that matters is a call ringing on the "
                    "laptop during the phone's music. One host can be "
                    "heard. In the twin the call takes the audio, the "
                    "phone is paused, and the music resumes when the call "
                    "ends. That order is the twin's model; Dell publishes "
                    "no arbitration rule."
                ),
                expert=(
                    "Call preempts media, media resumes after. The twin's "
                    "model; Dell's order is unpublished."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="hosts", option_id="connected-two", qty=1,
                        rationale="Laptop and phone both hold a link all day."),
            UseCaseItem(category_id="hosts", option_id="paired-eight", qty=1,
                        rationale="Five devices remembered, three places spare."),
            UseCaseItem(category_id="hosts", option_id="heard-one", qty=1,
                        rationale="The call and the music are never mixed."),
            UseCaseItem(category_id="radio", option_id="usb-c-receiver", qty=1,
                        rationale="The laptop's path."),
            UseCaseItem(category_id="radio", option_id="bluetooth-53", qty=1,
                        rationale="The phone's path."),
        ],
        outcomes=[
            Stat(label="Paired in the trace", value="5 of Dell's 8"),
            Stat(label="Connected in the trace", value="2 of Dell's 2"),
            Stat(label="Heard at once, at most", value="1"),
            Stat(label="What the switch costs", value="The phone's music is paused"),
        ],
    ),
    UseCase(
        id="it-fleet",
        title="An IT admin keeping a fleet current",
        summary=(
            "Hundreds of pairs across a company, and one person "
            "responsible for their firmware and settings."
        ),
        narrative=[
            L(
                novice=(
                    "Earbuds contain software, called firmware, and it "
                    "gets updates like any other software. For one person, "
                    "Dell says the update comes through a Windows program, "
                    "Dell Display and Peripheral Manager, or through the "
                    "Dell Audio app on a phone. The same program is where "
                    "the pinch controls and the sound presets are set. The "
                    "receiver has its own firmware, updated separately."
                ),
                standard=(
                    "Firmware reaches a pair of earbuds through Dell "
                    "Display and Peripheral Manager on Windows or the Dell "
                    "Audio app, per Dell's guide; the same application "
                    "sets controls, equaliser presets, sidetone and "
                    "adaptive ANC. The receiver's firmware is updated "
                    "separately."
                ),
                expert=(
                    "Firmware by DDPM (Windows) or Dell Audio. Receiver "
                    "firmware is separate."
                ),
            ),
            L(
                novice=(
                    "For a whole company, Dell points to a cloud service "
                    "called the Dell Device Management Console, which it "
                    "says manages Dell peripherals at scale, and to "
                    "command line features of the Windows program for "
                    "scripting. This twin shows the management block and "
                    "what Dell says it does. It does not invent fleet "
                    "sizes, update times or success rates, because Dell "
                    "publishes none for this product."
                ),
                standard=(
                    "For a fleet Dell points to the cloud-based Dell "
                    "Device Management Console and to command line "
                    "features of Dell Display and Peripheral Manager. The "
                    "twin draws the management block and states Dell's "
                    "description; it carries no fleet numbers, because "
                    "none are published."
                ),
                expert=(
                    "Fleet: Dell Device Management Console, DDPM command "
                    "line. No fleet figures published or shown."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="management", option_id="ddpm", qty=1,
                        rationale="Per-user settings and firmware on Windows."),
            UseCaseItem(category_id="management", option_id="device-management-console", qty=1,
                        rationale="Dell's console for the fleet."),
            UseCaseItem(category_id="management", option_id="dell-audio", qty=1,
                        rationale="The update path for people without a Windows PC."),
            UseCaseItem(category_id="published", option_id="not-published", qty=1,
                        rationale="What an admin should not expect a number for."),
        ],
        outcomes=[
            Stat(label="Firmware paths (Dell)", value="Dell Display and Peripheral Manager, or Dell Audio"),
            Stat(label="Fleet console (Dell)", value="Dell Device Management Console"),
            Stat(label="Fleet figures in this twin", value="None; not published"),
        ],
    ),
    UseCase(
        id="call-breaks-up",
        title="The call breaks up when I turn to the whiteboard",
        summary=(
            "Music from the same laptop plays without a gap, and the call "
            "stutters. The radio page works out why."
        ),
        narrative=[
            L(
                novice=(
                    "This person sits in a meeting room with the laptop a few "
                    "metres behind. Whenever they turn to the whiteboard the "
                    "call stutters, yet music never does. Two things happen "
                    "at once. Their head is now between the earbud and the "
                    "laptop, so the signal is weaker. And turning slowly "
                    "carries the earbud through spots where the signal almost "
                    "vanishes. Music has enough sound stored to cover such a "
                    "gap. A call does not."
                ),
                plain=(
                    "Facing the whiteboard puts the wearer's head between the "
                    "earbud and the laptop and weakens the signal. The slow "
                    "turn then makes each fade last longer than the little "
                    "audio a call keeps in hand. Music keeps more, so it "
                    "rides over the same fades."
                ),
                standard=(
                    "Turning away puts the head in the path, and the turn "
                    "itself is slow, so each fade lasts longer than a call's "
                    "buffer. On the twin's estimates, with one radio channel, "
                    f"a call stays clean to {CALL_TURN:.1f} m during the turn "
                    f"and music to {MUSIC_TURN:.0f} m. The second connected "
                    "host is not the cause."
                ),
                technical=(
                    "Body loss cuts the margin and a 0.3 m/s turn lengthens "
                    f"the fades past a 40 ms buffer. One channel, estimated "
                    f"budget: call {CALL_TURN:.1f} m, music {MUSIC_TURN:.0f} m."
                ),
                expert=(
                    "Body loss plus low Doppler: fades outlast 40 ms. Call "
                    f"{CALL_TURN:.1f} m, music {MUSIC_TURN:.0f} m (1 look, "
                    "estimated budget)."
                ),
            ),
            L(
                novice=(
                    "What helps is getting signal back: move the laptop, or "
                    "the receiver in it, closer or to where the head does not "
                    "block it. Unplugging the second device hardly matters. "
                    "Dell publishes no figures for any of this, so the "
                    "distances are guesses, and the comparison between a call "
                    "and music is the part to trust."
                ),
                plain=(
                    "Bring the laptop or its receiver closer, or to the side "
                    "the wearer faces. Disconnecting the phone changes little. "
                    "The distances are the twin's estimates; Dell publishes "
                    "none."
                ),
                standard=(
                    "The fix is margin: the receiver nearer, or on the side "
                    "the wearer faces. Dropping the second connection buys "
                    "almost nothing. Channel hopping helps by an unknown "
                    "amount; with four independent channels the call would "
                    f"reach {HOP_CALL_TURN:.0f} m. Dell publishes no buffer, "
                    "power or sensitivity figure."
                ),
                technical=(
                    "Recover margin: distance and line of sight. Multipoint "
                    f"is second order. Four independent channels: "
                    f"{HOP_CALL_TURN:.0f} m. Inputs are estimates."
                ),
                expert=(
                    "Fix the margin, not multipoint. 4 looks: "
                    f"{HOP_CALL_TURN:.0f} m. Estimates throughout."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="radio", option_id="usb-c-receiver", qty=1,
                        rationale="Where it is plugged in decides how much of the room and the wearer is in the way."),
            UseCaseItem(category_id="radio", option_id="bluetooth-53", qty=1,
                        rationale="The phone's idle link costs the call almost nothing."),
            UseCaseItem(category_id="hosts", option_id="connected-two", qty=1,
                        rationale="The usual suspect, and not the cause."),
            UseCaseItem(category_id="published", option_id="not-published", qty=1,
                        rationale="Dell gives a 30 m range and no buffer or signal figure."),
        ],
        outcomes=[
            Stat(label="Call while turning, one channel (estimate)", value=f"Clean to {CALL_TURN:.1f} m"),
            Stat(label="Music while turning, one channel (estimate)", value=f"Clean to {MUSIC_TURN:.0f} m"),
            Stat(label="Call while turning, four channels (estimate)", value=f"Clean to {HOP_CALL_TURN:.0f} m"),
            Stat(label="Range (Dell)", value="30 m, no conditions given"),
        ],
    ),
]
