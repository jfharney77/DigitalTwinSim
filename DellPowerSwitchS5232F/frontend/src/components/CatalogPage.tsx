import { useEffect, useState } from "react";
import { fetchAnatomy, fetchCatalog, fetchFabric } from "../api";
import { useLevel } from "../level";
import { FabricView } from "./FabricView";
import type { CatalogCategory, DesignRow, FabricAnatomy } from "../types";
import { ratioText } from "../spines";

// The build-to-order menu: every category is either a part of the switch,
// a part of the fabric, or something the fabric depends on (services).
// Hovering a category lights up where it lives on the mini floorplan.

export function CatalogPage() {
  const [catalog, setCatalog] = useState<CatalogCategory[]>([]);
  const [anatomy, setAnatomy] = useState<FabricAnatomy | null>(null);
  const [builds, setBuilds] = useState<DesignRow[]>([]);
  const [activeCat, setActiveCat] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchCatalog(), fetchAnatomy(), fetchFabric()])
      .then(([cats, an, pair]) => {
        setCatalog(cats);
        setAnatomy(an);
        setBuilds(pair.arithmetic.designs);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  const active = catalog.find((c) => c.id === activeCat) ?? null;

  const jump = (id: string) => {
    setActiveCat(id);
    document
      .getElementById(`cat-${id}`)
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <>
      <div className="an-hero">
        <h2>Components &amp; options</h2>
        <p>
          One switch model, and the choices around it: how many spines
          the row has, and the supplies and airflow each one is ordered
          with. The spine count decides how many leaves fit and what one
          failure costs. Hover a category to light up where it lives on
          the map.
        </p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {builds.length > 0 && (
          <section className="an-card cat-section">
            <h3 className="cat-name">The spine layers side by side</h3>
            <p className="cat-blurb">
              Every figure is 32 ports over the links a leaf lands on one
              spine. The leaf is this twin's example, not a Dell design.
            </p>
            <div className="budget-scroll">
              <table className="builds-table">
                <thead>
                  <tr>
                    <th>Spines</th>
                    <th>Links per leaf per spine</th>
                    <th>Leaves</th>
                    <th>Server ports</th>
                    <th>Leaf ratio</th>
                    <th>One spine away</th>
                  </tr>
                </thead>
                <tbody>
                  {builds.map((d) => (
                    <tr key={d.spines}>
                      <td>{d.spines}</td>
                      <td>{d.linksPerLeafPerSpine}</td>
                      <td>{d.leaves}</td>
                      <td>{d.serverPorts.toLocaleString("en-US")}</td>
                      <td>{ratioText(d.oversub)}</td>
                      <td>
                        {d.uplinkGbpsOneDown > 0
                          ? ratioText(d.oversubOneDown)
                          : "every rack cut off"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
        {catalog.map((cat) => (
          <section
            key={cat.id}
            id={`cat-${cat.id}`}
            className="an-card cat-section"
            onMouseEnter={() => setActiveCat(cat.id)}
          >
            <h3 className="cat-name">{cat.name}</h3>
            <p className="cat-blurb">{cat.blurb}</p>
            {cat.limits && <div className="mini cat-limits">{cat.limits}</div>}
            <div className="cat-grid">
              {cat.options.map((opt) => (
                <article key={opt.id} className="cat-card">
                  <h4>{opt.name}</h4>
                  <div className="cat-summary">{opt.summary}</div>
                  <p className="cat-details">{opt.details}</p>
                </article>
              ))}
            </div>
          </section>
        ))}
      </div>

      <aside className="controls">
        {anatomy && (
          <section className="an-panel cat-map">
            <h2>Where it lives</h2>
            <FabricView
              anatomy={anatomy}
              active={new Set(active?.regionIds ?? [])}
            />
            <div className="mini">
              {active
                ? active.regionIds.length > 0
                  ? `${active.name} — highlighted on the row map.`
                  : `${active.name} — not a physical part of the row.`
                : "Hover a category to highlight its home on the map."}
            </div>
          </section>
        )}
        <section className="an-panel">
          <h2>Categories</h2>
          <nav className="cat-index">
            {catalog.map((cat) => (
              <button
                key={cat.id}
                className={cat.id === activeCat ? "active" : ""}
                onClick={() => jump(cat.id)}
              >
                {cat.name}
              </button>
            ))}
          </nav>
        </section>
      </aside>
    </>
  );
}
