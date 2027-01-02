# Browser smoke tests

One generic Playwright spec (`smoke.spec.ts`) loads every route a component
lists in its `<Component>/frontend/smoke.json` and fails the route when the
page is broken. A component opts in by adding that file; it writes no test code.

## Running

```
scripts/smoke.sh GPU                 # start backend + frontend, run the spec, stop both
scripts/smoke.sh GPU --keep          # same, then leave the servers up to poke at
scripts/smoke.sh --all               # every reference/built/partial component, then a table
npm run smoke -- DellPowerEdgeR760   # the same script through npm
```

`smoke.sh` reads the ports from `components.json`, starts the backend with
`.venv/bin/python -m uvicorn app.main:app` (creating the venv from
`requirements.txt` if it has none) and the frontend with
`npx vite --port <frontendPort> --strictPort` with `API_TARGET` aimed at the
backend. It waits for `/api/health` and the Vite index, runs the spec with
`COMPONENT` and `BASE_URL` set, and kills both process trees on exit.

If something unrelated already holds a registry port, the run stops with
"port N is already in use". For a single component you can move it aside:

```
SMOKE_BACKEND_PORT=8090 SMOKE_FRONTEND_PORT=5290 scripts/smoke.sh GPU
```

With both servers already running (for example from `scripts/dev.sh`), you
can run the spec on its own:

```
COMPONENT=GPU BASE_URL=http://localhost:5173 npx playwright test -c e2e/playwright.config.ts
```

`SMOKE_PYTHON=python3` runs a component that has no `backend/.venv` with that
interpreter instead of making one; it needs fastapi and uvicorn.
`SMOKE_MANIFEST=path/to/other.json` swaps in a different manifest, and
`SMOKE_CHROME=/usr/bin/google-chrome` forces a browser binary.
`@playwright/test` is pinned to 1.63.0 because that release uses the
`chromium-1243` build cached in `~/.cache/ms-playwright`. If that build is
missing, the config falls back to `/usr/bin/google-chrome`.

`SMOKE_LIVE=<dir>` answers a request for a live picture with the file of the
same name in `<dir>` instead of a grey stand-in. Use it to judge whether the
outlines sit on the right parts (`e2e/artifacts/<Component>/live-compare.png`).
Keep that folder outside the repo: the pictures are the vendor's.

## Output

- `e2e/artifacts/<Component>/<route>.png`: a screenshot of each route. The
  viewport is grown to the tallest scrolling container first, because twin
  pages scroll inside the layout rather than the document.
- `e2e/artifacts/<Component>/backend.log`, `frontend.log`: server output.
  Read these first after a startup failure.
- `e2e/test-results/<Component>/`: Playwright traces for failed tests. Open
  one with `npx playwright show-trace e2e/test-results/<Component>/<dir>/trace.zip`.

Playwright empties its output directory at the start of every run, so each
component gets its own. Runs for different components can therefore overlap
(several agents or CI shards on one machine) without deleting each other's
trace files. Before this, overlapping runs failed passing tests at
`browserContext.close` with `ENOENT ... .playwright-artifacts-N/traces/...`;
if you see that error, something is still sharing a directory.
`SMOKE_OUTPUT=<dir>` picks the directory explicitly, `SMOKE_TRACE=off` turns
traces off, and anything after `--` goes straight to `playwright test`:

```
scripts/smoke.sh DellPowerStore -- --grep tour
```

All three directories are gitignored.

## Dark theme and phone width

Two variants of the same run, each a flag on `scripts/smoke.sh` (and on
`scripts/smoke_static.sh`), each with its own screenshot and trace directory
(`e2e/artifacts/<Component>/dark`, `.../mobile`):

```
scripts/smoke.sh DellPowerStore --dark      # page chrome in its dark theme
scripts/smoke.sh DellPowerStore --mobile    # a 390x844 touch phone
```

`--dark` sets `SMOKE_COLOR_SCHEME=dark`, which emulates `prefers-color-scheme`;
the page follows it unless a theme was chosen with the header's toggle. The
accessibility scan's contrast check then runs against the dark tokens.

