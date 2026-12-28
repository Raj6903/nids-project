import { useState } from "react";
import Dashboard from "./Dashboard";
import Upload from "./Upload";
import Alerts from "./Alerts";
import LiveCapture from "./LiveCapture";
import History from "./History";

const PAGES = { Dashboard, "Live Capture": LiveCapture, "Analyse Traffic": Upload, Alerts, History };

export default function App() {
  const [page, setPage] = useState("Dashboard");
  const Page = PAGES[page];

  return (
    <div className="layout">
      <aside>
        <h3>🛡️ NetGuard NIDS</h3>
        <nav>
          {Object.keys(PAGES).map((name) => (
            <a key={name} className={name === page ? "active" : ""}
               onClick={() => setPage(name)}>{name}</a>
          ))}
        </nav>
      </aside>
      <main><Page /></main>
    </div>
  );
}