# PowerSwitch and foreign optics: turns off a plug it doesn't know, and lets it shine if you say that you will answer for it

- **Twin:** `DellThirdPartyOptics` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellForeignCardCooling` blows harder at a card that a server doesn't recognize, and lets it work. `DellTransceiver100GSR12` is about what one of Dell's own plugs can do. The spec for `DellFECSetting` has two ends that must name the same repair code. Here the plug may be perfect, and what is looked at is its papers.

## The idea

In the ports of a switch go small plugs that turn current into light. They all look alike, they are made to a common standard, and some cost many times what others do. In each there is a tiny memory, and in it stands who made it. When one is pushed in, the switch reads that first. If it finds a name it knows, the light goes on. If not, it writes a line in its log, "is third party and is disabled", and the port stays dark. The glass is whole, the plug is whole, and at the other end somebody is searching for a break in the cable. There is a command by which one can change this. Then the switch no longer asks for papers, and most of the foreign ones run at once. But not all do. For the name was also the key to a list in which the switch looked up what the plug can do, at what speed and with which repair code. Without the list somebody has to tell it by hand. And from then on one has no one to ring when it flickers.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A log line on an S4112F-ON says that a part "is third party and is disabled". The owner tried two commands that should allow such parts, and the line still came | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/networking-general/unlock-third-party-transceiver-doesnt-work-on-os10-10553-license-question/653af5dc7af2d67a933c8281)) |
| The cure there was to set the speed of the ports by hand | read in the same thread |
| On an S5232F-ON a foreign 10G plug worked after the same commands, and a foreign 25G one didn't | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/networking-general/third-party-and-is-disabled-log-question/66f3c9d81dbf6b33a5281c54)) |
| "Dell does not guarantee that third party or unqualified optics work reliably, or at all" | quoted from Dell, summarised ([article 000317304](https://www.dell.com/support/kbdoc/000317304/layer-1-optical-troubelshooting)) |
| One of Dell's people in the forum says the same: only its own certified parts are vouched for | read in the first thread |
| The name of the maker stands in a small memory in the plug | from memory |
| That the list behind the name also holds speed and repair code | inferred from the cure in the forum |
| 24 ports, 8 plugs from Dell and 16 from elsewhere, 4 of them difficult | illustrative |

**Added up:** 8 and 16 are 24. Of the 16 foreign ones 12 run after the command, and 4 need a setting by hand. In the end 24 shine, and for 8 of them somebody vouches.

## The picture

No address of a picture was seen. Use a drawing of a concert hall entrance with a doorman and a guest list. Do not copy anything.

## The map

A long wall with twenty-four windows, and a lamp can be set in each. **In front of it sits a doorman at a table with a list, and everyone who brings a lamp has to show its label.** Eight lamps have a label that is on the list. They burn. **Sixteen others stand in their windows, whole, screwed in and dark, and across each window runs a paper strip.** Far away on a hill somebody looks through a telescope at a dark window and shakes their head over the glass. **On the doorman's table lies a form: "I will answer for it myself". A pen is beside it.** In the next picture the strips are gone and most of the lamps burn. Four still flicker, and beside them somebody turns a small wheel with numbers on it. **On the wall hangs a telephone, and under it a note: only for lamps on the list.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `show-your-label`. **Ledger:** the 24 ports: running and vouched for, turned off, running at your own risk, empty. The total is 24 on every step.

| Step | What happens | Vouched for / turned off / own risk / empty | Lines in the log about strangers |
|---|---|---|---|
| 1 | Eight of Dell's own plugs are in | 8 / 0 / 0 / 16 | 0 |
| 2 | Sixteen cheaper ones are pushed in | 8 / 16 / 0 / 0 | 16 |
| 3 | The command is given, and twelve come up | 8 / 4 / 12 / 0 | 16 |
| 4 | For the last four somebody sets the speed by hand | 8 / 0 / 16 / 0 | 16 |
| 5 | One link flickers in the night. Support asks for a plug from the list first | 9 / 0 / 15 / 0 | 16 |

Step 2 makes the claim: sixteen plugs are in good order, and sixteen ports are dark. No one has measured the light and found it bad. Nobody has looked at it. The only trace is a line in the log, and whoever doesn't read it hunts for a fault in the cable. Step 5 is the bill for the cheaper price, and it comes on a night when one has other worries. It may also never come. So the sum is easy to do and hard to trust: what was saved on sixteen, against one night. A single plug of Dell's own in the drawer makes that night shorter.

## Components, builds and tour

- **Categories:** window, lamp, label, doorman, list, paper strip, form, number wheel, telephone.
- **Builds:** Only plugs from the list. Foreign ones without the command. With the command. With the command and the speed by hand.
- **Signature step:** `whole-and-dark`
- **Question:** A new plug from another maker sits in a switch, and the port stays dark. The cable is good. Where should one look first? A: at the other building's power. B: in the log, for a line about a third party. C: in the fan. Answer: B.

## Tests that only this twin has

- The four figures add to 24 on every step.
- A plug is turned off because of its name and never because of its light.
- The command changes nothing for the eight from the list.
- No foreign plug ever moves into the first column.

## Open questions

- What is the exact command on today's OS10, and is it needed in every version? The thread has two, and for some people neither was enough. Dell's own page on it wasn't found.
- Is the turning off only a check of the name, or does the switch also refuse plugs that draw too much power? The second would be a good reason, and the twin should say so.
- Dell also sells switches with SONiC. Do those ask for labels? It may be a build of its own, in which the doorman has gone home.
- The thread mixes cables with plugs on both ends and single plugs. The page should stay with the single plugs.
