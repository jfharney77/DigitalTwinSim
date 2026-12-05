# Future enhancements

Fifty proposed improvements to this repository, one specification per file. Each states the problem, the proposal, design notes, acceptance checks and risks. Specs 41–49 (content and provenance) were implemented on 2026-11-25, 01, 06 and 33–37 on 2026-11-27, and the rest of the real-images set (02–05, 07, 08) by 2026-12-03. Each of those files states in its status line what was built and what was left. The Visual set (09–24) followed on 2026-12-03, specs 51 and 52 on 2026-12-04, and the last ten (27–32, 38–40, 50) on 2026-12-05. No spec is `proposed` any more; several are `partly built` or built on pilots only, and each status line says how far it got.

Effort is S (a day or two), M (about a week) or L (several weeks).

| Category | Count |
|---|---|
| Real images | 8 |
| Visual | 16 |
| Teaching | 8 |
| Verification | 8 |
| Content and provenance | 9 |
| Platform and tooling | 1 |

## Real images

| # | Specification | Effort |
|---|---|---|
| 01 | [A fetch-and-manifest pipeline for openly licensed photos](01-a-fetch-and-manifest-pipeline-for-openly-licensed-photos.md) | M |
| 02 | [A photo beside the schematic, with matching hotspots](02-a-photo-beside-the-schematic-with-matching-hotspots.md) | M |
| 03 | [Photos in the guided tours](03-photos-in-the-guided-tours.md) | M |
| 04 | [Die shots and board photos for the accelerator twins](04-die-shots-and-board-photos-for-the-accelerator-twins.md) | M |
| 05 | [Real site photographs on the customer-setup pages](05-real-site-photographs-on-the-customer-setup-pages.md) | S |
| 06 | [A licence, credit and link-rot auditor](06-a-licence-credit-and-link-rot-auditor.md) | S |
| 07 | [A picture gallery on the landing page](07-a-picture-gallery-on-the-landing-page.md) | S |
| 08 | [Vendor line art as service-view references](08-vendor-line-art-as-service-view-references.md) | M |

## Visual

