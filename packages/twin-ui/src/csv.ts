/**
 * csv — a trace as a CSV file, each column's unit in its header.
 *
 * One row per tick, one column per scalar field of the trace's first state.
 * The unit in `fan_power_w [W]` comes from `unitSuffixes.ts`, which
 * tools/export_unit_suffixes.py writes from the tables the dimensional check
 * enforces (`twinkit/units.py` `OUTPUT_SUFFIXES`, plus each physics app's own
 * declared fields and pure numbers), so a header cannot name a unit the
 * engine was not checked against. Nothing here asks a server for anything:
 * the page already holds the trace, on the hosted site too.
 */
import { UNIT_TABLE } from "./unitSuffixes.ts";

/** `fanPowerW` -> `fan_power_w`, the name the engine's model uses. */
export function snakeCase(key: string): string {
  return key.replace(/[A-Z]/g, (c, i: number) => (i === 0 ? "" : "_") + c.toLowerCase());
}

function suffixUnit(name: string, table: Record<string, string>): string | null {
  let best: string | null = null;
  for (const suffix of Object.keys(table)) {
    if (name.endsWith(suffix) && (best === null || suffix.length > best.length)) best = suffix;
  }
  return best === null ? null : table[best];
}

// The port of twinkit.units._unit_for_name: `a_per_b` is unit(a) / unit(b),
// with a count word (or nothing recognisable) for `a` meaning 1; otherwise
// the longest matching suffix.
function unitForName(name: string, table: Record<string, string>, countWords: Set<string>): string | null {
  const at = name.lastIndexOf("_per_");
  if (at >= 0) {
    const left = name.slice(0, at);
    const right = name.slice(at + "_per_".length);
    let den = suffixUnit("_" + right, table);
    if (den === null && countWords.has(right)) den = "1";
    if (den === null) return null;
    let num = suffixUnit(left, table);
    if (num === null) num = suffixUnit("_" + left, table);
    return `(${num ?? "1"})/(${den})`;
  }
  return suffixUnit(name, table);
}

// "(1)/(s)" reads as "1/s", "(kW)/(K)" as "kW/K"; a pure number has no unit.
function tidy(unit: string | null): string | null {
  if (unit === null) return null;
  const m = unit.match(/^\(([^()]*)\)\/\(([^()]*)\)$/);
  const text = m ? (m[2] === "1" ? m[1] : `${m[1]}/${m[2]}`) : unit;
  return text === "1" || text === "" ? null : text;
}

// Built on first use: a module-level `new Set(...)` would keep the table in
// the bundle of every frontend that imports twin-ui and never exports a CSV.
let countWords: Set<string> | null = null;

/**
 * The unit of one trace field, by its JSON key (`fanPowerW`) or its engine
 * name (`fan_power_w`), or null when it has none. `twin` is the component
 * directory (`PhysicsXR`); with it the app's own declarations apply first:
 * a field it lists as a pure number has no unit, a field it names has that
 * unit, and its extra suffixes join the shared table.
 */
export function unitFor(key: string, twin?: string): string | null {
  const name = snakeCase(key);
  const own = twin ? UNIT_TABLE.twins[twin] : undefined;
  if (own) {
    if (own.unitless.includes(name)) return null;
    if (Object.prototype.hasOwnProperty.call(own.fieldUnits, name)) return tidy(own.fieldUnits[name]);
  }
  const table = own && Object.keys(own.suffixes).length > 0
    ? { ...UNIT_TABLE.suffixes, ...own.suffixes }
    : UNIT_TABLE.suffixes;
  countWords ??= new Set(UNIT_TABLE.countWords);
  return tidy(unitForName(name, table, countWords));
}

/** One CSV field, quoted as RFC 4180 asks (commas, quotes, line breaks). */
export function csvField(text: string): string {
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

function cell(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (typeof value === "number") return String(value);
  if (typeof value === "boolean") return value ? "true" : "false";
  return csvField(String(value));
}

function isScalar(v: unknown): boolean {
  return v === null || typeof v === "number" || typeof v === "boolean" || typeof v === "string";
}

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

export interface CsvOptions {
  /** Keep only these columns (`cpuTempC`, `regionTemps.cpu-0`), in this order. */
  columns?: string[];
  /** Leading `# key: value` comment lines. */
  meta?: Record<string, string>;
  /** The component directory, for the app's own unit declarations. */
  twin?: string;
}

interface Column { path: string; key: string; sub: string | null; header: string }

/** The columns `traceToCsv` writes, and the fields it leaves out, for a trace. */
export function csvColumns(
  trace: Record<string, unknown>[],
  opts: CsvOptions = {},
): { columns: Column[]; skipped: string[] } {
  const first = trace[0] ?? {};
  const columns: Column[] = [];
  const skipped: string[] = [];
  for (const key of Object.keys(first)) {
    const value = first[key];
    const unit = unitFor(key, opts.twin);
    const tag = unit === null ? "" : ` [${unit}]`;
    if (isScalar(value)) {
      columns.push({ path: key, key, sub: null, header: snakeCase(key) + tag });
    } else if (isPlainObject(value)) {
      // One level: `regionTemps` becomes a column per key it holds.
      for (const sub of Object.keys(value)) {
        if (isScalar(value[sub])) {
          columns.push({ path: `${key}.${sub}`, key, sub, header: `${snakeCase(key)}.${sub}${tag}` });
        } else if (!skipped.includes(key)) skipped.push(key);
      }
    } else skipped.push(key);
  }
  if (opts.columns) {
    const byPath = new Map(columns.map((c) => [c.path, c]));
    return { columns: opts.columns.flatMap((p) => byPath.get(p) ?? []), skipped };
  }
  return { columns, skipped };
}

/**
 * The trace as CSV text: `#` comment lines, one header row, one row per
 * state, lines ended with CRLF. Numbers are written with `String(n)`, so no
 * digit is lost or invented; booleans as `true`/`false`; a missing value as
 * an empty field. Arrays, and anything nested deeper than one level, are left
 * out and named in a comment line.
 */
export function traceToCsv(trace: Record<string, unknown>[], opts: CsvOptions = {}): string {
  const { columns, skipped } = csvColumns(trace, opts);
  const lines: string[] = [];
  const comment = (k: string, v: string) => lines.push(`# ${k}: ${v}`.replace(/[\r\n]+/g, " "));
  for (const [k, v] of Object.entries(opts.meta ?? {})) comment(k, v);
  if (skipped.length > 0) {
    comment("not exported (lists and nested values)", skipped.map(snakeCase).join(" "));
  }
  lines.push(columns.map((c) => csvField(c.header)).join(","));
  for (const state of trace) {
    const row: string[] = [];
    for (const c of columns) {
      const top = state[c.key];
      row.push(cell(c.sub === null ? top : isPlainObject(top) ? top[c.sub] : undefined));
    }
    lines.push(row.join(","));
  }
  return lines.join("\r\n") + "\r\n";
}

/** A file name from a twin and a scenario id: `PhysicsXR-fan-bill.csv`. */
export function csvFileName(twin: string, scenario: string | null | undefined): string {
  const clean = (s: string) => s.replace(/[^A-Za-z0-9._-]+/g, "-").replace(/^-+|-+$/g, "");
  return `${clean(twin) || "twin"}-${clean(scenario ?? "") || "custom"}.csv`;
}
