import { useEffect, useRef, useState } from "react";
import { fetchExplain, fetchPoe, planPoe } from "../api";
import { useLevel } from "../level";
import type { Explain, PoePage as PoePageData, PoeReport, PoeRequest } from "../types";
import { PoeControls } from "./PoeControls";
import { PoeFigures, PoeResult } from "./PoeResult";
import "../poe.css";

export function PoePage() {
  const level = useLevel();
  const [page, setPage] = useState<PoePageData | null>(null);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [request, setRequest] = useState<PoeRequest | null>(null);
  const [report, setReport] = useState<PoeReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);

  useEffect(() => {
    Promise.all([fetchPoe(), fetchExplain()])
      .then(([p, ex]) => {
        setPage(p);
        setExplains(ex);
        setRequest((r) => r ?? p.report.request);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    if (!request || !page) return;
    const mine = ++latest.current;
    // The opening request is already answered; do not ask twice.
    const opening =
      JSON.stringify(request) === JSON.stringify(page.report.request);
    (opening ? Promise.resolve(page.report) : planPoe(request))
      .then((r) => {
        if (mine !== latest.current) return;
        setReport(r);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [request, page, level]);

  return (
    <>
      <div className="an-hero">
        <h2>PoE heat in the cable</h2>
        <p>
          A port's power does not all arrive. Some of it warms the cable, the
          cables warm each other in their bundle, and warm copper loses a little
          more. Choose the runs and see which of three limits applies: the
          supplies, the bundle or the current each class is allowed.
        </p>
        {page && (
          <div className="btnrow poe-presets">
            {page.presets.map((p) => (
              <button
                key={p.id}
                className={
                  JSON.stringify(p.request) === JSON.stringify(request)
                    ? "active"
                    : ""
                }
                onClick={() => setRequest(p.request)}
              >
                {p.title}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="stage">
        {error && <div className="mini an-error">{error}</div>}
        {report && <PoeResult report={report} />}
        {explains.length > 0 && (
          <section className="an-card poe-explain">
            <h3>How the numbers are computed</h3>
            {explains.map((e) => (
              <div key={e.id}>
                <h4>{e.title}</h4>
                <code>{e.equation}</code>
                <p>{e.text}</p>
              </div>
            ))}
            {report?.notes.map((n) => (
              <p key={n}>{n}</p>
            ))}
          </section>
        )}
      </div>
      <aside className="controls">
        {request && <PoeControls value={request} onChange={setRequest} />}
        {report && <PoeFigures report={report} />}
      </aside>
    </>
  );
}
