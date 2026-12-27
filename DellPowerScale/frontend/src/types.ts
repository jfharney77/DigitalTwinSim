import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerScale namespace visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize
// snake_case → camelCase.

export type RegionKind =
  | "node"
  | "media"
  | "protocol"
  | "interconnect"
  | "namespace"
  | "management";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ClusterRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo: Photo | null;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface ClusterAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ClusterRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type NamespacePhase =
  | "off"
  | "form"
  | "stripe"
  | "serve"
  | "fill"
  | "addnode"
  | "rebalance"
  | "served";

export interface NamespaceState {
  step: number;
  phase: NamespacePhase;
  label: string;
  description: string;
  activeRegions: string[];
  nodes: number;
  namespaces: number;
  capacityTb: number;
  usedPercent: number;
  migrationsRequired: number;
  rebalancing: boolean;
  elapsedSeconds: number;
  cycleCost: number;
  // Per-node fill, keyed by node region id (node_used_tb / node_capacity_tb).
  nodeUsedTb?: Record<string, number>;
  nodeCapacityTb?: Record<string, number>;
  // DCI-394: set only by the reprotect scenario's trace.
  protection?: string;
  layoutData?: number;
  layoutFec?: number;
  usableTb?: number;
  fileTb?: number;
  onDiskTb?: number;
  reprotected?: boolean;
}

export interface Scenario {
  id: string;
  title: string;
  kind: "happy" | "what-if";
  summary: string;
  hero: string;
  sources: { label: string; url: string }[];
}

export interface OverheadLedgerRow {
  step: number;
  nodes: number;
  rawTb: number;
  layoutData: number | null;
  layoutFec: number | null;
  usableTb: number;
  fileTb: number;
  onDiskTb: number;
  usedPercent: number;
  protectionTb: number;
  staleFileTb: number;
  holdsAsLaidOutTb: number;
  reprotected: boolean;
}

export interface OverheadResponse {
  protection: string;
  intro: string;
  guideNote: string;
  restripeNote: string;
  hoursNote: string;
  table: {
    nodes: number;
    dataUnits: number;
    fecUnits: number;
    dellOverhead: string;
    usableSharePct: number;
  }[];
  ledgers: Record<string, OverheadLedgerRow[]>;
  expansion: {
    oldNodes: number;
    newNodes: number;
    oldLayout: string;
    newLayout: string;
    rawBeforeTb: number;
    rawAfterTb: number;
    usableBeforeTb: number;
    usableAfterTb: number;
    usableIfLayoutStayedTb: number;
    fileTb: number;
    keptOnDiskTb: number;
    keptPercent: number;
    reprotectedOnDiskTb: number;
    reprotectedPercent: number;
    freedTb: number;
    movedTb: number;
    rewrittenTb: number;
    writeRatio: number;
    movedHours: number;
    rewrittenHours: number;
    assumedGbPerS: number;
  };
  sources: { label: string; url: string }[];
}

export interface NamespaceResponse {
  trace: NamespaceState[];
  viz?: Viz | null;
}

export interface CatalogOption {
  id: string;
  name: string;
  summary: string;
  details: string;
}

export interface CatalogCategory {
  id: string;
  name: string;
  blurb: string;
  limits: string;
  regionIds: string[];
  options: CatalogOption[];
}

export interface UseCaseItem {
  categoryId: string;
  optionId: string;
  qty: number;
  rationale: string;
}

export interface UseCase {
  id: string;
  title: string;
  summary: string;
  narrative: string[];
  config: UseCaseItem[];
  outcomes: Stat[];
}

// --- Protection explorer (DCI-008) -------------------------------------------

export interface SizeClass {
  fileKib: number;
  sharePct: number;
}

export interface FileTile {
  node: number;
  stripe: number;
  kind: "copy" | "data" | "parity";
  blocks: number;
}

