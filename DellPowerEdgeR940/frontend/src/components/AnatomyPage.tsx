import { useCallback, useEffect, useState } from "react";
import { fetchAnatomy } from "../api";
import { LiveCompare } from "@twinsim/twin-ui";
import { useLevel } from "../level";
import { ChassisView } from "./ChassisView";
import type { ChassisAnatomy, RegionKind } from "../types";
import { Legend } from "@twinsim/twin-ui";

const TOOLTIP_W = 280; // px; keep in sync with .an-tooltip width

const KIND_LABEL: Record<RegionKind, string> = {
  storage: "storage",
  cooling: "cooling",
  cpu: "processor and heat sink",
  memory: "memory slots",
  power: "power supply",
  expansion: "cards and connections",
  management: "management controller",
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
  // The part pointed at in Dell's picture or in the part-by-part list. A part
  // hovered in the drawing wins, so each view always answers the other.
  const [keyId, setKeyId] = useState<string | null>(null);
  const level = useLevel();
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
            <LiveCompare
              pictures={anatomy.livePictures}
              regions={anatomy.regions}
              mapWidth={anatomy.width}
              mapHeight={anatomy.height}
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
            </LiveCompare>
            <div className="mini an-hint">
              Point at a part in Dell's picture, in the drawing or in the list,
              and the other views mark the same part. Click one to pin its
              details. The drawing keeps the order and rough proportions of the
              parts; it is not to scale.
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
