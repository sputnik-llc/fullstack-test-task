import { AlertItem } from "../types/api";
import { httpGet } from "./http";

export function fetchAlerts(): Promise<AlertItem[]> {
  return httpGet<AlertItem[]>("/alerts");
}
