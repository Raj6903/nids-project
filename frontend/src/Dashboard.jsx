import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer,
         Tooltip, XAxis, YAxis } from "recharts";
import { get } from "./api";
import TrafficStats from "./TrafficStats";

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  function load() {
    setError("");
    setData(null);
    Promise.all([get("/sessions"), get("/alerts"), get("/model/metrics")])
      .then(([sessions, alerts, metrics]) =>
        setData({ sessions, alerts, metrics }))
      .catch(() => setError("Could not load data. Is the backend running?"));
  }
  useEffect(load, []);

  if (error)
    return <div className="card error">{error} <button onClick={load}>Retry</button></div>;
  if (!data) return <div className="card">Loading...</div>;

  const { sessions, alerts, metrics } = data;
  const high = alerts.filter((a) => a.severity === "High").length;
  const stats = [
    ["Analysis sessions", sessions.length],
    ["Records analysed", sessions.reduce((n, s) => n + s.total_records, 0)],
    ["Total alerts", alerts.length],
    ["High severity", high],
  ];
  const severity = ["High", "Medium"].map((level) => ({
    level, alerts: alerts.filter((a) => a.severity === level).length }));
  const models = Object.entries(metrics).map(([name, m]) => ({
    name, Precision: +m.precision.toFixed(3),
    Recall: +m.recall.toFixed(3), F1: +m.f1.toFixed(3) }));

  return (
    <>
      <div className="header">
        <h1>Security Overview</h1>
        <button onClick={load}>Refresh</button>
      </div>

      <div className="grid stats">
        {stats.map(([label, value]) => (
          <div className="card" key={label}>
            <span>{label}</span><strong>{value.toLocaleString()}</strong>
          </div>
        ))}
      </div>

      <div className="grid charts">
        <div className="card">
          <h2>Alerts by severity</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={severity}>
              <XAxis dataKey="level" stroke="#94a3b8" />
              <YAxis allowDecimals={false} stroke="#94a3b8" />
              <Tooltip contentStyle={{ background: "#0f172a" }} cursor={{ fill: "#334155" }} />
              <Bar dataKey="alerts" fill="#f97316" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h2>Model comparison (macro average)</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={models}>
              <CartesianGrid stroke="#334155" vertical={false} />
              <XAxis dataKey="name" stroke="#94a3b8" />
              <YAxis domain={[0, 1]} stroke="#94a3b8" />
              <Tooltip contentStyle={{ background: "#0f172a" }} />
              <Legend />
              <Bar dataKey="Precision" fill="#38bdf8" />
              <Bar dataKey="Recall" fill="#a78bfa" />
              <Bar dataKey="F1" fill="#34d399" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
      
      <TrafficStats />

      <div className="card table">
        <h2>Recent alerts</h2>
        {alerts.length === 0 ? <p>No alerts yet.</p> : (
          <table>
            <thead><tr><th>Severity</th><th>Type</th><th>Source</th><th>Reason</th></tr></thead>
            <tbody>
              {alerts.slice(0, 8).map((a) => (
                <tr key={a.id}>
                  <td><em className={a.severity}>{a.severity}</em></td>
                  <td>{a.alert_type}</td><td>{a.source_ip}</td><td>{a.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}