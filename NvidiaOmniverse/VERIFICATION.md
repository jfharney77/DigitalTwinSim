# NvidiaOmniverse — source verification, 27 November 2026

Every source was read as raw text on 27 November 2026: the page's HTML was
downloaded with `curl` and converted to text locally, or the files were read
from a cloned Git repository or the GitHub API. No summarizing fetch tool
stands between any quotation in the twin and its source. Two web searches
were used only to find addresses; nothing rests on their summaries.

No trace number changed. The trace with its prose removed hashes the same
before and after this pass. Phase order, the unique longest stage (`resolve`,
32 layer sites) and the signature tour step (`stronger-opinion-wins`) are
unchanged. `leveling.py` is untouched and `engine.py` is still pure.

## Sources

| Source | Outcome | URL actually read | How read | What it settled or changed |
|---|---|---|---|---|
| OpenUSD glossary | **corrected** | https://openusd.org/release/glossary.html | raw text, whole page (OpenUSD 26.11 docs) | The glossary itself writes **LIVERPS**; the twin called LIVRPS the name and LIVERPS a "recent" variant. "Direct Opinion" says ancestral references are weaker than direct ones, so the engine's ordering is documented and was wrongly labelled a simplification and "the twin's own reading". "List Editing" says an explicit list resets the result; the engine concatenated reference lists across layers and now takes the strongest layer's list. LayerStack, Opinions, SubLayers and the note that a prim Index is cached are confirmed. The glossary has no entry on muting. |
| AOUSD Core Specification | **corrected** | https://github.com/aousd/specifications-public (`core/1.0.1/core_spec.md`, `core/1.1.0/core_spec.md`, `core/README.md`) | raw Markdown from a clone | Never opened before. The "1.0" document is v1.0.1, dated 12 December 2025. **Version 1.1.0 was released 13 August 2026** and is current; the twin said only that 1.1 was planned. Its Strength Ordering section confirms local over remote, LIVERPS, and "deeper in namespace is stronger". It does not define layer muting. USDZ packages "must be stored without compression" (confirms the catalog). |
| AOUSD specification page and blog | confirmed | https://aousd.org/usd-core-specification/ and https://aousd.org/blog/foundations-of-open-3d-development-introducing-aousd-core-specification-1-0/ | raw text | What the specification covers; where it is published. Not cited in the twin. |
| Linux Foundation press release | confirmed | https://www.linuxfoundation.org/press/alliance-for-openusd-announces-core-specification-1.0-the-universal-language-for-building-3d-worlds | raw text | 17 December 2025; "advancing Core Specification 1.1 for 2026"; member names. |
| OpenUSD `UsdStage` API | confirmed | https://openusd.org/release/api/class_usd_stage.html | raw text | The quotation "are ignored by the stage; they do not participate in value resolution or composition" is verbatim. The root layer may not be muted. A muted reference target is a composition error in OpenUSD; the engine skips it silently, now stated in its docstring. |
| NVIDIA Learn OpenUSD, What Is LIVERPS? | confirmed | https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/strength-ordering/what-is-liverps.html | raw text | "What was previously known as LIVRPS is now LIVERPS"; layer stack depth-first with the root strongest; sublayer opinions are local. |
| NVIDIA Learn OpenUSD, Edit Targets and Layer Muting | confirmed (new source) | https://docs.nvidia.com/learn-openusd/latest/beyond-basics/edit-targets-layer-muting.html | raw text | "muting is stage-level state, not scene description. It is not recorded in any layer, it is not saved". Documents what the README said OpenUSD's API left unsaid. |
| Omniverse Kit, `omni.kit.usd.layers` | **corrected** (new source) | https://docs-prod.omniverse.nvidia.com/kit/docs/omni.kit.usd.layers/latest/Overview.html and `.../omni.kit.usd.layers.LayersState.html` | raw text (the `docs.` host returned 403; `docs-prod.` serves the same pages) | Kit has a "global" muteness scope: "mute states will be persistent inside the customLayerData of root layer". The twin said flatly that muting is in no layer. That holds for OpenUSD and for Kit's "local" scope only. Said now in the `mute` step at all five levels, the tour step, the review-layer region, the catalog and the README. |
| NVIDIA Developer, Omniverse | confirmed, status moved | https://developer.nvidia.com/omniverse | raw text | Library and blueprint names and one-line descriptions as quoted. The page is now titled "Omniverse Libraries" and calls them "part of NVIDIA Agent Toolkit". It lists a BReps project for exact CAD geometry in OpenUSD, which qualifies the catalog's "CAD surfaces become triangle meshes"; the catalog now says so. |
| NVIDIA Developer blog, 8 April 2026 | confirmed | https://developer.nvidia.com/blog/integrate-physical-ai-capabilities-into-existing-apps-with-nvidia-omniverse-libraries/ | raw text | Early access; "production release planned for later in 2026"; "avoiding costly manual data migrations" is verbatim; S3 and Azure; Kit for new feature-rich applications; the six partner names; Isaac Lab; DSX. No mention of Nucleus. |
| GitHub: ovrtx, PhysX/ovphysx, ovstorage, ovstage, ovnewton, ovui, ovstream, kit-app-template | **corrected** (new sources) | https://github.com/NVIDIA-Omniverse/ovrtx, https://github.com/NVIDIA-Omniverse/PhysX/tree/main/ovphysx, https://github.com/NVIDIA-Omniverse/ovstorage and siblings | GitHub API (releases, repository metadata) and raw READMEs | **The production release has not happened.** ovrtx 0.7.0 (14 Nov 2026, pre-release), ovphysx 0.8.0 (13 Nov 2026, "pre-release software and not yet mature"), ovstorage 0.4.0 (15 Oct 2026, "Preview"), ovstage 0.4.0 (pre-release), ovnewton 0.3.0, ovui 0.3.1, ovstream 0.5.7. Licences: ovrtx and ovstage NVIDIA proprietary; ovphysx source Apache 2.0, binaries NVIDIA Omniverse licence. ovstorage is now on GitHub. Kit App Template branches run to 110.4.1. The twin's "status and versions unpublished" and "licensing unverified" lines are replaced with these. |
| NVIDIA Developer, legacy tools | confirmed | https://developer.nvidia.com/omniverse/legacy-tools | raw text | Launcher and Nucleus Workstation deprecated 1 October 2025; Enterprise Nucleus Server terms; no direct migration; Live Sync; Kit App Templates; the end-of-life list; connectors "many of these are now in maintenance mode" (the anatomy said "largely"; reworded); "Omniverse is not going away". |
| NVIDIA blog, Omniverse on Azure (editor's note) | confirmed, upgraded from search excerpt | https://blogs.nvidia.com/blog/omniverse-cloud-services-microsoft-azure/ | raw text | "as of July 24, 2025, NVIDIA Omniverse on cloud is being offered as a part of NVIDIA DGX Cloud" is verbatim. |
| Omniverse on DGX Cloud documentation | confirmed, upgraded from not opened | https://docs-prod.omniverse.nvidia.com/omniverse-dgxc/latest/index.html, `.../release-notes.html`, `.../release-notes/2025_august.html` | raw text (`docs.` host 403) | "a fully managed platform" for application streaming; initial release August 2025; newest release note February 2026; pages last updated 4 March 2026. |
| NVIDIA product pages for Omniverse cloud | status unclear | https://www.nvidia.com/en-us/data-center/omniverse-dgx-cloud/ and https://www.nvidia.com/en-us/omniverse/cloud/ | HTTP redirects observed with `curl` | The first now redirects (301) to the general Omniverse page, the second to the DGX Cloud page. No retirement notice found. The catalog reports the redirects and says the status is unclear. |
| NVIDIA newsroom, Omniverse Cloud APIs | confirmed, upgraded from search excerpt | https://nvidianews.nvidia.com/news/omniverse-cloud-apis-industrial-digital-twin | raw text | 18 March 2024; five APIs (the twin named four; Omniverse Channel added); "Available first on Microsoft Azure". Says nothing of their later fate. |
| Pixar open-source release | confirmed (new source) | https://openusd.org/release/press_opensource_release.html | raw text | 26 July 2016. The twin's "open-sourced in 2016" had no source behind it. |
| Digital Today, 6 January 2026 | second-hand | https://www.digitaltoday.co.kr/jp/view/39532/nvidia-halts-omniverse-cloud-digital-twin-platform-for-manufacturing-why | raw text of a press report citing The Information | Reports that NVIDIA ended "Omniverse Cloud" in August 2025. The Information's article was not read and NVIDIA has not confirmed it. Mentioned once in the catalog, labelled as a press report. Not in `sources.json` because the twin does not cite the address. |
| `docs.omniverse.nvidia.com` | still unavailable at that host | — | HTTP 403 to `curl` and to the fetch tool | Read at `docs-prod.omniverse.nvidia.com` instead. |
| The Information's article; NGC listings; blueprint pages; forum threads | still unavailable / not read | — | — | Nothing in the trace or the map rests on them. The catalog's remark that a forum user asked about Nucleus's future still rests on the first build's search excerpt. |

## What changed in the twin

- Mnemonic: LIVRPS as the name, LIVERPS as a recent variant → **LIVERPS**,
  with LIVRPS as the older spelling (engine docstring, overview at the
  technical and expert levels, resolver region, stats, catalog).
- Direct over ancestral references: "taken as stronger (a simplification)",
  listed under the twin's own reading → documented OpenUSD rule, with a test.
- Reference lists: concatenated across the layers of a stack → the strongest
  layer's explicit list replaces weaker ones, with a test. The trace has one
  reference list, so no number moved.
- Muting: "a call on the open stage and not a field in any layer" → true of
  OpenUSD; Omniverse Kit's global muteness scope saves it in the root
  layer's `customLayerData`, under which the `mute` step would write
  `cell.usda`.
- AOUSD specification: "1.0, a 1.1 release is planned for 2026; this twin did
  not read the specification" → 1.0.1 (12 December 2025) and **1.1.0 (13
  August 2026)**, read.
