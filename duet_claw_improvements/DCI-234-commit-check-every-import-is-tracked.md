# DCI-234 A commit check that every import resolves to a file git tracks: John's `15ddf9c5` imports about 130 modules that were never committed and registers 16 twins with no directory, and every local check passed because the files are on his disk

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

`15ddf9c5` ("WIP: new improvbements", 2026-12-11 23:26 ET) changes 857
files and **adds none**. Its edits import new modules (`twinkit/fancontrol.py`,
`twinkit/restrictions.py`, `PhysicsFabric/frontend/src/linkGlyphs.ts`,
`NvidiaRunAI/backend/app/power.py` and so on), and `components.json`,
`CLAUDE.md`, `ports.json` and `budgets.json` register 16 new twins
(`DellPowerEdgeR760xs`, `DellPowerEdgeR7625`, `DellProMaxMicro`,
`DellPro7Webcam` and twelve more) whose directories are not in the
commit. It also deletes `PhysicsFabric/backend/app/linkphy.py` and
`PhysicsME5/backend/app/durability.py`, whose `twinkit/` replacements are
among the missing files. On a fresh clone the backends of PhysicsClient,
PhysicsFabric, PhysicsCDU, PhysicsME5, R760Thermal, NvidiaRunAI and many
others fail at import, so no test in them can run. On the author's machine
everything passes, because the new files exist there untracked.

A scratch resolver run on both trees (Python imports by AST, TypeScript
relative imports by regex, both resolved against `git ls-files`) found 5
unresolved targets on `15ddf9c5~1`, all false positives of the scratch
resolver, and 132 on `5f368ec`, imported from 134 files, plus the 16
registered directories. So the net is about 127 modules and 16 twins. A
check that resolves against **the git index rather than the disk** would
have stopped the commit.

## Motivation

- The catalog's review step found 89 items partly built in `15ddf9c5`
  whose remaining pieces are exactly these missing files; until they are
  committed, none of that work can be checked or merged, and a clone of
  `add-ai-factory-twins` does not run.
- The repo already has many generators with `--check` (components, docs,
  CI shards, golden digests, budgets), but each reads the disk, so an
  untracked file satisfies them.
- It is cheap: one pure script, a hook and a CI job.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `scripts/gen_components.py --check` (run in the `component-index` CI job)
  builds `components.json` from disk; on a clean clone it would flag the 16
  directories, but only in CI, after the push.
- `scripts/build_frontends.sh` already treats "uncommitted and untracked
  files" as changes when deciding what to rebuild, so the repo knows the
  distinction but does not enforce it.
- No pre-commit hook and no import-resolution check exist.

## Proposed design

`scripts/check_tracked_imports.py` (stdlib only):

1. `tracked = git ls-files` (with `--cached` so staged files count, and an
   `--index` flag for the pre-commit hook that reads the staged tree).
2. **Python:** parse each tracked `.py` with `ast`; resolve relative
   imports against the file's package, `app.*` against the component's
   `backend/`, and `twinkit.*` against the root; for `from pkg import
   name`, accept either `pkg/name.py`, `pkg/name/__init__.py` or a name
   defined in `pkg/__init__.py`. Ignore third-party and stdlib modules
   (anything whose top-level name is not a tracked directory).
3. **TypeScript / JavaScript:** for each tracked `.ts`, `.tsx`, `.mjs`,
   resolve `from "./x"`, `import("../y")` and `import "./z.css"` with the
   bundler's extension order (`.ts`, `.tsx`, `.js`, `.mjs`, `/index.ts`,
   `/index.tsx`) and accept a tracked target only.
4. **Registries:** every `directory` in `components.json`, every key of
   `ports.json` and `budgets.json`, and every `source` path in
   `sources.json` files must be tracked.
5. Output: one line per missing target with the files that import it,
   exit 1 if any. An allow-list file (`scripts/tracked_imports_allow.json`)
   takes `{target, reason}` entries for generated files, and an entry with
   no reason fails, as the repo's other allow-lists do.

Wiring:

- `.githooks/pre-commit` runs it with `--index`; `scripts/dev.sh
  --install-hooks` sets `core.hooksPath` (opt-in, documented in
  CONTRIBUTING or CLAUDE.md).
- A `tracked-imports` job in the `validate` stage of `.gitlab-ci.yml`, and
  the same step in `.github/workflows/pages.yml` before the build.

## Implementation steps

1. Write the script with tests in `scripts/tests/test_tracked_imports.py`:
   a temporary git repo where a tracked file imports an untracked one
   (fails), a staged one (passes with `--index`), a third-party module
   (passes), and an allow-list entry with no reason (fails).
2. Run it on `15ddf9c5~1` and drive its false positives to zero (the
   scratch run's five came from `Learn/` and `scripts/` path conventions).
3. Run it on the current head and attach its list to the commit that adds
   the missing files, so the list is the checklist.
4. Add the hook, the CI jobs and one paragraph in `CLAUDE.md`.

## Acceptance criteria

- On `15ddf9c5~1` the script exits 0.
- On `5f368ec` it exits 1 and names, among others,
  `twinkit/fancontrol.py`, `twinkit/restrictions.py`,
  `PhysicsFabric/frontend/src/linkGlyphs.ts` and the 16 directories.
- With the hook installed, committing a file that imports an untracked
  file is refused with that file's name.
- Runs in under 5 seconds on the whole repo.

## Effort estimate with reasoning

M (about 4 hours): the resolver rules are simple but have to match how
each backend's `sys.path` and Vite's resolution actually work, and the
false positives on the clean tree must reach zero before it can gate
anything.

## Risks

- Path conventions differ between twins (`app.*` from `backend/`,
  `twinkit` from the root, Learn's own layout); test on the clean tree
  first so the check never blocks a good commit.
- A hook is opt-in; the CI job is the backstop.
- It does not prove the missing files are correct, only that they exist
  in the commit.

## Status history

- 2026-12-12: Proposed (00:00 ET slot). `15ddf9c5`'s file list read
  (`git show --diff-filter=A` is empty; two deletions, one rename) and a
  scratch resolver run on `15ddf9c5~1` and `5f368ec`; counts are from
  that run.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