export interface FileAtSize {
  fileKib: number;
  policy: string;
  whyNot: string | null;
  mirrored: boolean;
  copies: number;
  efficiencyAtSizePct: number | null;
  diskKib: number | null;
  dataBlocks: number;
  stripes: number;
  stripesDrawn: number;
  tiles: FileTile[];
  curve: { fileKib: number; efficiencyPct: number; mirrored: boolean }[];
  byPolicy: {
    id: string;
    copies: number;
    diskKib: number | null;
    efficiencyPct: number | null;
  }[];
  mix: {
    classes: (SizeClass & { efficiencyPct: number })[];
    efficiencyPct: number;
    usableTb: number;
    largeFileEfficiencyPct: number;
    largeFileUsableTb: number;
  } | null;
  summary: string;
  note: string;
  packingNote: string;
}

export interface ProtectionQuery {
  fileKib?: number;
  policy?: string;
  mix?: SizeClass[];
  nodes: number;
  drivesPerNode: number;
  driveTb: number;
  fillPct: number;
  nodeAfrPct: number;
  reprotectMbpsPerDrive: number;
}

export interface ProtectionConstant {
  id: string;
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
}

export interface ProtectionRow {
  id: string;
  label: string;
  tolerates: string;
  default: boolean;
  supported: boolean;
  whyNot: string | null;
  unitsPerNode: number | null;
  parityUnits: number;
  dataUnits: number;
  efficiencyPct: number;
  mttdlYears: number | null;
  mttdlYearsNoUre: number | null;
  mttdlYearsCorrelated: number | null;
  pLossOneYear: number | null;
  pLossFiveYears: number | null;
  pLossFiveYearsNoUre: number | null;
  dominant: "ure" | "node" | "drive" | "failure" | null;
  dominantText: string | null;
}

export interface ProtectionResponse {
  scenario: ProtectionQuery;
  intro: string;
  rawTb: number;
  dataTb: number;
  driveRepairHours: number;
  nodeRepairHours: number;
  raidRepairHours: number;
  rows: ProtectionRow[];
  comparison: ProtectionRow;
  constants: ProtectionConstant[];
  caveat: string;
  atSize?: FileAtSize;
}

// --- Mirroring, neighborhoods, outages that end (DCI-008, /api/durability) ---

export type NodeStyle = "stand-alone" | "chassis";

export interface DurabilityQuery {
  nodes: number;
  drivesPerNode: number;
  driveTb: number;
  fillPct: number;
  nodeAfrPct: number;
  reprotectMbpsPerDrive: number;
  nodeStyle: NodeStyle;
  permanentSharePct: number;
  returnHours: number;
}

export interface NeighborhoodRow {
  id: string;
  supported: boolean;
  whyNot: string | null;
  dataUnits: number | null;
  mttdlYears: number | null;
  mttdlYearsNoUre: number | null;
  pLossFiveYears: number | null;
  oneGroupMttdlYears: number | null;
  oneGroupMttdlYearsNoUre: number | null;
}

export interface NeighborhoodView {
  nodeStyle: NodeStyle;
  sizes: number[];
  split: boolean;
  idealSize: number;
  maximumSize: number;
  chassisNodesTogether: number | null;
  note: string;
  rows: NeighborhoodRow[];
}

export interface TransientRow {
  id: string;
  supported: boolean;
  whyNot: string | null;
  mttdlYears: number | null;
  mttdlYearsNoUre: number | null;
  pLossFiveYears: number | null;
  pLossFiveYearsNoUre: number | null;
  permanentMttdlYears: number | null;
  permanentMttdlYearsNoUre: number | null;
  unavailableHoursPerYear: number | null;
  dominant: "ure" | "node" | "drive" | null;
  dominantText: string | null;
}

export interface TransientView {
  permanentSharePct: number;
  returnHours: number;
  note: string;
  rows: TransientRow[];
}

export interface DurabilityResponse {
  scenario: DurabilityQuery;
  intro: string;
  defaultPolicy: string;
  mirrorNote: string;
  mirrors: ProtectionRow[];
  neighborhoods: NeighborhoodView;
  transient: TransientView;
  constants: ProtectionConstant[];
  caveat: string;
}
