
import { Navigate, Route, Routes } from "react-router-dom";
import App from "./App";
import ProtectedRoute from "./components/ProtectedRoute";
import DashboardLayout from "./layouts/DashboardLayout";

import DashboardHome from "./pages/dashboard/DashboardHome";
import PatientSafetyPage from "./pages/dashboard/PatientSafetyPage";
import BedOccupancyPage from "./pages/dashboard/BedOccupancyPage";
import ActivityMonitoringPage from "./pages/dashboard/ActivityMonitoringPage";
import WanderingDetectionPage from "./pages/dashboard/WanderingDetectionPage";

import ChestXrayPage from "./pages/dashboard/ChestXrayPage";
import BrainTumorPage from "./pages/dashboard/BrainTumorPage";
import BoneFracturePage from "./pages/dashboard/BoneFracturePage";

import CrowdQueuePage from "./pages/dashboard/CrowdQueuePage";
import FireSmokePage from "./pages/dashboard/FireSmokePage";

function DivisionPlaceholder({ title }: { title: string }) {
  return (
    <section className="overview-welcome">
      <span className="overview-eyebrow">
        MEDIVISION AI / INTELLIGENCE DIVISION
      </span>
      <h1>{title}</h1>
      <p>
        This workspace is being prepared. Feature integration will be added
        in its development phase.
      </p>
    </section>
  );
}

function AppRouter() {
  return (
    <Routes>
      <Route path="/" element={<App />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/dashboard" element={<DashboardLayout />}>
          <Route index element={<DashboardHome />} />

          <Route path="patient-safety" element={<PatientSafetyPage />} />

          <Route
            path="patient-safety/bed-occupancy"
            element={<BedOccupancyPage />}
          />

          <Route
            path="patient-safety/activity-monitoring"
            element={<ActivityMonitoringPage />}
          />

          <Route
            path="patient-safety/wandering-detection"
            element={<WanderingDetectionPage />}
          />

          <Route path="medical-imaging" element={<ChestXrayPage />} />

          <Route
            path="medical-imaging/brain-tumor"
            element={<BrainTumorPage />}
          />

          <Route
            path="medical-imaging/bone-fracture"
            element={<BoneFracturePage />}
          />

          <Route
            path="hospital-operations"
            element={
              <DivisionPlaceholder title="Hospital Operations Intelligence" />
            }
          />

          <Route
            path="hospital-operations/crowd-queue"
            element={<CrowdQueuePage />}
          />

          <Route
            path="hospital-operations/fire-smoke"
            element={<FireSmokePage />}
          />

          <Route
            path="casualty"
            element={<DivisionPlaceholder title="Casualty Intelligence" />}
          />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default AppRouter;
