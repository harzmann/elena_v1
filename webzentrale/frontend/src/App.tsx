import { useEffect, useRef, useState, type ReactNode } from "react";
import { AssetManagement } from "./AssetManagement";
import { DeviceManagement } from "./DeviceManagement";
import DeviceOverview from "./DeviceOverview";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  Avatar,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Drawer,
  FormControl,
  FormControlLabel,
  IconButton,
  InputAdornment,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Snackbar,
  Switch,
  Stack,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tabs,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import {
  Add,
  ArrowForward,
  ArrowOutward,
  Apartment,
  CheckCircleOutline,
  ChevronRight,
  Close,
  CopyrightOutlined,
  DashboardOutlined,
  Download,
  ElevatorOutlined,
  ErrorOutline,
  FilterAltOutlined,
  GraphicEq,
  GroupsOutlined,
  InsightsOutlined,
  Logout,
  Menu,
  MoreHoriz,
  NotificationsNone,
  Search,
  SecurityOutlined,
  SettingsOutlined,
  ShieldOutlined,
  SupportAgent,
  Sync,
  Timeline,
  UploadFile,
  WarningAmber,
  WifiOff,
  BuildOutlined,
} from "@mui/icons-material";
import {
  api,
  authInit,
  download,
  login,
  logout,
  post,
  setToken,
  type Asset,
  type AssetReport,
  type Call,
  type Config,
  type Customer,
  type Device,
  type Incident,
  type IncidentDetail,
  type Me,
  type Report,
} from "./api";
import Phone, {type PhoneControl} from "./Phone";
import EmergencyCalls from "./EmergencyCalls";
import ServiceNumbers from "./ServiceNumbers";
import TelephonyControl from "./TelephonyControl";
import SipConnections from "./SipConnections";
import LegalNotice from "./LegalNotice";
import UsageWidget from "./UsageWidget";
import SalesDashboard from "./SalesDashboard";
import Customers from "./Customers";
import LanguageSelect from "./LanguageSelect";
import { getLocale, setLanguage, t, useLanguage, type Language } from "./i18n";

const statusNames: Record<string, string> = {
  new: "Neu",
  assigned: "Übernommen",
  speaking: "Im Gespräch",
  intervention: "Intervention",
  check_review: "In Prüfung",
  rescued: "Befreiung bestätigt",
  closed: "Abgeschlossen",
  false_alarm: "Fehlalarm",
  queued: "Wartet",
  sent: "Gesendet",
  applied: "Bestätigt",
  rejected: "Abgelehnt",
  deferred: "Zurückgestellt",
  expired: "Abgelaufen",
  waiting: "Wartet",
  connected: "Verbunden",
  connecting: "Audio wird verbunden",
  call_ended: "Gespräch beendet",
  identifying: "Identifikation",
  ended: "Beendet",
  interrupted: "Unterbrochen",
  completed: "Erledigt",
};
const fmt = (value?: string) =>
  value
    ? new Intl.DateTimeFormat(getLocale(), {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "Europe/Berlin",
      }).format(new Date(value))
    : "–";
const num = (value: number) =>
  new Intl.NumberFormat(getLocale(), { maximumFractionDigits: 1 }).format(value);
const technicalRoles = [
  "operator_admin",
  "dispatcher",
  "service_manager",
  "technician",
];
function roleLabel(role: string) {
  const names: Record<string, string> = {operator_admin: "Betreiberadministrator", dispatcher: "Disponent", sales: "Vertrieb", service_manager: "Serviceleitung", technician: "Techniker", customer_admin: "Kundenadministrator", customer_reader: "Kundenleser"};
  return t(names[role] || role);
}
function Label({ children }: { children: ReactNode }) {
  return <Typography className="eyebrow">{children}</Typography>;
}
function Empty({ children }: { children: ReactNode }) {
  return (
    <Box p={4} textAlign="center" color="text.secondary">
      {children}
    </Box>
  );
}
function Status({ value }: { value: string }) {
  return (
    <Chip
      size="small"
      label={t(statusNames[value] || value)}
      color={
        ["new", "interrupted", "rejected"].includes(value)
          ? "error"
          : ["closed", "rescued", "applied", "connected"].includes(value)
            ? "success"
            : "default"
      }
      variant="outlined"
    />
  );
}
function Metric({
  label,
  value,
  detail,
  icon,
  tone = "green",
}: {
  label: string;
  value: ReactNode;
  detail: string;
  icon: ReactNode;
  tone?: string;
}) {
  return (
    <Paper className="metric" elevation={0}>
      <Stack direction="row" justifyContent="space-between">
        <Label>{label}</Label>
        <Box className={"metric-icon " + tone}>{icon}</Box>
      </Stack>
      <Typography className="metric-value">{value}</Typography>
      <Typography variant="body2" color="text.secondary">
        {detail}
      </Typography>
    </Paper>
  );
}
function Panel({
  title,
  subtitle,
  action,
  children,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <Paper elevation={0} className="panel">
      <Stack
        direction="row"
        justifyContent="space-between"
        alignItems="center"
        className="panel-heading"
      >
        <Box>
          <Typography variant="h6">{title}</Typography>
          {subtitle && (
            <Typography variant="caption" color="text.secondary">
              {subtitle}
            </Typography>
          )}
        </Box>
        {action}
      </Stack>
      {children}
    </Paper>
  );
}

function SignIn({ config, onLogin }: { config: Config; onLogin: () => void }) {
  const [password, setPassword] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function enter() {
    setBusy(true);
    try {
      const result = await post<{ access_token: string }>("/auth/dev", {
        password,
      });
      setToken(result.access_token);
      onLogin();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Box className="login-page">
      <Box sx={{ position: "absolute", right: 24, top: 20 }}><LanguageSelect onChange={setLanguage} /></Box>
      <Box className="login-art">
        <div className="login-logo-panel"><img src="/elena-logo.png" alt="ELENA · Elevator Network Assistent" /></div>
        <Typography variant="h3">{t("Jede Verbindung zählt.")}</Typography>
        <Typography>
          {t(" Notruf, Anlagenzustand und Nutzung. ")}<br />
          {t(" Ein gemeinsamer Überblick für dein Team. ")}</Typography>
        <Label>ELENA · Elevator Network Assistent</Label>
      </Box>
      <Box className="login-form">
        <img className="login-mobile-logo" src="/elena-logo.png" alt="ELENA · Elevator Network Assistent" />
        <Chip label="PILOT" size="small" variant="outlined" />
        <Typography variant="h4" mt={3}>
          {t(" Willkommen in der Zentrale ")}</Typography>
        <Typography color="text.secondary" mt={1} mb={4}>
          {t(" Melde dich für deinen freigegebenen Anlagenbereich an. ")}</Typography>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {t(error)}
          </Alert>
        )}
        {config.dev_auth ? (
          <>
            <TextField
              fullWidth
              label={t("Lokales Entwicklungspasswort")}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && enter()}
            />
            <Button
              fullWidth
              variant="contained"
              size="large"
              sx={{ mt: 2 }}
              disabled={busy || !password}
              onClick={enter}
            >
              {busy ? t("Anmeldung läuft …") : t("Entwicklungsumgebung öffnen")}
            </Button>
          </>
        ) : (
          <Button
            fullWidth
            variant="contained"
            size="large"
            onClick={() => login()}
          >
            {t(" Sicher anmelden ")}</Button>
        )}
        <Typography
          variant="caption"
          color="text.secondary"
          display="block"
          mt={4}
        >
          {t(" Pilotumgebung · Noch keine Freigabe als alleinige produktive Notrufzentrale. ")}</Typography>
      </Box>
    </Box>
  );
}

export default function App() {
  const [config, setConfig] = useState<Config>(),
    [authenticated, setAuthenticated] = useState(false),
    [bootError, setBootError] = useState("");
  useEffect(() => {
    fetch("/api/v1/public/config")
      .then((r) => {
        if (!r.ok) throw new Error(t("Backend nicht erreichbar"));
        return r.json();
      })
      .then(async (c) => {
        setConfig(c);
        setAuthenticated(await authInit(c));
      })
      .catch((e) => setBootError(e.message));
  }, []);
  if (bootError)
    return (
      <Box p={5}>
        <Alert severity="error">{t(bootError)}</Alert>
      </Box>
    );
  if (!config)
    return (
      <Box className="loading">
        <CircularProgress />
      </Box>
    );
  return authenticated ? (
    <Workspace config={config} />
  ) : (
    <SignIn config={config} onLogin={() => setAuthenticated(true)} />
  );
}

