import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "@/styles/tokens.css";
import "@/styles/base.css";

import App from "@/App";
import { PaperGrain } from "@/components/PaperGrain/PaperGrain";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <PaperGrain />
    <App />
  </StrictMode>,
);
