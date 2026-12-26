import { useCallback, useEffect, useState } from "react";
import { fetchAnatomy } from "../api";
import { PhotoKey, PhotoComparison } from "@twinsim/twin-ui";
import { useLevel } from "../level";
import { ChassisView } from "./ChassisView";
import { IsoMap } from "./IsoMap";
import { IsoSwitch, hasDepth, useIsoMode } from "@twinsim/twin-ui";
import type { ChassisAnatomy, Photo, RegionKind } from "../types";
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

const KIND_LABEL: Record<RegionKind, string> = {
  storage: "drive bays & storage controllers",
  cooling: "hot-swap fan",
  cpu: "CPU socket + heatsink",
  memory: "DDR5 DIMM bank",
  power: "power delivery",
  expansion: "PCIe risers & OCP slot",
  management: "iDRAC service processor",
  board: "system board",
};


export function AnatomyPage() {
  const [anatomy, setAnatomy] = useState<ChassisAnatomy | null>(null);
  // Honor a /#anatomy/<regionId> deep link for the initial selection.
  const [regionId, setRegionId] = useState<string | null>(
    () => window.location.hash.split("/")[1] ?? null,
  );
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  // PhotoKey: the part pointed at or focused on the photo. A part hovered in
  // the drawing wins, so each view always answers the other.
  const [keyId, setKeyId] = useState<string | null>(null);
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
            ) : anatomy.photo ? (
              <PhotoKey
                photo={anatomy.photo}
                regions={anatomy.regions}
                activeId={hover?.id ?? keyId}
                onActive={setKeyId}
                onSelect={setRegionId}
              >
                <ChassisView
                  anatomy={anatomy}
                  selected={regionId}
                  highlighted={keyId}
                  onSelect={setRegionId}
                  onHover={onHover}
                />
              </PhotoKey>
            ) : (
              <ChassisView
                anatomy={anatomy}
                selected={regionId}
                onSelect={setRegionId}
                onHover={onHover}
              />
            )}
            <div className="mini an-hint">
              Hover a block to see what it is; click to pin its details.
              Parts that can be picked out in the photo are outlined on it:
              point at one there, or at its block here, and the other view
              marks the same part. The
              layout is a stylized top-down view with the lid off — front
              (drive bay) on the left, rear (power and I/O) on the right.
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
