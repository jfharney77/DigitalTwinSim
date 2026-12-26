import { useCallback, useEffect, useState } from "react";
import { fetchAnatomy } from "../api";
import { useLevel } from "../level";
import { useDockModel } from "../dock";
import { DockPicker } from "./DockPicker";
import { DockView } from "./DockView";
import type { Photo, DockAnatomy, RegionKind } from "../types";
import { kindSwatches, PhotoComparison } from "@twinsim/twin-ui";
import { Legend } from "@twinsim/twin-ui";

const TOOLTIP_W = 280; // px; keep in sync with .an-tooltip width

function PhotoCard({ photo, small }: { photo: Photo; small?: boolean }) {
  return (
    <figure className={small ? "an-photo an-photo-small" : "an-photo"}>
      <img src={photo.url} alt={photo.caption} loading="lazy" />
      <figcaption>
        {photo.caption}
        <span className="an-credit">{photo.credit}</span>
      </figcaption>
    </figure>
  );
}

export const KIND_LABEL: Record<RegionKind, string> = {
  host: "laptop",
  cable: "host cable",
  pd: "PD controller",
  router: "Thunderbolt 5 router",
  power: "power stage",
  adapter: "AC adapter",
  display: "display outputs",
  usb: "USB hub",
  downstream: "downstream Thunderbolt 5",
  network: "Ethernet",
  management: "management + Wi-Fi",
  cooling: "fan",
};

// The WD25's "router" block is its multi-stream hub.
export function kindLabel(kind: string, model: string): string {
  if (model === "wd25" && kind === "router") return "MST hub";
  return (KIND_LABEL as Record<string, string>)[kind] ?? kind;
}

// Swatches for the legend: the shared palette, by kind family, as in DockView.
export const KIND_SWATCH = kindSwatches<RegionKind>([
  "host",
  "cable",
  "pd",
  "router",
  "power",
  "adapter",
  "display",
  "usb",
  "downstream",
  "network",
  "management",
  "cooling",
]);

export function AnatomyPage() {
  const [anatomy, setAnatomy] = useState<DockAnatomy | null>(null);
  // Honor a /#anatomy/<regionId> deep link for the initial selection.
  const [regionId, setRegionId] = useState<string | null>(
    () => window.location.hash.split("/")[1] ?? null,
  );
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  const model = useDockModel();

  const onHover = useCallback((id: string | null, x: number, y: number) => {
    setHover(id ? { id, x, y } : null);
  }, []);

  useEffect(() => {
    fetchAnatomy()
      .then(setAnatomy)
      .catch((e) => setError(String(e)));
  }, [level, model]);

  useEffect(() => {
    window.location.hash = regionId ? `anatomy/${regionId}` : "anatomy";
  }, [regionId]);

  const region = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const hovered = anatomy?.regions.find((r) => r.id === hover?.id) ?? null;


  return (
    <>
      {anatomy && (
        <div className="an-hero">
          <DockPicker />
          <h2>{anatomy.name}</h2>
          <p>
            {anatomy.vendor} · {anatomy.formFactor} · {anatomy.generation} ·{" "}
            {anatomy.year}
          </p>
        </div>
      )}
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {anatomy && (
          <div className="an-card">
            <DockView
              anatomy={anatomy}
              selected={regionId}
              onSelect={setRegionId}
              onHover={onHover}
            />
            <div className="mini an-hint">
              Hover a block to see what it is; click to pin its details. The
              laptop is on the left, the dock on the right, and the only
              shape between them is the host cable. The two dock blocks that
              face the cable are the ones that negotiate over it: the Power
              Delivery controller, which settles the wattage, and the
              Thunderbolt 5 router, which every port sits behind. The adapter
              is at the far edge, so power crosses the whole dock to reach
              the cable. This is a block diagram of functions, not a board
              layout; Dell does not publish the dock's internal design.
            </div>
          </div>
        )}
        {hovered && hover && (
          <div
            className="an-tooltip"
            style={{
              left: Math.min(hover.x + 16, window.innerWidth - TOOLTIP_W - 16),
              top: hover.y + 16,
            }}
          >
            <div className="an-tooltip-label">
              {hovered.label || kindLabel(hovered.kind, model)}
            </div>
            <div className="mini">{kindLabel(hovered.kind, model)}</div>
            {hovered.photo && <PhotoCard photo={hovered.photo} small />}
          </div>
        )}
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>{region ? region.label || kindLabel(region.kind, model) : "Overview"}</h2>
          {region && (
            <div className="mini an-kind">{kindLabel(region.kind, model)}</div>
          )}
          <p className="an-desc">
            {region ? region.description : anatomy?.overview}
          </p>
          {region?.photo && <PhotoCard photo={region.photo} />}
          {!region && anatomy?.photo && <PhotoCard photo={anatomy.photo} />}
        </section>

        {anatomy && (
          <section className="an-panel">
            <h2>Specs</h2>
            {anatomy.stats.map((s) => (
              <div className="stat" key={s.label}>
                <span>{s.label}</span>
                <span>{s.value}</span>
              </div>
            ))}
          </section>
        )}

        {anatomy && (
          <section className="an-panel">
            <Legend
              regions={anatomy?.regions ?? []}
              kindLabel={(k) => kindLabel(k, model)}
            />
          </section>
        )}

        {anatomy && (

          <PhotoComparison regions={anatomy.regions} onSelect={setRegionId} />

        )}


        {anatomy && anatomy.sources.length > 0 && (
          <section className="an-panel">
            <h2>Sources</h2>
            <div className="an-sources">
              {anatomy.sources.map((s) => (
                <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                  {s.label} ↗
                </a>
              ))}
            </div>
          </section>
        )}
      </aside>
    </>
  );
}
