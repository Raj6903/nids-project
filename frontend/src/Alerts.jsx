import { useEffect, useState } from "react";
import { API, get } from "./api";

export default function Alerts() {
  const [alerts, setAlerts] = useState(null);
  const [filter, setFilter] = useState("All");
  const [error, setError] = useState("");

  function load() {
    setError("");
    get("/alerts").then(setAlerts).catch(() => setError("Could not load alerts"));
  }
  useEffect(load, []);

  async function toggle(a) {
    const status = a.status === "open" ? "acknowledged" : "open";
    try {
      const res = await fetch(`${API}/alerts/${a.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
      if (!res.ok) throw new Error();
      load();
    } catch {
      setError("Could not update the alert");
    }
  }

  function download(rows) {
    const cols = ["id", "severity", "alert_type", "source_ip",
                  "destination_ip", "reason", "event_time", "status"];
    const quote = (v) => `"${String(v ?? "").replaceAll('"', '""')}"`;
    const csv = [cols, ...rows.map((a) => cols.map((c) => a[c]))]
      .map((r) => r.map(quote).join(",")).join("\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    link.download = "alerts_report.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  if (!alerts) return <div className="card">{error || "Loading..."}</div>;
  const shown = alerts.filter((a) => filter === "All" || a.severity === filter);

  return (
    <>
      <div className="header">
        <h1>Security Alerts</h1>
        <div>
          <select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option>All</option><option>High</option><option>Medium</option>
          </select>{" "}
          <button onClick={() => download(shown)} disabled={!shown.length}>
            Export CSV
          </button>
        </div>
      </div>
      {error && <div className="card error">{error}</div>}
      <div className="card table">
        {!shown.length ? <p>No alerts found.</p> : (
          <table>
            <thead><tr>
              <th>Severity</th><th>Type</th><th>Source</th>
              <th>Reason</th><th>Status</th><th>Action</th>
            </tr></thead>
            <tbody>
              {shown.map((a) => (
                <tr key={a.id}>
                  <td><em className={a.severity}>{a.severity}</em></td>
                  <td>{a.alert_type}</td><td>{a.source_ip}</td>
                  <td>{a.reason}</td><td>{a.status}</td>
                  <td><button onClick={() => toggle(a)}>
                    {a.status === "open" ? "Acknowledge" : "Reopen"}
                  </button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}