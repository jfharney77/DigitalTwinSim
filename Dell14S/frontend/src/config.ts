// The day's configuration: machine-processor-panel-nits, one id that the
// backend validates. The default carries no query parameter.

export interface Config {
  machine: "ds14260" | "ds16260";
  processor: "355" | "386h" | "322";
  panel: "lcd" | "oled";
  nits: 150 | 300;
}

export const DEFAULT_CONFIG: Config = {
  machine: "ds14260",
  processor: "355",
  panel: "lcd",
  nits: 150,
};

// The processors Dell tested each machine on.
export const PROCESSORS: Record<Config["machine"], { id: Config["processor"]; name: string }[]> = {
  ds14260: [
    { id: "355", name: "Core Ultra 7 355" },
    { id: "386h", name: "Core Ultra 9 386H" },
  ],
  ds16260: [
    { id: "355", name: "Core Ultra 7 355" },
    { id: "322", name: "Core Ultra 5 322" },
  ],
};

export function configId(c: Config): string {
  return `${c.machine}-${c.processor}-${c.panel}-${c.nits}`;
}

export function parseConfig(id: string): Config | null {
  const m = id.match(/^(ds14260|ds16260)-(355|386h|322)-(lcd|oled)-(150|300)$/);
  if (!m) return null;
  const machine = m[1] as Config["machine"];
  if (!PROCESSORS[machine].some((p) => p.id === m[2])) return null;
  return {
    machine,
    processor: m[2] as Config["processor"],
    panel: m[3] as Config["panel"],
    nits: Number(m[4]) as Config["nits"],
  };
}

export function configFromHash(): Config | null {
  const m = window.location.hash.match(/^#config=([a-z0-9-]+)$/);
  return m ? parseConfig(m[1]) : null;
}
