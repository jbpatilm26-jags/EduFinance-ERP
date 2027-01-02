
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  Wallet,
  IndianRupee,
  CreditCard,
  GraduationCap,
  ReceiptText,
  Clock,
  Users,
  User,
  ArrowUpRight,
  RefreshCw,
  CheckCircle,
  ShieldCheck,
  ClipboardList,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";

import { feeApi } from "../../api/fees";
import { paymentApi } from "../../api/payments";
import { receiptApi } from "../../api/receipts";
import { scholarshipApi } from "../../api/scholarships";

import {
  StatCard,
  Loading,
  ErrorAlert,
  money,
  errorMessage,
  secondaryButton,
} from "../../components/fees/FeeUI";


// ==========================================
// QUICK ACTION CONFIGURATION
// ==========================================

const staffActions = [
  {
    title: "Fee Management",
    description: "Manage categories and fee structures",
    path: "/fees",
    icon: Wallet,
  },
  {
    title: "Fee Allocations",
    description: "Allocate fees to students",
    path: "/fees/allocations",
    icon: ClipboardList,
  },
  {
    title: "Payments",
    description: "Monitor payment transactions",
    path: "/payments",
    icon: CreditCard,
  },
  {
    title: "Receipts",
    description: "Manage financial receipts",
    path: "/receipts",
    icon: ReceiptText,
  },
  {
    title: "Scholarships",
    description: "Manage schemes and applications",
    path: "/scholarships",
    icon: GraduationCap,
  },
];

const studentActions = [
  {
    title: "My Fees",
    description: "View and pay outstanding fees",
    path: "/my-fees",
    icon: Wallet,
  },
  {
    title: "My Payments",
    description: "View payment history",
    path: "/my-payments",
    icon: CreditCard,
  },
  {
    title: "My Receipts",
    description: "Download payment receipts",
    path: "/my-receipts",
    icon: ReceiptText,
  },
  {
    title: "My Scholarships",
    description: "Apply for financial assistance",
    path: "/my-scholarships",
    icon: GraduationCap,
  },
];


// ==========================================
// FINANCIAL CALCULATION HELPERS
// ==========================================

function sumAmount(records, field) {
  return records.reduce(
    (sum, record) =>
      sum + Math.round(Number(record[field] ?? 0) * 100),
    0
  ) / 100;
}

function calculateFeeTotals(allocations) {
  return {
    original: sumAmount(allocations, "total_amount"),
    paid: sumAmount(allocations, "paid_amount"),
    concession: sumAmount(allocations, "concession_amount"),
    outstanding: sumAmount(allocations, "outstanding_amount"),
  };
}


// ==========================================
// REUSABLE DASHBOARD COMPONENTS
// ==========================================

function QuickAction({ action }) {
  const Icon = action.icon;

  return (
    <Link
      to={action.path}
      className="group rounded-xl border bg-white p-5 transition hover:border-teal-400 hover:shadow-md"
    >
      <div className="flex items-start justify-between">
        <div className="rounded-lg bg-teal-50 p-3 text-teal-700">
          <Icon size={24} />
        </div>

        <ArrowUpRight
          size={18}
          className="text-slate-400 group-hover:text-teal-600"
        />
      </div>

      <h3 className="mt-4 font-semibold text-slate-800">
        {action.title}
      </h3>

      <p className="mt-1 text-sm text-slate-500">
        {action.description}
      </p>
    </Link>
  );
}


