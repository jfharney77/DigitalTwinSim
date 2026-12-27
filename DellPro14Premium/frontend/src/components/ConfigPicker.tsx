import type { LaptopConfigRow, ModelsResponse } from "../types";

// Which build the repair runs on: the Pro 14 Premium the twin is drawn as, or
// one of the Pro 14 Plus configuration cards. Every badge and count comes from
// the backend (/api/models), which asks the engine.

const short = (s: string) => s.replace(/[®™]/g, "");

function Row({
  c,
  selected,
  onSelect,
}: {
  c: LaptopConfigRow;
  selected: boolean;
  onSelect: (id: string) => void;
}) {
  return (
    <button
      className={`build-row${selected ? " active" : ""}`}
      aria-pressed={selected}
      onClick={() => onSelect(c.id)}
    >
      <span>
        {short(c.processor).replace("Intel Core ", "").replace(/, \d+ cores/, "")},{" "}
        {c.memory}, {c.storage}, {short(c.display).replace(/ \(.*\)/, "")}
      </span>
      <span>
        {c.price}
        {c.outOfStock ? " · out of stock" : ""} ·{" "}
        {c.vproLabel ? "vPro label" : "no vPro label"}
      </span>
      <span className={c.devicesShipped ? "build-ships" : "build-remote"}>
        {c.badge}
      </span>
    </button>
  );
}

export function ConfigPicker({
  data,
  config,
  onSelect,
}: {
  data: ModelsResponse;
  config: string | null;
  onSelect: (id: string | null) => void;
}) {
  const plus = data.models.find((m) => m.id === "pb14250");
  const premium = data.models.find((m) => m.id === "pa14260");
  if (!plus) return null;
  return (
    <section className="an-panel build-picker">
      <h2>Which build</h2>
      <button
        className={`build-row${config === null ? " active" : ""}`}
        aria-pressed={config === null}
        onClick={() => onSelect(null)}
      >
        <span>{premium?.name}</span>
        <span>the trace this twin is drawn for</span>
      </button>
      <p className="an-desc build-count">
        {plus.name}: {data.countLine}
      </p>
      {(["200U", "200V"] as const).map((family) => (
        <div key={family}>
          <h3>Core Ultra {family}</h3>
          {plus.configs
            .filter((c) => c.family === family)
            .map((c) => (
              <Row key={c.id} c={c} selected={config === c.id} onSelect={onSelect} />
            ))}
        </div>
      ))}
      <details>
        <summary>What the listing does not settle</summary>
        {data.notes.map((n) => (
          <p className="mini" key={n}>
            {n}
          </p>
        ))}
        <p className="mini">
          Source:{" "}
          <a href={data.source} target="_blank" rel="noreferrer">
            Dell's US product page
          </a>
          , read {data.readDate}. Listings change; these rows are a snapshot.
        </p>
      </details>
    </section>
  );
}
