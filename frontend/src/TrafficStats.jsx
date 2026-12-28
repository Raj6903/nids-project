import { useEffect, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { get } from "./api";

export default function TrafficStats() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    get("/stats").then(setStats).catch(() => setError("Could not load traffic statistics"));
  }, []);

  if (error) return <div className="card error">{error}</div>;
  if (!stats) return <div className="card">Loading...</div>;

  return (
    <div className="grid charts">
      <div className="card">
        <h2>Packets by protocol</h2>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={stats.protocols}>
            <XAxis dataKey="name" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" width={70} />
            <Tooltip contentStyle={{ background: "#0f172a" }} cursor={{ fill: "#334155" }} />
            <Bar dataKey="packets" fill="#38bdf8" />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="card">
        <h2>Top 5 sources</h2>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={stats.sources} layout="vertical">
            <XAxis type="number" stroke="#94a3b8" />
            <YAxis type="category" dataKey="name" width={240}
                   stroke="#94a3b8" tick={{ fontSize: 11 }} />
            <Tooltip contentStyle={{ background: "#0f172a" }} />
            <Bar dataKey="packets" fill="#a78bfa" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}