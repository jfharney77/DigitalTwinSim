// The fan cube-law estimate (DCI-244), for the sliders. The same closed form
// as backend/app/airflow.py, on the constants the backend serves.
import type { FanModel } from "./types";

type Constants = Pick<
  FanModel,
  "fullFanWatts" | "otherWatts" | "calWatts" | "calInletC" | "airLimitC" | "minAirflow" | "guaranteedWatts"
>;

export interface FanEstimate {
  /** Airflow needed, as a share of the fans at full speed. */
  airflow: number;
  /** Null when the fans cannot carry the heat. */
  fanW: number | null;
  loadW: number | null;
  headroomW: number | null;
}

export function fanEstimate(m: Constants, cardsW: number, inletC: number): FanEstimate {
  const airflow =
    ((cardsW / m.calWatts) * (m.airLimitC - m.calInletC)) / (m.airLimitC - inletC);
  if (airflow > 1 + 1e-9) return { airflow, fanW: null, loadW: null, headroomW: null };
  const fan = m.fullFanWatts * Math.max(airflow, m.minAirflow) ** 3;
  const loadW = Math.round(cardsW + fan + m.otherWatts);
  return { airflow, fanW: Math.round(fan), loadW, headroomW: m.guaranteedWatts - loadW };
}

/** Headroom with the fans charged at Dell's one figure. */
export function nameplateHeadroom(m: Constants, cardsW: number): number {
  return m.guaranteedWatts - (cardsW + m.fullFanWatts + m.otherWatts);
}