`--mobile` sets `SMOKE_VIEWPORT=mobile`, which makes the config define the
`mobile` project (390x844, touch) instead of `desktop` (1440x900). On it a
route also fails if the page scrolls sideways (a wide table scrolling inside
its own box is fine), and a manifest's `play` control is tapped instead of
clicked and must be at least 44 px in both directions.

Every route also fails if visible page text is smaller than 11 px
(`--text-min` in `packages/twin-ui/src/tokens.css`). Text inside an `<svg>`,
superscripts and text for screen readers are not counted.

## Keyboard-only and the reader's camera (`keyboard.spec.ts`)

`scripts/smoke.sh <Component> --keyboard` runs `e2e/keyboard.spec.ts` instead of
the smoke spec (it sets `SMOKE_SPEC`, which the config's `testMatch` reads). It
uses the same `smoke.json`: the first route with a `play` block outside the tour
names the control that advances the trace. Three tests, no manifest changes:

- **Keyboard only.** Tab reaches a map region; the region is a named button and
  its name is in the map's generated description; an arrow key moves to a
  neighbour; Enter selects; Tab reaches the play control; Enter advances the
  trace and the polite live region (`[data-map-live]`) says what is lit. No
  mouse is used. A physics map has no "lit" and no live region, so there the
  test stops at "the trace advanced".
- **The reader's camera.** A wheel over an unfocused map does not zoom (the
  page keeps its scroll); Ctrl+wheel does; plus, minus and arrows zoom and pan;
  Reset and `0` return the default view box, compared as a string.
- **Tour hand-over.** The reader zooms, opens `#tour` (the tour's camera, no
  reader controls, reader keys ignored), leaves, and the view box is the one
  they left, compared as a string.

The camera tests skip on a map with no reader camera (the physics maps, GPU).

`DellAlienware` and `compose` fail this check and are known to: the page their
first `play` route opens has no keyboard map.

## What fails a route

Every route is checked for:

- an uncaught page error (`pageerror`)
- any `console.error`, which includes React key warnings and failed resource loads
- any `/api/...` response with status >= 400, or an `/api/` request that fails
  outright (aborted streams are not counted)
- a visible `.an-error` line (every twin renders one when a fetch fails) or
  ErrorBoundary text ("... view hit an error", "something went wrong")
- a body with fewer than 20 characters of text

The manifest can add more checks per route (below). Problems are gathered over
the whole test and reported together at the end, one per line, for example
`api 500: GET http://127.0.0.1:5174/api/poweron` or
`console.error: Warning: Each child in a list ... (at http://.../App.tsx)`.

## Diagram labels against their own fills (DCI-035)

