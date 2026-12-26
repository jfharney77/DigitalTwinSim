import { useCallback, useEffect, useState } from "react";
import { fetchAnatomy } from "../api";
import { useLevel } from "../level";
import { ChassisView } from "./ChassisView";
import { PopulationSwitch } from "./PopulationSwitch";
import { WiringPanel } from "./WiringPanel";
import { withPopulation } from "../types";
import type { Photo, PopulationId, ServerAnatomy, RegionKind } from "../types";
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
  gpu: "GPU slots",
  compute: "processors",
  memory: "memory",
  network: "PCIe and OCP slots",
  storage: "drives and boot",
  cooling: "fans",
  power: "power supplies",
  management: "iDRAC10",
};

// Swatches for the legend: the shared palette, by kind family, as in ChassisView.
export const KIND_SWATCH = kindSwatches<RegionKind>([
  "gpu",
  "compute",
  "memory",
  "network",
  "storage",
  "cooling",
  "power",
  "management",
]);

export function AnatomyPage() {
  const [served, setAnatomy] = useState<ServerAnatomy | null>(null);
  // Which card population the cage is drawn with. Both come from the data.
  const [population, setPopulation] = useState<PopulationId>("dw");
  const anatomy = served ? withPopulation(served, population) : null;
  const fitted = anatomy?.populations.find((p) => p.id === population) ?? null;
  // Honor a /#anatomy/<regionId> deep link for the initial selection;
  // /#anatomy/wiring opens with the wiring view on.
  const [regionId, setRegionId] = useState<string | null>(() => {
    const id = window.location.hash.split("/")[1];
    return id && id !== "wiring" ? id : null;
  });
  const [wiringOn, setWiringOn] = useState(
    () => window.location.hash === "#anatomy/wiring",
  );
  // The last two cards picked, and the job size placed on the map.
  const [pair, setPair] = useState<string[]>([]);
  const [jobCards, setJobCards] = useState<number | null>(null);
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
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
    window.location.hash = regionId
      ? `anatomy/${regionId}`
      : wiringOn
        ? "anatomy/wiring"
        : "anatomy";
  }, [regionId, wiringOn]);

  const region = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const hovered = anatomy?.regions.find((r) => r.id === hover?.id) ?? null;
  const wired =
    anatomy?.wiring?.populations.find((p) => p.population === population) ??
    null;
  const job = wired?.jobs.find((j) => j.cards === jobCards) ?? null;

  const select = (id: string | null) => {
    setRegionId(id);
    const picked = anatomy?.regions.find((r) => r.id === id);
    if (wiringOn && picked?.kind === "gpu") {
      setPair((now) =>
        now.includes(picked.id) ? now : [...now, picked.id].slice(-2),
      );
    }
  };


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
            <PopulationSwitch
              populations={anatomy.populations}
              value={population}
              onChange={(id) => {
                setPopulation(id);
                setRegionId(null);
                setPair([]);
              }}
            />
            {anatomy.wiring && wired && (
              <WiringPanel
                wiring={anatomy.wiring}
                wired={wired}
                regions={anatomy.regions}
                on={wiringOn}
                onToggle={() => {
                  setWiringOn(!wiringOn);
                  setPair([]);
                  setJobCards(null);
                }}
                jobCards={jobCards}
                onJob={setJobCards}
                pair={pair}
                onClearPair={() => setPair([])}
                cageCards={fitted?.cardCount ?? 0}
              />
            )}
            <ChassisView
              anatomy={anatomy}
              selected={regionId}
              onSelect={select}
              onHover={onHover}
              active={
                wiringOn && job
                  ? new Set(job.slots.map((n) => `slot-${n}`))
                  : undefined
              }
              wiring={wiringOn ? { pair } : undefined}
            />
            {fitted && (
              <div className="mini an-hint pop-facts">
                {fitted.name}: {fitted.cardCount} cards, each covering{" "}
                {fitted.slotsPerCard} slot{fitted.slotsPerCard > 1 ? "s" : ""},
                up to {fitted.cardCapWatts} W each. Dell's inlet-air limit
                with the cage full of {fitted.exampleCard} cards is{" "}
                {fitted.maxInletC} °C.
              </div>
            )}
            <div className="mini an-hint">
              Hover a block to see what it is; click to pin its details. The
              chassis is two zones stacked, so the map draws them side by
              side, each from above with the front of the server at the top:
              the 1U CPU zone on the left and the 3U GPU zone on the right.
              Switch the population to redraw the cage. The geometry is
              stylized from the part lists in Dell's manual, not measured.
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

          <PhotoComparison regions={anatomy.regions} />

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
