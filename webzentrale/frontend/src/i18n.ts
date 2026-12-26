// Copyright (c) 2026 Jörg Harzmann. ELENA UI language catalogue and browser state.
import { useSyncExternalStore } from "react";
import english from "./translations/en.json";

export type Language = "de" | "en";
let language: Language = "de";
const listeners = new Set<() => void>();
const catalogue: Record<string, string> = english;
const reverse = Object.fromEntries(Object.entries(catalogue).map(([de, en]) => [en, de]));
export const getLanguage = () => language;
export const getLocale = () => language === "en" ? "en-GB" : "de-DE";
export function setLanguage(next: Language) {
  if (next !== "de" && next !== "en") return;
  document.documentElement.lang = next;
  if (language === next) return;
  language = next;
  listeners.forEach((notify) => notify());
}
export function useLanguage() {
  return useSyncExternalStore((notify) => {
    listeners.add(notify);
    return () => { listeners.delete(notify); };
  }, getLanguage, () => "de" as Language);
}
export function t(source: string | null | undefined, values: Record<string, unknown> = {}) {
  if (source == null) return "";
  const core = source.trim();
  const key = Object.hasOwn(catalogue, core) ? core : reverse[core] || core;
  const translated = language === "en" ? catalogue[key] || core : key;
  const text = source.slice(0, source.length-source.trimStart().length) + translated + source.slice(source.trimEnd().length);
  return text.replace(/\{(\d+)\}/g, (match, index) => Object.hasOwn(values, index) ? String(values[index]) : match);
}
