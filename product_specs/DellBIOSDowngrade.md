# Dell BIOS downgrade: works until one update closes a hole, and that update shuts every older version out for good

- **Twin:** `DellBIOSDowngrade` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellSafeBIOS` checks whether the BIOS is still the real one. `DellLifecycleController` keeps the last version of a server's software to go back to. The spec for `DellBIOSUpdateBitLocker` is about the morning after an update. This one is about the way back, and about who shuts it.

## The idea

An update can go wrong. The fan is louder, a card isn't found, the PC falls over once a day. Then one goes back to the version from last month, and it is good to know that this is possible. On a Dell PC it is, as a rule. The older files are on Dell's page. But some updates close a hole through which somebody could get in. If the way back stayed open, the hole would be open too, because a thief would first put the old version on and then climb in. So such an update shuts the way behind it. Not only to the last version, but to all that came before. Dell says so and says that nothing can be done about it. From outside this update looks like the others. And if it is the very one that makes the PC fall over, there is nowhere to go. One has to wait for the next, and until then live with a PC that is safe and doesn't work properly.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Going back to an older BIOS is usually possible, by hand. SupportAssist and Command Update don't do it | read from Dell, summarised ([article 000130652](https://www.dell.com/support/kbdoc/en-in/000130652/downgrading-the-system-bios-on-a-dell-system?lang=en)) |
| A BIOS that answers an Intel security notice is locked for good. The PC says that the downgrade isn't permitted, and there is no way round it | read in the same article |
| Dell advises staying on the newest one because of the holes that it closes | read in the same article |
| Somebody with a Precision 7875 got crashes after an update, had allowed downgrades in the BIOS and was still refused. Dell's support told them to wait for the next version | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/precision-fixed-workstations/precision-7875-how-do-i-force-a-bios-downgrade-when-dell-blocked-it/68991f1b52a7a02679877512)) |
| On an Alienware Aurora R15 the lock came with the version that protects Intel's 13th and 14th generation from damage | written by a user in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/alienware-desktops/aurora-r15-bios-downgrade-blocked/674befb267003b41b6b37605)) |
| There is a switch in the BIOS named Allow BIOS Downgrade, and it is on by default | read from Dell, summarised, for four laptops ([article 000287554](https://www.dell.com/support/kbdoc/en-au/000287554/&)) |
| On those four, with the switch off, even the newer version 2.6.0 was refused as a step back | read in the same article |
| Twelve versions in a PC's life, a lock in the tenth, and thirty days until the eleventh | illustrative |

**Added up:** Twelve versions. A PC with the sixth has five behind it. With the tenth it has nine behind it, and with the lock all nine are out of reach. With the eleventh there is one again, the tenth.

## The picture

No address of a picture was seen. Use a drawing of a staircase with twelve steps and a door. Do not copy anything.

## The map

A staircase goes up from left to right, with twelve steps, and on each stands a small box with a number. **A PC stands on one of them.** **Behind it the steps are lit, and it can go down again and pick up any of the boxes.** On the ninth step nothing has changed. **On the tenth stands a door, and it falls shut behind whoever has gone through.** It has no handle on this side. The nine steps behind it go dark together. **The box on the tenth step looks like the others, and only on its underside is a small shield.** On this step the PC coughs. **In front of it the eleventh step isn't built yet, and a calendar hangs there.** At the foot of the stairs somebody with a mask is waiting, and they have an old box under their arm. The door is there because of them. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-door-behind`. **Ledger:** the twelve versions in a PC's life: older and within reach, older and locked, the present one with those still to come. The total is 12 on every step.

| Step | What happens | Within reach / locked / present and to come | Days with a fault |
|---|---|---|---|
| 1 | The PC runs the sixth version | 5 / 0 / 7 | 0 |
| 2 | It is brought to the ninth, and all the older ones are still there | 8 / 0 / 4 | 0 |
| 3 | The tenth closes a hole | 0 / 9 / 3 | 0 |
| 4 | The PC falls over once a day since then, and the ninth is refused | 0 / 9 / 3 | 30 |
| 5 | The eleventh arrives and puts it right | 1 / 9 / 2 | 0 |

Step 3 makes the claim: one update takes nine ways back at once, and it takes them from the owner and the thief alike. Step 4 is the cost, thirty days on which the only cure is a file that doesn't exist yet. Step 5 shows that the lock isn't against going back as such. The tenth can be had again, since it has the shield too.

## Components, builds and tour

- **Categories:** staircase, box, shield, door, dark steps, unbuilt step, calendar, somebody with a mask.
- **Builds:** A plain update. An update with a lock. The switch in the BIOS turned off.
- **Signature step:** `nine-ways-back-gone-at-once`
- **Question:** A Dell PC has crashed since a security update to its BIOS. The switch that allows downgrades is on. Can the owner go back? A: yes, always. B: no, if that update carries a lock. C: only with Command Update. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- The number of locked versions never falls.
- With the lock the switch in the BIOS changes nothing.
- An update without a shield never locks anything.

## Open questions

- Can the eleventh really go back to the tenth? It follows from what the lock is for, but it wasn't read. If each version locks by itself from then on, step 5 is 0 / 10 / 2.
- Does Dell's page say beforehand that an update has a lock? If it does, the build should show the sentence on the box and not on its underside.
- With the switch turned off, does the PC refuse a repair of its own BIOS as well? The article about the four laptops suggests that the check was too strict there, and says nothing about others.
