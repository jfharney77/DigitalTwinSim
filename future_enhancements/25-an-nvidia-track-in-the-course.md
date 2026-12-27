# 25. An NVIDIA track in the course

- **Category:** Teaching
- **Effort:** medium (about a week)
- **Status:** built before 2026-12-04 — the NVIDIA modules (N1 to N8) and the `nvidia` track are in `Learn/course.js`; spec 51 added a failure stop to each twin and spec 27 added four lab stops.

## Problem

The twenty NVIDIA twins are registered and tested but absent from `Learn/`. The course still ends at the Dell AI-factory capstone and never teaches the GPU-software layer those twins cover.

## Proposal

Add course modules for the NVIDIA twins and a track that orders them from silicon to service: card, DLSS and Reflex, MIG, Triton, NIM, Run:ai, then the rack and facility twins.

## Design notes

- Each module follows the existing shape in `course.js`: a predict-before-you-play question, the tour beat or `#phase=` link that settles it, checks with cites, and a bridge.
- Regenerate shells with `Learn/scripts/gen_pages.py`.
- Every quoted number goes in `pins`, so `test_quoted_numbers` reads it from the twin's trace.

## Acceptance checks

- `pytest Learn` passes with the new modules, and not vacuously (see spec 34).
- Each new module links a live signature tour step.

## Risks and open questions

- Twenty modules is long; group several twins into one module where they share an idea.
