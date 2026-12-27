import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell UltraSharp 49 Curved USB-C Hub Monitor twin. These mirror backend/app/models.py
// (snake_case there, camelCase on the wire).

export type RegionKind =
  | "source"
  | "link"
  | "videolink"
  | "usblink"
  | "videoin"
  | "usbup"
  | "controller"
  | "scaler"
  | "panel"
  | "backlight"
  | "hub"
  | "nic"
  | "peripheral"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface LinkRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // "desk", "cable" or "monitor". The renderer outlines the monitor from
  // this field.
  zone: string;
  photo: Photo | null;
}

// A connection between two regions; `path` is what it carries.
export interface Wire {
  a: string;
  b: string;
  path: "all" | "video" | "usb" | "power";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface LinkAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: LinkRegion[];
  wires: Wire[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type LinkPhase =
  | "standby"
  | "plug"
  | "high_data"
  | "ten_bit_ask"
  | "high_resolution"
  | "older_laptop"
  | "older_high_resolution"
  | "second_cable";

// What one of the USB-C cable's four fast pairs carries.
export type PairCarry = "dp" | "usb3" | "idle";

export interface LinkState {
  step: number;
  phase: LinkPhase;
  label: string;
  description: string;
  activeRegions: string[];
  host: "none" | "dp14" | "dp12";
  cabling: "none" | "usbc" | "dp+data";
  cables: number;
  prioritization: "none" | "high_data_speed" | "high_resolution";
  pairs: PairCarry[];
  dpLanes: number;
  laneRate: string;
  dpGbps: number;
  requestedRefreshHz: number;
  requestedBits: number;
  gbpsNeeded: number;
  shareNeeded: number;
  refreshHz: number;
  // 10 is 8 bits plus 2 bits of dithering, as Dell's guide lists it.
  colourBits: number;
  gbpsDelivered: number;
  dpLaneShare: number;
  tenBitsWouldFit: boolean;
  usbMode: "none" | "usb2" | "usb3";
  hubUsableGbps: number;
  ethernetUsableGbps: number;
  ethernetIsEstimate: boolean;
  givenUp: string[];
  cableTradeOffs: number;
  laptopChargeWatts: number;
  wallWatts: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface SettingRow {
  id: string;
  host: string;
  hostLabel: string;
  setting: string;
  settingLabel: string;
  dpLanes: number;
  dpGbps: number;
  guideRefreshHz: number;
  guideBits: number;
  guideUsb: string;
  share8: number;
  share10: number;
  fits8: boolean;
  fits10: boolean;
  shareListed: number;
  ethernetGbps: number;
  ethernetIsEstimate: boolean;
  cableTradeOffs: number;
}

export interface ClockRow {
  id: string;
  label: string;
  clockMhz: number;
  gbps8: number;
  gbps10: number;
  share8TwoLanes: number;
  share10TwoLanes: number;
  share10FourLanes: number;
}

export interface LinkResponse {
  trace: LinkState[];
  viz?: Viz | null;
  settings: SettingRow[];
  clocks: ClockRow[];
  usb2EstimateGbps: number;
  usb2SignallingGbps: number;
  ethernetPortGbps: number;
  introTitle: string;
  intro: string;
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
