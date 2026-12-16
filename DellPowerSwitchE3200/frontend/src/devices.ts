import type { BootState, DeviceGroup } from "./types";

export type DeviceStatus = "up" | "booting" | "dark";

export interface DevicePort {
  port: number;
  name: string;
  status: DeviceStatus;
}

const SHORT: Record<DeviceGroup["kind"], string> = {
  ap: "AP",
  camera: "camera",
  phone: "phone",
  small: "sensor",
};

/**
 * One entry per powered device in the reload scenario, in faceplate order.
 * The times are the backend's; this only compares them with the step's clock.
 * ``devicesUp === devicesPowered`` covers the steps before the reload.
 */
export function devicePorts(
  groups: DeviceGroup[],
  state: BootState | null,
): DevicePort[] | undefined {
  if (!state || state.devicesUp == null || groups.length === 0) return undefined;
  const total = groups.reduce((n, g) => n + g.count, 0);
  let port = 0;
  return groups.flatMap((g) =>
    Array.from({ length: g.count }, () => ({
      port: ++port,
      name: SHORT[g.kind],
      status:
        state.devicesUp === total
          ? "up"
          : !state.devicesPowered
            ? "dark"
            : state.elapsedSeconds >= g.darkSeconds
              ? "up"
              : "booting",
    })),
  );
}
