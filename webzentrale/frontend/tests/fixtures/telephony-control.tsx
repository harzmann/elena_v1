import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import TelephonyControl from "../../src/TelephonyControl";

function Fixture() {
  const [message, setMessage] = useState("");
  return <><TelephonyControl action={async (fn, success) => {
    try { await fn(); setMessage(success); }
    catch (error) { setMessage((error as Error).message); }
  }}/><div role="alert">{message}</div></>;
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={new QueryClient()}><Fixture/></QueryClientProvider>,
);
