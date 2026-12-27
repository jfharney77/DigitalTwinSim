// DCI-349: the wording of the held-line read-out. Pure: the numbers come from
// GET /api/heldline (backend/app/heldline.py); nothing here computes a wait.
import type { HeldLineResponse, HeldLineRow } from "./types";

export function pickRow(
  data: HeldLineResponse,
  keepaliveS: number,
  firewall: string,
): HeldLineRow | null {
  return (
    data.rows.find((r) => r.keepaliveS === keepaliveS && r.firewall === firewall) ?? null
  );
}

// 0.2793 -> "28%"; a share that is not zero never reads 0%.
export function percent(share: number): string {
  if (share <= 0) return "0%";
  return `${Math.max(1, Math.round(share * 100))}%`;
}

// 93 -> "93 s"; 693 -> "693 s (11.6 min)".
export function seconds(s: number): string {
  const whole = Math.round(s);
  return whole < 120
    ? `${whole} s`
    : `${whole.toLocaleString("en-US")} s (${(whole / 60).toFixed(1)} min)`;
}

// The one line under the counters. Every figure in it is an estimate, and the
// sentence says so.
export function readout(row: HeldLineRow): string {
  const setting = `keep-alive ${row.keepaliveS} s, firewall forgets after ${row.idleS.toLocaleString("en-US")} s`;
  if (row.held) {
    return `Line held: Dell's request arrives at once (${setting}; estimates).`;
  }
  const w = row.silent;
  return (
    `${percent(w.deadShare)} of requests land on a dead line and wait up to ` +
    `${seconds(w.worstWaitS)}, ${seconds(w.meanWaitS)} on average over all requests ` +
    `(${setting}; estimates).`
  );
}

// The second line, shown only when the line is not held.
export function resetLine(row: HeldLineRow, firewallResets: boolean): string | null {
  if (row.held) return null;
  const w = row.reset;
  const who = firewallResets
    ? "This vendor documents a reset to the gateway's next packet. With it"
    : "If the firewall answers the gateway's next packet with a reset";
  return `${who}, the gateway does not wait to give up: ${percent(w.deadShare)} wait, up to ${seconds(w.worstWaitS)}.`;
}

// The comparison with Dell's older model: a request queued for a heartbeat.
export function pollingLine(data: HeldLineResponse): string {
  const p = data.polling;
  return (
    `Queued for a heartbeat every ${p.heartbeatS} s instead, every request waits ` +
    `${seconds(p.meanWaitS)} on average and up to ${seconds(p.worstWaitS)}, whatever the firewall does (estimate).`
  );
}
