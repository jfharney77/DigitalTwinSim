import { useEffect, useState } from "react";
import { fetchOptions, fetchVerdict } from "../api";
import type { BuildRequest, Options, Verdict } from "../types";

const DEFAULT: BuildRequest = {
  cpu: "6505P", cage: "e3s-8", fan: "std", heatsink: "extended", ambient: "A2",
  dimmGb: 64, gpu: false, psus: 2,
};

// #build=cpu/cage/fan/heatsink/ambient/dimmGb/gpu/psus opens the form filled in.
function buildFromHash(): BuildRequest | null {
  const m = window.location.hash.match(/^#build=([^/]+)\/([^/]+)\/([^/]+)\/([^/]+)\/(A[234])\/(\d+)\/([01])\/([12])$/);
  if (!m) return null;
  const [, cpu, cage, fan, heatsink, ambient, dimm, gpu, psus] = m;
  return { cpu, cage, fan, heatsink, ambient, dimmGb: Number(dimm), gpu: gpu === "1", psus: Number(psus) };
}

const STATUS: Record<Verdict["status"], string> = {
  supported: "supported",
  not_supported: "not supported",
  unknown: "unknown",
};

// The reader's own build. Every answer is the backend engine's.
export function BuildCheck() {
  const [build, setBuild] = useState<BuildRequest>(() => buildFromHash() ?? DEFAULT);
  const [options, setOptions] = useState<Options | null>(null);
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchOptions().then(setOptions).catch((e) => setError(String(e)));
    const onHash = () => {
      const b = buildFromHash();
      if (b) setBuild(b);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    let live = true;
    fetchVerdict(build)
      .then((v) => {
        if (!live) return;
        setVerdict(v);
        setError(null);
      })
      .catch((e) => {
        if (!live) return;
        setVerdict(null);
        setError(String(e));
      });
    return () => {
      live = false;
    };
  }, [build]);

  const set = (patch: Partial<BuildRequest>) => setBuild((b) => ({ ...b, ...patch }));
  const cool = build.ambient === "A2";

  const select = (
    label: string,
    value: string,
    choices: [string, string][],
    onChange: (v: string) => void,
    disabled = false,
  ) => (
    <label className="field">
      {label}
      <select aria-label={label} value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)}>
        {choices.map(([v, text]) => (
          <option key={v} value={v}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );

  return (
    <div className="an-card rule-check">
      <h3>Check your own build</h3>
      <div className="rule-check-grid">
        {select("Processor", build.cpu, options?.cpus.map((c) => [c.id, c.label]) ?? [], (cpu) => set({ cpu }))}
        {select("Front cage", build.cage, options?.cages.map((c) => [c.id, c.label]) ?? [], (cage) => set({ cage }))}
        {select("Fans", build.fan, [["std", "standard"], ["hpr-silver", "high-performance silver"]], (fan) => set({ fan }))}
        {select("Heat sink", build.heatsink, [["extended", "extended"], ["remote", "remote"]], (heatsink) => set({ heatsink }))}
        {select("Room", build.ambient, [["A2", "A2, 35 °C"], ["A3", "A3, 40 °C"], ["A4", "A4, 45 °C"]], (ambient) => set({ ambient }))}
      </div>
      <div className={`rule-check-grid${cool ? " rule-check-off" : ""}`}>
        {select("Each RDIMM", String(build.dimmGb), options?.dimmGb.map((g) => [String(g), `${g} GB`]) ?? [],
          (v) => set({ dimmGb: Number(v) }), cool)}
        {select("GPU or DPU", build.gpu ? "1" : "0", [["0", "none"], ["1", "fitted"]], (v) => set({ gpu: v === "1" }), cool)}
        {select("Power supplies", String(build.psus), [["2", "two"], ["1", "one"]], (v) => set({ psus: Number(v) }), cool)}
      </div>
      {cool && (
        <p className="mini">
          No 35 °C rule read for memory size, GPU or power supplies: they change no answer until the room is A3 or A4.
        </p>
      )}
      {error && <p className="mini an-error">{error}</p>}
      {verdict && (
        <p className="rule-check-answer">
          <span className={`rule-verdict rule-${verdict.status}`}>{STATUS[verdict.status]}</span>
          {verdict.limitW
            ? `, ${verdict.headroomW >= 0 ? `${verdict.headroomW} W to spare` : `${-verdict.headroomW} W over`} under ${verdict.limitW} W`
            : ""}
          . {verdict.reason} <em>({verdict.table})</em>
        </p>
      )}
    </div>
  );
}