function FinancialOverview({ totals }) {
  const original = totals.original;

  const percentage = (amount) =>
    original > 0
      ? Math.max(0, Math.min(100, (amount / original) * 100))
      : 0;

  const items = [
    {
      label: "Actual Payments",
      amount: totals.paid,
      color: "bg-teal-600",
    },
    {
      label: "Scholarship Concessions",
      amount: totals.concession,
      color: "bg-green-500",
    },
    {
      label: "Outstanding Fees",
      amount: totals.outstanding,
      color: "bg-slate-300",
    },
  ];

  return (
    <section className="space-y-5 rounded-xl border bg-white p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">
            Fee Settlement Overview
          </h2>

          <p className="text-sm text-slate-500">
            Payments, concessions and outstanding fees
          </p>
        </div>

        <p className="text-xl font-bold">
          {money(original)}
        </p>
      </div>

      <div className="flex h-5 overflow-hidden rounded-full bg-slate-100">
        {items.map((item) => (
          <div
            key={item.label}
            className={item.color}
            style={{
              width: `${percentage(item.amount)}%`,
            }}
            title={`${item.label}: ${money(item.amount)}`}
          />
        ))}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {items.map((item) => (
          <div key={item.label}>
            <div className="flex items-center gap-2">
              <span
                className={`h-3 w-3 rounded-full ${item.color}`}
              />

              <span className="text-sm text-slate-500">
                {item.label}
              </span>
            </div>

            <p className="mt-1 font-semibold">
              {money(item.amount)}
            </p>

            <p className="text-xs text-slate-500">
              {percentage(item.amount).toFixed(1)}%
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}


function RecentPayments({ payments, isStaff }) {
  const recent = [...payments]
    .sort(
      (a, b) =>
        new Date(b.created_at) - new Date(a.created_at)
    )
    .slice(0, 5);

  return (
    <section className="rounded-xl border bg-white">
      <div className="flex items-center justify-between border-b p-5">
        <h2 className="text-lg font-semibold">
          Recent Transactions
        </h2>

        <Link
          to={isStaff ? "/payments" : "/my-payments"}
          className="text-sm font-medium text-teal-700"
        >
          View All
        </Link>
      </div>

      {recent.length === 0 ? (
        <p className="p-8 text-center text-slate-500">
          No payment transactions available.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                {isStaff && (
                  <th className="p-4">Student</th>
                )}

                <th className="p-4">Transaction</th>
                <th className="p-4">Amount</th>
                <th className="p-4">Status</th>
                <th className="p-4">Action</th>
              </tr>
            </thead>

            <tbody>
              {recent.map((payment) => (
                <tr
                  key={payment.id}
                  className="border-t"
                >
                  {isStaff && (
                    <td className="p-4">
                      {payment.student?.name ??
                        `Student #${payment.student_id}`}
                    </td>
                  )}

                  <td className="p-4">
                    <p className="font-medium uppercase">
                      {payment.payment_method.replaceAll("_", " ")}
                    </p>

                    <p className="text-xs text-slate-500">
                      {new Date(
                        payment.created_at
                      ).toLocaleDateString("en-IN")}
                    </p>
                  </td>

                  <td className="p-4 font-semibold">
                    {money(payment.amount)}
                  </td>

                  <td className="p-4">
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${
                        payment.status === "successful"
                          ? "bg-green-100 text-green-700"
                          : "bg-red-100 text-red-700"
                      }`}
                    >
                      {payment.status}
                    </span>
                  </td>

                  <td className="p-4">
                    <Link
                      to={`/payments/${payment.id}`}
                      className="font-medium text-teal-700"
                    >
                      View
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}


// ==========================================
// MAIN DASHBOARD
// ==========================================

export default function Dashboard() {
  const { user } = useAuth();

  const role = user?.role?.toLowerCase();

  const isStaff =
    role === "admin" || role === "accountant";

  const isStudent = role === "student";

  const [data, setData] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      setLoading(true);
      setError("");
      setData({});

      try {
        let requests = {};

        if (isStaff) {
          requests = {
            allocations: feeApi.getAllocations(),
            payments: paymentApi.getPayments(),
            paymentSummary: paymentApi.getSummary(),
            receiptSummary: receiptApi.getSummary(),
            scholarshipSummary: scholarshipApi.getSummary(),
          };
        } else if (isStudent) {
          requests = {
            allocations: feeApi.getMyFees(),
            payments: paymentApi.getMyPayments(),
            receipts: receiptApi.getMyReceipts(),
            applications: scholarshipApi.getMyApplications(),
          };
        }

        const keys = Object.keys(requests);

        const results = await Promise.allSettled(
          Object.values(requests)
        );

        if (!active) return;

        const dashboardData = {};
        const failures = [];

        results.forEach((result, index) => {
          const key = keys[index];

          if (result.status === "fulfilled") {
            dashboardData[key] = result.value.data;
          } else {
            failures.push(
              `${key}: ${errorMessage(result.reason)}`
            );
          }
        });

        setData(dashboardData);

        if (failures.length > 0) {
          setError(
            "Some dashboard information is unavailable. " +
            failures.join(" | ")
          );
        }
      } catch (err) {
        if (active) {
          setError(errorMessage(err));
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      active = false;
    };
  }, [isStaff, isStudent, user?.id, refreshKey]);

  const totals = calculateFeeTotals(
    data.allocations ?? []
  );

  const feeValue = (amount) =>
    data.allocations === undefined
      ? "Unavailable"
      : money(amount);

  const actions = isStaff
    ? [...staffActions]
    : isStudent
      ? [...studentActions]
      : [];

  if (role === "admin") {
    actions.push({
      title: "User Management",
      description: "Manage users and access roles",
      path: "/users",
      icon: Users,
    });
  }

  actions.push({
    title: "My Profile",
    description: "View your account information",
    path: "/profile",
    icon: User,
  });

  if (loading) return <Loading />;

  return (
    <div className="space-y-6">

      {/* WELCOME BANNER */}

      <section className="rounded-2xl bg-gradient-to-r from-slate-900 to-teal-900 p-7 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div>
            <p className="text-sm font-medium uppercase tracking-widest text-teal-200">
              EduFinance ERP
            </p>

            <h1 className="mt-2 text-3xl font-bold">
              Welcome back, {user?.name || "User"}
            </h1>

            <p className="mt-2 text-slate-300">
              {isStaff
                ? "Monitor and manage institutional finances."
                : isStudent
                  ? "Manage your fees, payments and scholarships."
                  : "Welcome to your financial management portal."}
            </p>

            <span className="mt-4 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-sm capitalize">
              <ShieldCheck size={16} />
              {role}
            </span>
          </div>

          <button
            onClick={() =>
              setRefreshKey((previous) => previous + 1)
            }
            className="flex items-center gap-2 rounded-lg bg-white/10 px-4 py-2 text-sm hover:bg-white/20"
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>
      </section>

      {error && <ErrorAlert message={error} />}


      {/* FINANCIAL STATISTICS */}

      {(isStaff || isStudent) && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              title={
                isStaff
                  ? "Total Allocated Fees"
                  : "Original Fees"
              }
              value={feeValue(totals.original)}
              icon={Wallet}
            />

            <StatCard
              title="Total Paid"
              value={feeValue(totals.paid)}
              icon={IndianRupee}
              color="text-teal-600"
            />

            <StatCard
              title="Scholarship Concessions"
              value={feeValue(totals.concession)}
              icon={GraduationCap}
              color="text-green-600"
            />

            <StatCard
              title="Outstanding Balance"
              value={feeValue(totals.outstanding)}
              icon={Clock}
              color="text-amber-600"
            />
          </div>

          {data.allocations !== undefined && (
            <FinancialOverview totals={totals} />
          )}
        </>
      )}


      {/* STAFF SERVICE STATISTICS */}

      {isStaff && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Successful Payments"
            value={
              data.paymentSummary?.successful_transactions ??
              "Unavailable"
            }
            icon={CheckCircle}
            color="text-green-600"
          />

          <StatCard
            title="Receipts Issued"
            value={
              data.receiptSummary?.total_receipts ??
              "Unavailable"
            }
            icon={ReceiptText}
          />

          <StatCard
            title="Active Scholarships"
            value={
              data.scholarshipSummary?.active_schemes ??
              "Unavailable"
            }
            icon={GraduationCap}
            color="text-teal-600"
          />

          <StatCard
            title="Pending Applications"
            value={
              data.scholarshipSummary?.pending_applications ??
              "Unavailable"
            }
            icon={ClipboardList}
            color="text-amber-600"
          />
        </div>
      )}


      {/* STUDENT SERVICE STATISTICS */}

      {isStudent && (
        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard
            title="Successful Payments"
            value={
              data.payments
                ? data.payments.filter(
                    (payment) =>
                      payment.status === "successful"
                  ).length
                : "Unavailable"
            }
            icon={CheckCircle}
            color="text-green-600"
          />

          <StatCard
            title="My Receipts"
            value={
              data.receipts?.length ?? "Unavailable"
            }
            icon={ReceiptText}
          />

          <StatCard
            title="Pending Scholarships"
            value={
              data.applications
                ? data.applications.filter(
                    (application) =>
                      application.status === "pending"
                  ).length
                : "Unavailable"
            }
            icon={GraduationCap}
            color="text-amber-600"
          />
        </div>
      )}


      {/* STUDENT PAYMENT ALERT */}

      {isStudent &&
        data.allocations !== undefined &&
        totals.outstanding > 0 && (
          <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-amber-200 bg-amber-50 p-5">
            <div>
              <h3 className="font-semibold text-amber-800">
                Outstanding Fee Balance
              </h3>

              <p className="mt-1 text-sm text-amber-700">
                You have {money(totals.outstanding)} in
                outstanding fees.
              </p>
            </div>

            <Link
              to="/my-fees"
              className={secondaryButton}
            >
              View Fees
            </Link>
          </section>
        )}


      {/* QUICK ACTIONS */}

      <section className="space-y-4">
        <h2 className="text-xl font-semibold">
          Quick Actions
        </h2>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {actions.map((action) => (
            <QuickAction
              key={action.path}
              action={action}
            />
          ))}
        </div>
      </section>


      {/* RECENT TRANSACTIONS */}

      {(isStaff || isStudent) &&
        data.payments !== undefined && (
          <RecentPayments
            payments={data.payments}
            isStaff={isStaff}
          />
        )}


      {/* PARENT ACCESS */}

      {role === "parent" && (
        <section className="rounded-xl border bg-white p-6">
          <h2 className="text-lg font-semibold">
            Parent Account
          </h2>

          <p className="mt-2 text-sm text-slate-600">
            Your account is active. Access to student financial
            records requires a verified parent-student association.
            This functionality is not currently enabled.
          </p>
        </section>
      )}

      <footer className="border-t py-4 text-center text-xs text-slate-500">
        EduFinance ERP — Fee and Financial Management System
      </footer>
    </div>
  );
}
