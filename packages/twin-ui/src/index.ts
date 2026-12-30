/**
 * twin-ui — the Dell clean-design skin and the shell every twin reuses.
 *
 * Import the stylesheets once, in the frontend's `main.tsx`, before the
 * component's own `styles.css`:
 *
 *     import "@twinsim/twin-ui/tokens.css";
 *     import "./styles.css";
 *
 * `npm run gallery` in packages/twin-ui renders every component below on one
 * page — the visual reference the dell-clean-design skill checks against.
 *
 * TourPlayer is the narrated tour mode (ACTIVE_TWIN_SPEC.md); it imports its
 * own stylesheet. The backend half is twinkit.tour, and the recipe for adding
 * a tour to a twin is DellPowerStore/TOUR_PATTERN.md.
 */
// The lit-region pulse and the fan/pump dash lines, with the one rule that
// stops both under prefers-reduced-motion (DCI-115). Imported here, first, so
// every twin gets it ahead of its own styles.css.
import "./styles/motion.css";
export { TwinLayout } from "./components/TwinLayout";
export type { TwinTab } from "./components/TwinLayout";
export { ControlPanel } from "./components/ControlPanel";
export { Timeline } from "./components/Timeline";
export type { TimelineStep } from "./components/Timeline";
export { MetricReadout } from "./components/MetricReadout";
export type { Metric } from "./components/MetricReadout";
export { TourPlayer, useCameraTween, useReducedMotion, makeRegionLook, speak, silence, speechSupported } from "./components/tour";
export type {
  TourPlayerProps,
  CameraBox,
  Tour,
  TourStep,
  TourPhoto,
  TourSource,
  TourResponse,
  TourRegion,
  RegionLook,
  TourStage,
} from "./components/tour";
// PhotoKey: a real photo beside the twin's schematic, hovering a part in one
// outlines it in the other. Hotspots are data (the anatomy Photo's `hotspots`).
export { PhotoKey } from "./components/photokey";
export type { PhotoKeyProps, PhotoKeyPhoto, PhotoKeyRegion, PhotoKeyLineArt, PhotoHotspot } from "./components/photokey";
// LiveCompare: the vendor's own picture, loaded from the vendor's site and never
// copied, beside the drawing, then every part of one next to the same part of the
// other. Data: the anatomy's `livePictures` (backend: twinkit.poweredge).
export { LiveCompare } from "./components/livecompare";
export type { LiveCompareProps, LiveCompareRegion, LivePicture, LiveSpot } from "./components/livecompare";
// Static hosting (docs/STATIC_HOSTING.md): the fetch shim a twin's api.ts uses
// so the same build can run against a backend or with none.
export { apiFetch, assetUrl, hostedHref, warmEngine, isStatic, bodyKey } from "./staticApi";
// FlowLayer: markers moving along power, coolant and data paths, at a speed
// and density read from a trace field. Paths are data (anatomy `flowPaths`).
export { FlowLayer, FlowLegend, readFlows } from "./components/flowpath";
export type { FlowPathData, FlowKind, FlowState, FlowReading } from "./components/flowpath";
// Page-chrome theme (light, dark, system): one toggle, one localStorage key
// (`twin-theme`) shared by every twin. The dark token set is in tokens.css.
export { ThemeToggle, THEMES, THEME_STORAGE_KEY, getTheme, setTheme, useTheme } from "./components/theme";
export type { Theme } from "./components/theme";
// HeroCounter: the counter a twin exists to show, read against its expected
// value, with the counterfactual beside it and a sparkline over the trace.
export { HeroCounter, HeroCounterRow, TraceHeroCounters, heroCountersFromTrace } from "./components/herocounter";
export type { HeroCounterData, HeroCounterSpec } from "./components/herocounter";
// LedgerFlow: a ledger drawn as a two-column flow (a Sankey with one hop).
export { LedgerFlow, TraceLedgerFlow } from "./components/ledgerflow";
export type { LedgerFlowProps, LedgerRow, LedgerFlowSpec } from "./components/ledgerflow";
// TraceCharts: sparklines and stacked bars declared by the twin's response.
// `Viz` is the response's optional `viz` field (backend: twinkit.viz).
export { TraceCharts } from "./components/charts";
export type { ChartSpec, Viz } from "./components/charts";
export { segmentWidths, MIN_SEGMENT_PERCENT } from "./components/timelineScale";
export type { TimelineScale } from "./components/timelineScale";
// IsoView: an optional isometric, explodable drawing of a chassis map for
// anatomies whose regions carry `z` or `height`. Top-down stays the default.
export { IsoView, IsoSwitch, hasDepth, levelsOf, paintOrder, project, readIsoMode, writeIsoMode, useIsoMode } from "./components/isometric";
export type { IsoViewProps, IsoRegion, IsoPaint, IsoMode } from "./components/isometric";
// Accessible maps (spec 17): the SVG gets a role and a generated description,
// regions are named, focusable and reachable by arrow key, and a polite live
// region says what the current step lights. MapFrame wraps the map's <svg>.
export { useAccessibleMap, MapFrame, nearestNeighbour, arrowDirection, describeMap, litSentence, regionName } from "./components/a11y";
export { ensureFlowArrowDefs, FLOW_ARROW_ID } from "./styles/flowArrow";
export type { AccessibleMap, AccessibleMapOptions, MapRegion, Direction } from "./components/a11y";
// One palette and one legend for region kinds (spec 22). The colours are
// generated and checked by scripts/gen_palette.py.
export { Legend, FAMILY_COLOURS, FAMILY_ORDER, familyOf, isGhostKind, kindStyles, kindActiveFills, kindSwatches, unseenKinds } from "./components/legend";
export type { LegendProps, KindFamily, FamilyColours, KindStyle } from "./components/legend";
// Reader-driven pan and zoom on the tour's camera (spec 21).
export { usePanZoom, PanZoomControls, clampCamera, defaultCamera, zoomAt, panBy, MAX_ZOOM } from "./components/panzoom";
export type { PanZoom, PanZoomOptions, MapBounds } from "./components/panzoom";
export { TraceViz } from "./components/charts";
// CompareView: the twin's map beside its counterfactual's, one cursor for
// both. The right-hand anatomy is data (GET /api/counterfactual).
export { CompareView, DiffOutline, diffRegions, counterfactualActive } from "./components/compare";
export type { ComparePane, CompareRegion } from "./components/compare";
// AskPanel (spec 31): an optional assistant that answers from the twin's own
// data. Renders nothing unless the backend reports a configured key.
export { AskPanel, fetchAskStatus, readAskStatus, postAsk } from "./components/ask";
export type { AskPanelProps, AskStatus, AskAnswer, AskFlag } from "./components/ask";
// Take the run away (DCI-075, DCI-080): the trace as a CSV with each column's
// unit in its header, and a link that carries the whole request and the tick
// in the URL hash. Both work with no backend. unitSuffixes.ts is generated by
// tools/export_unit_suffixes.py from the units the engines are checked against.
export { traceToCsv, csvColumns, csvField, csvFileName, unitFor, snakeCase } from "./csv";
export type { CsvOptions } from "./csv";
export { encodeRun, decodeRun, decodeRunDetailed, isRunHash, sameTopLevelShape, runKey, RunTooLarge, RUN_VERSION, MAX_PAYLOAD_CHARS, MAX_BODY_BYTES } from "./shareLink";
export type { SharedRun, DecodeResult, DecodeFailure } from "./shareLink";
export { RunTools, DownloadCsvButton, ShareButton, useSharedRun } from "./components/runtools";
export type { RunToolsProps, DownloadCsvButtonProps, ShareButtonProps, SharedRunOptions, SharedRunState } from "./components/runtools";
export { canonical } from "./staticApi";
// TurboPanel (DCI-173): package watts against seconds, coloured by the binding
// limiter. The data is twinkit.turbo's TurboResponse.
export { TurboPanel, bindingSegments, BINDING_LABEL } from "./components/turbo";
export type { TurboData, TurboProfile, TurboParameter, TurboBinding, TurboSample, TurboSegment } from "./components/turbo";
// PhotoComparison: the twin's map against a photo of the product, verdict per
// region, run from the page (twinkit/photo_compare, tools/photo_compare).
export {
  PhotoComparison,
  VERDICT_LABEL,
  VERDICT_COLOUR,
  usePhotoVerdicts,
  setPhotoVerdicts,
  setShowPhotoVerdicts,
  resetPhotoVerdicts,
} from "./components/photocompare";
export type { PhotoComparisonProps, PhotoCompareStatus, RegionVerdict, Verdict } from "./components/photocompare";
// IdeaTwin: the whole page of a one-idea twin (backend: twinkit/oneidea.py). A
// twin passes its API, its reading-level store and its name; the map, the
// trace, the ledger, the reader's what-if and the tour are data.
export { IdeaTwin, IdeaMap, LedgerBook, LedgerStrip, WhatIfPanel } from "./components/ideatwin";
export type {
  IdeaApi, IdeaTwinProps, IdeaAnatomy, IdeaCategory, IdeaFact, IdeaLedger, IdeaLine, IdeaLook, IdeaRegion, IdeaResponse,
  IdeaState, IdeaUseCase, IdeaWhatIf,
} from "./components/ideatwin";
