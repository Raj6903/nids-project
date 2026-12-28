import { useEffect, useState } from "react";
import { get } from "./api";

export default function History() {
  const [sessions, setSessions] = useState([]);
  const [selected, setSelected] = useState(null);
  const [protocol, setProtocol] = useState("");
  const [ip, setIp] = useState("");
  const [records, setRecords] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    get("/sessions").then(setSessions).catch(() => setError("Could not load sessions"));
  }, []);

  useEffect(() => {
    if (!selected) return;
    const query = new URLSearchParams({ protocol, ip });
    get(`/sessions/${selected}/records?${query}`)
      .then(setRecords).catch(() => setError("Could not load packets"));
  }, [selected, protocol, ip]);

  return (
    <>
      <h1>Traffic History</h1>
      {error && <div className="card error">{error}</div>}
      <div className="card table">
        <table>
          <thead><tr><th>ID</th><th>Type</th><th>Input</th><th>Time</th><th>Records</th><th></th></tr></thead>
          <tbody>
            {sessions.map((s) => (
              <tr key={s.id}>
                <td>{s.id}</td><td>{s.source_type}</td><td>{s.input_name}</td>
                <td>{new Date(s.start_time).toLocaleString()}</td>
                <td>{s.total_records}</td>
                <td>{s.source_type !== "csv" &&
                  <button onClick={() => setSelected(s.id)}>View</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected && (
        <div className="card table">
          <h2>Session #{selected} (first 200 matches)</h2>
          <select value={protocol} onChange={(e) => setProtocol(e.target.value)}>
            <option value="">All protocols</option>
            <option>TCP</option><option>UDP</option><option>ICMP</option><option>OTHER</option>
          </select>{" "}
          <input placeholder="Filter by IP" value={ip} onChange={(e) => setIp(e.target.value)} />
          <table>
            <thead><tr><th>Source</th><th>Destination</th><th>Protocol</th><th>Port</th><th>Bytes</th></tr></thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.source_ip}</td><td>{r.destination_ip}</td><td>{r.protocol}</td>
                  <td>{r.destination_port ?? "-"}</td><td>{r.packet_length}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
