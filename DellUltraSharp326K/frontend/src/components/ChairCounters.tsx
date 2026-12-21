import type { ChairState, Distances, LinkRow, PanelRow, Scaling } from "../types";
import { arcminText, mmAndInches } from "../chair";

// The two hero counters are how many of this panel's pixels fit in a degree
// from the chair and whether a 20/20 eye can still separate them. The angles
// are the backend's arithmetic on Dell's pixel pitches (backend/app/acuity.py).

export function ChairCounters({
  state,
  stepIndex,
  stepCount,
  panels,
  links,
  scaling,
  distances,
}: {
  state: ChairState | null;
  stepIndex: number;
  stepCount: number;
  panels: PanelRow[];
  links: LinkRow[];
  scaling: Scaling | null;
  distances: Distances | null;
}) {
  const linked = !!state && state.linkGbps > 0;
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>pixels per degree</span>
          <span className="hero">{state ? state.pixelsPerDegree.toFixed(1) : "—"}</span>
        </div>
        <div className="stat">
          <span>a 20/20 eye can separate the pixels</span>
          <span className="hero">{state ? (state.resolvablePixels ? "yes" : "no") : "—"}</span>
        </div>
        <div className="stat">
          <span>eye to panel</span>
          <span>{state ? mmAndInches(state.viewerDistanceMm) : "—"}</span>
        </div>
        <div className="stat">
          <span>one pixel subtends</span>
          <span>{state ? `${arcminText(state.arcminPerPixel)} (arc minutes)` : "—"}</span>
        </div>
        <div className="stat">
          <span>32-inch 4K from here</span>
          <span>
            {state ? `${state.ppdFourK.toFixed(1)}, ${state.resolvableFourK ? "separable" : "merged"}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>52-inch 6K from here</span>
          <span>
            {state ? `${state.ppdFiftyTwo.toFixed(1)}, ${state.resolvableFiftyTwo ? "separable" : "merged"}` : "—"}
          </span>
        </div>
        <div className="stat">
          <span>input</span>
          <span>
            {!state || state.input === "none"
              ? "no cable"
              : state.input === "thunderbolt"
                ? "Thunderbolt 4"
                : "Mini DisplayPort"}
          </span>
        </div>
        <div className="stat">
          <span>picture, uncompressed</span>
          <span>{linked ? `${state.streamGbps.toFixed(2)} Gb/s` : "—"}</span>
        </div>
        <div className="stat">
          <span>link carries</span>
          <span>{linked ? `${state.linkGbps.toFixed(2)} Gb/s` : "—"}</span>
        </div>
        <div className="stat">
          <span>compressed on this input</span>
          <span>{linked ? state.compressedOnThisInput : "—"}</span>
        </div>
        <div className="stat">
          <span>wall draw</span>
          <span>{state ? `${state.wallWatts} W` : "—"}</span>
        </div>
        <div className="mini" style={{ marginTop: 8 }}>
          60 pixels per degree, one arc minute a pixel, is the usual line for
          20/20 vision. It is a convention: eyes, light and content differ.
        </div>
      </div>
      <div className="an-panel">
        <h2>Where each panel's pixels merge</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Panel</th>
              <th>Merge past</th>
              <th>At {distances ? distances.deskMm : 635} mm</th>
            </tr>
          </thead>
          <tbody>
            {panels.map((p) => (
              <tr key={p.id}>
                <td>
                  {p.label}
                  <span className="contract-terms">
                    {p.model}, {p.pitchMm} mm pitch, {p.megapixels.toFixed(2)} Mpx
                  </span>
                </td>
                <td>
                  {Math.round(p.vanishMm)} mm
                  <span className="contract-terms">{p.vanishIn.toFixed(1)} in</span>
                </td>
                <td>
                  {p.ppdDesk.toFixed(1)}
                  <span className="contract-terms">
                    {p.ppdNear.toFixed(1)} at {distances ? distances.nearMm : 500}, {p.ppdBack.toFixed(1)} at{" "}
                    {distances ? distances.backMm : 760}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          Pixel pitches are from Dell's product pages. The distances and
          pixels per degree are this twin's arithmetic.
        </div>
      </div>
      <div className="an-panel">
        <h2>What each connection carries</h2>
        <table className="contract-table">
          <thead>
            <tr>
              <th>Connection</th>
              <th>Needs / carries</th>
              <th>Uncompressed</th>
            </tr>
          </thead>
          <tbody>
            {links.map((l) => (
              <tr key={l.id}>
                <td>
                  {l.label}
                  <span className="contract-terms">
                    {l.guideSays ? `Dell's guide: ${l.guideSays}` : "Not a row of Dell's guide"}
                  </span>
                </td>
                <td>
                  {l.streamGbps.toFixed(2)} / {l.linkGbps.toFixed(2)} Gb/s
                  <span className="contract-terms">{l.usePct.toFixed(1)}%</span>
                </td>
                <td>{l.fitsUncompressed ? "fits" : "does not fit"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mini" style={{ marginTop: 8 }}>
          The picture's rate is the pixel clock in Dell's user's guide times
          three samples times the bits per colour. Link payloads are from
          Wikipedia's DisplayPort article.
        </div>
      </div>
      {scaling && (
        <div className="an-panel">
          <h2>What 6K buys at a desk</h2>
          <div className="stat">
            <span>this panel at 2x</span>
            <span>
              {scaling.logicalWidth} x {scaling.logicalHeight}
            </span>
          </div>
          <div className="stat">
            <span>physical pixels to each desktop pixel</span>
            <span>{scaling.physicalPerLogical}</span>
          </div>
          <div className="stat">
            <span>a 4K panel at 2x</span>
            <span>
              {scaling.fourKIntegerWidth} x {scaling.fourKIntegerHeight}
            </span>
          </div>
          <div className="stat">
            <span>a 4K panel at 1.5x</span>
            <span>
              {scaling.fourKFractionalWidth} x {scaling.fourKFractionalHeight}
            </span>
          </div>
          <div className="stat">
            <span>this desktop against that one</span>
            <span>{scaling.workspaceRatio.toFixed(2)} times the area</span>
          </div>
          <div className="stat">
            <span>on mode, per megapixel</span>
            <span>
              {panels.map((p) => `${p.wattsPerMegapixel.toFixed(2)} W`).join(" / ")}
            </span>
          </div>
          <div className="mini" style={{ marginTop: 8 }}>
            Watts per megapixel are Dell's on-mode figures over each panel's
            pixel count, in the order of the table above. Dell's page also
            lists 420 W as typical; its guide says that is the maximum with
            every USB port loaded.
          </div>
        </div>
      )}
    </>
  );
}
