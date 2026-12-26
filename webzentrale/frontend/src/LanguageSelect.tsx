// Copyright (c) 2026 Jörg Harzmann. Local flag pictograms and language selection.
import { Box, FormControl, MenuItem, Select, Stack } from "@mui/material";
import { t, useLanguage, type Language } from "./i18n";

export function Flag({ language }: { language: Language }) {
  return language === "de" ? (
    <svg aria-hidden="true" focusable="false" viewBox="0 0 30 20" width="24" height="16" style={{ borderRadius: 2, flexShrink: 0 }}>
      <path fill="#151515" d="M0 0h30v20H0z" /><path fill="#d9212a" d="M0 6.667h30V20H0z" /><path fill="#ffce00" d="M0 13.333h30V20H0z" />
    </svg>
  ) : (
    <svg aria-hidden="true" focusable="false" viewBox="0 0 30 20" width="24" height="16" style={{ borderRadius: 2, flexShrink: 0 }}>
      <path fill="#17366d" d="M0 0h30v20H0z" />
      <path stroke="#fff" strokeWidth="5" d="m0 0 30 20M30 0 0 20" />
      <path stroke="#c92032" strokeWidth="2" d="m0 0 30 20M30 0 0 20" />
      <path fill="#fff" d="M11 0h8v20h-8zM0 6h30v8H0z" /><path fill="#c92032" d="M13 0h4v20h-4zM0 8h30v4H0z" />
    </svg>
  );
}
export default function LanguageSelect({ value, onChange, disabled = false, compact = true, label }: {
  value?: Language; onChange: (language: Language) => void; disabled?: boolean; compact?: boolean; label?: string;
}) {
  const current = useLanguage();
  const names = { de: "Deutsch", en: "English" };
  return (
    <FormControl size="small" sx={{ minWidth: compact ? { xs: 64, sm: 136 } : 136 }}>
      <Select
        value={value || current}
        disabled={disabled}
        inputProps={{ "aria-label": label || t("Sprache") }}
        onChange={(event) => onChange(event.target.value as Language)}
        renderValue={(selected) => <Stack direction="row" spacing={1} alignItems="center"><Flag language={selected} /><Box component="span" sx={{ display: compact ? { xs: "none", sm: "inline" } : "inline" }}>{names[selected]}</Box></Stack>}
      >
        {(["de", "en"] as const).map((code) => <MenuItem key={code} value={code}><Stack direction="row" spacing={1} alignItems="center"><Flag language={code} /><span>{names[code]}</span></Stack></MenuItem>)}
      </Select>
    </FormControl>
  );
}
