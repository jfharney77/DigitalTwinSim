import { useEffect, useState } from "react";
import { fetchPrefillExplain, fetchPrefillLabs, gradePrefillLab, postPrefillAttempt } from "../api";
import type { Lab } from "../labs";
import { useLevel } from "../level";
import { MFU_MAX, MFU_MIN, MODES, TWIN_MFU, clampInt, outcomeLine, withMode } from "../prefillLab";
import type { Explain, PrefillAttempt, PrefillOutcome } from "../types";
import { LabPanel } from "./LabPanel";

// The prefill lab "Chunk, whole or split" and the utilisation control
// (DCI-303). The inputs are one configuration; backend/app/prefill_lab.py
// prices it on the roofline (POST /api/prefill/attempt) and grades it (POST
// /api/prefill/labs/{id}/grade). This component holds no rules.

const n = (x: number, d = 0) =>
  x.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });

const INTS: {
  key: "promptTokens" | "batch" | "decodeGpus" | "prefillGpus";
  label: string;
  min: number;
  max: number;
  modes: string[];
}[] = [
  { key: "promptTokens", label: "Prompt tokens", min: 128, max: 16384, modes: ["whole", "chunked", "split"] },
  { key: "batch", label: "Decode slots a GPU", min: 0, max: 128, modes: ["whole", "chunked", "split"] },
  { key: "decodeGpus", label: "Decode GPUs", min: 0, max: 16, modes: ["split"] },
  { key: "prefillGpus", label: "Prefill GPUs", min: 0, max: 16, modes: ["split"] },
];

function Controls({
  attempt,
  outcome,
  targetMs,
  onChange,
}: {
  attempt: PrefillAttempt;
  outcome: PrefillOutcome | null;
  targetMs: number;
  onChange: (a: PrefillAttempt) => void;
}) {
  return (
    <div className="prefill-try">
      <div className="generate-strategies" role="group" aria-label="How the prompt is run">
        {MODES.map((m) => (
          <button
            key={m.mode}
            className={m.mode === attempt.mode ? "active" : ""}
            aria-pressed={m.mode === attempt.mode}
            onClick={() => onChange(withMode(attempt, m.mode))}
          >
            {m.label}
          </button>
        ))}
      </div>
      <div className="lab-controls">
        {INTS.filter((f) => f.modes.includes(attempt.mode)).map((f) => (
          <label key={f.key} className="field">
            {f.label}
            <input
              type="number"
              min={f.min}
              max={f.max}
              value={attempt[f.key]}
              onChange={(e) =>
                onChange({ ...attempt, [f.key]: clampInt(e.target.value, f.min, f.max, attempt[f.key]) })
              }
            />
          </label>
        ))}
        {attempt.mode === "chunked" && (
          <label className="field">
            Chunk, prompt tokens a step (empty is the scheduler’s rule)
            <input
              type="number"
              min={1}
              max={16384}
              value={attempt.chunkTokens ?? ""}
              placeholder="scheduler’s rule"
              onChange={(e) =>
                onChange({
                  ...attempt,
                  chunkTokens:
                    e.target.value === "" ? null : clampInt(e.target.value, 1, 16384, attempt.chunkTokens ?? 1),
                })
              }
            />
          </label>
        )}
      </div>
      <label className="prefill-mfu">
        <span>
          Utilisation estimate μ: <strong>{n(attempt.mfu, 2)}</strong> of the estimated dense rate. The
          twin’s own value is {n(TWIN_MFU, 1)}, and nothing sources it.
        </span>
        <input
          type="range"
          min={MFU_MIN}
          max={MFU_MAX}
          step={0.05}
          value={attempt.mfu}
          aria-valuetext={`${n(attempt.mfu, 2)}`}
          onChange={(e) => onChange({ ...attempt, mfu: Number(e.target.value) })}
        />
      </label>
      {outcome && (
        <div className="lab-run-stats prefill-outcome">
          <p>{outcomeLine(outcome, targetMs)}</p>
          <p>
            Memory time <strong>{n(outcome.memoryMs, 2)} ms</strong>, mean gap{" "}
            <strong>{n(outcome.meanGapMs, 2)} ms</strong>, slowest gap{" "}
            <strong>{n(outcome.slowestGapMs, 2)} ms</strong>. Prompt tokens a step needed{" "}
            <strong>{n(outcome.needTokensPerStep)}</strong>, free under the memory time{" "}
            <strong>{n(outcome.freeTokensPerStep)}</strong>. Longest prompt that rides free at these
            slots and this μ: <strong>{n(outcome.hiddenLimitTokens)} tokens</strong>. A lone prompt’s
            first token: <strong>{n(outcome.loneFirstTokenMs, 1)} ms</strong>.
          </p>
        </div>
      )}
    </div>
  );
}

export function PrefillLab() {
  const level = useLevel();
  const [labs, setLabs] = useState<Lab<PrefillAttempt>[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [labId, setLabId] = useState<string | null>("chunk-whole-or-split");
  const [attempt, setAttempt] = useState<PrefillAttempt | null>(null);
  const [outcome, setOutcome] = useState<PrefillOutcome | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchPrefillLabs()
      .then((ls) => {
        setLabs(ls);
        setAttempt((a) => a ?? ls[0]?.start ?? null);
      })
      .catch((e) => setError(String(e)));
    fetchPrefillExplain()
      .then(setExplains)
      .catch(() => setExplains([]));
  }, [level]);

  useEffect(() => {
    if (!attempt) return;
    postPrefillAttempt(attempt)
      .then((o) => {
        setOutcome(o);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [attempt]);

  if (error && !labs.length) return <div className="mini an-error">{error}</div>;
  if (!labs.length || !attempt) return null;
  const lab = labs.find((l) => l.id === labId) ?? null;
  const target = lab?.criteria.find((c) => c.id === "token-gap")?.threshold ?? 12;

  return (
    <div className="prefill-lab">
      <LabPanel<PrefillAttempt>
        labs={labs}
        lab={lab}
        scenario={attempt}
        explains={explains}
        heading="Try it: chunk, whole or split"
        lede="Choose how the prompt is run, how many decode slots each GPU keeps and how much of the GPU's arithmetic a step reaches. The figures below are recomputed on every change from the same model as the table above. The table's rule holds the slots at 32; here they move."
        idleNote="A configuration with no slots, or a split pool missing either side, serves nothing and fails."
        controls={
          <Controls attempt={attempt} outcome={outcome} targetMs={target} onChange={setAttempt} />
        }
        onSelect={(l) => setLabId(l.id)}
        onLoadStart={(l) => setAttempt(l.start)}
        onClose={() => setLabId(null)}
        grade={gradePrefillLab}
      />
      {!lab && (
        <Controls attempt={attempt} outcome={outcome} targetMs={target} onChange={setAttempt} />
      )}
    </div>
  );
}
