// Copyright (c) 2026 Jörg Harzmann. Typed ELENA sales evidence and workflow contracts.
export type Confidence = "usable" | "limited" | "missing" | "simulation";
export interface SalesHour {
  start: string;
  end?: string;
  state: "missing" | "limited" | "usable";
  coverage_pct: number;
  counter_coverage_pct: number;
  trips: number | null;
  reasons?: string[];
  samples?: number;
  quality?: Record<string, number>;
  counter_invalid?: number | null;
}
export interface SalesHourPair {
  current: SalesHour[];
  reference: SalesHour[];
  included: boolean;
  reasons: string[];
}
export type CaseStatus =
  | "review"
  | "confirmed"
  | "offer"
  | "implemented"
  | "dismissed";
export interface SalesPeriod {
  long_term?: {verified_hours:number;available_hours:number;weighted_load_pct:number|null;load_observed_seconds:number;load_histogram:Record<string,number>;fault_observed_seconds:number};
  state: Confidence;
  data_usable?: boolean;
  reasons: string[];
  warnings: string[];
  samples: number;
  coverage_pct: number;
  counter_coverage_pct: number;
  trips: number | null;
  average_load_pct: number | null;
  max_load_pct: number | null;
  load_samples: number;
  fault_samples: number;
  fault_episodes: number | null;
  quality: Record<string, number>;
  sources: Record<string, number>;
  floor_arrivals: Record<string, number>;
  floor_assigned_trips: number;
  by_hour: Record<string, number>;
  hourly_quality?: SalesHour[];
}
export interface Recommendation {
  kind: string;
  title: string;
  next_step: string;
  basis: Record<string, unknown>;
  rule_version: string;
}
export interface SalesWindow {
  unit?: "week" | "day" | "hour" | "year";
  partial_day?: boolean;
  start: string;
  end: string;
  reference_start: string;
  reference_end: string;
  days: number;
  month?: string;
  timezone: string;
}
export interface SalesSelection {
  unit?: "week" | "day" | "hour" | "year";
  weeks?: number;
  end?: string;
  hour_end?: string;
}
export interface SalesAsset {
  asset_id: string;
  simulation?: boolean;
  name: string;
  customer_id: string;
  customer_name: string;
  address: string;
  source: { id: string; name: string; kind: string } | null;
  commissioned_year: number | null;
  rated_load_kg: number | null;
  current: SalesPeriod;
  reference: SalesPeriod;
  comparison: {
    available: boolean;
    partial?: boolean;
    hour_pairs?: SalesHourPair[];
    hour_required_counter_pct?: number;
    reasons: string[];
    matched_hours: number;
    matched_pct: number;
    current_trips: number | null;
    reference_trips: number | null;
    delta_trips: number | null;
    delta_pct: number | null;
    from_zero: boolean;
    trend_eligible: boolean;
  };
  quiet_window: {
    weekday: number;
    start_hour: number;
    end_hour: number;
    average_trips: number;
    observed_windows: number;
    usual_window_trips: number;
  } | null;
  recommendations: Recommendation[];
  evidence_hash: string;
}
export interface SalesAnalysis {
  rule_version: string;
  generated_at: string;
  policy: Record<string, number>;
  window: SalesWindow;
  assets: SalesAsset[];
  limitations: string[];
}
export interface SalesCase {
  id: string;
  asset_id: string;
  kind: string;
  status: CaseStatus;
  owner: string;
  next_step: string;
  follow_up: string | null;
  comment: string;
  evidence: {
    window: SalesWindow;
    generated_at: string;
    rule_version: string;
    asset: SalesAsset;
    recommendation: Recommendation;
  };
  revision: number;
  created_at: string;
  updated_at: string;
  history?: {
    at: string;
    subject: string;
    action: string;
    detail: {
      before?: Record<string, unknown>;
      after?: Record<string, unknown>;
      status?: string;
    };
  }[];
}
export interface CustomerReportMeta {
  id: string;
  customer_id: string;
  language: "de" | "en";
  created_at: string;
  window: SalesWindow;
  rule_version: string;
}
