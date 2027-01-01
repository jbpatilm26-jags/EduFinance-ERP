import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";

import ProtectedRoute from "./components/ProtectedRoute";
import DashboardLayout from "./layouts/DashboardLayout";

import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";
import Dashboard from "./pages/dashboard/Dashboard";
import Users from "./pages/users/Users";
import Profile from "./pages/profile/Profile";

import FeeDashboard from "./pages/fees/FeeDashboard";
import FeeCategories from "./pages/fees/FeeCategories";
import FeeStructures from "./pages/fees/FeeStructures";
import FeeStructureDetails from "./pages/fees/FeeStructureDetails";
import FeeAllocations from "./pages/fees/FeeAllocations";
import MyFees from "./pages/fees/MyFees";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route
            path="/"
            element={<Navigate to="/dashboard" replace />}
          />

          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<DashboardLayout />}>
              {/* Admin and Accountant Fee Management */}

              <Route
                element={
                  <ProtectedRoute roles={["admin", "accountant"]} />
                }
              >
                <Route path="/fees" element={<FeeDashboard />} />

                <Route
                  path="/fees/categories"
                  element={<FeeCategories />}
                />

                <Route
                  path="/fees/structures"
                  element={<FeeStructures />}
                />

                <Route
                  path="/fees/structures/:id"
                  element={<FeeStructureDetails />}
                />

                <Route
                  path="/fees/allocations"
                  element={<FeeAllocations />}
                />
              </Route>

              {/* Student Fee Management */}

              <Route
                element={<ProtectedRoute roles={["student"]} />}
              >
                <Route path="/my-fees" element={<MyFees />} />
              </Route>
              <Route
                path="/dashboard"
                element={<Dashboard />}
              />

              <Route
                path="/profile"
                element={<Profile />}
              />

              <Route
                element={<ProtectedRoute roles={["admin"]} />}
              >
                <Route path="/users" element={<Users />} />
              </Route>
            </Route>
          </Route>

          <Route
            path="*"
            element={<Navigate to="/dashboard" replace />}
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}