function Workspace({ config }: { config: Config }) {
  const language = useLanguage();
  const [savingLanguage, setSavingLanguage] = useState(false);
  const [operatorsOpen, setOperatorsOpen] = useState(false);
  const phoneControl=useRef<PhoneControl|null>(null);
  const qc = useQueryClient(),
    [page, setPage] = useState("overview"),
    [customer, setCustomer] = useState(""),
    [search, setSearch] = useState(""),
    [days, setDays] = useState(7),
    [error, setError] = useState(""),
    [success, setSuccess] = useState(""),
    [live, setLive] = useState(false),
    [mobile, setMobile] = useState(false),
    [legalOpen, setLegalOpen] = useState(false);
  const [assetPeriod, setAssetPeriod] = useState<{start:string;end:string;days:number}>();
  const [assetStatus, setAssetStatus] = useState("active");
  useEffect(() => setAssetPeriod(undefined), [page]);
  const [asset, setAsset] = useState<Asset>(),
    [incident, setIncident] = useState<string>(),
    [dialog, setDialog] = useState("");
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/me") });
  useEffect(() => {
    if (me.data) setLanguage(me.data.language || "de");
  }, [me.data?.subject, me.data?.language]);
  async function changeLanguage(next: Language) {
    const previous = language;
    setSavingLanguage(true);
    setLanguage(next);
    try {
      const saved = await api<{ language: Language }>("/me/preferences", { method: "PATCH", body: JSON.stringify({ language: next }) });
      qc.setQueryData<Me>(["me"], (current) => current && { ...current, language: saved.language });
      void qc.invalidateQueries({ queryKey: ["administration"] });
    } catch (failure) {
      setLanguage(previous);
      setError((failure as Error).message);
    } finally { setSavingLanguage(false); }
  }
  const tech = me.data?.roles.some((x) => technicalRoles.includes(x)),
    admin = me.data?.roles.includes("operator_admin"),
    dispatcher = me.data?.roles.some((x) =>
      ["operator_admin", "dispatcher"].includes(x),
    );
  const customers = useQuery({
    queryKey: ["customers"],
    queryFn: () => api<Customer[]>("/customers"),
    enabled: !!me.data,
  });
  const assets = useQuery({
    queryKey: ["assets"],
    queryFn: () => api<Asset[]>("/assets"),
    enabled: !!me.data,
  });
  useEffect(() => {
    if (assets.data) setAsset(current => current ? assets.data.find(row => row.id === current.id) : undefined);
  }, [assets.data]);
  const devices = useQuery({
    queryKey: ["devices"],
    queryFn: () => api<Device[]>("/devices"),
    enabled: !!me.data,
    refetchInterval: 15000,
  });
  const incidents = useQuery({
    queryKey: ["incidents"],
    queryFn: () => api<Incident[]>("/incidents"),
    enabled: !!tech,
    refetchInterval: 10000,
  });
  const calls = useQuery({
    queryKey: ["calls"],
    queryFn: () => api<Call[]>("/calls"),
    enabled: !!tech,
    refetchInterval: 15000,
  });
  const reportQuery = `?start=${encodeURIComponent(new Date(Date.now() - days * 86400000).toISOString())}${customer ? "&customer_id=" + customer : ""}`;
  const analytics = useQuery({
    queryKey: ["analytics", customer, days],
    queryFn: () => api<Report>("/analytics" + reportQuery),
    enabled: !!me.data,
    refetchInterval: 60000,
  });
  const operations = useQuery({
    queryKey: ["operations"],
    queryFn: () =>
      api<{ disk_warning: boolean; disk_free_bytes: number }>("/operations"),
    enabled: !!admin,
    refetchInterval: 60000,
  });
  const allAssets = assets.data || [],
    allDevices = devices.data || [],
    visibleAssets = allAssets.filter(
      (a) =>
        (!customer || a.customer_id === customer) &&
        (!search ||
          [a.name, a.address, a.building]
            .join(" ")
            .toLowerCase()
            .includes(search.toLowerCase())),
    ),
    ids = new Set(visibleAssets.map((a) => a.id)),
    visibleDevices = allDevices.filter((d) => ids.has(d.asset_id)),
    activeIncidents = (incidents.data || []).filter(
      (i) => !i.asset_id || ids.has(i.asset_id),
    );
  const directoryAssets = visibleAssets.filter(row => assetStatus === "all" || (assetStatus === "archived" ? !!row.archived_at : !row.archived_at));
  const directoryIds = new Set(directoryAssets.map(row => row.id));
  const data = analytics.data,
    online = visibleDevices.filter((d) => d.online).length,
    overdue = visibleDevices.filter((d) => d.check_overdue).length;
  const reportAssets = data?.assets || [];
  const refresh = () => qc.invalidateQueries();
  async function action(run: () => Promise<unknown>, message = t("Gespeichert")) {
    try {
      await run();
      setSuccess(message);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    if (!me.data) return;
    let disposed = false,
      socket: WebSocket | undefined,
      timer: ReturnType<typeof setTimeout>;
    async function connect() {
      try {
        const result = await post<{ ticket: string }>("/events/ticket");
        if (disposed) return;
        socket = new WebSocket(
          `${location.protocol === "https:" ? "wss:" : "ws:"}//${location.host}/api/v1/events?ticket=${encodeURIComponent(result.ticket)}`,
        );
        socket.onopen = () => setLive(true);
        socket.onmessage = () => {
          qc.invalidateQueries({ queryKey: ["incidents"] });
          qc.invalidateQueries({ queryKey: ["devices"] });
          qc.invalidateQueries({ queryKey: ["calls"] });
          qc.invalidateQueries({ queryKey: ["incident"] });
          qc.invalidateQueries({ queryKey: ["operator-workspace"] });
        };
        socket.onclose = () => {
          setLive(false);
          if (!disposed) timer = setTimeout(connect, 5000);
        };
        socket.onerror = () => socket?.close();
      } catch {
        if (!disposed) timer = setTimeout(connect, 5000);
      }
    }
    connect();
    return () => {
      disposed = true;
      clearTimeout(timer);
      socket?.close();
    };
  }, [me.data?.subject, qc]);
  const titles: Record<string, [string, string]> = {
    overview: [
      t("Deine Zentrale im Überblick"),
      t("Notrufe, Anlagen und Nutzung an einem Ort."),
    ],
    assets: [t("Anlagenpark"), t("Alle freigegebenen Aufzüge und Datenlogger.")],
    devices: [t("Geräteübersicht"), t("Geräte kundenübergreifend finden und verwalten.")],
    emergencies: [t("Vorgänge"),t("Notrufe, Kontrollrufe und technische Meldungen bearbeiten und nachverfolgen.")],
    service: [
      t("Service & Diagnose"),
      t("Zustände verstehen und Maßnahmen vorbereiten."),
    ],
    usage: [
      t("Nutzung & Auslastung"),
      t("Fahrten, Haltestellen und Lastprofile deiner Anlagen."),
    ],
    sales: [
      t("Vertrieb & Potenziale"),
      t("Nachvollziehbare Hinweise für das nächste Kundengespräch."),
    ],
    customers: [t("Kunden"), t("Ansprechpartner und zugeordnete Anlagen.")],
    admin: ["Administration", t("Zugriffe und Anlagenfreigaben verwalten.")],
    configuration: [t("Konfiguration"), t("Telefonie und SIP-Anschlüsse verwalten.")],
  };
  const nav = [
    {
      id: "overview",
      label: tech ? t("Leitstand") : t("Übersicht"),
      icon: <DashboardOutlined />,
    },
    { id: "assets", label: t("Anlagenpark"), icon: <ElevatorOutlined /> },
    { id: "devices", label: t("Geräteübersicht"), icon: <GraphicEq /> },
    ...(tech ? [{id:"emergencies",label:t("Vorgänge"),icon:<NotificationsNone/>}]:[]),
    ...(dispatcher ? [{id:"operators",label:t("Operatoren & Notrufe"),icon:<SupportAgent/>}] : []),
    ...(tech
      ? [
          {
            id: "service",
            label: t("Service & Diagnose"),
            icon: <BuildOutlined />,
          },
        ]
      : []),
    { id: "usage", label: t("Nutzung & Auslastung"), icon: <Timeline /> },
    ...(me.data?.roles.some((x) => ["sales", "operator_admin"].includes(x))
      ? [
          {
            id: "sales",
            label: t("Vertrieb & Potenziale"),
            icon: <InsightsOutlined />,
          },
        ]
      : []),
    { id: "customers", label: t("Kunden"), icon: <Apartment /> },
    ...(admin
      ? [{ id: "configuration", label: t("Konfiguration"), icon: <BuildOutlined /> },
         { id: "admin", label: "Administration", icon: <SecurityOutlined /> }]
      : []),
  ];
  const sidebar = (
    <Box className="sidebar-inner">
      <Stack
        direction="row"
        spacing={1.5}
        alignItems="center"
        className="brand"
      >
        <div className="sidebar-logo-panel"><img src="/elena-logo.png" alt="ELENA" /></div>
        <Box>
          <Typography fontWeight={750} fontSize={15} letterSpacing={0.2}>
            {t(" Webzentrale ")}</Typography>
          <Typography fontSize={10} color="#a0b0bb" letterSpacing={2}>
            PILOT
          </Typography>
        </Box>
      </Stack>
      <Box className="workspace-badge">
        <span className="live-dot" />
        <Box>
          <Typography fontSize={12} fontWeight={600}>
            {t(" Pilotzentrale ")}</Typography>
          <Typography fontSize={10} color="#8fa6b6">
            {config.max_devices} {t(" Geräte · ")}{config.max_customers} {t(" Kunden ")}</Typography>
        </Box>
        <Chip label="PILOT" size="small" />
      </Box>
      <Label>{t("ARBEITSBEREICH")}</Label>
      <Box component="nav" mt={1}>
        {nav.map((n) => (
          <button
            key={n.id}
            aria-label={n.label}
            className={"nav-button " + (page === n.id ? "active" : "")}
            onClick={() => {
              if (n.id === "operators") { setOperatorsOpen(true); setMobile(false); return; }
              setPage(n.id);
              setMobile(false);
            }}
          >
            {n.icon}
            <span>{n.label}</span>
            {n.id === "overview" && activeIncidents.length > 0 && (
              <b>{activeIncidents.length}</b>
            )}
          </button>
        ))}
        <button
          className="nav-button"
          aria-haspopup="dialog"
          aria-expanded={legalOpen}
          aria-controls={legalOpen ? "legal-notice" : undefined}
          onClick={() => {
            setMobile(false);
            setLegalOpen(true);
          }}
        >
          <CopyrightOutlined />
          <span>{t("Copyright & Lizenz")}</span>
        </button>
      </Box>
      <Box className="sidebar-bottom">
        <Box className="connection">
          <span className={"live-dot " + (!live ? "offline" : "")} />
          <Typography fontSize={11}>
            {live ? t("Liveverbindung aktiv") : t("Verbindung wird aufgebaut")}
          </Typography>
        </Box>
        <Divider sx={{ borderColor: "#2b3c48", my: 2 }} />
        <Stack direction="row" alignItems="center" spacing={1.5}>
          <Avatar
            sx={{ width: 32, height: 32, bgcolor: "#314654", fontSize: 12 }}
          >
            {me.data?.display_name.slice(0, 2).toUpperCase()}
          </Avatar>
          <Box flex={1}>
            <Typography fontSize={12}>
              {me.data?.display_name || t("Anmeldung")}
            </Typography>
            <Typography fontSize={10} color="#90a5b4">
              {admin
                ? "Administration"
                : dispatcher
                  ? t("Disposition")
                  : t("Portalzugang")}
            </Typography>
          </Box>
          <IconButton
            size="small"
            sx={{ color: "#a9bdca" }}
            aria-label={t("Abmelden")}
            onClick={() => logout()}
          >
            <Logout fontSize="small" />
          </IconButton>
        </Stack>
      </Box>
    </Box>
  );
  if (me.isError)
    return (
      <Box p={5}>
        <Alert severity="error">{t(me.error.message)}</Alert>
        <Button onClick={() => logout()}>{t("Abmelden")}</Button>
      </Box>
    );
  return (
    <Box className="app-shell">
      <Box className="desktop-sidebar">{sidebar}</Box>
      <Drawer open={mobile} onClose={() => setMobile(false)}>
        <Box className="mobile-sidebar">{sidebar}</Box>
      </Drawer>
      <Box className="main-shell">
        <header className="topbar">
          <Stack direction="row" alignItems="center" spacing={1}>
            <IconButton
              className="mobile-menu"
              onClick={() => setMobile(true)}
              aria-label={t("Menü öffnen")}
            >
              <Menu />
            </IconButton>
            <Typography variant="body2" color="text.secondary">
              {t(" Arbeitsbereich ")}</Typography>
            <ChevronRight sx={{ fontSize: 16, color: "#a2afb7" }} />
            <Typography variant="body2">
              {nav.find((n) => n.id === page)?.label}
            </Typography>
          </Stack>
          <Stack direction="row" alignItems="center" spacing={2}>
            <LanguageSelect onChange={changeLanguage} disabled={savingLanguage || !me.data} />
            {dispatcher && <Phone controlsRef={phoneControl} onError={setError} consoleOpen={operatorsOpen} onConsoleOpen={()=>setOperatorsOpen(true)} onConsoleClose={()=>setOperatorsOpen(false)} onIncident={(id)=>{setAsset(undefined);setMobile(false);setIncident(id);}} />}
            <Chip
              className="pilot-chip"
              size="small"
              label={t("Pilotbetrieb")}
              sx={{ bgcolor: "#fff4db", color: "#9b6b16" }}
            />
            <Tooltip title={t("Aktive Vorgänge")}>
              <IconButton
                onClick={() => setPage("overview")}
                aria-label={t("Aktive Vorgänge")}
              >
                <NotificationsNone />
              </IconButton>
            </Tooltip>
          </Stack>
        </header>
        <main className="content">
          <Stack
            direction={{ xs: "column", md: "row" }}
            justifyContent="space-between"
            gap={2}
            mb={3}
          >
            <Box>
              <Label>ELENA CONTROL CENTER</Label>
              <Typography variant="h4" mt={0.7}>
                {titles[page]?.[0]}
              </Typography>
              <Typography variant="body2" color="text.secondary" mt={0.8}>
                {titles[page]?.[1]}
              </Typography>
            </Box>
            <Stack direction="row" spacing={1} alignItems="center">
              <Typography variant="caption" color="text.secondary">
                {new Intl.DateTimeFormat(getLocale(), {
                  day: "numeric",
                  month: "long",
                  year: "numeric",
                }).format(new Date())}
              </Typography>
              <IconButton
                aria-label={t("Daten aktualisieren")}
                onClick={() => refresh()}
              >
                <Sync fontSize="small" />
              </IconButton>
            </Stack>
          </Stack>
          {operations.data?.disk_warning && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              {t(" Speicherreserve knapp. Aufbewahrung und Speicherbelegung prüfen. ")}</Alert>
          )}
          {[
            assets.error,
            devices.error,
            analytics.error,
            incidents.error,
            calls.error,
          ]
            .filter(Boolean)
            .map((e, i) => (
              <Alert key={i} severity="error" sx={{ mb: 1 }}>
                {t((e as Error).message)}
              </Alert>
            ))}
          {!["devices","emergencies"].includes(page) && <Stack
            className="filterbar"
            direction={{ xs: "column", sm: "row" }}
            spacing={1.5}
            mb={3}
          >
            <FormControl size="small" sx={{ minWidth: 230 }}>
              <InputLabel>{t("Kundenbereich")}</InputLabel>
              <Select
                inputProps={{ "aria-label": t("Kundenbereich") }}
                label={t("Kundenbereich")}
                value={customer}
                onChange={(e) => setCustomer(e.target.value)}
              >
                <MenuItem value="">{t("Alle freigegebenen Kunden")}</MenuItem>
                {customers.data?.map((c) => (
                  <MenuItem key={c.id} value={c.id}>
                    {c.name}{c.archived_at ? " · "+t("Archiviert") : ""}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              size="small"
              placeholder={t(page === "customers" ? "Kunde, Kundennummer oder Ort suchen …" : "Anlage oder Standort suchen …")}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              slotProps={{
                input: {
                  startAdornment: (
                    <InputAdornment position="start">
                      <Search fontSize="small" />
                    </InputAdornment>
                  ),
                },
              }}
              sx={{ flex: 1, minWidth: 200 }}
            />
            {page !== "sales" && page !== "customers" && (<FormControl size="small" sx={{ minWidth: 160 }}>
              <InputLabel>{t("Zeitraum")}</InputLabel>
              <Select
                inputProps={{ "aria-label": t("Zeitraum") }}
                label={t("Zeitraum")}
                value={days}
                onChange={(e) => setDays(Number(e.target.value))}
              >
                <MenuItem value={1}>{t("Letzte 24 Stunden")}</MenuItem>
                <MenuItem value={7}>{t("Letzte 7 Tage")}</MenuItem>
                <MenuItem value={30}>{t("Letzte 30 Tage")}</MenuItem>
                <MenuItem value={365}>{t("Letzte 12 Monate")}</MenuItem>
              </Select>
            </FormControl>)}
          </Stack>}
          {page === "devices" && <DeviceOverview devices={allDevices} assets={allAssets} customers={customers.data || []} loading={devices.isPending || assets.isPending || customers.isPending} error={devices.isError || assets.isError || customers.isError} onAsset={setAsset} onRegister={admin ? ()=>setDialog("device") : undefined} />}
          {page==="emergencies" && <EmergencyCalls assets={allAssets} devices={allDevices} customers={customers.data||[]} dispatcher={!!dispatcher} onIncident={setIncident} onQueue={()=>setOperatorsOpen(true)} onConnect={id=>action(()=>phoneControl.current!.connectCall(id))}/>}
          {page === "overview" && (
            <>
              <Box className="metrics-grid">
                <Metric
                  label={tech ? t("Aktive Vorgänge") : t("Freigegebene Anlagen")}
                  value={tech ? activeIncidents.length : visibleAssets.length}
                  detail={
                    tech
                      ? t("Offene Alarme und Servicemeldungen")
                      : t("In deinem Kundenbereich")
                  }
                  icon={tech ? <SupportAgent /> : <ElevatorOutlined />}
                  tone={activeIncidents.length ? "red" : "green"}
                />
                <Metric
                  label={t("Geräte erreichbar")}
                  value={
                    <>
                      {online}
                      <small> / {visibleDevices.length}</small>
                    </>
                  }
                  detail={t("Telemetrie innerhalb von drei Minuten")}
                  icon={<GraphicEq />}
                />
                <Metric
                  label={t("Kontrollrufe überfällig")}
                  value={overdue}
                  detail={
                    overdue
                      ? t("Überwachung erfordert Aufmerksamkeit")
                      : t("Keine überschrittenen Kontrollruffristen")
                  }
                  icon={<ShieldOutlined />}
                  tone={overdue ? "amber" : "green"}
                />
                <Metric
                  label={t("Erfasste Fahrten")}
                  value={num(data?.trips || 0)}
                  detail={t("Im gewählten Zeitraum · {0} Tage", {"0": days})}
                  icon={<Timeline />}
                />
              </Box>
              <Box className="overview-grid">
                <Panel
                  title={
                    tech ? t("Vorgänge mit Handlungsbedarf") : t("Deine Anlagen")
                  }
                  subtitle={
                    tech
                      ? t("Notrufe und technische Meldungen")
                      : t("Freigegebene Standorte")
                  }
                  action={
                    <Chip
                      size="small"
                      label={
                        tech
                          ? t("{0} offen", {"0": activeIncidents.length})
                          : t("{0} Anlagen", {"0": visibleAssets.length})
                      }
                      color={activeIncidents.length ? "error" : "default"}
                      variant="outlined"
                    />
                  }
                >
                  {tech ? (
                    activeIncidents.length ? (
                      activeIncidents.map((i) => (
                        <Box
                          key={i.id}
                          className="incident-row"
                          onClick={() => setIncident(i.id)}
                        >
                          <Box
                            className={
                              "incident-icon " +
                              (i.category === "alarm" ? "alarm" : "")
                            }
                          >
                            <WarningAmber fontSize="small" />
                          </Box>
                          <Box flex={1}>
                            <Typography variant="body2" fontWeight={650}>
                              {i.title}
                            </Typography>
                            <Typography
                              variant="caption"
                              color="text.secondary"
                            >
                              {allAssets.find((a) => a.id === i.asset_id)
                                ?.address || t("Identifikation prüfen")}{" "}
                              · {fmt(i.created_at)}
                            </Typography>
                          </Box>
                          <Status value={i.status} />
                          <ChevronRight fontSize="small" />
                        </Box>
                      ))
                    ) : (
                      <Empty>{t("Alle Vorgänge sind bearbeitet.")}</Empty>
                    )
                  ) : (
                    visibleAssets.slice(0, 4).map((a) => (
                      <Box
                        className="incident-row"
                        key={a.id}
                        onClick={() => setAsset(a)}
                      >
                        <ElevatorOutlined color="primary" />
                        <Box flex={1}>
                          <Typography variant="body2" fontWeight={600}>
                            {a.name}
                          </Typography>
                          <Typography variant="caption">{a.address}</Typography>
                        </Box>
                        <ChevronRight />
                      </Box>
                    ))
                  )}
                </Panel>
                <UsageWidget values={data?.by_hour || {}} days={days} loading={analytics.isPending} error={analytics.isError} />
              </Box>
              <AssetTable
                assets={visibleAssets.slice(0, 5)}
                devices={allDevices}
                reports={reportAssets}
                onSelect={setAsset}
                heading={t("Anlagen im Blick")}
                action={
                  <Button
                    size="small"
                    endIcon={<ArrowForward />}
                    onClick={() => setPage("assets")}
                  >
                    {t(" Alle Anlagen ")}</Button>
                }
              />
              {tech && (
                <Panel
                  title={t("Anrufhistorie")}
                  subtitle={t("Notruf, Kontrollruf, Serviceanruf und Rückruf")}
                >
                  <TableContainer>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>{t("Zeitpunkt")}</TableCell>
                          <TableCell>{t("Gerät")}</TableCell>
                          <TableCell>{t("Art")}</TableCell>
                          <TableCell>{t("Status")}</TableCell>
                          <TableCell>{t("Vorgang")}</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {calls.data?.slice(0, 8).map((c) => (
                          <TableRow key={c.id}>
                            <TableCell>{fmt(c.created_at)}</TableCell>
                            <TableCell>
                              {allDevices.find((d) => d.id === c.device_id)
                                ?.name || (c.kind === "service" ? `${c.service_name} · ${c.caller_number || t("Anonym")} → ${c.called_number}` : t("Unbekannt"))}
                            </TableCell>
                            <TableCell>
                              {{
                                service: t("Serviceanruf"),
                                alarm: t("Notruf"),
                                check: t("Kontrollruf"),
                                fault: t("Störung"),
                                outgoing: t("Rückruf"),
                                unknown: t("Unbekannt"),
                              }[c.kind] || c.kind}
                            </TableCell>
                            <TableCell>
                              <Status value={c.state} />
                            </TableCell>
                            <TableCell>{c.incident_id ? <Button size="small" aria-label={`${t("Vorgang öffnen")}: ${fmt(c.created_at)}`} onClick={()=>setIncident(c.incident_id)}>{t("Öffnen")}</Button> : "–"}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                </Panel>
              )}
            </>
          )}
          {page === "assets" && (
            <>
              <Stack direction={{xs:"column",md:"row"}} gap={2} justifyContent="space-between" mb={2}>
                <Typography variant="body2" color="text.secondary">
                  {directoryAssets.length} {t(" Anlagen · ")}{visibleDevices.filter(row=>directoryIds.has(row.asset_id)).length}{" "}
                  {t(" Geräte ")}</Typography>
                <Stack direction="row" flexWrap="wrap" gap={1}>
                  <TextField select size="small" label={t("Anlagenstatus")} value={assetStatus} onChange={event=>setAssetStatus(event.target.value)} sx={{minWidth:180}}>
                    <MenuItem value="active">{t("Aktive Anlagen")}</MenuItem>
                    <MenuItem value="archived">{t("Archivierte Anlagen")}</MenuItem>
                    <MenuItem value="all">{t("Alle Anlagen")}</MenuItem>
                  </TextField>
                  {admin && (
                    <Button
                      variant="outlined"
                      startIcon={<Add />}
                      onClick={() => setDialog("device")}
                    >
                      {t(" Gerät registrieren ")}</Button>
                  )}
                  {(admin || me.data?.roles.includes("customer_admin")) && (
                    <Button
                      variant="contained"
                      startIcon={<Add />}
                      onClick={() => setDialog("asset")}
                    >
                      {t(" Anlage hinzufügen ")}</Button>
                  )}
                </Stack>
              </Stack>
              <AssetTable
                assets={directoryAssets}
                devices={allDevices}
                reports={reportAssets}
                onSelect={setAsset}
                heading={t("Anlagenverzeichnis")}
              />
            </>
          )}
          {page === "service" && (
            <>
              <Box className="metrics-grid">
                <Metric
                  label={t("Geräte erreichbar")}
                  value={online}
                  detail={t("{0} ohne aktuelle Telemetrie", {"0": visibleDevices.length - online})}
                  icon={<GraphicEq />}
                />
                <Metric
                  label={t("Kontrollrufe")}
                  value={overdue}
                  detail={t("Überfällige Prüfverbindungen")}
                  icon={<ShieldOutlined />}
                  tone={overdue ? "amber" : "green"}
                />
                <Metric
                  label={t("Störungsmessungen")}
                  value={reportAssets.reduce((n, a) => n + a.fault_samples, 0)}
                  detail={t("Messungen, keine Anzahl einzelner Fehler")}
                  icon={<ErrorOutline />}
                  tone="amber"
                />
                <Metric
                  label={t("Datenabdeckung")}
                  value={`${num(reportAssets.length ? reportAssets.reduce((n, a) => n + a.coverage_pct, 0) / reportAssets.length : 0)} %`}
                  detail={t("Anteil durch Messintervalle belegter Zeit")}
                  icon={<Timeline />}
                />
              </Box>
              <Panel
                title={t("Gerätezustand")}
                subtitle={t("Telemetrie und Kontrollrufe werden unabhängig überwacht")}
              >
                {visibleDevices.map((d) => (
                  <Box key={d.id} className="device-row">
                    <Box
                      className={"device-icon " + (!d.online ? "muted" : "")}
                    >
                      <ElevatorOutlined />
                    </Box>
                    <Box sx={{ flex: "1 1 200px", minWidth: 0 }}>
                      <Typography fontWeight={600} variant="body2">
                        {d.name}
                      </Typography>
                      <Typography color="text.secondary" variant="caption">
                        {allAssets.find((a) => a.id === d.asset_id)?.name}
                        <br />
                        {t(" Letzter Kontrollruf: ")}{fmt(d.last_check)}
                      </Typography>
                      <DeviceManagement device={d} />
                    </Box>
                    <Chip
                      size="small"
                      label={d.online ? t("Telemetrie aktuell") : t("Daten fehlen")}
                      color={d.online ? "success" : "default"}
                      variant="outlined"
                    />
                    {d.check_overdue && (
                      <Chip
                        size="small"
                        label={t("Kontrollruf überfällig")}
                        color="warning"
                      />
                    )}
                    <Button
                      size="small"
                      endIcon={<ArrowForward />}
                      onClick={() =>
                        setAsset(allAssets.find((a) => a.id === d.asset_id))
                      }
                    >
                      {t(" Diagnose ")}</Button>
                  </Box>
                ))}
              </Panel>
            </>
          )}
          {page === "usage" && (
            <>
              <Stack direction="row" justifyContent="space-between" mb={2}>
                <Box>
                  <Typography variant="h6">{t("Nutzungsbericht")}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    {t(" Messwerte mit Quellen- und Qualitätsangaben ")}</Typography>
                </Box>
                <Stack direction="row" spacing={1}>
                  {["csv", "pdf"].map((ext) => (
                    <Button
                      key={ext}
                      variant="outlined"
                      startIcon={<Download />}
                      onClick={() =>
                        action(
                          () =>
                            download(
                              "/analytics/export." + ext + reportQuery,
                              ext,
                            ),
                          t("Bericht exportiert"),
                        )
                      }
                    >
                      {ext.toUpperCase()}
                    </Button>
                  ))}
                </Stack>
              </Stack>
              <Box className="metrics-grid">
                <Metric
                  label={t("Fahrten")}
                  value={num(data?.trips || 0)}
                  detail={t("Aus plausiblen Zähleränderungen")}
                  icon={<Timeline />}
                />
                <Metric
                  label={t("Messungen")}
                  value={num(data?.samples || 0)}
                  detail={t("Im gewählten Auswertungszeitraum")}
                  icon={<GraphicEq />}
                />
                <Metric
                  label={t("Anlagen")}
                  value={reportAssets.length}
                  detail={t("Mit freigegebenem Zugriff")}
                  icon={<ElevatorOutlined />}
                />
                <Metric
                  label={t("Simulationsmessungen")}
                  value={num(data?.quality.simulated || 0)}
                  detail={t("Als Simulation gekennzeichnet")}
                  icon={<InsightsOutlined />}
                />
              </Box>
              <Box className="overview-grid">
                <UsageWidget values={data?.by_hour || {}} days={days} loading={analytics.isPending} error={analytics.isError} />
                <Panel
                  title={t("Haltestellen")}
                  subtitle={t("Zuordenbare Fahrtenankünfte")}
                >
                  <Box p={2.5}>
                    {Object.entries(data?.floor_arrivals || {}).map(
                      ([floor, count]) => (
                        <Box key={floor} mb={1.5}>
                          <Stack direction="row" justifyContent="space-between">
                            <Typography variant="body2">
                              {t(" Haltestelle ")}{floor}
                            </Typography>
                            <Typography variant="body2" fontWeight={600}>
                              {num(count)}
                            </Typography>
                          </Stack>
                          <Box className="horizontal-track">
                            <Box
                              style={{
                                width: `${(count / Math.max(1, ...Object.values(data?.floor_arrivals || {}))) * 100}%`,
                              }}
                            />
                          </Box>
                        </Box>
                      ),
                    )}
                  </Box>
                </Panel>
              </Box>
              <AssetTable
                assets={visibleAssets}
                devices={allDevices}
                reports={reportAssets}
                onSelect={setAsset}
                heading={t("Nutzung je Anlage")}
              />
              <Alert severity="info">
                {data?.limitations.map(value => t(value)).join(" · ") ||
                  t("Noch keine Messdaten verfügbar.")}
              </Alert>
              <Box mt={2}>
                <Label>{t("Datenqualität und Quellen")}</Label>
                <Stack direction="row" gap={1} flexWrap="wrap" mt={1}>
                  {Object.entries(data?.quality || {}).map(([k, v]) => (
                    <Chip
                      key={k}
                      label={`${k}: ${num(v)}`}
                      size="small"
                      variant="outlined"
                    />
                  ))}
                  {Object.keys(data?.sources || {}).map((k) => (
                    <Chip key={k} label={t("Quelle: ") + k} size="small" />
                  ))}
                </Stack>
              </Box>
            </>
          )}
          {page === "sales" && <SalesDashboard customerId={customer} customers={customers.data || []} search={search} onAsset={(id, window) => { setAsset(allAssets.find(a => a.id === id)); setAssetPeriod(window); }} />}
          {page === "customers" && (
            <Customers customers={customers.data || []} assets={allAssets} customerId={customer} search={search} maxCustomers={config.max_customers} canCreate={!!admin} onAssets={id=>{setCustomer(id);setPage("assets");}} />
          )}
          {page === "configuration" && admin && (
            <><TelephonyControl action={action}/><SipConnections action={action}/><ServiceNumbers action={action}/></>
          )}
          {page === "admin" && admin && (
            <><Administration
              assets={allAssets}
              customers={customers.data || []}
              action={action}
              onError={setError}
            /><SipConnections action={action}/><ServiceNumbers action={action}/></>
          )}
          <footer>
            <span>ELENA · Elevator Network Assistent</span>
            <span>
              {t(" Pilot · Keine automatische Sprach- oder Videoaufzeichnung ")}</span>
          </footer>
        </main>
      </Box>
      <Snackbar
        open={!!error}
        autoHideDuration={10000}
        onClose={() => setError("")}
      >
        <Alert severity="error" onClose={() => setError("")}>
          {t(error)}
        </Alert>
      </Snackbar>
      <Snackbar
        open={!!success}
        autoHideDuration={3500}
        onClose={() => setSuccess("")}
      >
        <Alert severity="success">{t(success)}</Alert>
      </Snackbar>
      <AssetDrawer
        asset={asset}
        days={assetPeriod?.days || days}
        start={assetPeriod?.start || data?.start}
        end={assetPeriod?.end || data?.end}
        devices={allDevices}
        report={assetPeriod ? undefined : reportAssets.find((r) => r.asset_id === asset?.id)}
        tech={!!tech}
        dispatcher={!!dispatcher}
        administrator={!!admin}
        onClose={() => {setAsset(undefined);setAssetPeriod(undefined);}}
        action={action}
      />
      <IncidentDrawer
        identity={incident}
        assets={allAssets}
        devices={allDevices}
        dispatcher={!!dispatcher}
        onConnect={id=>action(()=>phoneControl.current!.connectCall(id))}
        onClose={() => setIncident(current=>current===incident ? undefined : current)}
        action={action}
      />
      <CreationDialog
        kind={dialog}
        customers={customers.data || []}
        assets={allAssets}
        onClose={() => setDialog("")}
        action={action}
      />
      <LegalNotice open={legalOpen} onClose={() => setLegalOpen(false)} />
    </Box>
  );
}

function AssetTable({
  assets,
  devices,
  reports,
  onSelect,
  heading,
  action,
}: {
  assets: Asset[];
  devices: Device[];
  reports: AssetReport[];
  onSelect: (a: Asset) => void;
  heading: string;
  action?: ReactNode;
}) {
  return (
    <Panel title={heading} action={action}>
      <TableContainer>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>{t("Anlage / Standort")}</TableCell>
              <TableCell>{t("Status")}</TableCell>
              <TableCell align="right">{t("Fahrten")}</TableCell>
              <TableCell align="right">{t("Last Ø")}</TableCell>
              <TableCell align="right">{t("Abdeckung")}</TableCell>
              <TableCell />
            </TableRow>
          </TableHead>
          <TableBody>
            {assets.map((a) => {
              const ds = devices.filter((d) => d.asset_id === a.id),
                report = reports.find((r) => r.asset_id === a.id),
                ok = ds.length > 0 && ds.every((d) => d.online),
                warn = ds.some((d) => d.check_overdue);
              return (
                <TableRow
                  hover
                  key={a.id}
                  className="clickable"
                  onClick={() => onSelect(a)}
                >
                  <TableCell>
                    <Stack direction="row" alignItems="center" spacing={1.5}>
                      <Avatar
                        variant="rounded"
                        sx={{
                          bgcolor: "#edf5f2",
                          color: "#227568",
                          width: 36,
                          height: 36,
                        }}
                      >
                        <ElevatorOutlined fontSize="small" />
                      </Avatar>
                      <Box>
                        <Typography variant="body2" fontWeight={600}>
                          {a.name}
                        </Typography>
                        {a.archived_at && <Chip size="small" label={t("Archiviert")} sx={{my:0.5}} />}
                        <Typography variant="caption" color="text.secondary">
                          {a.address || a.building}
                        </Typography>
                      </Box>
                    </Stack>
                  </TableCell>
                  <TableCell>
                    <Chip
                      size="small"
                      label={
                        warn
                          ? t("Kontrollruf prüfen")
                          : ok
                            ? t("Telemetrie aktuell")
                            : ds.length
                              ? t("Daten fehlen")
                              : t("Kein Gerät")
                      }
                      color={warn ? "warning" : ok ? "success" : "default"}
                      variant="outlined"
                    />
                  </TableCell>
                  <TableCell align="right">{num(report?.trips || 0)}</TableCell>
                  <TableCell align="right">
                    {report?.average_load_pct != null
                      ? num(report.average_load_pct) + " %"
                      : "–"}
                  </TableCell>
                  <TableCell align="right">
                    {report?.coverage_pct != null
                      ? num(report.coverage_pct) + " %"
                      : "–"}
                  </TableCell>
                  <TableCell>
                    <ChevronRight fontSize="small" color="action" />
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>
      {!assets.length && <Empty>{t("Noch keine Anlagen in diesem Bereich.")}</Empty>}
    </Panel>
  );
}

type Action = (run: () => Promise<unknown>, message?: string) => Promise<void>;
function AssetDrawer({
  asset,
  days,
  start,
  end,
  devices,
  report: summary,
  tech,
  dispatcher,
  administrator,
  onClose,
  action,
}: {
  asset?: Asset;
  days: number;
  start?: string;
  end?: string;
  devices: Device[];
  report?: AssetReport;
  tech: boolean;
  dispatcher: boolean;
  administrator: boolean;
  onClose: () => void;
  action: Action;
}) {
  const [deviceStatus, setDeviceStatus] = useState("all");
  useEffect(() => setDeviceStatus("all"), [asset?.id]);
  const usage = useQuery({
    queryKey: ["asset-usage", asset?.id, start, end],
    queryFn: () => api<Report>("/analytics?" + new URLSearchParams({asset_id: asset!.id, start: start!, end: end!})),
    enabled: !!asset && !!start && !!end,
    refetchInterval: 60000,
  });
  const report = usage.data?.assets[0] || summary;
  return (
    <Drawer anchor="right" open={!!asset} onClose={onClose}>
      <Box className="detail-drawer">
        <Stack
          direction="row"
          justifyContent="space-between"
          alignItems="center"
        >
          <Label>{t("ANLAGENKARTE")}</Label>
          <IconButton onClick={onClose} aria-label={t("Anlagenkarte schließen")}>
            <Close />
          </IconButton>
        </Stack>
        <Typography variant="h5" mt={1}>
          {asset?.name}
        </Typography>
        <Typography color="text.secondary" variant="body2" mt={1}>
          {asset?.address}
        </Typography>
        {asset && <AssetManagement key={asset.id} asset={asset} />}
        <Divider sx={{ my: 3 }} />
        <Stack direction="row" spacing={3} mb={3}>
          <Box>
            <Label>{t("Fahrten")}</Label>
            <Typography variant="h5">{num(report?.trips || 0)}</Typography>
          </Box>
          <Box>
            <Label>{t("Last Ø")}</Label>
            <Typography variant="h5">
              {report?.average_load_pct != null
                ? num(report.average_load_pct) + " %"
                : "–"}
            </Typography>
          </Box>
          <Box>
            <Label>{t("Abdeckung")}</Label>
            <Typography variant="h5">
              {num(report?.coverage_pct || 0)} %
            </Typography>
          </Box>
        </Stack>
        <Box mb={3}><UsageWidget values={usage.data?.by_hour || {}} days={days} asset loading={usage.isPending} error={usage.isError} /></Box>
        {asset?.rated_load_kg && (
          <Typography variant="body2" color="text.secondary" mb={2}>
            {t(" Nennlast: ")}{asset.rated_load_kg} {t(" kg · Baujahr:")}{" "}
            {asset.commissioned_year || "unbekannt"}
          </Typography>
        )}
        {tech && (
          <>
            <Typography variant="h6" mb={1}>
              {t(" Befreiung & Ansprechpartner ")}</Typography>
            <Alert severity="info" sx={{ mb: 2, whiteSpace: "pre-wrap" }}>
              {asset?.rescue_instructions ||
                t("Keine Befreiungsanweisung hinterlegt.")}
            </Alert>
            {asset?.contacts?.map((c, i) => (
              <Typography key={i} variant="body2" mb={1}>
                {c.name} · {c.phone}
              </Typography>
            ))}
          </>
        )}
        <Divider sx={{ my: 3 }} />
        <Typography variant="h6" mb={2}>
          {t(" Geräte & Diagnose ")}</Typography>
        <TextField select size="small" label={t("Geräteanzeige")} value={deviceStatus} onChange={event=>setDeviceStatus(event.target.value)} fullWidth sx={{mb:2}}>
          <MenuItem value="all">{t("Alle Geräte")}</MenuItem>
          <MenuItem value="active">{t("Nicht archivierte Geräte")}</MenuItem>
          <MenuItem value="archived">{t("Archivierte Geräte")}</MenuItem>
        </TextField>
        {deviceStatus !== "all" && <Alert severity="info" sx={{mb:2}}>{t("Der Filter betrifft nur diese Geräteliste. Die Überwachung berücksichtigt weiterhin alle Geräte.")}</Alert>}
        {devices
          .filter((d) => d.asset_id === asset?.id && (deviceStatus === "all" || (deviceStatus === "archived" ? !!d.archived_at : !d.archived_at)))
          .map((d) => (
            <DeviceCard
              key={d.id}
              device={d}
              tech={tech}
              dispatcher={dispatcher}
              administrator={administrator}
              action={action}
            />
          ))}
        <Typography variant="caption" color="text.secondary">
          {t(" Messwerte zeigen den zuletzt empfangenen Zustand. Fehlende Daten bedeuten keinen nachgewiesenen Stillstand. ")}</Typography>
      </Box>
    </Drawer>
  );
}

function DeviceCard({
  device: d,
  tech,
  dispatcher,
  administrator,
  action,
}: {
  device: Device;
  tech: boolean;
  dispatcher: boolean;
  administrator: boolean;
  action: Action;
}) {
  const [configure, setConfigure] = useState(false),
    [parameters, setParameters] = useState('{"speaker_gain": 0.2}'),
    [csv, setCsv] = useState(false),
    [boot, setBoot] = useState(""),
    [file, setFile] = useState<File>(),
    [localError, setLocalError] = useState("");
  const commands = useQuery({
    queryKey: ["commands", d.id],
    queryFn: () =>
      api<
        {
          id: string;
          kind: string;
          status: string;
          result?: { detail: string };
        }[]
      >(`/devices/${d.id}/commands`),
    enabled: tech,
    refetchInterval: 10000,
  });
  async function send() {
    try {
      const values = JSON.parse(parameters);
      await action(
        () =>
          post(`/devices/${d.id}/commands`, {
            kind: "configure",
            parameters: values,
            ttl_seconds: 300,
          }),
        t("Konfigurationsauftrag angelegt"),
      );
      setConfigure(false);
    } catch (e) {
      setLocalError((e as Error).message);
    }
  }
  return (
    <Paper className="device-card" variant="outlined" sx={{ p: 2, mb: 2 }}>
      <Stack direction="row" justifyContent="space-between" mb={1}>
        <Typography fontWeight={650}>{d.name}</Typography>
        <Chip
          size="small"
          label={d.online ? t("Erreichbar") : t("Keine aktuellen Daten")}
          color={d.online ? "success" : "default"}
          variant="outlined"
        />
      </Stack>
      <Typography variant="caption" color="text.secondary">
        {d.analytics_primary
          ? t("Auswertungsquelle · ")
          : t("Zusätzliche Diagnosequelle · ")}
        {d.kind.toUpperCase()} {t(" · Letzte Telemetrie ")}{fmt(d.last_seen)}
        <br />
        {d.check_calls_enabled ? t("Kontrollruf fällig: {0}", {"0": fmt(d.check_due_at)}) : t("Kontrollrufüberwachung deaktiviert")}
      </Typography>
      {(d.manufacturer || d.model || d.serial_number || d.installation_location) && <Typography variant="body2" sx={{mt:1,overflowWrap:"anywhere"}}>{[d.manufacturer,d.model,d.serial_number,d.installation_location].filter(Boolean).join(" · ")}</Typography>}
      {d.notes && <Typography variant="body2" sx={{mt:1,whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{d.notes}</Typography>}
      <DeviceManagement device={d} />
      {tech && d.kind === "elena" && d.sip_endpoint?.startsWith("internet") && <Typography variant="body2" sx={{mt:1}}>{t("Internettelefonie: ")}{d.voice_online ? t("verbunden") : t("nicht verbunden")}</Typography>}
      {administrator && d.kind === "elena" && !d.sip_endpoint?.startsWith("internet") && <Button sx={{mt:1}} size="small" onClick={()=>action(()=>post(`/devices/${d.id}/internet-voice`,{}),t("Internettelefonie eingerichtet. Im Technikerprogramm ELENA über Internet wählen und vorhandenen Gerätezugang verwenden."))}>{t("Internettelefonie einrichten")}</Button>}
      {d.latest?.quality?.includes("simulated") && (
        <Alert
          icon={<InsightsOutlined fontSize="small" />}
          severity="info"
          sx={{ mt: 1, fontSize: 12 }}
        >
          {t(" Simulierte Messwerte ")}</Alert>
      )}
      <Box className="measurements">
        {d.latest?.acquisition && <Box><Typography variant="caption">V2 · {d.latest.acquisition.protocol}</Typography><Typography variant="body2">{d.latest.acquisition.connection} · {d.latest.acquisition.profile} / {d.latest.acquisition.revision}</Typography></Box>}
        {Object.entries(d.latest?.metrics || {}).map(([key, value]) => (
          <Box key={key}>
            <Typography variant="caption" color="text.secondary">
              {key}
            </Typography>
            <Typography variant="body2">{typeof value === 'object' ? JSON.stringify(value) : String(value)}</Typography>
          </Box>
        ))}
      </Box>
      {tech && (
        <Stack direction="row" flexWrap="wrap" gap={1} mt={2}>
          <Button
            size="small"
            variant="outlined"
            onClick={() =>
              action(
                () =>
                  post(`/devices/${d.id}/commands`, {
                    kind: "status",
                    parameters: {},
                    ttl_seconds: 300,
                  }),
                t("Diagnose angefordert"),
              )
            }
          >
            {t(" Diagnose ")}</Button>
          {(administrator || !dispatcher) && (
            <Button size="small" onClick={() => setConfigure(true)}>
              {t(" Konfigurieren ")}</Button>
          )}
          <Button
            size="small"
            onClick={() =>
              action(
                () =>
                  post(`/devices/${d.id}/commands`, {
                    kind: "test_call",
                    parameters: {},
                    ttl_seconds: 300,
                  }),
                t("Testverbindung angefordert"),
              )
            }
          >
            {t(" Testverbindung ")}</Button>
          {(administrator || !dispatcher) && (
            <Button
              size="small"
              startIcon={<UploadFile />}
              onClick={() => setCsv(true)}
            >
              {t(" CSV importieren ")}</Button>
          )}
          {administrator && !d.analytics_primary && (
            <Tooltip title={t("Diese Quelle wird für den gesamten ausgewählten Berichtszeitraum verwendet.")}>
              <Button
                size="small"
                onClick={() =>
                  action(
                    () => post(`/devices/${d.id}/analytics-primary`),
                    t("Auswertungsquelle geändert"),
                  )
                }
              >
                {t(" Für Auswertungen verwenden ")}</Button>
            </Tooltip>
          )}
          {dispatcher && (
            <Button
              size="small"
              onClick={() =>
                action(
                  () => post(`/devices/${d.id}/callback`),
                  t("Rückruf wird aufgebaut"),
                )
              }
            >
              {t(" Rückruf ")}</Button>
          )}
        </Stack>
      )}
      {tech &&
        commands.data?.slice(0, 3).map((c) => (
          <Stack
            key={c.id}
            direction="row"
            justifyContent="space-between"
            alignItems="center"
            mt={1}
          >
            <Typography variant="caption">
              {c.kind}
              {c.result?.detail ? " · " + c.result.detail : ""}
            </Typography>
            <Status value={c.status} />
          </Stack>
        ))}
      <Dialog open={configure} onClose={() => setConfigure(false)} fullWidth>
        <DialogTitle>{t("Notrufgerät konfigurieren")}</DialogTitle>
        <DialogContent>
          <Alert severity="info" sx={{ mb: 2 }}>
            {t(" Änderungen werden bestätigt ausgeführt und während eines Notrufs zurückgestellt. Keine Fahr- oder Türbefehle. ")}</Alert>
          {localError && <Alert severity="error">{t(localError)}</Alert>}
          <TextField
            label={t("Konfigurationsparameter (JSON)")}
            multiline
            minRows={5}
            fullWidth
            value={parameters}
            onChange={(e) => setParameters(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfigure(false)}>{t("Abbrechen")}</Button>
          <Button variant="contained" onClick={send}>
            {t(" Auftrag senden ")}</Button>
        </DialogActions>
      </Dialog>
      {administrator && d.kind !== "elena" && (
        <FormControlLabel
          sx={{ ml: 2 }}
          label={t("Kontrollrufe überwachen")}
          control={<Switch checked={d.check_calls_enabled} onChange={(_, enabled) => action(
            () => api(`/devices/${d.id}/check-monitoring`, {method: "PATCH", body: JSON.stringify({enabled})}),
            enabled ? t("Kontrollrufüberwachung aktiviert") : t("Kontrollrufüberwachung deaktiviert"),
          )} />}
        />
      )}
      <Dialog open={csv} onClose={() => setCsv(false)} fullWidth>
        <DialogTitle>{t("Pico-CSV importieren")}</DialogTitle>
        <DialogContent>
          <Typography variant="body2" mb={2}>
            {t(" Eine eindeutige Bootkennung pro zusammengehörigem Simulatorlauf verwenden. Wiederholte Importe bleiben ohne Doppelzählung. ")}</Typography>
          <TextField
            label={t("Bootkennung")}
            fullWidth
            value={boot}
            onChange={(e) => setBoot(e.target.value)}
            sx={{ mb: 2 }}
          />
          <input
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => setFile(e.target.files?.[0])}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCsv(false)}>{t("Abbrechen")}</Button>
          <Button
            disabled={!file || !boot}
            onClick={() =>
              action(async () => {
                const form = new FormData();
                form.append("file", file!);
                await api(
                  `/devices/${d.id}/import/csv?boot_id=${encodeURIComponent(boot)}`,
                  { method: "POST", body: form },
                );
                setCsv(false);
              }, t("CSV importiert"))
            }
          >
            {t(" Importieren ")}</Button>
        </DialogActions>
      </Dialog>
    </Paper>
  );
}

function IncidentDrawer({
  identity,
  assets,
  devices,
  dispatcher,
  onConnect,
  onClose,
  action,
}: {
  identity?: string;
  assets: Asset[];
  devices: Device[];
  dispatcher: boolean;
  onConnect: (id:string)=>void;
  onClose: () => void;
  action: Action;
}) {
  const [note, setNote] = useState(""),
    [reason, setReason] = useState(""),
    [next, setNext] = useState(""),
    [target, setTarget] = useState("");
  useEffect(()=>{setNote("");setReason("");setNext("");setTarget("");},[identity]);
  const detail = useQuery({
      queryKey: ["incident", identity],
      queryFn: () => api<IncidentDetail>("/incidents/" + identity),
      enabled: !!identity,
      refetchInterval: 5000,
    }),
    i = detail.data,
    a = assets.find((a) => a.id === i?.asset_id),
    call = i?.calls.find((c) =>
      !c.ended_at && ["waiting", "connecting", "connected", "identifying"].includes(c.state),
    );
  const transitions: Record<string, string[]> = {
    new: ["assigned", "false_alarm"],
    assigned: ["intervention", "rescued", "false_alarm"],
    speaking: ["intervention", "rescued", "false_alarm"],
    intervention: ["rescued", "false_alarm"],
    rescued: ["closed"],
  };
  const checkOverdue=i?.category==="check_overdue";
  const checkTransitions:Record<string,string[]>={new:["assigned"],assigned:["intervention","closed"],speaking:["intervention","closed"],intervention:["closed"]};
  const checkActionNames:Record<string,string>={assigned:"Prüfung übernehmen",intervention:"Prüfung starten",closed:"Kontrollrufprüfung abschließen"};
  const checkHistoryNames:Record<string,string>={assigned:"Prüfung übernommen",intervention:"Prüfung gestartet",closed:"Kontrollrufprüfung abgeschlossen"};
  const actionLabel=(status:string)=>checkOverdue?(checkActionNames[status]||statusNames[status]):statusNames[status];
  const historyLabel=(status:string)=>status==="check_received"?"Gültiger Kontrollruf empfangen":checkOverdue?(checkHistoryNames[status]||statusNames[status]||status):statusNames[status]||status;
  return (
    <Drawer anchor="right" open={!!identity} onClose={onClose}>
      <Box className="detail-drawer">
        <Stack direction="row" justifyContent="space-between">
          <Label>{t("VORGANG")}</Label>
          <IconButton onClick={onClose} aria-label={t("Vorgang schließen")}>
            <Close />
          </IconButton>
        </Stack>
        {detail.error && <Alert severity="error">{t(detail.error.message)}</Alert>}
        {i && (
          <>
            <Stack direction="row" spacing={1} mt={2} mb={2}>
              <Status value={checkOverdue&&i.status==="intervention"?"check_review":i.status==="speaking"&&call?.state!=="connected"?"assigned":i.status} />
              <Chip label={t(checkOverdue?"Kontrollruf überfällig":i.category)} size="small" />
            </Stack>
            <Typography variant="h5">{i.title}</Typography>
            <Typography variant="body2" color="text.secondary" mt={1}>
              {fmt(i.created_at)} ·{" "}
              {devices.find((d) => d.id === i.device_id)?.name ||
                t("Identifikation offen")}
            </Typography>
            <Divider sx={{ my: 3 }} />
            <Typography variant="h6">
              {a?.name || t("Anlage noch nicht identifiziert")}
            </Typography>
            <Typography variant="body2" my={1}>
              {a?.address}
            </Typography>
            <Alert severity="info" sx={{ my: 2, whiteSpace: "pre-wrap" }}>
              {a?.rescue_instructions ||
                t("Anlage und Befreiungsanweisung prüfen.")}
            </Alert>
            {a?.contacts?.map((c, index) => (
              <Typography key={index} variant="body2">
                {c.name} · {c.phone}
              </Typography>
            ))}
            {dispatcher && (
              <Box my={3}>
                <Typography variant="caption" color="text.secondary">
                  {t(call ? (call.state==="connected"?"Sprachverbindung aktiv":call.state==="connecting"?"Audio wird verbunden":call.state==="identifying"?"P100-Identifikation läuft":"Sprachverbindung wartet") : "Kein aktives Gespräch")}</Typography>
                {call && (
                  <Stack direction="row" gap={1} mt={2} flexWrap="wrap">
                    <Button
                      variant="contained"
                      disabled={call.state!=="waiting"}
                      onClick={() => onConnect(call.id)}
                    >
                      {t(" Gespräch übernehmen ")}</Button>
                    <Button
                      color="error"
                      onClick={() =>
                        action(
                          () => post(`/calls/${call.id}/hangup`),
                          t("Gespräch beendet"),
                        )
                      }
                    >
                      {t(" Auflegen ")}</Button>
                    <TextField
                      size="small"
                      label={t("SIP-Zielplatz")}
                      value={target}
                      onChange={(e) => setTarget(e.target.value)}
                    />
                    {["transfer", "conference"].map((kind) => (
                      <Button
                        key={kind}
                        disabled={!target||call.state!=="connected"}
                        onClick={() =>
                          action(
                            () =>
                              post(
                                `/calls/${call.id}/${kind}?target=${encodeURIComponent(target)}`,
                              ),
                            t("Vermittlung gestartet"),
                          )
                        }
                      >
                        {kind === "transfer" ? t("Weitergeben") : t("Konferenz")}
                      </Button>
                    ))}
                  </Stack>
                )}
              </Box>
            )}
            <Typography variant="h6" mt={3} mb={1}>
              {t(" Bearbeitung ")}</Typography>
            <Stack direction="row" flexWrap="wrap" gap={1}>
              {((checkOverdue?checkTransitions:transitions)[i.status] || []).map((status) => (
                <Button
                  key={status}
                  variant={status === "assigned" ? "contained" : "outlined"}
                  size="small"
                  onClick={() => {
                    if (["closed", "rescued", "false_alarm"].includes(status)) {
                      setNext(status);
                      setReason("");
                    } else
                      action(
                        () => post(`/incidents/${i.id}/status`, { status }),
                        t("Status aktualisiert"),
                      );
                  }}
                >
                  {t(actionLabel(status))}
                </Button>
              ))}
            </Stack>
            <Typography variant="h6" mt={3} mb={2}>
              {t(" Verlauf & Notizen ")}</Typography>
            {(i.history || i.notes.map(n=>({...n,action:"note",author_name:n.author}))).map((n) => (
              <Box key={n.id} className="note">
                <Typography variant="caption" color="text.secondary">
                  {fmt(n.created_at)} · {t(n.action === "note" ? "Notiz" : n.action === "operator.incident_takeover" ? "Administrative Übernahme" : historyLabel(n.action))} · {n.author_name || n.author}
                </Typography>
                <Typography variant="body2" whiteSpace="pre-wrap">
                  {n.text}
                </Typography>
              </Box>
            ))}
            <TextField
              label={t("Notiz hinzufügen")}
              multiline
              minRows={2}
              fullWidth
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
            <Button
              sx={{ mt: 1 }}
              disabled={!note.trim()}
              onClick={() =>
                action(async () => {
                  await post(`/incidents/${i.id}/notes`, { text: note });
                  setNote("");
                }, t("Notiz gespeichert"))
              }
            >
              {t(" Notiz speichern ")}</Button>
          </>
        )}
        <Dialog open={!!next} onClose={() => setNext("")} fullWidth>
          <DialogTitle>{t(actionLabel(next))}</DialogTitle>
          <DialogContent>
          {checkOverdue&&next==="closed"&&<Alert severity="warning" sx={{mt:1}}>{t("Der Abschluss dokumentiert die Bearbeitung, keinen eingegangenen Kontrollruf. Die Fristüberwachung bleibt aktiv. Bei weiterhin überfälligem Kontrollruf wird erneut eine Störung gemeldet.")}</Alert>}
          {["rescued", "false_alarm", "closed"].includes(next) && call && (
            <Alert severity="info" sx={{ mt: 1 }}>
              {t("Mit der Bestätigung werden der Vorgang abgeschlossen und alle zugehörigen Sprachverbindungen beendet.")}
            </Alert>
          )}
            <TextField
              label={t(checkOverdue?"Begründung / durchgeführte Maßnahmen":"Begründung / Befreiungsbestätigung")}
              autoFocus
              fullWidth
              multiline
              minRows={3}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              sx={{ mt: 1 }}
            />
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setNext("")}>{t("Abbrechen")}</Button>
            <Button
              disabled={!reason.trim()}
              variant="contained"
              onClick={() =>
                action(async () => {
                  await post(`/incidents/${identity}/status`, {
                    status: next,
                    reason,
                  });
                  setNext("");
                  setReason("");
                  onClose();
                }, t("Status gespeichert"))
              }
            >
              {t(" Bestätigen ")}</Button>
          </DialogActions>
        </Dialog>
      </Box>
    </Drawer>
  );
}

function CreationDialog({
  kind,
  customers,
  assets,
  onClose,
  action,
}: {
  kind: string;
  customers: Customer[];
  assets: Asset[];
  onClose: () => void;
  action: Action;
}) {
  const [values, setValues] = useState<Record<string, string>>({}),
    [token, setTokenValue] = useState(""),
    [deviceIdentity, setDeviceIdentity] = useState("");
  useEffect(() => {
    setValues({});
    setTokenValue("");
    setDeviceIdentity("");
  }, [kind]);
  const field = (key: string, label: string) => (
    <TextField
      key={key}
      fullWidth
      label={label}
      value={values[key] || ""}
      onChange={(e) => setValues({ ...values, [key]: e.target.value })}
      sx={{ mt: 2 }}
    />
  );
  async function save() {
    await action(async () => {
      if (kind === "customer")
        await post("/customers", {
          name: values.name,
          contact: values.contact || "",
        });
      if (kind === "asset")
        await post("/assets", {
          name: values.name,
          customer_id: values.customer_id,
          building: values.building || "",
          address: values.address || "",
          rescue_instructions: values.rescue_instructions || "",
          floors: {},
        });
      if (kind === "device") {
        const result = await post<{ id: string; device_token_once: string }>("/devices", {
          name: values.name,
          asset_id: values.asset_id,
          kind: values.kind || "elena",
          p100_id: values.p100_id || null,
          sip_endpoint: (values.kind || "elena") === "elena" && values.voice_connection !== "manual" ? null : values.sip_endpoint || null,
          voice_connection: (values.kind || "elena") === "elena" && values.voice_connection !== "manual" ? "elena_internet" : "manual",
        });
        setTokenValue(result.device_token_once);
        setDeviceIdentity(result.id);
        return;
      }
      onClose();
    }, t("Datensatz angelegt"));
  }
  return (
    <Dialog open={!!kind} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>
        {token
          ? t("Gerätezugang einmalig sichern")
          : {
              customer: t("Kunde hinzufügen"),
              asset: t("Anlage hinzufügen"),
              device: t("Gerät registrieren"),
            }[kind]}
      </DialogTitle>
      <DialogContent>
        {token ? (
          <>
            <Alert severity="warning">
              {t(" Diesen Gerätezugang einmalig speichern und im lokalen Konfigurationsprogramm importieren. ELENA über Internet benötigt keine VPN-Einrichtung und keine Portfreigaben am Standort. ")}</Alert>
            <TextField fullWidth label={t("Geräte-ID")} value={deviceIdentity} slotProps={{input:{readOnly:true}}} sx={{mt:2}} />
            <TextField
              fullWidth
              multiline
              value={token}
              slotProps={{ input: { readOnly: true } }}
              sx={{ mt: 2 }}
            />
            <Button sx={{mt:2}} onClick={() => {
              const url = URL.createObjectURL(new Blob([JSON.stringify({schema_version:1, device_id:deviceIdentity, device_token:token, elena_host:window.location.hostname, ...((values.kind || "elena") === "elena" && values.voice_connection !== "manual" ? {sip_profile:"elena_cloud",p100_id:values.p100_id} : {})}, null, 2)], {type:"application/json"}));
              const link = document.createElement("a");link.href=url;link.download=`elena-device-${deviceIdentity}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
            }}>{t("Gerätezugang lokal speichern")}</Button>
          </>
        ) : (
          <>
            {field("name", "Name")}
            {kind === "customer" && field("contact", t("Kontakt"))}
            {kind === "asset" && (
              <>
                <FormControl fullWidth sx={{ mt: 2 }}>
                  <InputLabel>{t("Kunde")}</InputLabel>
                  <Select
                    inputProps={{ "aria-label": t("Kunde") }}
                    label={t("Kunde")}
                    value={values.customer_id || ""}
                    onChange={(e) =>
                      setValues({ ...values, customer_id: e.target.value })
                    }
                  >
                    {customers.filter(c=>!c.archived_at).map((c) => (
                      <MenuItem key={c.id} value={c.id}>
                        {c.name}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
                {field("building", t("Gebäude"))}
                {field("address", t("Adresse"))}
                {field("rescue_instructions", t("Befreiungshinweise"))}
              </>
            )}
            {kind === "device" && (
              <>
                <FormControl fullWidth sx={{ mt: 2 }}>
                  <InputLabel>{t("Anlage")}</InputLabel>
                  <Select
                    inputProps={{ "aria-label": t("Anlage") }}
                    label={t("Anlage")}
                    value={values.asset_id || ""}
                    onChange={(e) =>
                      setValues({ ...values, asset_id: e.target.value })
                    }
                  >
                    {assets.map((a) => (
                      <MenuItem key={a.id} value={a.id}>
                        {a.name}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
                <FormControl fullWidth sx={{ mt: 2 }}>
                  <InputLabel>{t("Gerätetyp")}</InputLabel>
                  <Select
                    inputProps={{ "aria-label": t("Gerätetyp") }}
                    label={t("Gerätetyp")}
                    value={values.kind || "elena"}
                    onChange={(e) =>
                      setValues({ ...values, kind: e.target.value })
                    }
                  >
                    <MenuItem value="elena">ELENA</MenuItem>
                    <MenuItem value="pico">{t("Pico-Simulator")}</MenuItem>
                    <MenuItem value="logger">{t("Datenlogger")}</MenuItem>
                  </Select>
                </FormControl>
                {field("p100_id", t("P100-Kennung (8 Ziffern, optional)"))}
                {(values.kind || "elena") === "elena" && (
                  <FormControl fullWidth sx={{mt:2}}><InputLabel>{t("Sprachverbindung")}</InputLabel>
                    <Select label={t("Sprachverbindung")} value={values.voice_connection || "elena_internet"} onChange={(e)=>setValues({...values,voice_connection:e.target.value})}>
                      <MenuItem value="elena_internet">{t("ELENA über Internet")}</MenuItem>
                      <MenuItem value="manual">{t("Vorhandene SIP-Anbindung")}</MenuItem>
                    </Select>
                  </FormControl>
                )}
                {values.voice_connection === "manual" && field("sip_endpoint", t("Vorhandener SIP-Endpunkt"))}
                {(values.kind || "elena") === "elena" && values.voice_connection !== "manual" && <Alert severity="info" sx={{mt:2}}>{t("Gerätezugang importieren, Internetverbindung herstellen und speichern. Sprache und P100 werden verschlüsselt zur Webzentrale übertragen. Eine achtstellige P100-Kennung ist erforderlich.")}</Alert>}
                <Typography variant="body2" sx={{mt:2}}>
                  {t(" Bei Pico-Simulatoren und Datenloggern ist die Kontrollrufüberwachung zunächst deaktiviert. Sie lässt sich auf der Gerätekarte einschalten, wenn das Gerät echte Kontrollrufe liefert. ")}</Typography>
              </>
            )}
          </>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>{token ? t("Schließen") : t("Abbrechen")}</Button>
        {!token && (
          <Button variant="contained" disabled={!values.name} onClick={save}>
            {t(" Anlegen ")}</Button>
        )}
      </DialogActions>
    </Dialog>
  );
}

interface AdministrationData {
  memberships: {
    id: string;
    subject: string;
    role: string;
    display_name: string;
    language: Language;
    customer_id?: string;
    service_org_id?: string;
  }[];
  service_organizations: { id: string; name: string }[];
  grants: {
    id: string;
    asset_id: string;
    service_org_id: string;
    expires_at?: string;
  }[];
}
function Administration({
  assets,
  customers,
  action,
  onError,
}: {
  assets: Asset[];
  customers: Customer[];
  action: Action;
  onError: (x: string) => void;
}) {
  const data = useQuery({
      queryKey: ["administration"],
      queryFn: () => api<AdministrationData>("/administration"),
    }),
    [mode, setMode] = useState(""),
    [v, setV] = useState<Record<string, string>>({});
  const input = (key: string, label: string) => (
    <TextField
      fullWidth
      label={label}
      value={v[key] || ""}
      onChange={(e) => setV({ ...v, [key]: e.target.value })}
      sx={{ mt: 2 }}
    />
  );
  const select = (
    key: string,
    label: string,
    options: { id: string; name: string }[],
  ) => (
    <FormControl fullWidth sx={{ mt: 2 }}>
      <InputLabel>{label}</InputLabel>
      <Select
        inputProps={{ "aria-label": label }}
        label={label}
        value={v[key] || (key === "language" ? data.data?.memberships.find(member => member.subject === v.subject)?.language || "de" : "")}
        onChange={(e) => setV({ ...v, [key]: e.target.value })}
      >
        {options.map((x) => (
          <MenuItem key={x.id} value={x.id}>
            {x.name}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  );
  async function save() {
    await action(async () => {
      if (mode === "organization")
        await post("/service-organizations", { name: v.name });
      if (mode === "member")
        await post("/memberships", {
          subject: v.subject,
          role: v.role,
          display_name: v.name || "",
          language: v.language || (data.data?.memberships.some(member => member.subject === v.subject) ? undefined : "de"),
          customer_id: v.role?.startsWith("customer_") ? v.customer_id : null,
          service_org_id: ["technician", "service_manager"].includes(v.role)
            ? v.service_org_id
            : null,
        });
      if (mode === "grant")
        await post("/service-grants", {
          asset_id: v.asset_id,
          service_org_id: v.service_org_id,
          expires_at: v.expires_at
            ? new Date(v.expires_at).toISOString()
            : null,
        });
      setMode("");
    }, t("Zugriff gespeichert"));
  }
  return (
    <>
      {data.error && <Alert severity="error">{t(data.error.message)}</Alert>}
      <Panel
        title={t("Benutzerberechtigungen")}
        subtitle={t("Anmeldung über Keycloak; Anlagenrechte werden hier vergeben")}
        action={
          <Button
            startIcon={<Add />}
            onClick={() => {
              setV({ role: "customer_reader" });
              setMode("member");
            }}
          >
            {t(" Berechtigung hinzufügen ")}</Button>
        }
      >
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>{t("Person / OIDC-Kennung")}</TableCell>
                <TableCell>{t("Rolle")}</TableCell>
                <TableCell>{t("Sprache")}</TableCell>
                <TableCell>{t("Kundenbereich")}</TableCell>
                <TableCell />
              </TableRow>
            </TableHead>
            <TableBody>
              {data.data?.memberships.map((x) => (
                <TableRow key={x.id}>
                  <TableCell>
                    {x.display_name || x.subject}
                    <Typography
                      variant="caption"
                      display="block"
                      color="text.secondary"
                    >
                      {x.subject}
                    </Typography>
                  </TableCell>
                  <TableCell>{roleLabel(x.role)}</TableCell>
                  <TableCell>
                    <LanguageSelect compact={false} value={x.language || "de"} label={t("Sprache für ") + (x.display_name || x.subject)} onChange={(next) => action(async () => {
                      await api("/administration/users/" + encodeURIComponent(x.subject) + "/preferences", { method: "PATCH", body: JSON.stringify({ language: next }) });
                    }, t("Sprache gespeichert"))} />
                  </TableCell>
                  <TableCell>
                    {customers.find((c) => c.id === x.customer_id)?.name ||
                      data.data.service_organizations.find(
                        (o) => o.id === x.service_org_id,
                      )?.name ||
                      t("Betreiber")}
                  </TableCell>
                  <TableCell>
                    <Button
                      color="error"
                      size="small"
                      onClick={() =>
                        action(
                          () =>
                            api("/memberships/" + x.id, { method: "DELETE" }),
                          t("Berechtigung entzogen"),
                        )
                      }
                    >
                      {t(" Entziehen ")}</Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Panel>
      <Panel
        title={t("Serviceunternehmen & Freigaben")}
        subtitle={t("Anlagenzugriff auch über mehrere Kunden hinweg")}
        action={
          <Stack direction="row">
            <Button
              onClick={() => {
                setV({});
                setMode("organization");
              }}
            >
              {t(" Servicefirma anlegen ")}</Button>
            <Button
              startIcon={<Add />}
              onClick={() => {
                setV({});
                setMode("grant");
              }}
            >
              {t(" Anlage freigeben ")}</Button>
          </Stack>
        }
      >
        {data.data?.grants.map((g) => (
          <Box className="device-row" key={g.id}>
            <Box flex={1}>
              <Typography variant="body2" fontWeight={600}>
                {assets.find((a) => a.id === g.asset_id)?.name}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {
                  data.data?.service_organizations.find(
                    (o) => o.id === g.service_org_id,
                  )?.name
                }{" "}
                ·{" "}
                {g.expires_at ? t("bis ") + fmt(g.expires_at) : t("ohne Ablaufdatum")}
              </Typography>
            </Box>
            <Button
              color="error"
              onClick={() =>
                action(
                  () => api("/service-grants/" + g.id, { method: "DELETE" }),
                  t("Freigabe entzogen"),
                )
              }
            >
              {t(" Entziehen ")}</Button>
          </Box>
        ))}
        {!data.data?.grants.length && (
          <Empty>{t("Noch keine Anlagenfreigaben eingerichtet.")}</Empty>
        )}
      </Panel>
      <Dialog open={!!mode} onClose={() => setMode("")} fullWidth>
        <DialogTitle>
          {
            {
              member: t("Berechtigung hinzufügen"),
              organization: t("Serviceunternehmen anlegen"),
              grant: t("Anlage freigeben"),
            }[mode]
          }
        </DialogTitle>
        <DialogContent>
          {mode === "organization" && input("name", t("Firmenname"))}
          {mode === "member" && (
            <>
              {input("subject", t("Keycloak Benutzer-ID (sub)"))}
              {input("name", t("Anzeigename"))}
              {select("language", t("Voreingestellte Sprache"), [{ id: "de", name: "Deutsch" }, { id: "en", name: "English" }])}
              {select(
                "role",
                t("Rolle"),
                [
                  "operator_admin",
                  "dispatcher",
                  "sales",
                  "service_manager",
                  "technician",
                  "customer_admin",
                  "customer_reader",
                ].map((id) => ({ id, name: roleLabel(id) })),
              )}
              {v.role?.startsWith("customer_") &&
                select("customer_id", t("Kunde"), customers)}
              {["technician", "service_manager"].includes(v.role) &&
                select(
                  "service_org_id",
                  t("Serviceunternehmen"),
                  data.data?.service_organizations || [],
                )}
            </>
          )}
          {mode === "grant" && (
            <>
              {select(
                "service_org_id",
                t("Serviceunternehmen"),
                data.data?.service_organizations || [],
              )}
              {select("asset_id", t("Anlage"), assets)}
              {input("expires_at", t("Ablaufdatum optional (ISO 8601)"))}
            </>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setMode("")}>{t("Abbrechen")}</Button>
          <Button
            variant="contained"
            onClick={() => save().catch((e) => onError(e.message))}
          >
            {t(" Speichern ")}</Button>
        </DialogActions>
      </Dialog>
    </>
  );
}
