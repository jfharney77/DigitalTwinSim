import { useCallback, useEffect, useState } from "react";
import { fetchAnatomy } from "../api";
import { useLevel } from "../level";
import { DeskView } from "./DeskView";
import type { Photo, DeskAnatomy, MonitorId, RegionKind } from "../types";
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
  source: "computer",
  cable: "Thunderbolt cable",
  videolink: "video cable",
  usblink: "USB upstream cable",
  thunderbolt: "Thunderbolt 4 port",
  videoin: "video input",
  usbup: "USB-C upstream port",
  scaler: "scaler (PBP)",
  kvm: "KVM switch",
  panel: "panel",
  backlight: "backlight",
  hub: "USB hub",
  peripheral: "keyboard + mouse",
  network: "Ethernet",
  sensor: "light sensor",
  power: "power supply",
};

// Swatches for the legend: the shared palette, by kind family, as in DeskView.
export const KIND_SWATCH = kindSwatches<RegionKind>([
  "source",
  "cable",
  "videolink",
  "usblink",
  "thunderbolt",
  "videoin",
  "usbup",
  "scaler",
  "kvm",
  "panel",
  "backlight",
  "hub",
  "peripheral",
  "network",
  "sensor",
  "power",
]);

export function AnatomyPage({ monitor = "u5226kw" }: { monitor?: MonitorId }) {
  const [anatomy, setAnatomy] = useState<DeskAnatomy | null>(null);
  // Honor a /#anatomy/<regionId> deep link for the initial selection.
  const [regionId, setRegionId] = useState<string | null>(
    () => window.location.hash.split("/")[1] ?? null,
  );
  const [hover, setHover] = useState<{ id: string; x: number; y: number } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  const onHover = useCallback((id: string | null, x: number, y: number) => {
    setHover(id ? { id, x, y } : null);
  }, []);

  useEffect(() => {
    fetchAnatomy(monitor)
      .then(setAnatomy)
      .catch((e) => setError(String(e)));
  }, [level, monitor]);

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
            <DeskView
              anatomy={anatomy}
              selected={regionId}
              onSelect={setRegionId}
              onHover={onHover}
            />
            <div className="mini an-hint">
              {monitor === "u3225qe" ? (
                <>
                  Hover a block to see what it is; click to pin its details. Two
                  computers and a second screen are on the left, the 32-inch
                  monitor on the right. This is a block diagram of functions,
                  not a board layout; Dell does not publish the monitor's
                  internal design.
                </>
              ) : (
                <>
              Hover a block to see what it is; click to pin its details. Four
              computers are on the left and the monitor on the right, with
              nothing between them but cables: one for the laptop on the
              Thunderbolt port, two for each of the others. Inside the
              monitor, video runs up to the scaler and the panel, and USB
              runs down to the KVM switch and the hub. The panel is drawn as
              four quarters in its true proportion over one backlight. This
              is a block diagram of functions, not a board layout; Dell does
              not publish the monitor's internal design.
                </>
              )}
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
