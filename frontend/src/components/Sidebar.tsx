import { NavLink } from "react-router-dom";

const links = [
  { to: "/", label: "Dashboard", icon: "◈" },
  { to: "/evaluate", label: "Live Evaluation", icon: "▶" },
  { to: "/incidents", label: "Incidents", icon: "▲" },
  { to: "/risk-profile", label: "Risk Profile", icon: "◎" },
  { to: "/policies", label: "Policies", icon: "≡" },
  { to: "/data-science", label: "Data Science", icon: "◇" },
  { to: "/drift", label: "Drift Monitoring", icon: "∿" },
];

export default function Sidebar() {
  return (
    <aside className="w-64 shrink-0 border-r border-cp-border bg-cp-panel min-h-screen flex flex-col">
      <div className="px-5 py-6 border-b border-cp-border">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cp-accent to-cp-accent2 flex items-center justify-center font-bold text-cp-bg">
            C
          </div>
          <div>
            <div className="font-semibold text-sm tracking-tight">ControlPlane.ai</div>
            <div className="text-[10px] text-cp-muted">Predictive Control Layer</div>
          </div>
        </div>
      </div>
      <nav className="flex-1 py-4 px-3 space-y-1">
        {links.map((l) => (
          <NavLink
            key={l.to}
            to={l.to}
            end={l.to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                isActive
                  ? "bg-cp-panel2 text-cp-accent border border-cp-border"
                  : "text-cp-muted hover:text-cp-text hover:bg-cp-panel2"
              }`
            }
          >
            <span className="w-4 text-center">{l.icon}</span>
            {l.label}
          </NavLink>
        ))}
      </nav>
      <div className="px-5 py-4 border-t border-cp-border text-[10px] text-cp-muted leading-relaxed">
        Synthetic prototype data.
        <br />
        Hackathon Round 2 build.
      </div>
    </aside>
  );
}
