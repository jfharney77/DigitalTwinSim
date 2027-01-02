# Dell laptop on a monitor: sends its sound along with the picture, also to a screen that has no speakers

- **Twin:** `DellMonitorSound` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellHeadsetMute` has two switches in a row. `DellProPlusEarbuds` is about which of several devices is heard. The spec for `DellMonitorAutoSelect` is about which computer one sees. `DellSoundbarSB725` is a speaker that hangs under the screen. This one is about a sound that is played in full and reaches no one.

## The idea

You plug the monitor into the laptop, and the picture moves over to the big screen. Just as you want it. Without a word, the sound moves too. To Windows a cable that carries a picture is also a cable that can carry sound, and a monitor at its end is a new loudspeaker. Who wouldn't want the sound where the picture is? But this monitor has no speakers. It only has a small socket at the back for headphones, and for that reason it reports that it can play sound. It isn't lying. It takes the sound, turns it into a signal and lays it on a socket in which nothing is plugged. In the film people are talking, the bar for the volume jumps up and down, and the room is silent. One turns it up. One turns it up further. Nothing is off and nothing is broken. The laptop's own speakers work, and they have been sent home. And tomorrow, when you plug in again, it begins anew.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Windows can move the sound to a monitor on HDMI or DisplayPort as soon as it finds one. On laptops that are docked that is to be expected | read from Dell, summarised ([article 000139468](https://www.dell.com/support/kbdoc/en-us/000139468/frequently-asked-questions-faqs-about-the-hdmi-port-on-a-dell-pc)) |
| To get it back one chooses the speakers in the sound settings. That has to be done again at each docking, unless the switching is turned off | read in the same article |
| Almost all of Dell's gaming and Alienware monitors have no speakers. Windows shows them as a device for sound all the same | read from Dell, summarised ([article 000197984](https://www.dell.com/support/kbdoc/en-us/000197984/getting-audio-from-dell-gaming-and-alienware-monitors)) |
| With a headset or a speaker in the monitor's own headphone socket one does hear something | read in the same article |
| A meeting of 30 minutes, and 4 of them spent searching | illustrative |

**Added up:** 30 minutes of sound are 10 on the laptop's speakers, 4 on the empty socket and 16 on the laptop's speakers again. 26 heard and 4 not.

## The picture

No address of a picture was seen. Use a drawing of a water pipe that ends at a wall without a tap. Do not copy anything.

## The map

A desk with a small laptop and a large screen, both seen from the side and cut open. In the laptop sits a tiny band with trumpets, and at the moment it has no notes. **From the laptop to the screen runs a wide pipe, and in it flow two things side by side: a colored picture and a row of notes.** The picture spreads out over the screen. **The notes run on through the inside of the screen, round a corner, down to a small round hole at the back, and there they drop out and lie in a heap on the desk.** In front sits somebody with a hand behind the ear. On the screen a mouth is wide open. **Beside it a bar with many little lamps is lit up to the top.** A finger is on the key with the loudspeaker. **On the laptop is a list with two lines, "speakers" and "monitor", and the tick is beside the second. Nobody set it.** In a margin lies a cheap pair of headphones whose plug would fit the hole. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `it-went-along`. **Ledger:** 30 minutes of a meeting: heard, played and not heard, still to come. The total is 30 on every step.

| Step | What happens | Heard / not heard / to come | The sound goes to |
|---|---|---|---|
| 1 | The meeting begins on the laptop | 0 / 0 / 30 | the speakers |
| 2 | After 10 minutes you plug in the monitor | 10 / 0 / 20 | the monitor |
| 3 | You turn it up, twice. You ask the others to speak louder | 10 / 4 / 16 | the monitor |
| 4 | You find the list and choose the speakers | 10 / 4 / 16 | the speakers |
| 5 | The rest of the meeting | 26 / 4 / 0 | the speakers |

Step 3 makes the claim: in these four minutes every link of the chain does its duty. The meeting sends, Windows plays, the cable carries, the monitor takes it. Each of them would say "sound: fine". Only at the very end is there a hole with nothing in it, and the monitor doesn't report that. Turning up the volume is what everyone does, and it has an aftereffect: after step 4 the speakers may be very loud. Step 4 holds until the next time the cable goes in. One can switch off the monitor as a sound device for good. Then it is quiet about it, also on the day when you plug headphones into its socket and wonder why you hear nothing.

## Components, builds and tour

- **Categories:** laptop, band, pipe, picture, notes, screen, socket, list with a tick, volume bar.
- **Builds:** A monitor without speakers. A monitor with speakers. Headphones in the monitor's socket. The monitor switched off as a sound device.
- **Signature step:** `played-in-full-and-heard-by-no-one`
- **Question:** As soon as your laptop is connected to the monitor there is no sound, though the volume bar moves. What is the likely reason? A: the cable is broken. B: the sound now goes to the monitor, and that has no speakers. C: the meeting has been muted. Answer: B.

## Tests that only this twin has

- The three figures add to 30 on every step.
- The volume bar moves in step 3 just as it does in step 1.
- A higher volume never turns a minute that isn't heard into one that is.
- After the cable has been pulled out and put in again, step 2 comes back.

## Open questions

- Does Windows 11 remember the choice for a monitor that it knows? Dell's article says one has to choose again each time. It may not always be so, and it should be tried.
- Does a monitor without any headphone socket report itself as a sound device too? Probably not, and then it isn't part of this twin.
- Could the monitor tell the computer that nothing is plugged in at its socket? Nothing was read about that.
- One of Dell's pages says that DisplayPort carries no sound, and another says that it does. The second is right, from memory. The page should rely on neither without a test.
