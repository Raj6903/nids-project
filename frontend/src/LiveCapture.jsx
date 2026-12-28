import { useEffect, useState } from "react";
import { get, post } from "./api";

export default function LiveCapture() {
  const [status, setStatus] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function refresh() {
    get("/capture/status").then(setStatus)
      .catch(() => setError("Cannot reach the backend"));
  }

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 3000);
    return () => clearInterval(timer);
  }, []);

  async function run(action) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const data = await post(`/capture/${action}`);
      setMessage(action === "start" ? data.message
        : `Saved session #${data.session_id}: ${data.total_records} packets, ${data.total_alerts} alerts`);
    } catch (e) {
      setError(e.message);
    }
    setBusy(false);
    refresh();
  }

  if (!status) return <div className="card">{error || "Loading..."}</div>;

  return (
    <>
      <div className="header">
        <h1>Live Capture {status.active && "🔴"}</h1>
        <div>
          <button onClick={() => run("start")} disabled={busy || status.active}>Start</button>{" "}
          <button onClick={() => run("stop")} disabled={busy || !status.active}>Stop and save</button>
        </div>
      </div>
      <p>Monitor only networks you are authorised to test.</p>
      {error && <div className="card error">{error}</div>}
      {status.error && <div className="card error">{status.error}</div>}
      {message && <div className="card success">{message}</div>}

      <div className="grid stats">
        {[["Packets", status.packets], ["Alerts", status.alerts.length],
          ...Object.entries(status.protocols)].map(([label, value]) => (
          <div className="card" key={label}>
            <span>{label}</span><strong>{value.toLocaleString()}</strong>
          </div>
        ))}
      </div>

      <div className="card table">
        <h2>Latest packets</h2>
        <table>
          <thead><tr><th>Source</th><th>Destination</th><th>Protocol</th><th>Port</th><th>Bytes</th></tr></thead>
          <tbody>
            {status.recent.map((p, i) => (
              <tr key={i}>
                <td>{p.source_ip}</td><td>{p.destination_ip}</td><td>{p.protocol}</td>
                <td>{p.destination_port ?? "-"}</td><td>{p.packet_length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}