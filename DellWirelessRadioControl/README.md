# DellWirelessRadioControl

A twin of Dell Wireless Radio Control. Its one idea: **A laptop that turns off its Wi-Fi as soon as a network cable is in: it is never on two networks at once, and it doesn't ask whether the cable leads anywhere.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellWirelessRadioControl.md`](../product_specs/DellWirelessRadioControl.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellWirelessRadioControl        # backend :8410, frontend :5583
```

Trace endpoint: `GET /api/one-foot` (7 steps, the last 5 of them the act, `one-foot`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `never-in-two-networks` (`#tour/never-in-two-networks`); the beat before it, `one-foot-in-each`, carries the question.

## The act

The 480 minutes of the day, in minutes. The rows add to the last column on every step.

| Step | Label | Cable only | Wi-Fi only | In both networks | In no network | The whole day |
|---|---|---|---|---|---|---|
| 2 | The radio is always on | 0 | 120 | 360 | 0 | 480 |
| 3 | Cable in, radio off | 360 | 120 | 0 | 0 | 480 |
| 4 | It slept, and the radio stayed on | 180 | 120 | 180 | 0 | 480 |
| 5 | A new BIOS puts it right | 360 | 120 | 0 | 0 | 480 |
| 6 | A cable that leads nowhere | 300 | 120 | 0 | 60 | 480 |

Under the map the reader sets "The setting" (3 choices) and "At a desk with a cable" (5 choices) and "The cable leads nowhere for" (4 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The function "senses the connection of the laptop to a wired network and then disables the selected wireless radios". It is in the BIOS setup under Power Management, and on Latitudes "the BIOS default setting is Enabled". [Dell, How to Set up both Wired and Wireless Networks to work simultaneously on a Latitude Laptop](https://www.dell.com/support/kbdoc/en-ag/000140094/how-to-setup-both-wired-and-wireless-networks-to-work-at-same-time-on-a-latitude-system), read 2027-01-01.
- It looks for a network cable, also one that is plugged into a dock. If there is one, Wi-Fi and mobile radio are turned off. When the cable is unplugged, they come back. [Dell, Dell Pro 14 Plus PB14255: Control WLAN Radio Does Not Work After Resuming From Hibernation or Shutdown](https://www.dell.com/support/kbdoc/en-kz/000309835/wireless-radio-control-does-not-function-after-resuming-from-sleep), read 2027-01-01.
- On the Dell Pro 14 Plus PB14255 the radios stayed on after hibernation or shutdown with the cable in. BIOS 1.4.0 and later put that right. [Dell, Dell Pro 14 Plus PB14255: Control WLAN Radio Does Not Work After Resuming From Hibernation or Shutdown](https://www.dell.com/support/kbdoc/en-kz/000309835/wireless-radio-control-does-not-function-after-resuming-from-sleep), read 2027-01-01.
- On the Dell Pro Max 16 MC16250 the function is off from the factory. At one Thunderbolt dock, the WD24TB4, it missed a cable that was plugged in or pulled out while the laptop slept. Plugging the cable in again puts it right. [Dell, Dell Pro Max Laptops: Network State Incorrect if Wireless Radio Control Enabled in BIOS](https://dell.com/support/kbdoc/sv-se/000305447/dell-pro-max-laptops-network-state-incorrect-if-wireless-radio-control-enabled-in-bios), read 2027-01-01.

**Worked out from those**

- With the function off the laptop is in two networks for 360 of 480 minutes, three quarters of the day. With it on, for none. An hour on a cable that leads nowhere is an hour in no network.
- Dell's articles speak of a cable that is connected and not of a network that answers. So the twin takes it that a cable with a lit plug and no network behind it turns off the radio too. No page was found on which this was tried. With a quite dead socket, where no lamp comes on, the radio may well stay on.

**Chosen for this example**

- A day of 480 minutes, 360 of them at the desk and 120 in meetings, and an hour on a small switch that isn't joined to anything. The café with its open Wi-Fi and the two customers on the use-case page are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec has the laptop wake from hibernation after lunch. Dell's article says that the cable was in before it went into hibernation, so here the laptop is put to sleep for a moment at the dock, with the cable in.
- The step with the dead socket was made narrower. The cable ends in a small switch whose lamp is lit and which isn't joined to the network. A socket without any signal may not turn off the radio at all.
- Whether the function looks at the plug or at a network behind it wasn't found in words. The twin follows Dell's wording, a connected cable, and says that this is its own reading.
- Dell's articles say nothing about Bluetooth. The twin names it as an open point in the options.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every minute is counted once
- the rule never leaves two networks and without it there is always one
- pulling the cable always brings back the radio
- the strip shows the same minutes as the ledger
- a dead cable costs the network only with the rule on
- the radio is never on while the rule is obeyed

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
