import Dashboard from "./Dashboard";

export default function App() {
  return (
    <div className="layout">
      <aside>
        <h3>🛡️ NetGuard NIDS</h3>
        <nav><a className="active">Dashboard</a></nav>
      </aside>
      <main><Dashboard /></main>
    </div>
  );
}