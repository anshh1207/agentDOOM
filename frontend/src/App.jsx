import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { AdminPortalPage } from "./pages/AdminPortalPage";
import { CompanyAuthPage } from "./pages/CompanyAuthPage";
import { CompanyWorkspace } from "./pages/CompanyWorkspace";
import { EmployeeAuthPage } from "./pages/EmployeeAuthPage";
import { EmployeeWorkspace } from "./pages/EmployeeWorkspace";
import { LandingPage } from "./pages/LandingPage";

function ProtectedRoleRoute({ allowedRole, loginPath, children }) {
  const { loading, isAuthenticated, user } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-neutral-950 text-sm font-medium text-pink-400">
        Loading workspace...
      </div>
    );
  }

  if (!isAuthenticated || user?.role !== allowedRole) {
    return <Navigate to={loginPath} replace />;
  }

  return children;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />

          {/* Separate Employee & Company Authentication / Quiz Onboarding */}
          <Route
            path="/login/employee"
            element={<EmployeeAuthPage initialMode="login" />}
          />
          <Route
            path="/register/employee"
            element={<EmployeeAuthPage initialMode="register" />}
          />
          <Route
            path="/login/company"
            element={<CompanyAuthPage initialMode="login" />}
          />
          <Route
            path="/register/company"
            element={<CompanyAuthPage initialMode="register" />}
          />

          {/* Role-Guarded Workspaces */}
          <Route
            path="/employee"
            element={
              <ProtectedRoleRoute
                allowedRole="Employee"
                loginPath="/login/employee"
              >
                <EmployeeWorkspace />
              </ProtectedRoleRoute>
            }
          />
          <Route
            path="/company"
            element={
              <ProtectedRoleRoute
                allowedRole="Administration"
                loginPath="/login/company"
              >
                <CompanyWorkspace />
              </ProtectedRoleRoute>
            }
          />

          {/* Hidden Internal Admin Console (not linked anywhere in public UI) */}
          <Route path="/internal-admin-portal" element={<AdminPortalPage />} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
