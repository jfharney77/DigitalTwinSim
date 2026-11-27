# 39. Unit tests for the shared frontend package

- **Category:** Verification
- **Effort:** medium (about a week)
- **Status:** proposed

## Problem

Beyond the browser smoke test there is no frontend test. `packages/twin-ui` holds the tour player, the camera tween and the static fetch layer, and a regression there breaks every twin at once.

## Proposal

Add Vitest and Testing Library to `packages/twin-ui` and test its logic.

## Design notes

- Pure functions first: `motion.ts`, narration splitting, and the `safe`/`queryName`/`bodyKey` naming in `staticApi.ts`.
- Check the file-naming contract against `build_static.py` and `twinkit/static_dispatch.py` with shared fixtures, since all three must agree.
- Component tests for `TourPlayer` with fake timers.

## Acceptance checks

- The three implementations of the naming contract produce identical names for a shared fixture list.
- The package's tests run in CI.

## Risks and open questions

- Adding dev dependencies touches the root lockfile; do it deliberately in one commit.