- Libraries: "early access (NVIDIA, April 2026)" → still pre-release on 27
  November 2026, with version numbers and licences.
- ovstage, ovnewton, ovui, ovstream: "no status or version" → versions from
  GitHub.
- Omniverse on DGX Cloud: "read second-hand; pages not opened" → quoted from
  the pages; status in late 2026 reported as unclear.
- Omniverse Cloud APIs: four named → five, with the date.
- Tests: 83 → 85.

## Sentences no source supports

None of these was found to be a fabricated quotation. Every phrase the twin
puts in quotation marks and attributes to NVIDIA or OpenUSD was found
verbatim. What was found is mislabelling and unsourced description:

1. "Where a prim's own reference and an ancestor's would both apply, the
   prim's own is taken as stronger (a simplification)" and its listing under
   "the twin's own reading". The behaviour is documented; the label was
   wrong. Corrected.
2. "OpenUSD's ordering rule is known as LIVRPS ... Recent documentation
   writes LIVERPS." The canonical glossary and the specification use
   LIVERPS. Corrected.
3. "Until its Core Specification 1.0, OpenUSD was defined by Pixar's source
   code" (catalog). No source read says this in those words; the press
   release says the specification lets others "implement independently
   compliant tools". Kept as the twin's description.
4. "Until 2026 using Omniverse's renderer meant building on Kit" (use case).
   No source gives that date, and the ovrtx repository was created on 18
   December 2025. Reworded to "Before the libraries".
