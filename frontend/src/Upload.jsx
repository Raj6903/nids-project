import { useState } from "react";
import { upload } from "./api";

function UploadCard({ title, help, path, accept }) {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function analyse() {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await upload(path, file));
    } catch (e) {
      setError(e.message === "Failed to fetch"
        ? "Cannot reach the backend" : e.message);
    }
    setBusy(false);
  }

  return (
    <div className="card">
      <h2>{title}</h2>
      <p>{help}</p>
      <input type="file" accept={accept}
             onChange={(e) => setFile(e.target.files[0])} />
      <p>
        <button onClick={analyse} disabled={!file || busy}>
          {busy ? "Analysing..." : "Analyse"}
        </button>
      </p>

      {error && <div className="card error">{error}</div>}
      {result && (
        <div className="card success">
          <p>Session #{result.session_id}: {result.total_records} records analysed</p>
          {result.total_alerts !== undefined && <p>Alerts raised: {result.total_alerts}</p>}
          {result.accuracy != null && (
            <p>Accuracy on labelled rows: {(result.accuracy * 100).toFixed(2)}%</p>
          )}
          {result.predictions && (
            <table>
              <thead><tr><th>Predicted class</th><th>Flows</th></tr></thead>
              <tbody>
                {Object.entries(result.predictions).map(([name, count]) => (
                  <tr key={name}><td>{name}</td><td>{count}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}

export default function Upload() {
  return (
    <>
      <h1>Analyse Traffic</h1>
      <div className="grid charts">
        <UploadCard title="Packet capture (rules)" path="/upload/pcap"
          accept=".pcap,.pcapng" help="Checks packets against detection rules." />
        <UploadCard title="Flow dataset (machine learning)" path="/upload/csv"
          accept=".csv" help="Classifies flow records with the trained model." />
      </div>
    </>
  );
}