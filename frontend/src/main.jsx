import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

// CMSDS styles. Order matters: base CSS first, then theme tokens.
import "@cmsgov/design-system/css/index.css";
import "@cmsgov/design-system/css/core-theme.css";

// Our overrides go last so they win specificity ties.
import "./app.css";

import App from "./App.jsx";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
);
