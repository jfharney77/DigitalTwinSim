# Dell laptop Wi-Fi roaming: holds on to the access point it knows, while you sit right under a better one

- **Twin:** `DellWiFiRoaming` · **Family:** client · **Status:** proposed
- **Nearest twin:** The spec for `DellWirelessRadioControl` turns Wi-Fi off when a cable is in. `DellPowerSwitchE3200` feeds the access points. `DellProSmartDock` has a radio of its own for updates. This one is about a laptop that moves between two radios that both belong to the same network, and about who decides when to let go.

## The idea

In an office many access points hang from the ceiling, and all call the same name. So you think that you are connected to "the office". But the laptop is always connected to one of them, and it is the laptop that decides which. When you get up and go to a meeting at the other end of the floor, the old one gets fainter with each step. At your seat in the meeting room a new one hangs right above you. The laptop could change over. That takes a moment in which nothing goes through, and it isn't sure whether you will go back at once. So it holds on. It still hears the old one, after all. For half an hour your picture freezes, and it hangs by a thread that leads through four walls. There is a setting for how soon it lets go. If one sets it high, it changes at every opportunity, and at a desk just halfway between two it goes back and forth all day. Neither is right everywhere, and the laptop isn't told where it is.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Roaming Aggressiveness" in the driver of Intel's Wi-Fi cards "controls how aggressively the adapter scans for and switches to different access points" | quoted from Dell, summarised ([article 000132395](https://www.dell.com/support/kbdoc/en-us/000132395/change-the-intel-advanced-wi-fi-adapter-settings-to-improve-slow-performance-and-intermittent-connections)) |
| For a device at home that stays in one place Dell advises a low setting, to avoid delays and dropped connections | read in the same article |
| "Set to Medium only on business networks where you physically move between access points" | quoted from the same article |
| The laptop and not the access point decides on the change as a rule | from memory |
| During a change nothing goes through for a moment | from memory |
| A meeting of 40 minutes at the other end of the floor | illustrative |

**Added up:** Of 60 minutes 20 are at the desk. After that 26 are on the far access point, and 14 on the near one. Good ones are 20 and 14, so 34, and with the 26 they make 60.

## The picture

No address of a picture was seen. Use a drawing of a child with a balloon string stretched through a whole house. Do not copy anything.

## The map

An office floor seen from above, with a desk on the left, a long corridor and a meeting room on the right. On the ceiling hang two lamps, one over the desk and one over the meeting table, and both give a round patch of light. **On the left stands a chair, empty. On the right at the table sits somebody with a laptop, and from the laptop a string runs back through four walls to the lamp on the left.** **The string is so taut and thin that it is hardly to be seen.** On the screen is a face that has frozen with its mouth half open. **Right over the table the second lamp burns brightly, and nobody has a string to it.** In the margin is a small drawing of a desk exactly between two lamps. Two strings are fluttering there, and the laptop takes now one and now the other. **Below is a slider with a hand on the left end and a grasshopper on the right.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `holding-on`. **Ledger:** 60 minutes of a working morning: with a good connection, with a poor one, still to come. The total is 60 on every step.

| Step | What happens | Good / poor / to come | Connected to |
|---|---|---|---|
| 1 | At the desk, right under an access point | 0 / 0 / 60 | the one at the desk |
| 2 | After 20 minutes you get up and go to the meeting | 20 / 0 / 40 | the one at the desk |
| 3 | 25 minutes in the meeting. Your picture freezes again and again | 20 / 25 / 15 | the one at the desk |
| 4 | You turn Wi-Fi off and on again, and that takes a minute | 20 / 26 / 14 | the one above the table |
| 5 | The rest of the meeting | 34 / 26 / 0 | the one above the table |

Step 3 makes the claim: the best connection in the building is two meters above the laptop, and it doesn't ask for it. From its point of view nothing is wrong. It has a connection. Step 4 is the oldest trick there is, and now one sees why it works. It makes the laptop forget, and whoever has forgotten looks round. With the slider on "medium" the change might have come in the corridor. But the same slider costs something at the desk halfway between two lamps, where a laptop that holds on is the one that works. So it is a setting for people who walk, and it is set once for a machine that does both.

## Components, builds and tour

- **Categories:** desk, corridor, meeting room, lamp, patch of light, string, slider, frozen picture.
- **Builds:** The low setting and a walk. Medium and a walk. Medium at a desk between two access points. A laptop that never moves.
- **Signature step:** `two-meters-below-the-better-one`
- **Question:** In the meeting room Wi-Fi is bad, though an access point hangs above the table. At the next seat it is good. What may be the reason? A: the table is too thick. B: the laptop is still connected to the one at your desk. C: the access point is off. Answer: B.

## Tests that only this twin has

- The three figures add to 60 on every step.
- The laptop changes only when it decides to, or when it has forgotten.
- With one access point the setting changes nothing.
- At a desk between two, a higher setting never gives more good minutes.

## Open questions

- What is the setting as delivered on a Dell laptop? The article doesn't say. From memory it is the middle one on Intel's cards, and then step 3 would be less likely.
- Modern networks can suggest to a laptop that it should change, and many laptops listen to that, from memory. The page should have a build for it, or else it describes an older office.
- Qualcomm's and MediaTek's cards in newer Dell laptops have other names for the setting, or none.
- How weak must a signal be before the card looks round? The maker gives figures for it somewhere. With them the walk could be drawn to scale.
