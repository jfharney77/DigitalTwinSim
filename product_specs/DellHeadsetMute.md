# Headset mute and meeting mute: are two locks on one door, and each shows only its own state

- **Twin:** `DellHeadsetMute` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellProKB525C` has a key that only asks the meeting program. `DellProPlusEarbuds` is about which device is heard, and mentions in passing that its button doesn't keep in step. `DellSafeShutter` closes a lens and not a microphone. This one is about two switches in a row, of which one sees only one at a time.

## The idea

In a meeting somebody says something important, and nobody answers. In the window the small microphone is lit, so it must be on. It is. But there is a second switch on the headset itself, and that one has been pressed since the parcel came. With some headsets the two know of each other, and a press on one moves the other as well. With others they don't, and Dell says so of five of its own models together with Zoom: the headset is silent, and the window says it isn't. Nothing is broken. A voice has to get through both, and so there are four cases, and only in one of them does one hear anything. Whoever notices that they aren't heard presses the switch they can see, and now both are shut. They press it again, and it is as before. Worse is the case the other way round. Somebody relies on the headset's switch, a colleague puts on another headset, and the window was open the whole time.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With the Alienware AW510H, AW310H and AW988 and the Dell Pro UC150 and UC350, Zoom's own state "remains unchanged" when the headset's button is pressed, and the microphone is silent all the same | read from Dell, summarised ([article 000177278](https://www.dell.com/support/kbdoc/en-us/000177278/alienware-gaming-headsets-and-dell-pro-stereo-headsets-microphone-status-will-not-sync-with-zoom?lang=en)) |
| Dell calls that working as designed and names no way round it | read in the same article |
| With the WL5022 and WL7022 the computer can't mute the microphone outside a call. Dell points to Windows' own sound settings, which makes a third switch | read from Dell, summarised ([article 000185477](https://www.dell.com/support/kbdoc/en-gm/000185477/wl5022-wl7022-software-mic-mute-does-not-work)) |
| On some Latitudes the button of a Bluetooth headset also silenced the loudspeakers, while Teams or Zoom could still show an open microphone. A newer driver put that right | read from Dell, summarised ([article 000215611](https://www.dell.com/support/kbdoc/en-us/000215611/bluetooth-headset-mute-button-also-mutes-the-headset-speakers-on-latitude-5x30-laptops)) |
| Other headsets do keep in step with Teams or Zoom | inferred. Dell names the five as not made for Zoom |
| 40 sentences, 30 for the meeting and 10 for somebody in the room | illustrative |

**Added up:** two switches with two positions each are four cases. In one of them one is heard. Somebody who looks at only one of the two sees it open in two cases, and in one of these two they are silent.

## The picture

No address of a picture was seen. Use a drawing of a corridor with two doors, one behind the other. Do not copy anything.

## The map

A narrow corridor, and in it two doors, one behind the other. **On the left somebody stands and speaks, and the words are small slips of paper that fly along the corridor.** At the far end twelve people sit and listen. **The first door has a button on its outside that only the hand at the ear can feel, and the second has a lamp that only the eye can see.** Both work by themselves. **Between the two there is a small heap of slips that got through the first and not the second, and before the first lies another heap.** Overhead a thread is drawn that could join both doors, and it hangs loose. Beside the speaker stands a second person with a parcel, and two slips are meant only for them. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-doors-in-one-corridor`. **Ledger:** 40 sentences that are said during a meeting: went where they should, meant for the meeting and not heard, not meant for it and heard. The total is 40 on every step.

| Step | What happens | As meant / not heard / overheard | The window shows |
|---|---|---|---|
| 1 | Nobody touches either switch | 30 / 0 / 10 | open |
| 2 | They press the button on the headset for each aside, and again afterwards | 40 / 0 / 0 | open |
| 3 | Once they forget the second press | 10 / 30 / 0 | open |
| 4 | They notice, and press in the window, twice | 10 / 30 / 0 | open |
| 5 | They agree with themselves to use one of the two only | 40 / 0 / 0 | the truth |

Step 3 makes the claim: the lamp is on and nobody hears a word. Step 4 shows why it takes so long to be found, because one tries what one sees. Keeping both in step would cost nothing to the person who speaks, and Dell's newer headsets for meetings are sold for it. The cost falls to whoever buys a good pair of headphones for games and then sits in a meeting with it. And whoever uses only the one in the window gives up the one that works without looking.

## Components, builds and tour

- **Categories:** first door, second door, button at the ear, lamp, loose thread, heap of slips, parcel.
- **Builds:** A headset that keeps in step. One that doesn't. One with a microphone arm that mutes when it is folded up. Three switches, with Windows' own.
- **Signature step:** `the-lamp-is-on-and-nobody-hears`
- **Question:** In a meeting the window shows your microphone as on, and nobody hears you. What do you check first? A: whether the others have sound. B: the mute switch on the headset itself. C: the internet connection. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- A sentence is heard in the meeting only when both switches are open.
- A press on one switch never moves the other, unless the headset is one that keeps in step.
- With one of the two shut, nothing is ever overheard.

## Open questions

- Which of the headsets on sale today keep in step with Teams and Zoom, and which don't? Dell's list names five models, and some of them may be off sale.
- Do these five say anything in the ear when they are muted? If so, step 3 is less likely than it looks.
- Does a headset without an agreement with Zoom behave the same with Teams? Nothing was read about it.
- The numbers of sentences are made up, and the order of the steps is what counts.
