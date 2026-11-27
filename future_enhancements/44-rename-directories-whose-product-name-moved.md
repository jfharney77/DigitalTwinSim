# 44. Rename directories whose product name moved

- **Category:** Content and provenance
- **Effort:** small (a day or two)
- **Status:** built 2026-11-25 — three directories renamed (`NvidiaVeraRubinNVL72`, `NvidiaQuantumXPhotonics`, `DellPowerScaleAzure`) with `aliases` in `components.json` honoured by `scripts/dev.sh` and `scripts/smoke.sh`. `DellDataLakehouse` keeps its name on purpose. The directories were untracked, so no `git mv`.

## Problem

Several directory names no longer match the product: `NvidiaVeraRubinNVL144` is sold as NVL72, `NvidiaSpectrumXPhotonics` draws the Quantum-X switch, `DellAPEXFileAzure` and `DellDataLakehouse` carry old names. The mismatch is documented and still surprises.

## Proposal

Rename the directories, and add an alias mechanism so old names and links keep working.

## Design notes

- Add `aliases` to `components.json`; `scripts/dev.sh`, the smoke runner and the hosted link resolver accept an alias.
- Update `ports.json`, CI lists, `Learn/`, `CustomerSetup/` and `scenarios/` in the same commit.
- Rename with `git mv` so history follows.

## Acceptance checks

- `scripts/dev.sh <old name>` starts the renamed twin and prints the new name.
- All link tests pass.

## Risks and open questions

- The sixty newest twins are untracked; commit them before renaming so the rename is recorded as one.