5. "CAD surfaces become triangle meshes, and features without a USD
   equivalent are dropped or carried as custom data" (catalog) and the
   similar sentence on the CAD tool region. The twin's general description,
   attributed to nobody, and now qualified by NVIDIA's BReps listing.
6. "Nucleus ... tells connected applications when one changes" (storage
   region and catalog). Not stated on any page read; the legacy-tools page
   says only that Live Sync runs through Enterprise Nucleus Server.
7. "A .usdc file is binary and loads faster" (catalog). The specification
   calls USDC "high-performance binary"; no source read gives the
   comparison.

## Still unverified

- Whether and when ovrtx, ovphysx and ovstorage reach a production release.
- The commercial status of Omniverse on DGX Cloud after March 2026, and the
  report that Omniverse Cloud ended in August 2025.
- What became of the 2024 Omniverse Cloud APIs.
- Which muteness scope a given Kit application uses by default.
- The current version of `omni.kit.usd.layers` (the "latest" page read shows
  2.4.4; a search listed pages for 2.7.x).

## Addendum, 4 December 2026: the `broken-reference` failure scenario

| Source | Outcome | URL read | How read | Claims settled |
|---|---|---|---|---|
| OpenUSD API, `PcpErrorInvalidAssetPath` | new source | https://openusd.org/release/api/class_pcp_error_invalid_asset_path.html | verbatim quotes from a summarising fetch | "Invalid asset paths used by references or payloads." |
| OpenUSD API, `UsdStage` | re-read for one method | https://openusd.org/release/api/class_usd_stage.html | verbatim quotes from a summarising fetch (first 100,000 characters of the page) | `GetCompositionErrors` returns a vector "containing all composition errors encountered when composing the prims and layer stacks on this stage." The part read says nothing about unresolved references. |

Not supported by a page read for this scenario, and labelled the twin's reading in the UI: that the rest of the stage composes when a reference cannot be resolved and that the prim keeps its local opinions. It is how OpenUSD is generally described and it is what the twin's resolver already did.
