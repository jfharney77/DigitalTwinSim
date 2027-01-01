# Dell Wireless Radio Control: turns off the Wi-Fi as soon as a cable is in, and doesn't ask whether the cable leads anywhere

- **Twin:** [`DellWirelessRadioControl/`](../DellWirelessRadioControl/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThunderboltDock` and `DellProSmartDock` bring the cable to the laptop. `DellPro14Premium` can be reached over Wi-Fi when it is broken. This one decides which of the two networks a laptop may use at all.

## The idea

A laptop on a desk has two ways into the network, a cable and the radio. Windows takes the cable, because it is faster, and leaves the radio on, just in case. That is practical, and people who look after networks don't like it. For now the laptop stands with one foot in the company's network and with the other in that of the café downstairs, and is itself the bridge between the two. It also takes up a place on the wireless network that others in the meeting room could use. So there is a setting, not in Windows but beneath it: if a cable is in, the radio is off. If it is pulled out, the radio comes back. Nobody has to think of it. The rule is as simple as a light in a refrigerator, and just as simple-minded. It sees that a cable is there. It doesn't see whether there is a network at the other end. And it depends on being told each time when somebody pulls the plug, which can go wrong while the laptop is asleep.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| If it is on, the laptop looks for a cable, also at a dock, and turns off Wi-Fi and mobile radio. If the cable is pulled, they come back | read from Dell, summarised ([article 000309835](https://www.dell.com/support/kbdoc/en-kz/000309835/wireless-radio-control-does-not-function-after-resuming-from-sleep), Dell Pro 14 Plus) |
| It is set in the BIOS under power management, and Windows has no such setting | read from Dell, summarised ([article 000140094](https://www.dell.com/support/kbdoc/en-ag/000140094/how-to-setup-both-wired-and-wireless-networks-to-work-at-same-time-on-a-latitude-system), Latitude) |
| On Latitudes it is on from the start, says that article. On the Dell Pro Max 16 it is off | read in the same article, and in [article 000305447](https://dell.com/support/kbdoc/sv-se/000305447/dell-pro-max-laptops-network-state-incorrect-if-wireless-radio-control-enabled-in-bios) |
| On the Dell Pro 14 Plus the radio stayed on after hibernation or shutdown with a cable in. BIOS 1.4.0 corrects it | read in the first article |
| On the Dell Pro Max 16 at a Thunderbolt dock the state was wrong if the cable was moved while it slept. Plugging it in again helps | read in the third article |
| A day of 480 minutes, 360 of them at the desk and 120 in meetings | illustrative |

**Added up:** Without the setting the laptop is in two networks for 360 of 480 minutes, three quarters of the day. With it, for none. If a cable leads to a dead socket for an hour, it is in no network for 60 minutes, though the radio would have worked.

## The picture

No address of a picture was seen. Use a drawing of a refrigerator door with a light switch, and an antenna in place of the lamp. Do not copy anything.

## The map

On the left is a desk with a laptop on a dock, and on the right a meeting room. **From the laptop go a cable to the wall and waves to an antenna on the ceiling. Between the two inside the laptop is a seesaw. If the cable goes in, it tips, and the waves stop.** Behind the wall the company's network is on one side, and through the window one sees the antenna of the café. **In a second picture the seesaw is taken out, and through the laptop runs a thin line from the café to the company.** On the third desk the cable goes into a socket. **Behind the wall it ends in the air. The seesaw has tipped all the same.** A strip below shows the 480 minutes of the day in four colours. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-foot`. **Ledger:** 480 minutes of a day: cable only, Wi-Fi only, both, neither. The total is 480 on every step.

| Step | What happens | Cable / Wi-Fi / both / neither (minutes) | Setting |
|---|---|---|---|
| 1 | The radio is always on | 0 / 120 / 360 / 0 | off |
| 2 | The rule holds | 360 / 120 / 0 / 0 | on |
| 3 | After lunch the laptop wakes from hibernation at the dock, with the old BIOS | 180 / 120 / 180 / 0 | on, and not obeyed |
| 4 | The new BIOS is in | 360 / 120 / 0 / 0 | on |
| 5 | For an hour the cable is in a socket that leads nowhere | 300 / 120 / 0 / 60 | on |

Step 2 makes the claim: the laptop is never in two networks, and nobody had to do anything for it. Step 5 is the cost. The Wi-Fi would work, the laptop has none, and nothing on the screen says why.

## Components, builds and tour

- **Categories:** cable, dock, radio, mobile radio, seesaw, BIOS, waking up, dead socket.
- **Builds:** A Latitude, where it is on. A Dell Pro Max 16, where it is off. A laptop at a dock, with the fault of the old BIOS.
- **Signature step:** `never-in-two-networks`
- **Question:** A guest plugs in the cable in a hotel room and suddenly has no Wi-Fi any more. What happened? A: the hotel blocked the laptop. B: the laptop turned off its own radio because a cable is in. C: the cable disturbs the radio. Answer: B.

## Tests that only this twin has

- The four figures add to 480 on every step.
- With the rule on and obeyed, the laptop is never in both.
- Pulling the cable always brings back the radio.
- With the rule off, a dead cable never takes away the Wi-Fi.

## Open questions

- Does it look at the plug, or at a network at the other end? The articles speak of a connected cable. If the socket is quite dead, there may be no signal, and then the radio might stay on. Step 5 fits a socket that has a signal and no network.
- Is Bluetooth turned off with it, since it often sits on the same card? It wasn't mentioned, and a headset hangs on it.
- Why is it on in one line of laptops and off in another? The two articles are of different age.
