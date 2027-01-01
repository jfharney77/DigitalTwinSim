# DellIDRACVideoCapture

A twin of iDRAC9 video capture. Its one idea: **A server's management chip that films its last three starts and its last crash: in the morning you can read what the screen said at night, unless a fourth start has taped over the first or somebody restarted the chip before looking.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIDRACVideoCapture.md`](../product_specs/DellIDRACVideoCapture.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIDRACVideoCapture        # backend :8401, frontend :5574
```

Trace endpoint: `GET /api/night-film` (7 steps, the last 5 of them the act, `night-film`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-line-nobody-saw` (`#tour/the-line-nobody-saw`); the beat before it, `before-you-touch-it`, carries the question.

## The act

The eight starts of the night, in starts. The rows add to the last column on every step.

| Step | Label | On film | Gone, or never filmed | Still to come | All starts of the night |
|---|---|---|---|---|---|
| 2 | The crash, and a first try | 1 | 0 | 7 | 8 |
| 3 | Two more tries | 3 | 0 | 5 | 8 |
| 4 | Five more, and five are taped over | 3 | 5 | 0 | 8 |
| 5 | Somebody reads the line | 3 | 5 | 0 | 8 |
| 6 | Or the chip is restarted first | 0 | 8 | 0 | 8 |

Under the map the reader sets "Somebody comes after start" (8 choices) and "And does this first" (2 choices) and "Filming of starts" (2 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The iDRAC9 keeps films of the last three starts, the newest first, and one film of the last crash. The article was last changed on September 11, 2026. [Dell 000195058, iDRAC9: Crash Screen Capture](https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture), read 2027-01-01.
- "If iDRAC is reset, the boot capture video is not available as it is stored in RAM and is deleted." The article doesn't say where the film of a crash is kept. [Dell 000195058, iDRAC9: Crash Screen Capture](https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture), read 2027-01-01.
- It takes fifty pictures a minute while a server starts and plays them back at one a second. [Dell 000195058, iDRAC9: Crash Screen Capture](https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture), read 2027-01-01.
- One setting has three choices: no films, film until the memory for it is full, or film until the end of the self-test. [Dell 000195058, iDRAC9: Crash Screen Capture](https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture), read 2027-01-01.
- It needs the Enterprise licence, and the right to see the server's screen from afar or an administrator's rights. The time shown is the iDRAC's own. [Dell 000195058, iDRAC9: Crash Screen Capture](https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture), read 2027-01-01.
- The film of a crash can be saved as an .mpg file. The films of starts come in a format of their own and have to be exported to .mov. [Dell 000195058, iDRAC9: Crash Screen Capture](https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture), read 2027-01-01.
- A Dell moderator recommends filming until the end of the self-test, because then all of it is on the film. [Dell community, Video Capture](https://www.dell.com/community/en/conversations/poweredge-hardware-general/video-capture/66fa6d8d1dbf6b33a5298766), read 2027-01-01.
- The iDRAC's written log, the Lifecycle Log, is made to last. By the answers in Dell's forum, from 2013, restarting only the iDRAC doesn't clear it. [Dell community, Clear Lifecycle Logs](https://www.dell.com/community/en/conversations/systems-management-general/clear-lifecycle-logs/647f3016f4ccf8a8de6025fc), read 2027-01-01.
- The list of contents of the iDRAC10 guide has no entry for video capture. So this page is about the iDRAC9. [iDRAC10 User's Guide 1.20, list of contents](https://www.dell.com/support/manuals/en-in/idrac10-lifecycle-controller-v2-xx-series/idrac10_1.20.xx_ug/iDRAC10-Version-120xx-Users-Guide), read 2027-01-01.

**Read elsewhere**

- The guide of the older iDRAC8 describes the same function. "A crash video logs the sequence of events leading to the failure." It counts fifty pictures for a whole start. [iDRAC8 User's Guide, page 282, at a manuals site](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=282), read 2027-01-01.

**Worked out from those**

- Eight starts and room for three films: five are taped over. A start of four minutes makes 200 pictures, and playing them takes three minutes and 20 seconds.

**Chosen for this example**

- The server that crashes at two in the morning and tries eight times, four minutes for each start, the person who comes at eight, the line on the screen that explains the crash, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Whether the film of the crash survives a restart of the iDRAC is still not stated by Dell. The map turns it grey in that step and says so.
- Dell gives no length for the film of a crash. The older guide says that it holds the events leading to the failure, so the twin lets the decisive line be on it, as an example.
- The log that stays is now sourced: in Dell's forum the Lifecycle Log is called persistent, and a restart of the iDRAC alone is said to leave it.
- The contents of the iDRAC10 guide name no video capture, so the twin says iDRAC9 throughout and doesn't promise the function on newer servers.
- The row for what was lost is called "Gone, or never filmed", because the panel can also switch the filming off.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every start is counted once on every step
- there are never more than three starts on film
- a new start never touches the film of the crash
- after a restart of the chip no film of a start is left
- the first film is lost with the fourth start
- four minutes are 200 pictures and 200 seconds

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
