
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Wallet,
  IndianRupee,
  GraduationCap,
  CreditCard,
  CheckCircle,
} from "lucide-react";

import { feeApi } from "../../api/fees";

import {
  PageHeader,
  StatCard,
  Loading,
  ErrorAlert,
  money,
  errorMessage,
  primaryButton,
  secondaryButton,
} from "../../components/fees/FeeUI";

export default function MyFees() {
  const [allocations, setAllocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadFees() {
      try {
        const response = await feeApi.getMyFees();
        setAllocations(response.data);
      } catch (err) {
        setError(errorMessage(err));
      } finally {
        setLoading(false);
      }
    }

    loadFees();
  }, []);

  function total(field) {
    return allocations.reduce(
      (sum, allocation) =>
        sum + Math.round(Number(allocation[field] ?? 0) * 100),
      0
    ) / 100;
  }

  if (loading) return <Loading />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Fees"
        description="View fee allocations, payments and scholarship concessions."
        action={
          <Link
            to="/my-scholarships"
            className={secondaryButton}
          >
            <GraduationCap size={18} />
            Scholarships
          </Link>
        }
      />

      {error && <ErrorAlert message={error} />}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Original Fees"
          value={money(total("total_amount"))}
          icon={Wallet}
        />

        <StatCard
          title="Total Paid"
          value={money(total("paid_amount"))}
          icon={CreditCard}
          color="text-blue-600"
        />

        <StatCard
          title="Scholarship Concessions"
          value={money(total("concession_amount"))}
          icon={GraduationCap}
          color="text-green-600"
        />

        <StatCard
          title="Outstanding Balance"
          value={money(total("outstanding_amount"))}
          icon={IndianRupee}
          color="text-amber-600"
        />
      </div>

      <div className="flex flex-wrap gap-3">
        <Link to="/my-payments" className={secondaryButton}>
          Payment History
        </Link>

        <Link to="/my-receipts" className={secondaryButton}>
          My Receipts
        </Link>
      </div>

      {allocations.map((allocation) => {
        const original = Number(allocation.total_amount);
        const paid = Number(allocation.paid_amount);
        const concession = Number(allocation.concession_amount ?? 0);
        const outstanding = Number(allocation.outstanding_amount);

        const netPayable = Number(
          allocation.net_payable_amount ?? original - concession
        );

        const paidPercent =
          original > 0 ? (paid / original) * 100 : 0;

        const concessionPercent =
          original > 0 ? (concession / original) * 100 : 0;

        const today = new Date();

        const localDate = [
          today.getFullYear(),
          String(today.getMonth() + 1).padStart(2, "0"),
          String(today.getDate()).padStart(2, "0"),
        ].join("-");

        const overdue =
          outstanding > 0 && allocation.due_date < localDate;

        return (
          <div
            key={allocation.id}
            className="space-y-5 rounded-xl border bg-white p-6"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-semibold">
                  {allocation.structure.name}
                </h2>

                <p className="text-sm text-slate-500">
                  {allocation.structure.program} · Semester{" "}
                  {allocation.structure.semester} ·{" "}
                  {allocation.structure.academic_year}
                </p>
              </div>

              <span
                className={`rounded-full px-3 py-1 text-sm font-medium ${
                  outstanding === 0
                    ? "bg-green-100 text-green-700"
                    : "bg-amber-100 text-amber-700"
                }`}
              >
                {outstanding === 0
                  ? "Settled"
                  : allocation.status.replaceAll("_", " ")}
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {[
                ["Original Fees", original],
                ["Scholarship", concession],
                ["Net Payable", netPayable],
                ["Amount Paid", paid],
                ["Outstanding", outstanding],
              ].map(([label, amount]) => (
                <div key={label} className="rounded-lg bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">
                    {label}
                  </p>

                  <p
                    className={`mt-1 font-semibold ${
                      label === "Scholarship"
                        ? "text-green-700"
                        : ""
                    }`}
                  >
                    {money(amount)}
                  </p>
                </div>
              ))}
            </div>

            <div>
              <div className="flex h-3 overflow-hidden rounded-full bg-slate-200">
                <div
                  className="bg-blue-600"
                  style={{ width: `${paidPercent}%` }}
                />

                <div
                  className="bg-green-500"
                  style={{ width: `${concessionPercent}%` }}
                />
              </div>

              <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-500">
                <span>🔵 Actual Payments</span>
                <span>🟢 Scholarship Concessions</span>
                <span>⚪ Outstanding Fees</span>
              </div>
            </div>

            <p className="text-sm text-slate-500">
              Due Date: {allocation.due_date}
            </p>

            {overdue && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                This fee allocation is overdue.
              </p>
            )}

            {outstanding > 0 ? (
              <div className="flex flex-wrap gap-3">
                <Link
                  to={`/payments/make/${allocation.id}`}
                  className={primaryButton}
                >
                  Pay Now
                </Link>

                <Link
                  to="/my-scholarships"
                  className={secondaryButton}
                >
                  Apply for Scholarship
                </Link>
              </div>
            ) : (
              <p className="flex items-center gap-2 text-green-700">
                <CheckCircle size={18} />
                Fee allocation fully settled
              </p>
            )}
          </div>
        );
      })}

      {!error && allocations.length === 0 && (
        <div className="rounded-xl border bg-white p-8 text-center text-slate-500">
          No fee allocations found.
        </div>
      )}
    </div>
  );
}
