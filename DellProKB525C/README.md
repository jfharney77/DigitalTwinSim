# DellProKB525C

A twin of Dell Pro 5 Collaboration Keyboard (KB525C). Its one idea: **A keyboard with four meeting keys that only ask: a press passes through Dell's program on the PC and then Zoom or Teams, and since Microsoft closed its way in on 30 June 2026 the keys do nothing in Teams.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProKB525C.md`](../product_specs/DellProKB525C.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProKB525C        # backend :8241, frontend :5414
```

Trace endpoint: `GET /api/press` (7 steps, the last 5 of them the act, `press`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-key-only-asks` (`#tour/the-key-only-asks`); the beat before it, `dark-in-the-browser`, carries the question.

## The act

Eight pairs of a key and a meeting program, in . The rows add to the last column on every step.

| Step | Label | Work | Wait for something on this PC | Ended for good | Pairs the keyboard was made for |
|---|---|---|---|---|---|
| 2 | Nothing installed yet | 0 | 8 | 0 | 8 |
| 3 | Every gate open | 8 | 0 | 0 | 8 |
| 4 | Joined in the browser | 0 | 8 | 0 | 8 |
| 5 | The way in to Teams is taken away | 4 | 0 | 4 | 8 |
| 6 | Three shortcuts on other keys | 4 | 0 | 4 | 8 |

Under the map the reader sets "You meet in" (2 choices) and "The meeting is" (2 choices) and "The PC" (3 choices). The page looks up one of 12 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The way in that Dell's keys used in Teams ends on 30 June 2026. After it the keys for microphone, camera, share and chat "no longer function during a Microsoft Teams meeting". They still work in Zoom. The article was last changed on 12 August 2026. [Dell support article 000438619, retirement of the Teams third-party API](https://www.dell.com/support/kbdoc/en-us/000438619/upcoming-retirement-of-microsoft-teams-third-party-api-integration-for-dell-collaboration-keyboards), read 2026-12-30.
- From version 2.3.0.x on, Dell's program no longer supports the touch keys in Teams. [Dell support article 000438619, retirement of the Teams third-party API](https://www.dell.com/support/kbdoc/en-us/000438619/upcoming-retirement-of-microsoft-teams-third-party-api-integration-for-dell-collaboration-keyboards), read 2026-12-30.
- Dell's advice is three Teams shortcuts on programmable keys: camera, microphone and share. They work only while the Teams meeting is the active window. [Dell support article 000438619, retirement of the Teams third-party API](https://www.dell.com/support/kbdoc/en-us/000438619/upcoming-retirement-of-microsoft-teams-third-party-api-integration-for-dell-collaboration-keyboards), read 2026-12-30.
- The link to Teams had to be switched on in Teams and allowed in the first meeting. It did "not work with Teams on the web". The keys serve one meeting program at a time. Written for the sister model KB900. [Dell support article 000221475, touch controls and Microsoft Teams](https://dell.com/support/kbdoc/en-us/000221475/dell-premier-collaboration-keyboard-touch-controls-not-working-with-microsoft-teams), read 2026-12-30.
- $34.99, up to 15 programmable keys, one cable for USB-C with an adapter for USB-A. "Microsoft Teams support for the collaboration touch controls is supported only through 30 June 2026." Read from a copy of 2026-10-19. [Dell Pro Silent Wired Collaboration Keyboard, KB525C](https://www.dell.com/en-us/shop/keyboards-mice/apd/dell-pro-silent-wired-collaboration-keyboard-kb525c-us-english/dwhmf/-), read 2026-12-30.

**Read elsewhere**

- Dell's program has to be "installed and running". Zoom must be the desktop program, version 5.9.3 or later: "control keys are not supported for the Zoom web browser version". The keys light up "after successfully joining" a meeting. [Dell KB525C user's guide, on a price site](https://gzhls.at/blob/ldb/7/3/1/f/3bb33f9d42eb8a7ada9bc83fc4ee1bebc132.pdf), read 2026-12-30.
- Microsoft announced it for the Teams desktop program on Windows and Mac: "external applications or devices will no longer be able to control Teams meeting or calling functionality". [Microsoft message MC1266901, retirement of legacy meeting and call control APIs](https://mc.merill.net/message/MC1266901), read 2026-12-30.

**Worked out from those**

- Four keys and two meeting programs are 8 pairs. Four of them ended on one day. Three of those four can be replaced by a shortcut; Dell's list has none for chat.

**From memory, not checked**

- The Teams shortcuts pass through Dell's program because the keys were given them there, and Windows hands them to whatever window is in front.

**Chosen for this example**

- The dates of the meetings in the story, the colleague at the other end, and the two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether another way in to Teams has been opened since. Dell's article was changed as late as 12 August 2026 and names only the shortcuts, so the fourth step stands. Its text still speaks of the date as coming; no page that reports the day itself was found.
- The spec knew the browser limit only for Zoom. A Dell article on the sister model says the same of Teams on the web, so the third step holds for both.
- Dell's own program dropped the Teams keys as well, from version 2.3.0.x. The spec didn't have that; it is in the text of the fourth step.
- The order of the touch keys on the map is not that on the keyboard, where they stand in a row above the letters. They are stacked here so that each key's line can be followed.
- Whether a Teams user sees a message when a dark key is pressed is on no page read. The twin says only that nothing happens in the meeting.
- No picture is compared: the spec saw no address for the drawing in Dell's guide.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- eight pairs on every step
- a pair works only when every gate is open
- what has ended never works again
- typing works on every step
- shortcuts replace three keys and only with teams in front
- the strip shows the same pairs as the ledger

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
