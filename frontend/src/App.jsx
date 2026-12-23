import { useEffect, useState } from "react";

export default function App() {
  const [status, setStatus] = useState("Checking backend...");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/health")
      .then((res) => {
        if (!res.ok) throw new Error("Bad response");
        return res.json();
      })
      .then((data) => setStatus(data.message))
      .catch(() => setStatus("Cannot reach the backend"));
  }, []);

  return (
    <main style={{ padding: 40 }}>
      <h1>Network Intrusion Detection System</h1>
      <p>{status}</p>
    </main>
  );
}