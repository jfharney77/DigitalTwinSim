# Dell DisplayPort monitor at night: says nothing when it goes dark, and the PC takes it for gone and carries your windows away

- **Twin:** `DellMonitorWindowShuffle` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellUltraSharp52` divides one panel among four computers. `DellDisplayPeripheralManager` passes a keyboard to a second computer. `DellOptimizer` takes a turned head for an empty chair. This one is that mistake between two machines: the PC takes a sleeping screen for an unplugged one.

## The idea

Two screens stand on a desk, and on them lie twelve windows, each in its place. Some people need weeks until everything lies right. In the evening one of the screens goes dark. Now a PC constantly asks along its cable whether anybody is there. Some monitors go on answering in their sleep. Others switch off so thoroughly that nobody answers. Then the PC does what would be right if somebody had carried the screen away. It doesn't want to leave any window where nobody could reach it, so it gathers up all of them and puts them on the screen that is left, one over the other and squeezed small. In the morning the second screen wakes and reports. The PC greets it like a new one and leaves it empty. Nothing is lost, nothing is broken, and seven windows have to be carried back, every morning. Newer versions of Windows try to remember where things were. Dell's own program for its monitors has a way of writing it down as well.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With some Dell 4K monitors on DisplayPort, all open windows can be made smaller and moved to the corner after the PC wakes. Dell names the P2415Q, P2715Q and UP3214Q and says that other makers' monitors do it too | read from Dell in German, summarised ([article sln295708](https://dell.com/support/article/de/de/debsdt1/sln295708/display-windows-move-resize-after-resuming-from-sleep-state)) |
| Dell's way out there is to set the monitor to half its refresh rate, 30 Hz | read in the same article |
| With a U3415W, switching off made Windows treat it as unplugged, and with two U2713HM on the same desk it didn't | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/monitors/windows-move-and-resize-when-u3415w-monitor-is-powered-off/647f5f03f4ccf8a8dea32d60)) |
| Microsoft calls it "Rapid Hot Plug Detect", says that it concerns DisplayPort with more than one screen, and has softened it since Windows build 21287 | read at Microsoft, summarised ([blog](https://devblogs.microsoft.com/directx/avoid-unexpected-app-rearrangement/)) |
| Dell Display Manager could be made to write down the layout before sleep and put it back. "Not foolproof", says one who did it | read in Dell's forum, summarised ([thread](https://dell.com/community/Monitors/DDM-registry-tweak-fixes-Windows-move-and-resize-after-waking-up/td-p/6074120)) |
| That the monitor falls silent on the line by which the PC notices it | from memory |
| Twelve windows, seven of them on the large screen | illustrative |

**Added up:** 12 windows, 5 on the small screen and 7 on the large one. If carrying one back takes 10 seconds, that is 70 seconds a morning, and about four and a half hours in 230 working days.

## The picture

No address of a picture was seen. Use a drawing of a desk tidied up by somebody else. Do not copy anything.

## The map

Two desks side by side, a large one and a small one, joined by a thread with a bell on it. On both lie papers, neatly arranged. **Between them stands a helper who pulls the thread every few seconds and listens for the bell.** In the evening the lamp above the large desk goes out, **and with it the bell falls silent.** **The helper nods, gathers up all papers from the large desk and puts them on the small one in a heap.** In the morning the lamp is on again, the bell rings, and the large desk is there, wiped clean. **The heap on the small one is as tall as a cup.** At the edge stands a third desk. Its lamp is out as well, but the bell goes on ringing faintly, and its papers lie as before. On the wall hangs a sheet with a drawing of where everything belongs, and a pencil on a string. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `who-is-still-there`. **Ledger:** the 12 windows on the desk: in their place, in the wrong place. The total is 12 on every step.

| Step | What happens | In place / in the wrong place | Screens the PC believes in |
|---|---|---|---|
| 1 | Evening. Everything lies as it should | 12 / 0 | 2 |
| 2 | The large screen goes dark and no longer answers. The PC clears it | 5 / 7 | 1 |
| 3 | Morning. The screen is there again, and it is empty | 5 / 7 | 2 |
| 4 | Somebody carries seven windows back | 12 / 0 | 2 |
| 5 | The next morning, with the layout written down beforehand and put back by a program | 12 / 0 | 2 |

Step 3 makes the claim: both screens are back, and the order isn't. For the PC there is no connection between the two events. In the evening a screen left, and in the morning one came. Each time it did the polite thing. What is missing is the thought that it was the same one. Step 5 supplies it, and it needs a program that runs, a list that is up to date, and the same screens in the same sockets. The older cure from Dell's page has a price of its own: at half the refresh rate the mouse crawls all day, so that the windows lie still at night.

## Components, builds and tour

- **Categories:** large desk, small desk, lamp, bell, helper, paper, heap, sheet with the order.
- **Builds:** A monitor that falls silent. One that goes on answering. A PC that remembers. The monitor set to 30 Hz.
- **Signature step:** `both-are-back-and-the-order-is-not`
- **Question:** Each morning all windows lie on the small screen, and the large one is empty. What happened in the night? A: the large one is broken. B: it went dark without answering, and the PC took it for unplugged. C: somebody was at the desk. Answer: B.

## Tests that only this twin has

- The two figures add to 12 on every step.
- No window is ever closed.
- A monitor that answers in its sleep never loses a window.
- With only one screen the act doesn't happen.

## Open questions

- Which monitors that Dell sells today still do it? All models named here are old. If none does, the twin must be told as a story about Windows before 11, or left out.
- Dell's monitors have a setting for how deep they sleep, from memory. Its name and effect should be looked up, for it would be a better cure than the 30 Hz.
- Does Dell Display and Peripheral Manager offer the saving of a layout openly today? The forum tells of a hidden switch in an older program.
- Is the cause in the monitor, the graphics driver or Windows? Microsoft's text blames no one, and the page should do the same.
