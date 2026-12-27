import { useCallback, useEffect, useState } from "react";
import { fetchAnatomy } from "../api";
import { useLevel } from "../level";
import { TrayView } from "./TrayView";
import { IsoMap } from "./IsoMap";
import { IsoSwitch, hasDepth, useIsoMode, PhotoComparison } from "@twinsim/twin-ui";
import type { Photo, TrayAnatomy, RegionKind } from "../types";
import { kindSwatches } from "@twinsim/twin-ui";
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
  midplane: "manifold and midplane assembly",
  compute: "Vera Rubin superchip modules",
  network: "front bays drawn with ConnectX-9 SuperNICs",
  dpu: "front bay drawn with the BlueField-4 DPU",
  power: "busbar clip (chassis)",
  liquid: "manifold run to the rear couplings (chassis)",
  rackpower: "rack busbar (outside the tray)",
  rackspine: "NVLink spine (outside the tray)",
  rackcoolant: "rack coolant manifold (outside the tray)",
  fabric: "scale-out network cables (outside the tray)",
};

// Swatches for the legend: the shared palette, by kind family, as in TrayView.
export const KIND_SWATCH = kindSwatches<RegionKind>([
  "midplane",
  "compute",
  "network",
  "dpu",
  "power",
  "liquid",
  "rackpower",
  "rackspine",
  "rackcoolant",
  "fabric",
]);

export function AnatomyPage() {
  const [anatomy, setAnatomy] = useState<TrayAnatomy | null>(null);
  // Honor a /#anatomy/<regionId> deep link for the initial selection.
  const [regionId, setRegionId] = useState<string | null>(
    () => window.location.hash.split("/")[1] ?? null,
  );
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  // Top-down is the default; the isometric view is offered only when the
  // anatomy carries depth (future_enhancements/15).
  const iso = useIsoMode(anatomy ? hasDepth(anatomy.regions) : false);

  const onHover = useCallback((id: string | null, x: number, y: number) => {
    setHover(id ? { id, x, y } : null);
  }, []);

  useEffect(() => {
    fetchAnatomy()
      .then(setAnatomy)
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    window.location.hash = regionId ? `anatomy/${regionId}` : "anatomy";
  }, [regionId]);

  const region = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const hovered = anatomy?.regions.find((r) => r.id === hover?.id) ?? null;


  return (
    <>
      {anatomy && (
        <div className="an-hero">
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
            {hasDepth(anatomy.regions) && (
              <IsoSwitch
                mode={iso.mode}
                onMode={iso.setMode}
                exploded={iso.exploded}
                onExploded={iso.setExploded}
              />
            )}
            {iso.mode === "iso" ? (
              <IsoMap
                anatomy={anatomy}
                selected={regionId}
                onSelect={setRegionId}
                onHover={onHover}
                exploded={iso.exploded}
              />
            ) : (
              <TrayView
                anatomy={anatomy}
                selected={regionId}
                onSelect={setRegionId}
                onHover={onHover}
              />
            )}
            <div className="mini an-hint">
              Hover a block to see what it is; click to pin its details. The
              layout is a stylized top-down view of one compute tray, front
              at the left. The outline is the tray. Every module touches the
              manifold and midplane assembly, the strip across the middle,
              and the two small marks on that shared edge are its blind
              mates, one for signals and one for liquid: the only joins
              inside the tray. The rack's busbar, NVLink spine and coolant
              manifold are outside the outline at the rear, and the network
              cables are outside it at the front. The part list follows the
              example fanless tray in NVIDIA's MGX 1.2 specification at the
              Open Compute Project, which does not name Vera Rubin. The
              counts of superchips, SuperNICs and DPU are NVIDIA's; which
              front bay holds which card, and every dimension, are the
              drawing's. How power travels inside the tray is not published
              and is not drawn. The geometry is a mental model, not a
              service manual.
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
              {hovered.label || KIND_LABEL[hovered.kind]}
            </div>
            <div className="mini">{KIND_LABEL[hovered.kind]}</div>
            {hovered.photo && <PhotoCard photo={hovered.photo} small />}
          </div>
        )}
      </div>

      <aside className="controls">
        <section className="an-panel">
          <h2>{region ? region.label || KIND_LABEL[region.kind] : "Overview"}</h2>
          {region && (
            <div className="mini an-kind">{KIND_LABEL[region.kind]}</div>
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
              kindLabel={(k) => (KIND_LABEL as Record<string, string>)[k] ?? k}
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
