import { useEffect, useState } from "react";
import { fetchAnatomy, fetchCatalog, fetchOptics } from "../api";
import { useLevel } from "../level";
import { PortView } from "./PortView";
import { BuildsTable } from "./BuildsTable";
import type { BuildRow, CatalogCategory, SwitchAnatomy } from "../types";

// The build-to-order menu: every category is either a part of the switch,
// a choice made at order, or the role the switch plays.
// Hovering a category lights up where it lives on the mini floorplan.

export function CatalogPage() {
  const [catalog, setCatalog] = useState<CatalogCategory[]>([]);
  const [anatomy, setAnatomy] = useState<SwitchAnatomy | null>(null);
  const [builds, setBuilds] = useState<BuildRow[]>([]);
  const [activeCat, setActiveCat] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    Promise.all([fetchCatalog(), fetchAnatomy(), fetchOptics()])
      .then(([cats, an, optics]) => {
        setCatalog(cats);
        setAnatomy(an);
        setBuilds(optics.arithmetic.builds);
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
          One switch model and three decisions: which way the air blows,
          which optics go in the 32 cages, and what voltage feeds the two
          supplies. The first decides what the second may be. Hover a
          category to light up where it lives on the map.
        </p>
      </div>

      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {builds.length > 0 && (
          <section className="an-card cat-section">
            <h3 className="cat-name">The builds side by side</h3>
            <p className="cat-blurb">
              Every figure is read off that build's own trace. The optics'
              classes are illustrative, and the reverse-airflow build's
              powered optics are to confirm: Dell's threshold for that
              direction was not read for this twin.
            </p>
            <BuildsTable builds={builds} />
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
            <PortView
              anatomy={anatomy}
              active={new Set(active?.regionIds ?? [])}
            />
            <div className="mini">
              {active
                ? active.regionIds.length > 0
                  ? `${active.name} — highlighted on the rack map.`
                  : `${active.name} — not a physical part of the rack (procedure and sizing).`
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
