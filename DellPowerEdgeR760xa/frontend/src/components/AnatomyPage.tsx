import { useCallback, useEffect, useState } from "react";
import { fetchAnatomy } from "../api";
import { useLevel } from "../level";
import { ChassisView } from "./ChassisView";
import { IsoMap } from "./IsoMap";
import { IsoSwitch, hasDepth, useIsoMode, PhotoComparison } from "@twinsim/twin-ui";
import type { ChassisAnatomy, RegionKind } from "../types";
import { Legend } from "@twinsim/twin-ui";

const TOOLTIP_W = 280; // px; keep in sync with .an-tooltip width

const KIND_LABEL: Record<RegionKind, string> = {
  gpu: "GPU card position",
  storage: "drive bay & boot module",
  cooling: "hot-swap fan",
  cpu: "CPU socket + heatsink",
  memory: "DDR5 DIMM bank",
  power: "power delivery",
  expansion: "rear risers & OCP slot",
  management: "iDRAC and control panels",
  board: "system board",
};


export function AnatomyPage({ build }: { build: string }) {
  const [anatomy, setAnatomy] = useState<ChassisAnatomy | null>(null);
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
    fetchAnatomy(build)
      .then(setAnatomy)
      .catch((e) => setError(String(e)));
  }, [level, build]);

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
              <ChassisView
                anatomy={anatomy}
                selected={regionId}
                onSelect={setRegionId}
                onHover={onHover}
              />
            )}
            <div className="mini an-hint">
              Hover a block to see what it is; click to pin its details. A
              stylized top-down view with the lid off: front on the left, rear
              on the right. The front-to-back order comes from the manual's
              parts list, the spec sheet and a launch article; Dell's layout
              drawing was not seen.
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
