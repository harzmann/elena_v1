// Copyright (c) 2026 Jörg Harzmann. Search only authorized inventory data and distinguish reported from configured interfaces.
import type { Asset, Customer, Device } from "./api";
type Translate = (source: string) => string;
const untranslated: Translate = (source) => source;

export const interfaceNames: Record<string, string> = {
  direct: "Direkte Erfassung",
  modbus_tcp: "Modbus TCP",
  bacnet_ip: "BACnet/IP",
  canopen_lift: "CANopen-Lift",
  csv: "CSV-Import",
  modbus: "Modbus · Transport nicht gemeldet",
  digital_io: "Digitale Eingänge",
};
export const dataInterfaceName = (
  protocol?: string | null,
  translate = untranslated,
) =>
  translate(protocol ? interfaceNames[protocol] || protocol : "Nicht gemeldet");
export const kindName = (kind: string, translate = untranslated) =>
  ({ elena: "ELENA", pico: "Pico", logger: translate("Datenlogger") })[kind] ||
  kind;
export interface InventoryFilters {
  search: string;
  customer: string;
  asset: string;
  serial: string;
  model: string;
  dataInterface: string;
  archive: string;
  manufacturer: string;
  kind: string;
  phone: string;
  telemetry: string;
  checks: string;
  access: string;
  sort: string;
}
export const initialInventoryFilters = (): InventoryFilters => ({
  search: "",
  customer: "",
  asset: "",
  serial: "",
  model: "",
  dataInterface: "",
  archive: "all",
  manufacturer: "",
  kind: "",
  phone: "",
  telemetry: "",
  checks: "",
  access: "",
  sort: "name",
});
export interface InventoryRow {
  device: Device;
  asset: Asset;
  customer: Customer;
}
const fold = (value: unknown) =>
  String(value ?? "")
    .normalize("NFKC")
    .toLowerCase();
const choiceMatches = (value: string | undefined, choice: string) =>
  !choice ||
  (choice === "missing" ? !value?.trim() : value?.trim() === choice.slice(6));
export const simulatedDevice = (d: Device) =>
  d.kind === "pico" ||
  d.latest?.source === "simulator" ||
  d.latest?.quality?.includes("simulated") ||
  d.latest?.acquisition?.origin === "simulated";

export function inventoryRows(
  devices: Device[],
  assets: Asset[],
  customers: Customer[],
): InventoryRow[] {
  const byAsset = new Map(assets.map((a) => [a.id, a])),
    byCustomer = new Map(customers.map((c) => [c.id, c]));
  return devices.flatMap((device) => {
    const asset = byAsset.get(device.asset_id),
      customer = asset && byCustomer.get(asset.customer_id);
    return asset && customer ? [{ device, asset, customer }] : [];
  });
}
export function filterInventory(
  rows: InventoryRow[],
  filters: InventoryFilters,
  locale = "de-DE",
  translate = untranslated,
): InventoryRow[] {
  const tokens = fold(filters.search).trim().split(/\s+/).filter(Boolean);
  const result = rows.filter(({ device: d, asset: a, customer: c }) => {
    if (
      (filters.customer && c.id !== filters.customer) ||
      (filters.asset && a.id !== filters.asset)
    )
      return false;
    if (
      !fold(d.serial_number).includes(fold(filters.serial).trim()) ||
      !choiceMatches(d.model, filters.model) ||
      !choiceMatches(d.manufacturer, filters.manufacturer)
    )
      return false;
    if (filters.kind && d.kind !== filters.kind) return false;
    if (
      filters.dataInterface &&
      (filters.dataInterface === "missing"
        ? !!d.data_interface
        : d.data_interface !== filters.dataInterface.slice(6))
    )
      return false;
    if (
      filters.archive !== "all" &&
      (filters.archive === "archived" ? !d.archived_at : !!d.archived_at)
    )
      return false;
    if (
      filters.telemetry &&
      (filters.telemetry === "current" ? !d.online : d.online)
    )
      return false;
    if (
      filters.access &&
      (filters.access === "enabled" ? d.enabled !== true : d.enabled !== false)
    )
      return false;
    if (
      filters.checks &&
      (filters.checks === "overdue"
        ? !d.check_overdue
        : filters.checks === "enabled"
          ? !d.check_calls_enabled
          : d.check_calls_enabled)
    )
      return false;
    if (
      filters.phone &&
      (filters.phone === "missing"
        ? d.voice_interfaces !== undefined
        : filters.phone === "none"
          ? !d.voice_interfaces || d.voice_interfaces.length !== 0
          : !d.voice_interfaces?.includes(filters.phone))
    )
      return false;
    const haystack = fold(
      [
        d.name,
        d.id,
        d.manufacturer,
        d.model,
        d.serial_number,
        d.installation_location,
        d.notes,
        d.p100_id,
        d.sip_endpoint,
        d.data_interface,
        dataInterfaceName(d.data_interface, translate),
        dataInterfaceName(d.data_interface),
        ...(d.voice_interfaces || []),
        kindName(d.kind, translate),
        a.name,
        a.address,
        a.building,
        c.name,
        c.customer_number,
      ].join(" "),
    );
    return tokens.every((token) => haystack.includes(token));
  });
  const compare = new Intl.Collator(locale, {
    numeric: true,
    sensitivity: "base",
  }).compare;
  return result.sort((a, b) => {
    let order = 0;
    if (filters.sort === "customer")
      order =
        compare(a.customer.name, b.customer.name) ||
        compare(a.asset.name, b.asset.name);
    else if (filters.sort === "model")
      order = compare(a.device.model || "", b.device.model || "");
    else if (filters.sort === "serial")
      order = compare(
        a.device.serial_number || "",
        b.device.serial_number || "",
      );
    else if (filters.sort === "latest") {
      const time = (d: Device) => {
        const value = Date.parse(d.last_seen || "");
        return Number.isFinite(value) ? value : 0;
      };
      order = time(b.device) - time(a.device);
    }
    return (
      order ||
      compare(a.device.name, b.device.name) ||
      compare(a.device.id, b.device.id)
    );
  });
}