| # | Specification | Effort |
|---|---|---|
| 09 | [Dark mode for the page chrome](09-dark-mode-for-the-page-chrome.md) | M |
| 10 | [Sankey diagrams for every ledger](10-sankey-diagrams-for-every-ledger.md) | M |
| 11 | [Moving particles along power, coolant and data paths](11-moving-particles-along-power-coolant-and-data-paths.md) | M |
| 12 | [Side-by-side counterfactual view](12-side-by-side-counterfactual-view.md) | M |
| 13 | [Generated thumbnails of every anatomy map](13-generated-thumbnails-of-every-anatomy-map.md) | S |
| 14 | [A timeline whose segments are as wide as their cost](14-a-timeline-whose-segments-are-as-wide-as-their-cost.md) | S |
| 15 | [An isometric exploded view for the chassis twins](15-an-isometric-exploded-view-for-the-chassis-twins.md) | L |
| 16 | [One shared component for the hero counter](16-one-shared-component-for-the-hero-counter.md) | S |
| 17 | [Diagrams a screen reader and a keyboard can use](17-diagrams-a-screen-reader-and-a-keyboard-can-use.md) | M |
| 18 | [A map of how the twins refer to each other](18-a-map-of-how-the-twins-refer-to-each-other.md) | M |
| 19 | [Printable one-page posters](19-printable-one-page-posters.md) | S |
| 20 | [Layouts that work on a phone](20-layouts-that-work-on-a-phone.md) | M |
| 21 | [Pan, zoom and a minimap on the maps](21-pan-zoom-and-a-minimap-on-the-maps.md) | S |
| 22 | [One palette and one legend for region kinds](22-one-palette-and-one-legend-for-region-kinds.md) | S |
| 23 | [Export a tour as a video or animated image](23-export-a-tour-as-a-video-or-animated-image.md) | M |
| 24 | [Draw the trace's numbers, not only print them](24-draw-the-trace-s-numbers-not-only-print-them.md) | S |

## Teaching

| # | Specification | Effort |
|---|---|---|
| 25 | [An NVIDIA track in the course](25-an-nvidia-track-in-the-course.md) | M |
| 26 | [Failure scenarios for the NVIDIA twins](26-failure-scenarios-for-the-nvidia-twins.md) | L |
| 27 | [Graded labs for the narrative twins](27-graded-labs-for-the-narrative-twins.md) | L |
| 28 | [A glossary and a search across every twin](28-a-glossary-and-a-search-across-every-twin.md) | M |
| 29 | [Questions inside the tours](29-questions-inside-the-tours.md) | M |
| 30 | [Progress that survives the browser](30-progress-that-survives-the-browser.md) | M |
| 31 | [Ask the twin a question](31-ask-the-twin-a-question.md) | L |
| 32 | [Reading levels for the catalog and use cases](32-reading-levels-for-the-catalog-and-use-cases.md) | L |

## Verification

| # | Specification | Effort |
|---|---|---|
| 33 | [Make CI build the frontends](33-make-ci-build-the-frontends.md) | S |
| 34 | [Stop the course tests passing when they check nothing](34-stop-the-course-tests-passing-when-they-check-nothing.md) | S |
| 35 | [Fix the cooling app's tautology and its trip temperature](35-fix-the-cooling-app-s-tautology-and-its-trip-temperature.md) | M |
| 36 | [Negative tests for the shared invariant helpers](36-negative-tests-for-the-shared-invariant-helpers.md) | S |
| 37 | [Give every scenario app a real trace profile](37-give-every-scenario-app-a-real-trace-profile.md) | S |
| 38 | [Property-based tests for the physics engines](38-property-based-tests-for-the-physics-engines.md) | M |
| 39 | [Unit tests for the shared frontend package](39-unit-tests-for-the-shared-frontend-package.md) | M |
| 40 | [Budgets for bundle size and trace payloads](40-budgets-for-bundle-size-and-trace-payloads.md) | S |

## Content and provenance

| # | Specification | Effort |
|---|---|---|
| 41 | [Machine-readable sources for every twin](41-machine-readable-sources-for-every-twin.md) | M |
| 42 | [Open the primary documents the agents could not](42-open-the-primary-documents-the-agents-could-not.md) | M |
| 43 | [A watch list for announced products](43-a-watch-list-for-announced-products.md) | S |
| 44 | [Rename directories whose product name moved](44-rename-directories-whose-product-name-moved.md) | S |
| 45 | [Prices and buyer briefs for the NVIDIA twins](45-prices-and-buyer-briefs-for-the-nvidia-twins.md) | S |
| 46 | [Customer setups for NVIDIA-centred deployments](46-customer-setups-for-nvidia-centred-deployments.md) | M |
| 47 | [Couplings between the NVIDIA twins](47-couplings-between-the-nvidia-twins.md) | L |
| 48 | [Triage the seven scaffolds](48-triage-the-seven-scaffolds.md) | M |
| 49 | [Slim CLAUDE.md into per-directory guidance](49-slim-claude-md-into-per-directory-guidance.md) | M |

## Platform and tooling

| # | Specification | Effort |
|---|---|---|
| 50 | [A generator for new twins](50-a-generator-for-new-twins.md) | M |

## Added 2026-12-04

Two larger specs written after the visual set landed. Each continues earlier specs and is sized for parallel per-twin work.

| # | Specification | Effort |
|---|---|---|
| 51 | [A failure scenario for every NVIDIA twin](51-a-failure-scenario-for-every-nvidia-twin.md) (supersedes 26) | L |
| 52 | [Take the pilot visuals to every twin they fit](52-take-the-pilot-visuals-to-every-twin-they-fit.md) (continues 10, 11, 12, 20, 24) | L |

## Where to start

- **Broken now:** 33, 34, 35 and 37 fix checks that pass without checking.
- **Images:** 01 is the prerequisite for 02 to 07; 06 should land with it.
- **Visual:** 09, 17, 20 and 22 depend on finishing the shared `twin-ui` layout; 10, 14 and 16 do not and can go first.
- **The NVIDIA twins:** 25, 26, 45 and 46 bring them into the course, the scenarios and the customer setups.
