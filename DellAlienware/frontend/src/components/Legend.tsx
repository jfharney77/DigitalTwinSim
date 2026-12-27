export function Legend({
  failure = false,
  budget = false,
}: {
  failure?: boolean;
  budget?: boolean; // the trace draws the adapter's budget gauge
}) {
  return (
    <div className="an-panel">
      <h2>Flows</h2>
      <div className="legend">
        <div>
          <i style={{ background: "var(--flow-ac)" }} />
          AC power (adapter → system)
        </div>
        <div>
          <i style={{ background: "var(--flow-charge)" }} />
          Charging (adapter → battery)
        </div>
        <div>
          <i style={{ background: "var(--flow-hybrid)" }} />
          Hybrid supplement (battery → system)
        </div>
        <div>
          <i style={{ background: "var(--flow-off)" }} />
          Idle path (no power moving)
        </div>
        {budget && (
          <>
            <div>
              <i className="gauge-swatch" />
              Adapter budget: bar length is the rating, fill is the draw
            </div>
            <div>
              <i style={{ background: "var(--flow-hybrid)" }} />
              Past the bar's end: watts the battery adds
            </div>
            <div>
              <i className="withheld-swatch" />
              Hatched: rating the EC withholds from an adapter it can't verify
            </div>
            <div>
              <i className="ghost-swatch" />
              Outline behind the charge flow: its rate with no budget limit
            </div>
          </>
        )}
        {failure && (
          <div>
            <i className="failed-swatch" />
            Part stopping the charge (too hot, or not recognized)
          </div>
        )}
      </div>
    </div>
  );
}
