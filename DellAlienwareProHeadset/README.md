# DellAlienwareProHeadset

A twin of Alienware Pro Wireless Gaming Headset. Its one idea: **A gaming headset with two radios that listens to one at a time: while it plays the game the telephone doesn't exist for it, and its noise cancelling takes away the buzzing on the table.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellAlienwareProHeadset.md`](../product_specs/DellAlienwareProHeadset.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellAlienwareProHeadset        # backend :8374, frontend :5547
```

Trace endpoint: `GET /api/door` (8 steps, the last 6 of them the act, `door`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-door` (`#tour/one-door`); the beat before it, `one-call`, carries the question.

## The act

The evening's twenty sounds that matter, in sounds. The rows add to the last column on every step.

| Step | Label | Heard from the game | Heard from the telephone | Missed | Every sound of the evening |
|---|---|---|---|---|---|
| 2 | The telephone buzzes on the table | 17 | 3 | 0 | 20 |
| 3 | Noise cancelling is turned on | 17 | 0 | 3 | 20 |
| 4 | The door is turned for one call | 13 | 1 | 6 | 20 |
| 5 | The telephone is connected to the PC | 17 | 3 | 0 | 20 |
| 6 | The same evening at a console | 17 | 0 | 3 | 20 |
| 7 | A headset that keeps both radios on | 17 | 3 | 0 | 20 |

Under the map the reader sets "Noise cancelling" (2 choices) and "The telephone is connected to" (3 choices) and "Calls you press the button for" (4 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Three ways in: a USB-C dongle with 2.4 GHz for PC and PlayStation, Bluetooth 5.3 for telephones and others, and a USB cable. Sold with noise cancelling that can be turned on and off. [Dell's shop in the United Kingdom, Alienware Pro Wireless Gaming Headset](https://dell.com/en-uk/shop/aw-dsotm-pro-wl-gaming-headset/apd/545-BBFS/gaming-gaming-accessories), read 2026-12-30.
- 70 hours by dongle, 35 with noise cancelling, 75 by Bluetooth. [Dell's shop in the United Kingdom, Alienware Pro Wireless Gaming Headset](https://dell.com/en-uk/shop/aw-dsotm-pro-wl-gaming-headset/apd/545-BBFS/gaming-gaming-accessories), read 2026-12-30.

**Read elsewhere**

- "You cannot use both wireless connections simultaneously." A button on the right ear cup changes between them. [SoundGuys, Alienware Pro Wireless review](https://www.soundguys.com/alienware-pro-wireless-headset-review-126031/), read 2026-12-30.
- It has no multipoint and holds one paired device at a time. [Tom's Guide, Alienware Pro Wireless review](https://www.tomsguide.com/gaming/gaming-peripherals/alienware-pro-wireless-gaming-headset-review), read 2026-12-30.
- Noise cancelling "does attenuate low-end noise up to 25 dB" and makes little difference to high sounds. The closed cushions alone already make noise from outside seem 70% quieter, and with noise cancelling it is 81%. [SoundGuys, Alienware Pro Wireless review](https://www.soundguys.com/alienware-pro-wireless-headset-review-126031/), read 2026-12-30.
- SoundGuys measured 71 hours and 33 minutes by dongle without noise cancelling. [SoundGuys, Alienware Pro Wireless review](https://www.soundguys.com/alienware-pro-wireless-headset-review-126031/), read 2026-12-30.
- 314 g, and $230 at the start. A voice announces when it connects and disconnects. [PC Gamer, Alienware Pro Wireless review](https://www.pcgamer.com/hardware/gaming-headsets/alienware-pro-wireless-gaming-headset-review), read 2026-12-30.
- Windows can take an Android telephone's calls with a program called Phone Link. It needs the telephone to be connected to the PC over Bluetooth, so the PC must have Bluetooth. [Microsoft, Setting up calls in the Phone Link](https://support.microsoft.com/en-us/help/4531605/setting-up-and-using-calls), read 2026-12-30.
- Some headsets do keep both radios on. The Arctis Nova 7 mixes the two, but its microphone "cannot send voice to both sources at once". [SteelSeries, Can Arctis Nova 7 use Bluetooth and 2.4GHz at the same time?](https://support.steelseries.com/hc/en-us/articles/8602059869837-Can-Arctis-Nova-7-Use-Bluetooth-and-2-4GHz-at-the-Same-Time), read 2026-12-30.
- Bluetooth adds "roughly 200ms" to the sound, and most gaming headsets with a dongle stay under 20 ms. No figure for this headset was found. [Engadget, on Bluetooth headsets for games](https://engadget.com/2240120/bluetooth-headset-skip-for-better-gaming-experience), read 2026-12-31.
- "Not all computers come with built-in Bluetooth capability", and a small USB adapter adds it. [HP, Does my computer have Bluetooth?](https://hp.com/us-en/shop/tech-takes/does-my-computer-have-bluetooth), read 2026-12-31.

**Worked out from those**

- 17 sounds of the game and 3 calls are 20. One turn to the telephone costs 4 of the game's and wins one call: 13 and 1 are heard, 6 are missed.

**Chosen for this example**

- The evening with its 20 sounds, and the two players on the use-case page. That a telephone buzzing on the table is heard through the cushions, and no longer with noise cancelling on, follows from buzzing being a low sound. Nobody has measured it on this headset. A bright ringtone would probably still get through.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A step was added between the way out and the other headset: the same evening at a game console. Phone Link is a Windows program, so the way out through the PC isn't there.
- Windows taking the telephone's calls had no source in the spec. Microsoft's page confirms it and adds what it needs.
- Another headset that keeps both radios on is no longer a guess: SteelSeries describes one, and says that its microphone still serves only one side at a time.
- SoundGuys gives how much quieter things seem with the cushions alone and with noise cancelling: 70% and 81%. The cushions do most of the work, so the twin says that steps 1 and 2 are assumed and not measured.
- Still sold: Dell's British shop has it in the basket for £179.20. Dell's American page for it wasn't found on 2026-12-30, and no page calls it withdrawn.
- Open: whether the headset says anything when a call comes in on the radio that is off. Dell's user guide could not be opened from here.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- twenty sounds on every step and a square for each
- the numbers of the story
- the two radios are never on together on this headset
- noise cancelling never touches the game
- through the pc noise cancelling makes no difference to the calls
- with noise cancelling on only the pc misses nothing
- every turn of the door costs more than it wins
- the headset is drawn between the two

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
