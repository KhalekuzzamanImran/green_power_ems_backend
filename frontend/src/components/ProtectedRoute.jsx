import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "../state/AuthContext";

export function ProtectedRoute({ children }) {
  const { isAuthenticated, isBootstrapping } = useAuth();
  const location = useLocation();

  if (isBootstrapping) {
    return (
      <div className="panel loading-panel">
        <span className="eyebrow">Session</span>
        <h1>Restoring your workspace</h1>
        <p>Checking stored credentials and token freshness.</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return children;
}
