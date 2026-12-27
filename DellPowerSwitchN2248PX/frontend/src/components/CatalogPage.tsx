import { useEffect, useState } from "react";
import { fetchAnatomy, fetchCatalog, fetchOutlet } from "../api";
import { useLevel } from "../level";
import { ClosetView } from "./ClosetView";
import { BudgetTable } from "./BudgetTable";
import type { BudgetRow, CatalogCategory, SwitchAnatomy } from "../types";

// The build-to-order menu: every category is either a part of the switch,
// a choice made around it, or a device it feeds.
// Hovering a category lights up where it lives on the mini floorplan.

export function CatalogPage() {
  const [catalog, setCatalog] = useState<CatalogCategory[]>([]);
  const [anatomy, setAnatomy] = useState<SwitchAnatomy | null>(null);
  const [builds, setBuilds] = useState<BudgetRow[]>([]);
  const [activeCat, setActiveCat] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchCatalog(), fetchAnatomy(), fetchOutlet()])
      .then(([cats, an, outlet]) => {
        setCatalog(cats);
        setAnatomy(an);
        setBuilds(outlet.arithmetic.budgetTable);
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
          One switch model, and the choices around it that set its PoE
          budget: the voltage of the closet circuit, how many supplies are
          installed, and whether an external power shelf is attached. Hover
          a category to light up where it lives on the map.
        </p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {builds.length > 0 && (
          <section className="an-card cat-section">
            <h3 className="cat-name">Dell's PoE budget table</h3>
            <p className="cat-blurb">
              The budget Dell prints for each feed, the sum that reproduces
              it, and whether this project read the row itself. The two
              low-line rows were read on 2026-12-18; the rest are quoted.
            </p>
            <BudgetTable rows={builds} />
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
            <ClosetView
              anatomy={anatomy}
              active={new Set(active?.regionIds ?? [])}
            />
            <div className="mini">
              {active
                ? active.regionIds.length > 0
                  ? `${active.name} — highlighted on the closet map.`
                  : `${active.name} — not a physical part (a setting).`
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
