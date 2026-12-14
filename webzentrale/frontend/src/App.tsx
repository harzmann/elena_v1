import { useEffect, useRef, useState, type ReactNode } from "react";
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
import Phone from "./Phone";
import ServiceNumbers from "./ServiceNumbers";
import SipConnections from "./SipConnections";
import LegalNotice from "./LegalNotice";

const statusNames: Record<string, string> = {
  new: "Neu",
  assigned: "Übernommen",
  speaking: "Im Gespräch",
  intervention: "Intervention",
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
  identifying: "Identifikation",
  ended: "Beendet",
  interrupted: "Unterbrochen",
  completed: "Erledigt",
};
const fmt = (value?: string) =>
  value
    ? new Intl.DateTimeFormat("de-DE", {
        dateStyle: "short",
        timeStyle: "short",
        timeZone: "Europe/Berlin",
      }).format(new Date(value))
    : "–";
const num = (value: number) =>
  new Intl.NumberFormat("de-DE", { maximumFractionDigits: 1 }).format(value);
const technicalRoles = [
  "operator_admin",
  "dispatcher",
  "service_manager",
  "technician",
];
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
      label={statusNames[value] || value}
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
function Bars({ values }: { values: Record<string, number> }) {
  const hours = Array.from({ length: 24 }, () => 0);
  for (const [date, value] of Object.entries(values)) {
    const hour = Number(
      new Intl.DateTimeFormat("de-DE", {
        hour: "numeric",
        hourCycle: "h23",
        timeZone: "Europe/Berlin",
      })
        .formatToParts(new Date(date))
        .find((p) => p.type === "hour")?.value,
    );
    hours[hour] += value;
  }
  const max = Math.max(1, ...hours);
  return (
    <Box className="chart">
      <Box className="chart-bars">
        {hours.map((value, hour) => (
          <Tooltip
            key={hour}
            title={`${hour}:00–${hour + 1}:00 · ${num(value)} Fahrten`}
          >
            <Box className="bar-slot">
              <Box
                className="bar"
                style={{ height: Math.max(value ? 4 : 1, (value / max) * 140) }}
              />
              <span>{hour % 4 === 0 ? String(hour).padStart(2, "0") : ""}</span>
            </Box>
          </Tooltip>
        ))}
      </Box>
      <Stack direction="row" justifyContent="space-between">
        <Typography variant="caption" color="text.secondary">
          Tageszeit · Europe/Berlin
        </Typography>
        <Typography variant="caption" color="text.secondary">
          Fahrten nach Tagesstunde
        </Typography>
      </Stack>
    </Box>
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
      <Box className="login-art">
        <div className="login-logo-panel"><img src="/elena-logo.png" alt="ELENA · Elevator Network Assistent" /></div>
        <Typography variant="h3">Jede Verbindung zählt.</Typography>
        <Typography>
          Notruf, Anlagenzustand und Nutzung.
          <br />
          Ein gemeinsamer Überblick für dein Team.
        </Typography>
        <Label>ELENA · Elevator Network Assistent</Label>
      </Box>
      <Box className="login-form">
        <img className="login-mobile-logo" src="/elena-logo.png" alt="ELENA · Elevator Network Assistent" />
        <Chip label="PILOT" size="small" variant="outlined" />
        <Typography variant="h4" mt={3}>
          Willkommen in der Zentrale
        </Typography>
        <Typography color="text.secondary" mt={1} mb={4}>
          Melde dich für deinen freigegebenen Anlagenbereich an.
        </Typography>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}
        {config.dev_auth ? (
          <>
            <TextField
              fullWidth
              label="Lokales Entwicklungspasswort"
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
              {busy ? "Anmeldung läuft …" : "Entwicklungsumgebung öffnen"}
            </Button>
          </>
        ) : (
          <Button
            fullWidth
            variant="contained"
            size="large"
            onClick={() => login()}
          >
            Sicher anmelden
          </Button>
        )}
        <Typography
          variant="caption"
          color="text.secondary"
          display="block"
          mt={4}
        >
          Pilotumgebung · Noch keine Freigabe als alleinige produktive
          Notrufzentrale.
        </Typography>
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
        if (!r.ok) throw new Error("Backend nicht erreichbar");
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
        <Alert severity="error">{bootError}</Alert>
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
  const [asset, setAsset] = useState<Asset>(),
    [incident, setIncident] = useState<string>(),
    [dialog, setDialog] = useState("");
  const me = useQuery({ queryKey: ["me"], queryFn: () => api<Me>("/me") });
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
  const data = analytics.data,
    online = visibleDevices.filter((d) => d.online).length,
    overdue = visibleDevices.filter((d) => d.check_overdue).length;
  const reportAssets = data?.assets || [];
  const refresh = () => qc.invalidateQueries();
  async function action(run: () => Promise<unknown>, message = "Gespeichert") {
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
      "Deine Zentrale im Überblick",
      "Notrufe, Anlagen und Nutzung an einem Ort.",
    ],
    assets: ["Anlagenpark", "Alle freigegebenen Aufzüge und Datenlogger."],
    service: [
      "Service & Diagnose",
      "Zustände verstehen und Maßnahmen vorbereiten.",
    ],
    usage: [
      "Nutzung & Auslastung",
      "Fahrten, Haltestellen und Lastprofile deiner Anlagen.",
    ],
    sales: [
      "Vertrieb & Potenziale",
      "Nachvollziehbare Hinweise für das nächste Kundengespräch.",
    ],
    customers: ["Kunden", "Ansprechpartner und zugeordnete Anlagen."],
    admin: ["Administration", "Zugriffe und Anlagenfreigaben verwalten."],
  };
  const nav = [
    {
      id: "overview",
      label: tech ? "Leitstand" : "Übersicht",
      icon: <DashboardOutlined />,
    },
    { id: "assets", label: "Anlagenpark", icon: <ElevatorOutlined /> },
    ...(tech
      ? [
          {
            id: "service",
            label: "Service & Diagnose",
            icon: <BuildOutlined />,
          },
        ]
      : []),
    { id: "usage", label: "Nutzung & Auslastung", icon: <Timeline /> },
    ...(me.data?.roles.some((x) => ["sales", "operator_admin"].includes(x))
      ? [
          {
            id: "sales",
            label: "Vertrieb & Potenziale",
            icon: <InsightsOutlined />,
          },
        ]
      : []),
    { id: "customers", label: "Kunden", icon: <Apartment /> },
    ...(admin
      ? [{ id: "admin", label: "Administration", icon: <SecurityOutlined /> }]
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
            Webzentrale
          </Typography>
          <Typography fontSize={10} color="#a0b0bb" letterSpacing={2}>
            PILOT
          </Typography>
        </Box>
      </Stack>
      <Box className="workspace-badge">
        <span className="live-dot" />
        <Box>
          <Typography fontSize={12} fontWeight={600}>
            Pilotzentrale
          </Typography>
          <Typography fontSize={10} color="#8fa6b6">
            {config.max_devices} Geräte · {config.max_customers} Kunden
          </Typography>
        </Box>
        <Chip label="PILOT" size="small" />
      </Box>
      <Label>ARBEITSBEREICH</Label>
      <Box component="nav" mt={1}>
        {nav.map((n) => (
          <button
            key={n.id}
            aria-label={n.label}
            className={"nav-button " + (page === n.id ? "active" : "")}
            onClick={() => {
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
          <span>Copyright & Lizenz</span>
        </button>
      </Box>
      <Box className="sidebar-bottom">
        <Box className="connection">
          <span className={"live-dot " + (!live ? "offline" : "")} />
          <Typography fontSize={11}>
            {live ? "Liveverbindung aktiv" : "Verbindung wird aufgebaut"}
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
              {me.data?.display_name || "Anmeldung"}
            </Typography>
            <Typography fontSize={10} color="#90a5b4">
              {admin
                ? "Administration"
                : dispatcher
                  ? "Disposition"
                  : "Portalzugang"}
            </Typography>
          </Box>
          <IconButton
            size="small"
            sx={{ color: "#a9bdca" }}
            aria-label="Abmelden"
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
        <Alert severity="error">{me.error.message}</Alert>
        <Button onClick={() => logout()}>Abmelden</Button>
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
              aria-label="Menü öffnen"
            >
              <Menu />
            </IconButton>
            <Typography variant="body2" color="text.secondary">
              Arbeitsbereich
            </Typography>
            <ChevronRight sx={{ fontSize: 16, color: "#a2afb7" }} />
            <Typography variant="body2">
              {nav.find((n) => n.id === page)?.label}
            </Typography>
          </Stack>
          <Stack direction="row" alignItems="center" spacing={2}>
            {dispatcher && <Phone onError={setError} />}
            <Chip
              className="pilot-chip"
              size="small"
              label="Pilotbetrieb"
              sx={{ bgcolor: "#fff4db", color: "#9b6b16" }}
            />
            <Tooltip title="Aktive Vorgänge">
              <IconButton
                onClick={() => setPage("overview")}
                aria-label="Aktive Vorgänge"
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
                {new Intl.DateTimeFormat("de-DE", {
                  day: "numeric",
                  month: "long",
                  year: "numeric",
                }).format(new Date())}
              </Typography>
              <IconButton
                aria-label="Daten aktualisieren"
                onClick={() => refresh()}
              >
                <Sync fontSize="small" />
              </IconButton>
            </Stack>
          </Stack>
          {operations.data?.disk_warning && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              Speicherreserve knapp. Aufbewahrung und Speicherbelegung
              prüfen.
            </Alert>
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
                {(e as Error).message}
              </Alert>
            ))}
          <Stack
            className="filterbar"
            direction={{ xs: "column", sm: "row" }}
            spacing={1.5}
            mb={3}
          >
            <FormControl size="small" sx={{ minWidth: 230 }}>
              <InputLabel>Kundenbereich</InputLabel>
              <Select
                inputProps={{ "aria-label": "Kundenbereich" }}
                label="Kundenbereich"
                value={customer}
                onChange={(e) => setCustomer(e.target.value)}
              >
                <MenuItem value="">Alle freigegebenen Kunden</MenuItem>
                {customers.data?.map((c) => (
                  <MenuItem key={c.id} value={c.id}>
                    {c.name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              size="small"
              placeholder="Anlage oder Standort suchen …"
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
            <FormControl size="small" sx={{ minWidth: 160 }}>
              <InputLabel>Zeitraum</InputLabel>
              <Select
                inputProps={{ "aria-label": "Zeitraum" }}
                label="Zeitraum"
                value={days}
                onChange={(e) => setDays(Number(e.target.value))}
              >
                <MenuItem value={1}>Letzte 24 Stunden</MenuItem>
                <MenuItem value={7}>Letzte 7 Tage</MenuItem>
                <MenuItem value={30}>Letzte 30 Tage</MenuItem>
                <MenuItem value={365}>Letzte 12 Monate</MenuItem>
              </Select>
            </FormControl>
          </Stack>
          {page === "overview" && (
            <>
              <Box className="metrics-grid">
                <Metric
                  label={tech ? "Aktive Vorgänge" : "Freigegebene Anlagen"}
                  value={tech ? activeIncidents.length : visibleAssets.length}
                  detail={
                    tech
                      ? "Offene Alarme und Servicemeldungen"
                      : "In deinem Kundenbereich"
                  }
                  icon={tech ? <SupportAgent /> : <ElevatorOutlined />}
                  tone={activeIncidents.length ? "red" : "green"}
                />
                <Metric
                  label="Geräte erreichbar"
                  value={
                    <>
                      {online}
                      <small> / {visibleDevices.length}</small>
                    </>
                  }
                  detail="Telemetrie innerhalb von drei Minuten"
                  icon={<GraphicEq />}
                />
                <Metric
                  label="Kontrollrufe überfällig"
                  value={overdue}
                  detail={
                    overdue
                      ? "Überwachung erfordert Aufmerksamkeit"
                      : "Keine überschrittenen Kontrollruffristen"
                  }
                  icon={<ShieldOutlined />}
                  tone={overdue ? "amber" : "green"}
                />
                <Metric
                  label="Erfasste Fahrten"
                  value={num(data?.trips || 0)}
                  detail={`Im gewählten Zeitraum · ${days} Tage`}
                  icon={<Timeline />}
                />
              </Box>
              <Box className="overview-grid">
                <Panel
                  title={
                    tech ? "Vorgänge mit Handlungsbedarf" : "Deine Anlagen"
                  }
                  subtitle={
                    tech
                      ? "Notrufe und technische Meldungen"
                      : "Freigegebene Standorte"
                  }
                  action={
                    <Chip
                      size="small"
                      label={
                        tech
                          ? `${activeIncidents.length} offen`
                          : `${visibleAssets.length} Anlagen`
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
                                ?.address || "Identifikation prüfen"}{" "}
                              · {fmt(i.created_at)}
                            </Typography>
                          </Box>
                          <Status value={i.status} />
                          <ChevronRight fontSize="small" />
                        </Box>
                      ))
                    ) : (
                      <Empty>Alle Vorgänge sind bearbeitet.</Empty>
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
                <Panel
                  title="Nutzung im Tagesverlauf"
                  subtitle="Fahrten über alle ausgewählten Anlagen"
                  action={
                    <Chip
                      size="small"
                      label={`${days} Tage`}
                      variant="outlined"
                    />
                  }
                >
                  <Bars values={data?.by_hour || {}} />
                </Panel>
              </Box>
              <AssetTable
                assets={visibleAssets.slice(0, 5)}
                devices={allDevices}
                reports={reportAssets}
                onSelect={setAsset}
                heading="Anlagen im Blick"
                action={
                  <Button
                    size="small"
                    endIcon={<ArrowForward />}
                    onClick={() => setPage("assets")}
                  >
                    Alle Anlagen
                  </Button>
                }
              />
              {tech && (
                <Panel
                  title="Anrufhistorie"
                  subtitle="Notruf, Kontrollruf, Serviceanruf und Rückruf"
                >
                  <TableContainer>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>Zeitpunkt</TableCell>
                          <TableCell>Gerät</TableCell>
                          <TableCell>Art</TableCell>
                          <TableCell>Status</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {calls.data?.slice(0, 8).map((c) => (
                          <TableRow key={c.id}>
                            <TableCell>{fmt(c.created_at)}</TableCell>
                            <TableCell>
                              {allDevices.find((d) => d.id === c.device_id)
                                ?.name || (c.kind === "service" ? `${c.service_name} · ${c.caller_number || "Anonym"} → ${c.called_number}` : "Unbekannt")}
                            </TableCell>
                            <TableCell>
                              {{
                                service: "Serviceanruf",
                                alarm: "Notruf",
                                check: "Kontrollruf",
                                fault: "Störung",
                                outgoing: "Rückruf",
                                unknown: "Unbekannt",
                              }[c.kind] || c.kind}
                            </TableCell>
                            <TableCell>
                              <Status value={c.state} />
                            </TableCell>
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
              <Stack direction="row" justifyContent="space-between" mb={2}>
                <Typography variant="body2" color="text.secondary">
                  {visibleAssets.length} Anlagen · {visibleDevices.length}{" "}
                  Geräte
                </Typography>
                <Stack direction="row" spacing={1}>
                  {admin && (
                    <Button
                      variant="outlined"
                      startIcon={<Add />}
                      onClick={() => setDialog("device")}
                    >
                      Gerät registrieren
                    </Button>
                  )}
                  {(admin || me.data?.roles.includes("customer_admin")) && (
                    <Button
                      variant="contained"
                      startIcon={<Add />}
                      onClick={() => setDialog("asset")}
                    >
                      Anlage hinzufügen
                    </Button>
                  )}
                </Stack>
              </Stack>
              <AssetTable
                assets={visibleAssets}
                devices={allDevices}
                reports={reportAssets}
                onSelect={setAsset}
                heading="Anlagenverzeichnis"
              />
            </>
          )}
          {page === "service" && (
            <>
              <Box className="metrics-grid">
                <Metric
                  label="Geräte erreichbar"
                  value={online}
                  detail={`${visibleDevices.length - online} ohne aktuelle Telemetrie`}
                  icon={<GraphicEq />}
                />
                <Metric
                  label="Kontrollrufe"
                  value={overdue}
                  detail="Überfällige Prüfverbindungen"
                  icon={<ShieldOutlined />}
                  tone={overdue ? "amber" : "green"}
                />
                <Metric
                  label="Störungsmessungen"
                  value={reportAssets.reduce((n, a) => n + a.fault_samples, 0)}
                  detail="Messungen, keine Anzahl einzelner Fehler"
                  icon={<ErrorOutline />}
                  tone="amber"
                />
                <Metric
                  label="Datenabdeckung"
                  value={`${num(reportAssets.length ? reportAssets.reduce((n, a) => n + a.coverage_pct, 0) / reportAssets.length : 0)} %`}
                  detail="Anteil durch Messintervalle belegter Zeit"
                  icon={<Timeline />}
                />
              </Box>
              <Panel
                title="Gerätezustand"
                subtitle="Telemetrie und Kontrollrufe werden unabhängig überwacht"
              >
                {visibleDevices.map((d) => (
                  <Box key={d.id} className="device-row">
                    <Box
                      className={"device-icon " + (!d.online ? "muted" : "")}
                    >
                      <ElevatorOutlined />
                    </Box>
                    <Box flex={1}>
                      <Typography fontWeight={600} variant="body2">
                        {d.name}
                      </Typography>
                      <Typography color="text.secondary" variant="caption">
                        {allAssets.find((a) => a.id === d.asset_id)?.name}
                        <br />
                        Letzter Kontrollruf: {fmt(d.last_check)}
                      </Typography>
                    </Box>
                    <Chip
                      size="small"
                      label={d.online ? "Telemetrie aktuell" : "Daten fehlen"}
                      color={d.online ? "success" : "default"}
                      variant="outlined"
                    />
                    {d.check_overdue && (
                      <Chip
                        size="small"
                        label="Kontrollruf überfällig"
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
                      Diagnose
                    </Button>
                  </Box>
                ))}
              </Panel>
            </>
          )}
          {page === "usage" && (
            <>
              <Stack direction="row" justifyContent="space-between" mb={2}>
                <Box>
                  <Typography variant="h6">Nutzungsbericht</Typography>
                  <Typography variant="caption" color="text.secondary">
                    Messwerte mit Quellen- und Qualitätsangaben
                  </Typography>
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
                          "Bericht exportiert",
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
                  label="Fahrten"
                  value={num(data?.trips || 0)}
                  detail="Aus plausiblen Zähleränderungen"
                  icon={<Timeline />}
                />
                <Metric
                  label="Messungen"
                  value={num(data?.samples || 0)}
                  detail="Im gewählten Auswertungszeitraum"
                  icon={<GraphicEq />}
                />
                <Metric
                  label="Anlagen"
                  value={reportAssets.length}
                  detail="Mit freigegebenem Zugriff"
                  icon={<ElevatorOutlined />}
                />
                <Metric
                  label="Simulationsmessungen"
                  value={num(data?.quality.simulated || 0)}
                  detail="Als Simulation gekennzeichnet"
                  icon={<InsightsOutlined />}
                />
              </Box>
              <Box className="overview-grid">
                <Panel
                  title="Zeitliche Nutzung"
                  subtitle="Fahrten nach Tagesstunde"
                >
                  <Bars values={data?.by_hour || {}} />
                </Panel>
                <Panel
                  title="Haltestellen"
                  subtitle="Zuordenbare Fahrtenankünfte"
                >
                  <Box p={2.5}>
                    {Object.entries(data?.floor_arrivals || {}).map(
                      ([floor, count]) => (
                        <Box key={floor} mb={1.5}>
                          <Stack direction="row" justifyContent="space-between">
                            <Typography variant="body2">
                              Haltestelle {floor}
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
                heading="Nutzung je Anlage"
              />
              <Alert severity="info">
                {data?.limitations.join(" · ") ||
                  "Noch keine Messdaten verfügbar."}
              </Alert>
              <Box mt={2}>
                <Label>Datenqualität und Quellen</Label>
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
                    <Chip key={k} label={"Quelle: " + k} size="small" />
                  ))}
                </Stack>
              </Box>
            </>
          )}
          {page === "sales" && (
            <>
              <Alert severity="info" sx={{ mb: 3 }}>
                Hinweise basieren auf technischen Regeln und dokumentierten
                Messungen. Sie sind keine Ausfallprognose und enthalten keine
                Gesprächsinhalte.
              </Alert>
              {data?.opportunities.length ? (
                data.opportunities.map((o) => (
                  <Panel
                    key={o.asset_id}
                    title={o.name}
                    subtitle={
                      customers.data?.find(
                        (c) =>
                          c.id ===
                          allAssets.find((a) => a.id === o.asset_id)
                            ?.customer_id,
                      )?.name
                    }
                    action={
                      <Button
                        endIcon={<ArrowOutward />}
                        onClick={() =>
                          setAsset(allAssets.find((a) => a.id === o.asset_id))
                        }
                      >
                        Anlage ansehen
                      </Button>
                    }
                  >
                    <Box px={2.5} pb={2.5}>
                      {o.reasons.map((reason) => (
                        <Stack key={reason} direction="row" gap={1} mb={1}>
                          <CheckCircleOutline
                            color="primary"
                            fontSize="small"
                          />
                          <Typography variant="body2">{reason}</Typography>
                        </Stack>
                      ))}
                      <Typography variant="caption" color="text.secondary">
                        {o.basis} · Zeitraum: {days} Tage
                      </Typography>
                    </Box>
                  </Panel>
                ))
              ) : (
                <Panel title="Keine aktuellen Bedarfshinweise">
                  <Empty>
                    Im gewählten Zeitraum wurden keine Hinweise aus den
                    hinterlegten Regeln abgeleitet.
                  </Empty>
                </Panel>
              )}
            </>
          )}
          {page === "customers" && (
            <>
              <Stack direction="row" justifyContent="space-between" mb={2}>
                <Typography variant="body2" color="text.secondary">
                  {customers.data?.length || 0} von maximal{" "}
                  {config.max_customers} Kunden
                </Typography>
                {admin && (
                  <Button
                    variant="contained"
                    startIcon={<Add />}
                    onClick={() => setDialog("customer")}
                  >
                    Kunde hinzufügen
                  </Button>
                )}
              </Stack>
              <Box className="customer-grid">
                {customers.data
                  ?.filter((c) => !customer || c.id === customer)
                  .map((c) => (
                    <Panel
                      key={c.id}
                      title={c.name}
                      subtitle="Kundenbereich"
                      action={<Apartment color="primary" />}
                    >
                      <Box px={2.5} pb={2.5}>
                        <Typography
                          variant="body2"
                          color="text.secondary"
                          mb={2}
                        >
                          {c.contact || "Kein Ansprechpartner hinterlegt"}
                        </Typography>
                        <Chip
                          label={`${allAssets.filter((a) => a.customer_id === c.id).length} Anlagen`}
                          size="small"
                        />
                        <Button
                          fullWidth
                          sx={{ mt: 2 }}
                          endIcon={<ArrowForward />}
                          onClick={() => {
                            setCustomer(c.id);
                            setPage("assets");
                          }}
                        >
                          Anlagen anzeigen
                        </Button>
                      </Box>
                    </Panel>
                  ))}
              </Box>
            </>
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
              Pilot · Keine automatische Sprach- oder Videoaufzeichnung
            </span>
          </footer>
        </main>
      </Box>
      <Snackbar
        open={!!error}
        autoHideDuration={10000}
        onClose={() => setError("")}
      >
        <Alert severity="error" onClose={() => setError("")}>
          {error}
        </Alert>
      </Snackbar>
      <Snackbar
        open={!!success}
        autoHideDuration={3500}
        onClose={() => setSuccess("")}
      >
        <Alert severity="success">{success}</Alert>
      </Snackbar>
      <AssetDrawer
        asset={asset}
        devices={allDevices}
        report={reportAssets.find((r) => r.asset_id === asset?.id)}
        tech={!!tech}
        dispatcher={!!dispatcher}
        administrator={!!admin}
        onClose={() => setAsset(undefined)}
        action={action}
      />
      <IncidentDrawer
        identity={incident}
        assets={allAssets}
        devices={allDevices}
        dispatcher={!!dispatcher}
        onClose={() => setIncident(undefined)}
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
              <TableCell>Anlage / Standort</TableCell>
              <TableCell>Status</TableCell>
              <TableCell align="right">Fahrten</TableCell>
              <TableCell align="right">Last Ø</TableCell>
              <TableCell align="right">Abdeckung</TableCell>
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
                          ? "Kontrollruf prüfen"
                          : ok
                            ? "Telemetrie aktuell"
                            : ds.length
                              ? "Daten fehlen"
                              : "Kein Gerät"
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
      {!assets.length && <Empty>Noch keine Anlagen in diesem Bereich.</Empty>}
    </Panel>
  );
}

type Action = (run: () => Promise<unknown>, message?: string) => Promise<void>;
function AssetDrawer({
  asset,
  devices,
  report,
  tech,
  dispatcher,
  administrator,
  onClose,
  action,
}: {
  asset?: Asset;
  devices: Device[];
  report?: AssetReport;
  tech: boolean;
  dispatcher: boolean;
  administrator: boolean;
  onClose: () => void;
  action: Action;
}) {
  return (
    <Drawer anchor="right" open={!!asset} onClose={onClose}>
      <Box className="detail-drawer">
        <Stack
          direction="row"
          justifyContent="space-between"
          alignItems="center"
        >
          <Label>ANLAGENKARTE</Label>
          <IconButton onClick={onClose} aria-label="Anlagenkarte schließen">
            <Close />
          </IconButton>
        </Stack>
        <Typography variant="h5" mt={1}>
          {asset?.name}
        </Typography>
        <Typography color="text.secondary" variant="body2" mt={1}>
          {asset?.address}
        </Typography>
        <Divider sx={{ my: 3 }} />
        <Stack direction="row" spacing={3} mb={3}>
          <Box>
            <Label>Fahrten</Label>
            <Typography variant="h5">{num(report?.trips || 0)}</Typography>
          </Box>
          <Box>
            <Label>Last Ø</Label>
            <Typography variant="h5">
              {report?.average_load_pct != null
                ? num(report.average_load_pct) + " %"
                : "–"}
            </Typography>
          </Box>
          <Box>
            <Label>Abdeckung</Label>
            <Typography variant="h5">
              {num(report?.coverage_pct || 0)} %
            </Typography>
          </Box>
        </Stack>
        {asset?.rated_load_kg && (
          <Typography variant="body2" color="text.secondary" mb={2}>
            Nennlast: {asset.rated_load_kg} kg · Baujahr:{" "}
            {asset.commissioned_year || "unbekannt"}
          </Typography>
        )}
        {tech && (
          <>
            <Typography variant="h6" mb={1}>
              Befreiung & Ansprechpartner
            </Typography>
            <Alert severity="info" sx={{ mb: 2, whiteSpace: "pre-wrap" }}>
              {asset?.rescue_instructions ||
                "Keine Befreiungsanweisung hinterlegt."}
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
          Geräte & Diagnose
        </Typography>
        {devices
          .filter((d) => d.asset_id === asset?.id)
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
          Messwerte zeigen den zuletzt empfangenen Zustand. Fehlende Daten
          bedeuten keinen nachgewiesenen Stillstand.
        </Typography>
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
        "Konfigurationsauftrag angelegt",
      );
      setConfigure(false);
    } catch (e) {
      setLocalError((e as Error).message);
    }
  }
  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
      <Stack direction="row" justifyContent="space-between" mb={1}>
        <Typography fontWeight={650}>{d.name}</Typography>
        <Chip
          size="small"
          label={d.online ? "Erreichbar" : "Keine aktuellen Daten"}
          color={d.online ? "success" : "default"}
          variant="outlined"
        />
      </Stack>
      <Typography variant="caption" color="text.secondary">
        {d.analytics_primary
          ? "Auswertungsquelle · "
          : "Zusätzliche Diagnosequelle · "}
        {d.kind.toUpperCase()} · Letzte Telemetrie {fmt(d.last_seen)}
        <br />
        {d.check_calls_enabled ? `Kontrollruf fällig: ${fmt(d.check_due_at)}` : "Kontrollrufüberwachung deaktiviert"}
      </Typography>
      {tech && d.kind === "elena" && d.sip_endpoint?.startsWith("internet") && <Typography variant="body2" sx={{mt:1}}>Internettelefonie: {d.voice_online ? "verbunden" : "nicht verbunden"}</Typography>}
      {administrator && d.kind === "elena" && !d.sip_endpoint?.startsWith("internet") && <Button sx={{mt:1}} size="small" onClick={()=>action(()=>post(`/devices/${d.id}/internet-voice`,{}),"Internettelefonie eingerichtet. Im Technikerprogramm ELENA über Internet wählen und vorhandenen Gerätezugang verwenden.")}>Internettelefonie einrichten</Button>}
      {d.latest?.quality?.includes("simulated") && (
        <Alert
          icon={<InsightsOutlined fontSize="small" />}
          severity="info"
          sx={{ mt: 1, fontSize: 12 }}
        >
          Simulierte Messwerte
        </Alert>
      )}
      <Box className="measurements">
        {Object.entries(d.latest?.metrics || {}).map(([key, value]) => (
          <Box key={key}>
            <Typography variant="caption" color="text.secondary">
              {key}
            </Typography>
            <Typography variant="body2">{String(value)}</Typography>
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
                "Diagnose angefordert",
              )
            }
          >
            Diagnose
          </Button>
          {(administrator || !dispatcher) && (
            <Button size="small" onClick={() => setConfigure(true)}>
              Konfigurieren
            </Button>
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
                "Testverbindung angefordert",
              )
            }
          >
            Testverbindung
          </Button>
          {(administrator || !dispatcher) && (
            <Button
              size="small"
              startIcon={<UploadFile />}
              onClick={() => setCsv(true)}
            >
              CSV importieren
            </Button>
          )}
          {administrator && !d.analytics_primary && (
            <Tooltip title="Diese Quelle wird für den gesamten ausgewählten Berichtszeitraum verwendet.">
              <Button
                size="small"
                onClick={() =>
                  action(
                    () => post(`/devices/${d.id}/analytics-primary`),
                    "Auswertungsquelle geändert",
                  )
                }
              >
                Für Auswertungen verwenden
              </Button>
            </Tooltip>
          )}
          {dispatcher && (
            <Button
              size="small"
              onClick={() =>
                action(
                  () => post(`/devices/${d.id}/callback`),
                  "Rückruf wird aufgebaut",
                )
              }
            >
              Rückruf
            </Button>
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
        <DialogTitle>Notrufgerät konfigurieren</DialogTitle>
        <DialogContent>
          <Alert severity="info" sx={{ mb: 2 }}>
            Änderungen werden bestätigt ausgeführt und während eines Notrufs
            zurückgestellt. Keine Fahr- oder Türbefehle.
          </Alert>
          {localError && <Alert severity="error">{localError}</Alert>}
          <TextField
            label="Konfigurationsparameter (JSON)"
            multiline
            minRows={5}
            fullWidth
            value={parameters}
            onChange={(e) => setParameters(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfigure(false)}>Abbrechen</Button>
          <Button variant="contained" onClick={send}>
            Auftrag senden
          </Button>
        </DialogActions>
      </Dialog>
      {administrator && d.kind !== "elena" && (
        <FormControlLabel
          sx={{ ml: 2 }}
          label="Kontrollrufe überwachen"
          control={<Switch checked={d.check_calls_enabled} onChange={(_, enabled) => action(
            () => api(`/devices/${d.id}/check-monitoring`, {method: "PATCH", body: JSON.stringify({enabled})}),
            enabled ? "Kontrollrufüberwachung aktiviert" : "Kontrollrufüberwachung deaktiviert",
          )} />}
        />
      )}
      <Dialog open={csv} onClose={() => setCsv(false)} fullWidth>
        <DialogTitle>Pico-CSV importieren</DialogTitle>
        <DialogContent>
          <Typography variant="body2" mb={2}>
            Eine eindeutige Bootkennung pro zusammengehörigem Simulatorlauf
            verwenden. Wiederholte Importe bleiben ohne Doppelzählung.
          </Typography>
          <TextField
            label="Bootkennung"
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
          <Button onClick={() => setCsv(false)}>Abbrechen</Button>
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
              }, "CSV importiert")
            }
          >
            Importieren
          </Button>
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
  onClose,
  action,
}: {
  identity?: string;
  assets: Asset[];
  devices: Device[];
  dispatcher: boolean;
  onClose: () => void;
  action: Action;
}) {
  const [note, setNote] = useState(""),
    [reason, setReason] = useState(""),
    [next, setNext] = useState(""),
    [target, setTarget] = useState("");
  const detail = useQuery({
      queryKey: ["incident", identity],
      queryFn: () => api<IncidentDetail>("/incidents/" + identity),
      enabled: !!identity,
      refetchInterval: 5000,
    }),
    i = detail.data,
    a = assets.find((a) => a.id === i?.asset_id),
    call = i?.calls.find((c) =>
      ["waiting", "connected", "identifying"].includes(c.state),
    );
  const transitions: Record<string, string[]> = {
    new: ["assigned", "false_alarm"],
    assigned: ["speaking", "intervention", "rescued", "false_alarm"],
    speaking: ["intervention", "rescued", "false_alarm"],
    intervention: ["rescued", "false_alarm"],
    rescued: ["closed"],
  };
  return (
    <Drawer anchor="right" open={!!identity} onClose={onClose}>
      <Box className="detail-drawer">
        <Stack direction="row" justifyContent="space-between">
          <Label>VORGANG</Label>
          <IconButton onClick={onClose} aria-label="Vorgang schließen">
            <Close />
          </IconButton>
        </Stack>
        {detail.error && <Alert severity="error">{detail.error.message}</Alert>}
        {i && (
          <>
            <Stack direction="row" spacing={1} mt={2} mb={2}>
              <Status value={i.status} />
              <Chip label={i.category} size="small" />
            </Stack>
            <Typography variant="h5">{i.title}</Typography>
            <Typography variant="body2" color="text.secondary" mt={1}>
              {fmt(i.created_at)} ·{" "}
              {devices.find((d) => d.id === i.device_id)?.name ||
                "Identifikation offen"}
            </Typography>
            <Divider sx={{ my: 3 }} />
            <Typography variant="h6">
              {a?.name || "Anlage noch nicht identifiziert"}
            </Typography>
            <Typography variant="body2" my={1}>
              {a?.address}
            </Typography>
            <Alert severity="info" sx={{ my: 2, whiteSpace: "pre-wrap" }}>
              {a?.rescue_instructions ||
                "Anlage und Befreiungsanweisung prüfen."}
            </Alert>
            {a?.contacts?.map((c, index) => (
              <Typography key={index} variant="body2">
                {c.name} · {c.phone}
              </Typography>
            ))}
            {dispatcher && (
              <Box my={3}>
                <Typography variant="caption" color="text.secondary">
                  Browsertelefon über die Kopfzeile verbinden.
                </Typography>
                {call && (
                  <Stack direction="row" gap={1} mt={2} flexWrap="wrap">
                    <Button
                      variant="contained"
                      onClick={() =>
                        action(
                          () => post(`/calls/${call.id}/connect`),
                          "Gespräch wird zum Arbeitsplatz vermittelt",
                        )
                      }
                    >
                      Gespräch übernehmen
                    </Button>
                    <Button
                      color="error"
                      onClick={() =>
                        action(
                          () => post(`/calls/${call.id}/hangup`),
                          "Gespräch beendet",
                        )
                      }
                    >
                      Auflegen
                    </Button>
                    <TextField
                      size="small"
                      label="SIP-Zielplatz"
                      value={target}
                      onChange={(e) => setTarget(e.target.value)}
                    />
                    {["transfer", "conference"].map((kind) => (
                      <Button
                        key={kind}
                        disabled={!target}
                        onClick={() =>
                          action(
                            () =>
                              post(
                                `/calls/${call.id}/${kind}?target=${encodeURIComponent(target)}`,
                              ),
                            "Vermittlung gestartet",
                          )
                        }
                      >
                        {kind === "transfer" ? "Weitergeben" : "Konferenz"}
                      </Button>
                    ))}
                  </Stack>
                )}
              </Box>
            )}
            <Typography variant="h6" mt={3} mb={1}>
              Bearbeitung
            </Typography>
            <Stack direction="row" flexWrap="wrap" gap={1}>
              {(transitions[i.status] || []).map((status) => (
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
                        "Status aktualisiert",
                      );
                  }}
                >
                  {statusNames[status]}
                </Button>
              ))}
            </Stack>
            <Typography variant="h6" mt={3} mb={2}>
              Verlauf & Notizen
            </Typography>
            {i.notes.map((n) => (
              <Box key={n.id} className="note">
                <Typography variant="caption" color="text.secondary">
                  {fmt(n.created_at)} · {n.author}
                </Typography>
                <Typography variant="body2" whiteSpace="pre-wrap">
                  {n.text}
                </Typography>
              </Box>
            ))}
            <TextField
              label="Notiz hinzufügen"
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
                }, "Notiz gespeichert")
              }
            >
              Notiz speichern
            </Button>
          </>
        )}
        <Dialog open={!!next} onClose={() => setNext("")} fullWidth>
          <DialogTitle>{statusNames[next]}</DialogTitle>
          <DialogContent>
            <TextField
              label="Begründung / Befreiungsbestätigung"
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
            <Button onClick={() => setNext("")}>Abbrechen</Button>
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
                }, "Status gespeichert")
              }
            >
              Bestätigen
            </Button>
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
    }, "Datensatz angelegt");
  }
  return (
    <Dialog open={!!kind} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>
        {token
          ? "Gerätezugang einmalig sichern"
          : {
              customer: "Kunde hinzufügen",
              asset: "Anlage hinzufügen",
              device: "Gerät registrieren",
            }[kind]}
      </DialogTitle>
      <DialogContent>
        {token ? (
          <>
            <Alert severity="warning">
              Diesen Gerätezugang einmalig speichern und im lokalen Konfigurationsprogramm importieren.
              ELENA über Internet benötigt keine VPN-Einrichtung und keine Portfreigaben am Standort.
            </Alert>
            <TextField fullWidth label="Geräte-ID" value={deviceIdentity} slotProps={{input:{readOnly:true}}} sx={{mt:2}} />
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
            }}>Gerätezugang lokal speichern</Button>
          </>
        ) : (
          <>
            {field("name", "Name")}
            {kind === "customer" && field("contact", "Kontakt")}
            {kind === "asset" && (
              <>
                <FormControl fullWidth sx={{ mt: 2 }}>
                  <InputLabel>Kunde</InputLabel>
                  <Select
                    inputProps={{ "aria-label": "Kunde" }}
                    label="Kunde"
                    value={values.customer_id || ""}
                    onChange={(e) =>
                      setValues({ ...values, customer_id: e.target.value })
                    }
                  >
                    {customers.map((c) => (
                      <MenuItem key={c.id} value={c.id}>
                        {c.name}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
                {field("building", "Gebäude")}
                {field("address", "Adresse")}
                {field("rescue_instructions", "Befreiungshinweise")}
              </>
            )}
            {kind === "device" && (
              <>
                <FormControl fullWidth sx={{ mt: 2 }}>
                  <InputLabel>Anlage</InputLabel>
                  <Select
                    inputProps={{ "aria-label": "Anlage" }}
                    label="Anlage"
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
                  <InputLabel>Gerätetyp</InputLabel>
                  <Select
                    inputProps={{ "aria-label": "Gerätetyp" }}
                    label="Gerätetyp"
                    value={values.kind || "elena"}
                    onChange={(e) =>
                      setValues({ ...values, kind: e.target.value })
                    }
                  >
                    <MenuItem value="elena">ELENA</MenuItem>
                    <MenuItem value="pico">Pico-Simulator</MenuItem>
                    <MenuItem value="logger">Datenlogger</MenuItem>
                  </Select>
                </FormControl>
                {field("p100_id", "P100-Kennung (8 Ziffern, optional)")}
                {(values.kind || "elena") === "elena" && (
                  <FormControl fullWidth sx={{mt:2}}><InputLabel>Sprachverbindung</InputLabel>
                    <Select label="Sprachverbindung" value={values.voice_connection || "elena_internet"} onChange={(e)=>setValues({...values,voice_connection:e.target.value})}>
                      <MenuItem value="elena_internet">ELENA über Internet</MenuItem>
                      <MenuItem value="manual">Vorhandene SIP-Anbindung</MenuItem>
                    </Select>
                  </FormControl>
                )}
                {values.voice_connection === "manual" && field("sip_endpoint", "Vorhandener SIP-Endpunkt")}
                {(values.kind || "elena") === "elena" && values.voice_connection !== "manual" && <Alert severity="info" sx={{mt:2}}>Gerätezugang importieren, Internetverbindung herstellen und speichern. Sprache und P100 werden verschlüsselt zur Webzentrale übertragen. Eine achtstellige P100-Kennung ist erforderlich.</Alert>}
                <Typography variant="body2" sx={{mt:2}}>
                  Bei Pico-Simulatoren und Datenloggern ist die Kontrollrufüberwachung zunächst deaktiviert.
                  Sie lässt sich auf der Gerätekarte einschalten, wenn das Gerät echte Kontrollrufe liefert.
                </Typography>
              </>
            )}
          </>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>{token ? "Schließen" : "Abbrechen"}</Button>
        {!token && (
          <Button variant="contained" disabled={!values.name} onClick={save}>
            Anlegen
          </Button>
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
        value={v[key] || ""}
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
    }, "Zugriff gespeichert");
  }
  return (
    <>
      {data.error && <Alert severity="error">{data.error.message}</Alert>}
      <Panel
        title="Benutzerberechtigungen"
        subtitle="Anmeldung über Keycloak; Anlagenrechte werden hier vergeben"
        action={
          <Button
            startIcon={<Add />}
            onClick={() => {
              setV({ role: "customer_reader" });
              setMode("member");
            }}
          >
            Berechtigung hinzufügen
          </Button>
        }
      >
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Person / OIDC-Kennung</TableCell>
                <TableCell>Rolle</TableCell>
                <TableCell>Kundenbereich</TableCell>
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
                  <TableCell>{x.role}</TableCell>
                  <TableCell>
                    {customers.find((c) => c.id === x.customer_id)?.name ||
                      data.data.service_organizations.find(
                        (o) => o.id === x.service_org_id,
                      )?.name ||
                      "Betreiber"}
                  </TableCell>
                  <TableCell>
                    <Button
                      color="error"
                      size="small"
                      onClick={() =>
                        action(
                          () =>
                            api("/memberships/" + x.id, { method: "DELETE" }),
                          "Berechtigung entzogen",
                        )
                      }
                    >
                      Entziehen
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Panel>
      <Panel
        title="Serviceunternehmen & Freigaben"
        subtitle="Anlagenzugriff auch über mehrere Kunden hinweg"
        action={
          <Stack direction="row">
            <Button
              onClick={() => {
                setV({});
                setMode("organization");
              }}
            >
              Servicefirma anlegen
            </Button>
            <Button
              startIcon={<Add />}
              onClick={() => {
                setV({});
                setMode("grant");
              }}
            >
              Anlage freigeben
            </Button>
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
                {g.expires_at ? "bis " + fmt(g.expires_at) : "ohne Ablaufdatum"}
              </Typography>
            </Box>
            <Button
              color="error"
              onClick={() =>
                action(
                  () => api("/service-grants/" + g.id, { method: "DELETE" }),
                  "Freigabe entzogen",
                )
              }
            >
              Entziehen
            </Button>
          </Box>
        ))}
        {!data.data?.grants.length && (
          <Empty>Noch keine Anlagenfreigaben eingerichtet.</Empty>
        )}
      </Panel>
      <Dialog open={!!mode} onClose={() => setMode("")} fullWidth>
        <DialogTitle>
          {
            {
              member: "Berechtigung hinzufügen",
              organization: "Serviceunternehmen anlegen",
              grant: "Anlage freigeben",
            }[mode]
          }
        </DialogTitle>
        <DialogContent>
          {mode === "organization" && input("name", "Firmenname")}
          {mode === "member" && (
            <>
              {input("subject", "Keycloak Benutzer-ID (sub)")}
              {input("name", "Anzeigename")}
              {select(
                "role",
                "Rolle",
                [
                  "operator_admin",
                  "dispatcher",
                  "sales",
                  "service_manager",
                  "technician",
                  "customer_admin",
                  "customer_reader",
                ].map((id) => ({ id, name: id })),
              )}
              {v.role?.startsWith("customer_") &&
                select("customer_id", "Kunde", customers)}
              {["technician", "service_manager"].includes(v.role) &&
                select(
                  "service_org_id",
                  "Serviceunternehmen",
                  data.data?.service_organizations || [],
                )}
            </>
          )}
          {mode === "grant" && (
            <>
              {select(
                "service_org_id",
                "Serviceunternehmen",
                data.data?.service_organizations || [],
              )}
              {select("asset_id", "Anlage", assets)}
              {input("expires_at", "Ablaufdatum optional (ISO 8601)")}
            </>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setMode("")}>Abbrechen</Button>
          <Button
            variant="contained"
            onClick={() => save().catch((e) => onError(e.message))}
          >
            Speichern
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}
