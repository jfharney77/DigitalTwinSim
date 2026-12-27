import type { FanFailure } from "../types";

// The twin's answer with a failed fan: the verdict, each protected part's
// margin, the planning line, and what Dell's page does and does not say.
export function FanFailurePanel({ failure }: { failure: FanFailure }) {
  return (
    <section className="an-card verdict-grid-card rules-panel fan-panel">
      <h3 className="grid-title">With {6 - failure.fansAlive === 1 ? "one fan" : "two fans"} stopped (the twin&apos;s estimate)</h3>
      <p className={`mini verdict-reason ${failure.setsFans === "over-limit" ? "verdict-disk" : ""}`}>{failure.verdict}</p>
      <table className="verdict-grid">
        <thead>
          <tr>
            <th scope="col">Part</th>
            <th scope="col">At {failure.fanDutyPct} % fan duty</th>
            <th scope="col">Limit</th>
            <th scope="col">Margin</th>
          </tr>
        </thead>
        <tbody>
          {failure.margins.map((m) => (
            <tr key={m.part}>
              <th scope="row">{m.name}</th>
              <td>{m.tempC} °C</td>
              <td>{m.limitC} °C</td>
              <td className={m.marginK < 0 ? "verdict-disk" : ""}>
                {m.marginK < 0 ? `over by ${-m.marginK} K` : `${m.marginK} K in hand`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini fan-planner">{failure.planner}</p>
      <p className="mini">
        Two fans out, the rest at full speed: {failure.margins.find((m) => m.part === failure.twoOutPart)?.name ?? failure.twoOutPart} at{" "}
        {failure.twoOutTempC} °C,{" "}
        {failure.twoOutMarginK < 0 ? `over by ${-failure.twoOutMarginK} K` : `${failure.twoOutMarginK} K in hand`}.
      </p>
      <p className="mini">{failure.dellNote}</p>
      <p className="mini rule-source">{failure.note}</p>
    </section>
  );
}
