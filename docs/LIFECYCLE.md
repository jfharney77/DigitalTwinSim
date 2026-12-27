# Component lifecycle

Every top-level component directory has a `status` in `components.json`. The
status tells a reader, human or agent, whether a directory is something to
demo, something to finish, or something to leave alone. `scripts/dev.sh --list`
prints it, and the component tables in `CLAUDE.md` and `README.md` are sorted
by it.

The status is editorial: it lives in the `EDITORIAL` table in
`scripts/gen_components.py`, because reading the source cannot tell you whether
a component is the pattern the others follow or an experiment nobody finished.
Change it there, then run:

```bash
python3 scripts/gen_components.py   # rewrites components.json
python3 scripts/gen_docs.py         # rewrites the tables in CLAUDE.md and README.md
```

CI runs both with `--check`, so a status change that skips this step fails the
`component-index` job.

## The five statuses

| Status | Meaning | Rule |
|---|---|---|
| `reference` | Fully built, and the pattern new components copy. | Changes here should be made deliberately, because they propagate by imitation. |
| `built` | Fully built: backend, frontend, tests, reading levels, documentation. Demo-ready. | Its suite is green in the root `pytest`, and its frontend builds. |
| `partial` | Runs, but something a `built` component has is missing. | Its `README.md` opens with a `## What's missing` block of about three lines. `gen_components.py` refuses to write `components.json` otherwise. |
| `scaffold` | A spec with reserved ports and no code. | `scripts/dev.sh <name>` says so and points at the spec instead of failing. |
| `archived` | No longer maintained or demoed. | Lives under `archive/<name>/`, not at the top level. `gen_components.py` scans `archive/` and refuses a mismatch in either direction. |

## Where things stand

`components.json` is the live count; the figures this section used to carry
(3 `reference`, 38 `built`, 1 `partial`, 7 `scaffold`) were from September
2026 and are not kept up here.

The references are `GPU` (the pure-engine and trace pattern),
`DellPowerEdgeR760` (the chassis twin) and `DellPowerEdgeR760Thermal` (the
scenario-driven physics simulator).

No component is `partial`. `DellPowerScale` was promoted to `built` in
September 2026 once its trace steps were leveled and it gained a README.

**Update, 2026-12-18.** `DellCircularDesign`, the last `partial` component,
was promoted to `built` (DCI-355). The three gaps this section listed for it
had closed or stopped applying: its ten trace steps are authored at all five
reading levels (`tests/test_leveling.py`), its `initial_spec.md` says built,
and per-component guidance now lives in `<Component>/CLAUDE.md`, which it
gained with the promotion. On that day its backend suite passed (84 tests),
its frontend built, and its ten smoke routes passed. Its README had also
listed "no `CustomerSetup/` page"; the rule for `built` above does not ask
for one.

The seven `scaffold` components are the specs the twin-discovery loop left
behind (`LOOP_LOG.md` has the table): `DellAIDataPlatform`, `DellAPEX`,
`DellAutomationStudio`, `DellMDR`, `DellObjectScale`, `DellPowerEdgeXE7745`,
`DellTelecomBlocks`. They are future work, not abandoned work. They stay at
the top level until someone builds them or decides not to, and in the second
case they become `archived` and move under `archive/`.

**Update, 2026-11-25.** The seven scaffolds were triaged. Four were archived and moved under `archive/` (`DellAIDataPlatform`, `DellAPEX`, `DellAutomationStudio`, `DellPowerEdgeXE7745`), two are kept as scaffolds with a reason (`DellMDR`, `DellTelecomBlocks`), and `DellObjectScale` was built. Every scaffold and archived spec now carries a dated `decision` in `components.json`, from `SCAFFOLD_DECISIONS` in `scripts/gen_components.py`, and the generator refuses one without it. The paragraphs above and below describe the state before that.

Nothing is `archived` yet, so no directory has moved. The procedure for
archiving a component, and the loose files at the top level that are not
components, are listed in `DEFERRED_ACTIONS.md` at the repo root. Moving
directories breaks relative links and port registrations, so every move there
is a reviewed step, not something a script does on its own.

## Changing a status

- `scaffold` to `built`: build it, add its `ports.json` entry, set the status,
  regenerate. The root `pytest` picks up its tests once
  `scripts/gen_root_pytest.py` has written its `backend/conftest.py`. Add it to
  the `SHARD` list in `.gitlab-ci.yml`; `gen_root_pytest.py --check` fails
  until you do.
- A twin that states a shelf, list, launch or subscription price registers it
  in `price_watch.json`. `python3 scripts/price_watch.py` lists the prices due
  another look; `--check` fails when the copy no longer states a registered one.
- `built` to `partial`: add the `## What's missing` block to the top of the
  README first, or the generator will refuse.
- `partial` to `built`: close the gaps, delete the block, set the status.
- anything to `archived`: follow the archive steps in `DEFERRED_ACTIONS.md`.
