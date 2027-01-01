import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import "@twinsim/twin-ui/tokens.css";
import "@twinsim/twin-ui/skin.css";
import "@twinsim/twin-ui/shell.css";
import "@twinsim/twin-ui/idea.css";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
