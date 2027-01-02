import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

// Authentication and Layout
import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import DashboardLayout from "./layouts/DashboardLayout";

// Authentication Pages
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";

// Workspace Pages
import Dashboard from "./pages/dashboard/Dashboard";
import Users from "./pages/users/Users";
import Profile from "./pages/profile/Profile";

// S01 - Fee Management
import FeeDashboard from "./pages/fees/FeeDashboard";
import FeeCategories from "./pages/fees/FeeCategories";
import FeeStructures from "./pages/fees/FeeStructures";
import FeeStructureDetails from "./pages/fees/FeeStructureDetails";
import FeeAllocations from "./pages/fees/FeeAllocations";
import MyFees from "./pages/fees/MyFees";

// S02 - Payment Management
import PaymentDashboard from "./pages/payments/PaymentDashboard";
import MakePayment from "./pages/payments/MakePayment";
import MyPayments from "./pages/payments/MyPayments";
import PaymentDetails from "./pages/payments/PaymentDetails";

// S03 - Receipt Management
import ReceiptDashboard from "./pages/receipts/ReceiptDashboard";
import MyReceipts from "./pages/receipts/MyReceipts";
import ReceiptDetails from "./pages/receipts/ReceiptDetails";

import ScholarshipDashboard from "./pages/scholarships/ScholarshipDashboard";
import MyScholarships from "./pages/scholarships/MyScholarships";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>

          {/* Default Route */}

          <Route
            path="/"
            element={<Navigate to="/dashboard" replace />}
          />

          {/* Public Routes */}

          <Route path="/login" element={<Login />} />

          <Route path="/register" element={<Register />} />

          {/* All Authenticated Users */}

          <Route element={<ProtectedRoute />}>

            <Route element={<DashboardLayout />}>

              {/* Common Workspace Routes */}

              <Route
                path="/dashboard"
                element={<Dashboard />}
              />

              <Route
                path="/profile"
                element={<Profile />}
              />

              {/* Admin Only */}

              <Route
                element={
                  <ProtectedRoute roles={["admin"]} />
                }
              >
                <Route
                  path="/users"
                  element={<Users />}
                />
              </Route>

              {/* Admin and Accountant Services */}

              <Route
                element={
                  <ProtectedRoute
                    roles={["admin", "accountant"]}
                  />
                }
              >

                {/* Fee Management */}

                <Route
                  path="/fees"
                  element={<FeeDashboard />}
                />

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

                {/* Payment Management */}

                <Route
                  path="/payments"
                  element={<PaymentDashboard />}
                />

                {/* Receipt Management */}

                <Route
                  path="/receipts"
                  element={<ReceiptDashboard />}
                />

              </Route>

              {/* Student Services */}

              <Route
                element={
                  <ProtectedRoute roles={["student"]} />
                }
              >

                {/* Student Fees */}

                <Route
                  path="/my-fees"
                  element={<MyFees />}
                />

                {/* Student Payments */}

                <Route
                  path="/my-payments"
                  element={<MyPayments />}
                />

                <Route
                  path="/payments/make/:allocationId"
                  element={<MakePayment />}
                />

                {/* Student Receipts */}

                <Route
                  path="/my-receipts"
                  element={<MyReceipts />}
                />

              </Route>

              {/* Shared Payment and Receipt Details */}

              <Route
                element={
                  <ProtectedRoute
                    roles={[
                      "admin",
                      "accountant",
                      "student",
                    ]}
                  />
                }
              >

                <Route
                  path="/payments/:paymentId"
                  element={<PaymentDetails />}
                />

                <Route
                  path="/receipts/:receiptId"
                  element={<ReceiptDetails />}
                />

              </Route>

            </Route>

          </Route>

          <Route
            path="/scholarships"
            element={
              <ProtectedRoute roles={["admin", "accountant"]}>
                <ScholarshipDashboard />
              </ProtectedRoute>
            }
          />

          <Route
            path="/my-scholarships"
            element={
              <ProtectedRoute roles={["student"]}>
                <MyScholarships />
              </ProtectedRoute>
            }
          />

          {/* Unknown Route Fallback */}

          <Route
            path="*"
            element={<Navigate to="/dashboard" replace />}
          />

        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}