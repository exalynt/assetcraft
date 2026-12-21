import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/exo-2/index.css";
import "@xyflow/react/dist/base.css";
import "./style.css";
import "./panel.css";
import icon from "../../docs/logo/favicon/favicon.svg";
import { App } from "./App.tsx";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <link rel="icon" href={icon} />
    <App />
  </StrictMode>,
);
