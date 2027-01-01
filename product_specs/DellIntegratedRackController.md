# Integrated Rack Controller: lets a leak drip for up to five minutes, so that the servers can be shut down before their water is cut off

- **Twin:** [`DellIntegratedRackController/`](../DellIntegratedRackController/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIR7000` has a branch that leaks and compares two orders, power first or valves first. This twin is the box that has to choose, and it is about the minutes in between and who asks for them.

## The idea

In a rack cooled by water a wet sensor calls for two things at once, and they fight. Close the valves, and the water stops, but a hundred kilowatts of chips have nothing to cool them. Leave them open, and the servers can finish and switch off, but it drips. The controller settles this with a clock. When its rope sensor gets wet it starts a countdown, which somebody has set to between 0 and 300 seconds. Until it ends nothing is closed. A program on another machine can use the time to move work away and shut the servers down, can ask for more, or can say that it is done. If nobody says anything, the valves close anyway.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "A standalone, purpose-built IoT device designed to detect and manage leaks at the rack level" | read from Dell, summarised ([user's guide 1.0.0](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/irc_1.0.0_ug/About-Integrated-Rack-Controller?guid=guid-e3a06dc3-62c1-4945-9c71-e98dd5a4a149&lang=en-us)) |
| By default one rule is active. On a leak it "turns off the Rack Isolation Valves" | read from Dell, summarised ([policy settings](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/irc_1.0.0_ug/policy-settings?guid=guid-54d83a21-3bb4-4934-b765-968ff228684f&lang=en-us)) |
| A timeout of 0 to 300 seconds holds the answer back, to shut down equipment or move work. A signal starts the count again, and another says that all is done, and then it acts at once. Both go through a programming interface only. The page gives no default time | read from the same page |
| The rope sensors know only wet or dry, and are connected to the controller directly | read from Dell, summarised ([paper](https://www.dell.com/en-us/infohub/articles/rack-scale-management-protection-and-automation-for-ai-infrastructure-with-dell-integrated-rack-controller)) |
| The same paper describes a later form that can also switch servers off by itself. With a cooling unit inside the rack it only sends those orders, and with one in the row it closes the valve too | read from the same paper |
| It sits at the 24th place of an IR7000 rack and has a drip tray | read from Dell, summarised ([service manual](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/pe_irc_ism_pub/integrated-rack-controller-overview?guid=guid-e7cce43e-3ec7-4db8-9256-ba276cfda1a1&lang=en-us)) |
| 36 servers in the rack, 90 seconds to shut them down in good order | illustrative |
| Half a litre a minute from the leak | illustrative, and the same figure that the `DellIR7000` twin uses |

**Added up:** 90 seconds at half a litre a minute are 0.75 litres. 120 seconds are one litre, and the longest time that can be set, 300, is two and a half.

## The picture

- **The controller:** [Dell's page](https://www.dell.com/support/manuals/en-us/integrated-rack-controller/pe_irc_ism_pub/integrated-rack-controller-overview?guid=guid-e7cce43e-3ec7-4db8-9256-ba276cfda1a1&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/pe_irc_ism_pub/images/GUID-AA3DD4A1-53BE-47E5-950A-311733788739-low.jpg).
- **In the rack, with its tray:** the same page, [the picture](https://dl.dell.com/content/guides/public/Html/pe_irc_ism_pub/images/GUID-DAE570AD-1EA3-4E00-8143-650F4E196B19-low.jpg), three callouts.

The addresses come from Dell's page; the pictures were not looked at. Pair the controller, the stiffener and the power part that the callouts name. The rope and the valves are elsewhere in the rack and were not seen in a figure. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The rack from the back: 36 servers in two groups with **the controller between them**. Down both sides the pipes, at the bottom **the two valves** and **the rope along the floor**, with one wet spot. Above the rack **a clock that counts down**. To the right the console that can speak to it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `drip`. **Ledger:** servers in the rack: working, shut down in good order, cut off from their water while working. The total is 36 on every step. Beside it: litres on the floor.

| Step | What happens | Working / shut down / cut off | Litres |
|---|---|---|---|
| 1 | The rope is dry | 36 / 0 / 0 | 0 |
| 2 | The rope is wet and the clock is set to 0. The valves close at once | 0 / 0 / 36 | 0 |
| 3 | The same leak with the clock at 120 seconds. It counts, and nothing is closed | 36 / 0 / 0 | 0 |
| 4 | After 90 seconds the last server is off. The console says so, and the valves close then and not at 120 | 0 / 36 / 0 | 0.75 |
| 5 | The same leak on a night when the console is down. Nobody speaks, and at 120 the valves close | 0 / 0 / 36 | 1 |

Step 4 makes the claim. Its cost is three quarters of a litre under a rack full of power, taken on purpose. Step 5 is what the clock is really for: it must end by itself.

## Components, builds and tour

- **Categories:** rope sensors and sensors inside servers, valves, the clock, the console and its two signals, servers that protect themselves, cooling unit in the rack or in the row, alarms, what a wet floor means.
- **Builds:** A training cluster where a stopped job loses hours, whose console can save the work in two minutes. A rented room with nobody's console connected, where the clock should be at 0 or close to it.
- **Signature step:** `dry-floor-or-clean-stop`
- **Question:** The clock is set to 300 seconds. After 60 the console reports that every server is off. When do the valves close? A: at 60. B: at 300. C: when a person comes. Answer: A.

## Tests that only this twin has

- The three figures add to 36 on every step.
- Litres are the time until the valves close multiplied by the leak, and never typed in.
- The valves always close in the end, with or without a console, and no run lasts longer than the time that was set.
- With the clock at 0 no server is ever shut down in good order.

## Open questions

- Whether every signal starts the count again without limit. If so, a console that hangs in the wrong way could keep the valves open for hours, and test three is wrong.
- What a server does in the seconds after its water stops. It has its own protection and may switch off cleanly, and then the third column needs a kinder name.
- The guide read is for version 1.0.0, and the paper describes more. Find the current version before the build.
