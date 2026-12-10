import { BrowserRouter, Routes, Route } from "react-router-dom";

import NavigationBar from "./components/Navbar";

import Home from "./pages/Home";
import CreatePlan from "./pages/CreatePlan";
import MyPlans from "./pages/MyPlans";
import PlanDetails from "./pages/PlanDetails";
import TrackProgress from "./pages/TrackProgress";
import Result from "./pages/Result";
import ProgressReportDetails from "./pages/ProgressReportDetails";
import WeeklyReports from "./pages/WeeklyReports";
import AdvisorChat from "./pages/AdvisorChat";

function App() {
  return (
    <BrowserRouter>
      <NavigationBar />

      <Routes>
        {/* Home */}
        <Route path="/" element={<Home />} />

        {/* Create New Financial Plan */}
        <Route path="/create-plan" element={<CreatePlan />} />

        {/* All User Plans */}
        <Route path="/plans" element={<MyPlans />} />

        {/* Single Plan Details */}
        <Route path="/plan/:planId" element={<PlanDetails />} />

        {/* Track Weekly Progress */}
        <Route
          path="/track-progress/:planId"
          element={<TrackProgress />}
        />

        {/* Result Page (optional, if still used) */}
        <Route path="/result" element={<Result />} />
        <Route path="/plans/:planId/reports" element={<WeeklyReports />} />
        <Route path="/progress-report/:reportId" element={<ProgressReportDetails />} />

        {/* Agentic RAG advisor */}
        <Route path="/advisor" element={<AdvisorChat />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;