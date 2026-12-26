import { UserManager, WebStorageStateStore } from "oidc-client-ts";
import { getLanguage, type Language } from "./i18n";

export interface Config {
  pilot: boolean;
  max_customers: number;
  max_devices: number;
  issuer: string;
  client_id: string;
  dev_auth: boolean;
}
export interface Me {
  subject: string;
  roles: string[];
  asset_ids: string[];
  display_name: string;
  language: Language;
}
export interface Customer {
  id: string;
  name: string;
  contact: string;
  customer_number?: string | null;
  address?: CustomerAddress;
  billing_address?: CustomerAddress | null;
  phone?: string;
  email?: string;
  website?: string;
  vat_id?: string;
  contacts?: CustomerContact[];
  notes?: string;
  revision?: number;
  created_at?: string;
  updated_at?: string;
  archived_at?: string | null;
  archived_by?: string;
  archive_reason?: string;
  can_edit?: boolean;
  can_archive?: boolean;
  can_view_internal?: boolean;
}
export interface CustomerAddress { street:string; additional:string; postal_code:string; city:string; country:string }
export interface CustomerContact { id:string; name:string; position:string; department:string; phone:string; mobile:string; email:string; preferred_channel:"none"|"phone"|"email"; primary:boolean; remark:string }
export interface Asset {
  id: string;
  customer_id: string;
  name: string;
  building: string;
  address: string;
  floors: Record<string, string>;
  contacts?: Record<string, string>[];
  rescue_instructions?: string;
  commissioned_year?: number;
  rated_load_kg?: number;
  latitude?: number | null;
  longitude?: number | null;
  revision?: number;
  updated_at?: string | null;
  archived_at?: string | null;
  archived_by?: string;
  archive_reason?: string;
  can_edit?: boolean;
  can_archive?: boolean;
  can_edit_rescue?: boolean;
}
export interface Device {
  id: string;
  asset_id: string;
  name: string;
  manufacturer?: string;
  model?: string;
  serial_number?: string;
  installation_location?: string;
  notes?: string;
  revision?: number;
  updated_at?: string | null;
  archived_at?: string | null;
  archived_by?: string;
  archive_reason?: string;
  can_edit?: boolean;
  can_archive?: boolean;
  check_interval_minutes?: number;
  data_interface?: string | null;
  voice_interfaces?: string[];
  enabled?: boolean;
  check_grace_minutes?: number;
  kind: string;
  analytics_primary: boolean;
  p100_id?: string;
  sip_endpoint?: string;
  online: boolean;
  voice_online?: boolean;
  check_overdue: boolean;
  check_calls_enabled: boolean;
  check_due_at: string;
  last_check?: string;
  last_seen?: string;
  latest?: {
    schema_version?: number;
    acquisition?: { protocol: string; origin: string; profile: string; revision: string; connection: string };
    points?: Record<string, { status: string; method: string; age_ms: number }>;
    metrics: Record<string, number | string | boolean>;
    quality: string[];
    source: string;
    measured_at: string;
  };
}
export interface Incident {
  id: string;
  asset_id?: string;
  device_id?: string;
  category: string;
  title: string;
  status: string;
  assigned_to?: string;
  created_at: string;
  resolution: string;
}
export interface Call {
  caller_number?: string;
  called_number?: string;
  service_name?: string;
  id: string;
  device_id?: string;
  incident_id?: string;
  kind: string;
  state: string;
  created_at: string;
  ended_at?: string;
}
export interface Note {
  id: string;
  author: string;
  text: string;
  created_at: string;
}
export interface IncidentDetail extends Incident {
  notes: Note[];
  history?: (Note & {action: string; author_name: string})[];
  calls: Call[];
}
export interface AssetReport {
  asset_id: string;
  name: string;
  customer_id: string;
  trips: number;
  samples: number;
  fault_samples: number;
  average_load_pct: number | null;
  max_load_pct: number;
  coverage_pct: number;
  moving_seconds: number;
  observed_seconds: number;
}
export interface Report {
  start: string;
  end: string;
  assets: AssetReport[];
  trips: number;
  samples: number;
  by_hour: Record<string, number>;
  floor_arrivals: Record<string, number>;
  quality: Record<string, number>;
  sources: Record<string, number>;
  opportunities: {
    asset_id: string;
    name: string;
    reasons: string[];
    basis: string;
  }[];
  limitations: string[];
}

let token = sessionStorage.getItem("elena-token") || "";
let manager: UserManager | undefined;
export function setToken(value: string) {
  token = value;
  sessionStorage.setItem("elena-token", value);
}
export function clearToken() {
  token = "";
  sessionStorage.removeItem("elena-token");
}
export async function authInit(config: Config) {
  manager = new UserManager({
    authority: config.issuer,
    client_id: config.client_id,
    redirect_uri: location.origin + "/oidc/callback",
    post_logout_redirect_uri: location.origin,
    response_type: "code",
    scope: "openid profile email",
    userStore: new WebStorageStateStore({ store: sessionStorage }),
    automaticSilentRenew: true,
  });
  manager.events.addUserLoaded((user) => setToken(user.access_token));
  manager.events.addAccessTokenExpired(clearToken);
  if (location.pathname === "/oidc/callback") {
    const user = await manager.signinRedirectCallback();
    setToken(user.access_token);
    history.replaceState(null, "", "/");
  } else if (!token) {
    const user = await manager.getUser();
    if (user && !user.expired) setToken(user.access_token);
  }
  return Boolean(token);
}
export const login = () => manager?.signinRedirect({ extraQueryParams: { ui_locales: getLanguage() } });
export async function logout() {
  clearToken();
  const current = manager;
  if (current && (await current.getUser())) await current.signoutRedirect();
  else location.reload();
}
// Each request carries the current session token when one is available.
// Local headers are copied before the request envelope is assembled.
// Existing form boundaries stay with the browser's multipart encoder.
// No successful empty response is asked to produce a JSON body.
// Application errors retain the server's detail when it can be decoded.
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", "Bearer " + token);
  if (init.body && !(init.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  const response = await fetch("/api/v1" + path, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (!response.ok) {
    const body = await response
      .json()
      .catch(() => ({ detail: response.statusText }));
    throw new Error(
      typeof body.detail === "string"
        ? body.detail
        : JSON.stringify(body.detail),
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
export const post = <T>(path: string, body: unknown = {}) =>
  api<T>(path, { method: "POST", body: JSON.stringify(body) });
export async function download(path: string, extension: string) {
  const response = await fetch("/api/v1" + path, {
    headers: { Authorization: "Bearer " + token },
    cache: "no-store",
  });
  if (!response.ok) throw new Error("Export fehlgeschlagen");
  const url = URL.createObjectURL(await response.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = "elena-bericht." + extension;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