axe's `color-contrast` rule judges text against CSS backgrounds. An SVG
`<text>` drawn on a `<rect>` has none it can find, so axe files it under
`incomplete` ("background color could not be determined because it is
overlapped by another element"), and the axe scan above, which reads only
`violations`, never sees it. `e2e/fixtures/svg_contrast/index.html` shows this.

`e2e/svg_contrast.ts` closes the gap. On every route, once when the page has
rendered and again after the route's `play` action has moved the trace, it
takes every SVG text run (a `<text>`'s own words, and each `<tspan>`), finds
every filled shape of the same `<svg>` painted before it whose fill contains
the run's centre (`isPointInFill`, so `pointer-events: none` decoration still
counts), composites them bottom-up over the page background with their fill
opacity and group opacity, and computes the WCAG 2 ratio. Text under 24 px
(18.66 px bold) at its rendered size needs 4.5:1; larger text needs 3:1. A
halo stroke painted under the glyphs (`paint-order: stroke`) counts as the
background. A gradient, pattern or `<image>` under a label is listed "for
checking by eye", never guessed. A label whose ancestors are below 50%
opacity (a tour peeling a layer back) is counted as faded and not judged.

```
SMOKE_SVG_CONTRAST=report  scripts/smoke.sh DellPowerStore   # print findings, never fail
SMOKE_SVG_CONTRAST=enforce scripts/smoke.sh DellPowerStore   # a finding fails the route
SMOKE_SVG_CONTRAST=off     scripts/smoke.sh DellPowerStore   # skip it
SMOKE_SVG_CONTRAST_OUT=/tmp/svg scripts/smoke.sh DellPowerStore   # also write each route's findings as JSON
e2e/svg_contrast_fixture.sh                                  # the check's own acceptance run on the fixture page
node --test e2e/svg_contrast.test.ts                         # the WCAG helper's test vectors
```

Unset, the mode is `enforce` for every component (since 2026-12-10, when
GPU's dim labels were the last to be fixed). `e2e/svg_contrast.json` lists
under `enforce` the components seen to pass, light and dark, at the opening
state and after play; a component missing from that list is enforced all the
same. Its `report` list (`component`, `reason`) drops one component back to
printing only, and an entry without a reason fails the run. Its
`allow` list silences one label (`component`, `text` regex, optional `route`)
and must give a `reason`. Findings print in axe's shape, grouped by colour
pair: `svg-text-contrast (serious, 4 nodes, after play x3): #e8eef7 on #5fae4e
(2.35:1, needs 4.5:1) — "GPU" svg.tw-map > g.an-region > text | ...`. The pass
adds well under a second to a route.

The static half, `e2e/check_diagram_contrast.py` (run by the root `pytest`
through `e2e/test_diagram_contrast.py`), needs no browser: it checks twin-ui's
region palette (each family's text on its fill and active fill) and the local
activity ramps registered in `e2e/diagram_contrast.json`, sampled at 11 points.

## Manifest schema: `<Component>/frontend/smoke.json`

```json
{
  "routes": [
    {
      "hash": "",
      "name": "poweron",
      "svg": true,
      "visible": [".phase"],
      "text": ["Telemetry"],
      "play": { "click": "button:text-is('Step')", "watch": ".phase", "times": 2 },
      "ignoreConsole": []
    },
    { "hash": "#anatomy", "name": "anatomy", "svg": true, "text": ["Overview"] }
  ],
  "ignoreConsole": [],
  "ignoreApi": []
}
```

| Field | Required | Meaning |
|---|---|---|
| `routes` | yes | Non-empty list. Each route becomes one test, loaded fresh at `BASE_URL/` + `hash`. |
| `routes[].hash` | yes | `""` for the landing page, otherwise the hash with its `#` (`"#anatomy"`, `"#usecases"`, `"#live/tour"`). |
| `routes[].name` | no | Screenshot file name. Defaults to the hash with unsafe characters replaced, or `root`. |
| `routes[].svg` | no | `true` requires at least one visible `<svg>` of at least 100×80 px, so a diagram and not just an icon (24 px tall is enough with `--mobile`). Set it on diagram pages. |
| `routes[].visible` | no | CSS/Playwright selectors, each of which must match a visible element. These are also the "page has rendered" wait, with a 15 s limit per item. |
| `routes[].visibleOnDesktop` | no | The same, but not waited for with `--mobile`: a phone shows one map of a comparison at a time. |
| `routes[].text` | no | Strings that must appear visibly on the page (substring match, first match used). Use headings that only exist once data has loaded. |
| `routes[].play` | no | Interaction check. Reads the text of `watch`, clicks `click` `times` times (default 1, 150 ms apart), then requires `watch`'s text to change. |
| `routes[].ignoreConsole` | no | Regexes; a problem line matching one is ignored for this route. |
| `ignoreConsole` | no | The same, for every route. The match runs against the whole problem line, including its `(at <url>)` suffix. |
| `ignoreApi` | no | Regexes matched against the URL of a failing `/api` request; matches are not reported. |
| `livePictureHosts` | no | Hosts this twin may show a live picture from ([`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md#live-pictures)). Each must also be in `LIVE_HOSTS` in the spec. Requests to them are answered with a grey stand-in, so the run needs no internet. |

Add every `ignore*` entry with a comment in your report explaining why. They
exist for failures outside the app, like a hotlinked image host that is
unreachable offline, and should not be used to hide app bugs.

## Writing a manifest: what works

- Playback controls come from the shared `ControlPanel` in `packages/twin-ui`.
  Every trace twin therefore has a `button:text-is('Step')` and a `.phase` status line,
  so the `play` block above works unchanged on most twins. Physics apps have
  their own controls. Check their markup before copying it.
- `text` and `visible` are the waits. Without them the checks run once the
  `load` event fires, plus up to 5 s of network idle, and a page that fetches
  late could pass while still empty. Name something that only renders after
  the fetch returns.
- Pages holding an SSE stream (GPU `#live`) never reach network idle. The spec
  gives up after 5 s and carries on, which is expected.
- One route takes 1–2 s once the servers are up. Startup takes 5–15 s when the
  venv exists, and a minute or more when it has to be built.
- Anchor only on content every checkout has. Anything built from gitignored
  runtime data (GPU's `#live` recordings list, read from `backend/sessions/`)
  is empty on a fresh clone or a CI runner.
- `text` uses the first match, and an SVG `<title>` tooltip counts as a match
  that is never visible. Pick strings that do not also appear in a diagram's
  hover titles.
- Each test's title is the hash plus the route's `name`, so two routes on the
  same hash need different `name`s.
- `--all` treats a component without a manifest as "no manifest", not a failure.
  A startup failure is reported as "FAIL (startup)", separate from a test failure.
- Several agents running smoke at once should keep their own scratch files
  (explore scripts, logs, screenshots) in a per-component directory; the
  harness's own output is already per component.
- Stop `--keep` with Ctrl-C in the foreground, or with `kill -TERM <smoke.sh pid>`.
  Find the pid with `pgrep -f '[s]moke.sh DellPowerStore'`; a plain
  `pkill -f 'smoke.sh DellPowerStore'` also matches, and kills, the shell running it.
  SIGINT sent to a background job is ignored by bash. If `smoke.sh` is killed with
  SIGKILL, its servers are left running on the component's ports.

## Feature checks against a live component

`e2e/run_check.sh <check> <Component> [...]` starts one component's backend
and vite server on its registry ports (the `scripts/smoke.sh` recipe), runs
`node e2e/<check>.check.mjs` against it and stops both by PID. Do not run it
on a component whose smoke test is running: they use the same ports.

| Check | Pilots | What it asserts |
|---|---|---|
| `flowpath` | `DellIR7000`, `DellPowerSwitchSN6000`, `NvidiaKyber800VDC` | Each flow path in the anatomy draws one animated marker element where its trace field is above zero and none where it is zero; more flow is never slower; under `prefers-reduced-motion` nothing on the page animates and arrowheads and a rate label show instead; the legend says speed is not a velocity. |
| `isometric` | `DellPowerEdgeR760`, `DellPowerEdgeXE9680`, `NvidiaVeraRubinNVL72` | The anatomy page opens top-down; the isometric view's hit targets match its drawn faces at every sample point; real clicks on a top, a left and a right face select those regions; Explode lifts the upper levels with no tour; the tour draws the same view and lifts peeled layers. |
| `compare` | `DellPowerSwitchZ9964F`, `NvidiaKyber800VDC`, `NvidiaQuantumXPhotonics` | `#compare` draws two maps; both panes show the same step after every Step and at every animation-frame sample during playback; differing regions are outlined; the trace-page toggle opens and closes it; at 390 px one map shows and the switch and a swipe change which. |
| `reduced_motion` | every frontend (all 119 green on 2026-12-10; CI job `e2e-reduced-motion`, generated by `scripts/gen_ci.py`) | With `prefers-reduced-motion: reduce` no endless animation runs on any route in `smoke.json`, every fan or pump dash line (`.flow-*`) ends in the shared `#twin-flow-arrow` arrowhead, and a lit region keeps a heavier outline in a different colour (a lit ghost keeps its fixed dotted outline and is judged on colour); with no preference, a twin whose source sets `region-active` does pulse. Honours `SMOKE_BACKEND_PORT` / `SMOKE_FRONTEND_PORT` for one component. |

Each check reads the anatomy and the trace from the API and derives its steps
and regions from them, so a new pilot needs no change to the check.
