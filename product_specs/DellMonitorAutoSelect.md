# Dell monitor Auto Select: follows the computer that makes a noise, not the one you are working on

- **Twin:** `DellMonitorAutoSelect` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellUltraSharp52` shows four computers on one panel at once, so none has to give way. `DellProP27Conferencing` switches the hub, and with it the camera. The spec for `DellMonitorOffCharging` is about a monitor that looks off. This one is about who decides which computer is seen.

## The idea

Two computers hang on one monitor, and the monitor has two sockets. It would be a nuisance to press a button each time, so the monitor looks for itself. If a socket has a picture, it shows it. That works very well, as long as only one of the two has something to say. But the monitor doesn't know at which one somebody is working. It sees only whether a socket is alive. A laptop that is plugged in to charge has a picture, and so the screen jumps to it in the middle of a sentence. A computer that nobody has touched for ten minutes goes to sleep, and the monitor takes that as a reason to look round again, and for a moment or for longer there is nothing to see. And a laptop that is switched off but still on its cable can look like one that is there. The setting isn't broken. It answers a different question from the one the person at the desk has.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Auto Select lets the monitor scan for available inputs, and it is on as delivered | read from Dell's guide for the U2424H and U2424HE, summarised ([page 74](https://manualowl.com/m/Dell/U2424H/Manual/712753?page=74)), in a copy |
| A second setting covers USB-C and has three values: ask each time, always switch, never switch | read in the same guide, and in the one for the P3424WE ([page 58](https://www.manualslib.com/manual/3170590/Dell-P3424we.html?page=58)) |
| That second setting works only while the first is on | read in both |
| On a U3419W the screen went black when the computer that was **not** being shown went to sleep. Turning Auto Select off ended it | read in Dell's forum, summarised ([thread](https://www.dell.com/community/Monitors/U3419W-goes-to-sleep-if-the-non-active-source-goes-to-sleep/m-p/7506674/highlight/true)). The advice came from Dell's community manager |
| On a P2422HE the monitor did not go over to the desktop while a laptop that was switched off still hung on USB-C | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/monitors/p2422he-input-source-not-switching-to-dp-automatically/647fa3b1f4ccf8a8de9a2308)). It is marked as unsolved |
| That a socket tells the monitor only whether there is a signal, and nothing about the person | inferred |
| The minutes in the trace | illustrative |

**Added up:** in an hour with a surprise the person loses 2 or 3 minutes of 60. It isn't the time that annoys. It is that they didn't press anything.

## The picture

No address of a picture was seen. Use a drawing of a desk with a monitor and two computers. Do not copy anything.

## The map

A desk from above, with one monitor in the middle, a desktop on the left and a laptop on the right. **A cable runs from each to the monitor, and where it goes in there is a small ear.** **Behind the screen sits a figure with its back to the chair. It hears both ears and turns the picture to whichever speaks up.** On the chair somebody is typing, and a dotted line goes from their eyes to the computer they mean. **The figure can't see that line.** On the edge of the monitor there is a small switch with three positions beside the laptop's ear: ask, always, never. **A second switch, above it, sends the figure home, and then there is only a button under the screen's edge.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `whoever-speaks-up`. **Ledger:** the 60 minutes of one working hour: the screen shows the computer being used, the other one, nothing. The total is 60 on every step, and each step is an hour of its own.

| Step | What happens | The right one / the other / nothing | Times the person reaches for the monitor |
|---|---|---|---|
| 1 | Only the desktop is on | 60 / 0 / 0 | 0 |
| 2 | A laptop is plugged in to charge, and USB-C is set to "always" | 58 / 2 / 0 | 1 |
| 3 | The person works on the laptop, and the desktop falls asleep | 58 / 0 / 2 | 1 |
| 4 | The laptop is shut down and left on its cable, and the desktop is started | 57 / 0 / 3 | 1 |
| 5 | Auto Select is off, and the person changes computers twice | 59 / 1 / 0 | 2 |

Step 3 makes the claim: the computer that matters was working the whole time, and the screen went dark because of the other one. Step 5 is the cost of the cure. The person reaches for the monitor more often than before, and each time it is because they want to. Somebody with only one computer that is plugged in and out should leave the setting alone.

## Components, builds and tour

- **Categories:** monitor, socket, ear, figure, desktop, laptop, switch, button.
- **Builds:** On, with USB-C set to "ask". On, with "always". On, with "never". Off.
- **Signature step:** `dark-because-the-other-one-slept`
- **Question:** You are working on a laptop on a monitor with Auto Select on. The desktop on the second socket goes to sleep, and the screen goes black. What is the first thing to try? A: a new cable. B: turning Auto Select off. C: a new driver. Answer: B.

## Tests that only this twin has

- The three figures add to 60 on every step.
- With Auto Select off, the picture never changes without a press.
- The USB-C setting has no effect when Auto Select is off.
- The model never uses where the person is looking, and no step depends on it.

## Open questions

- Why does the screen go black when the computer that isn't shown falls asleep? The thread gives the cure and not the reason. The twin should show it as seen and not explain it.
- Is it the same on monitors sold today? The two cases are on a U3419W and a P2422HE.
- With Auto Select off, does a monitor still leave a dead socket? In another thread somebody says that theirs does, and nobody answered. It should be tried.
- Monitors with a keyboard switch have a rule of their own for which computer gets the keyboard. It belongs in a second build.
