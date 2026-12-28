import { Routes, Route } from "react-router-dom";
import Sidebar from "./components/Sidebar";
import Dashboard from "./pages/Dashboard";
import LiveEvaluation from "./pages/LiveEvaluation";
import Incidents from "./pages/Incidents";
import RiskProfile from "./pages/RiskProfile";
import Policies from "./pages/Policies";
import DataScience from "./pages/DataScience";
import Drift from "./pages/Drift";

export default function App() {
  return (
    <div className="flex min-h-screen bg-cp-bg">
      <Sidebar />
      <main className="flex-1 p-8 max-w-[1400px]">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/evaluate" element={<LiveEvaluation />} />
          <Route path="/incidents" element={<Incidents />} />
          <Route path="/risk-profile" element={<RiskProfile />} />
          <Route path="/policies" element={<Policies />} />
          <Route path="/data-science" element={<DataScience />} />
          <Route path="/drift" element={<Drift />} />
        </Routes>
      </main>
    </div>
  );
}
