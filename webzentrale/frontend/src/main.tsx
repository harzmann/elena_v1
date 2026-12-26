import React from "react";
import ReactDOM from "react-dom/client";
import { CssBaseline, ThemeProvider, createTheme } from "@mui/material";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import { deDE, enUS } from "@mui/material/locale";
import { useLanguage } from "./i18n";
import "./style.css";
const theme = createTheme({
  palette: {
    primary: { main: "#087e72" },
    secondary: { main: "#253b4b" },
    background: { default: "#f3f5f6", paper: "#fff" },
    text: { primary: "#192c38", secondary: "#647681" },
    success: { main: "#16836c" },
    error: { main: "#cc494b" },
    warning: { main: "#b87811" },
  },
  shape: { borderRadius: 12 },
  typography: {
    fontFamily: '"Segoe UI", Inter, Arial, sans-serif',
    h4: { fontSize: "1.75rem", fontWeight: 700, letterSpacing: "-.04em" },
    h5: { fontWeight: 650, letterSpacing: "-.025em" },
    h6: { fontWeight: 650, fontSize: "1.05rem" },
    button: { textTransform: "none", fontWeight: 600 },
  },
  components: {
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: { root: { borderRadius: 8 } },
    },
    MuiPaper: { styleOverrides: { root: { backgroundImage: "none" } } },
    MuiTableCell: {
      styleOverrides: {
        head: {
          fontWeight: 600,
          color: "#647681",
          background: "#fafbfc",
          fontSize: 12,
        },
        root: { borderColor: "#edf0f2", padding: "15px 18px" },
      },
    },
    MuiChip: { styleOverrides: { root: { fontSize: 11, fontWeight: 600 } } },
  },
});
const client = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, staleTime: 15000, refetchOnWindowFocus: true },
  },
});
function LocalizedApplication() {
  const language = useLanguage();
  const localizedTheme = React.useMemo(() => createTheme(theme, language === "en" ? enUS : deDE), [language]);
  return (
    <ThemeProvider theme={localizedTheme}>
      <CssBaseline />
      <QueryClientProvider client={client}>
        <App />
      </QueryClientProvider>
    </ThemeProvider>
  );
}
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <LocalizedApplication />
  </React.StrictMode>,
);
