import { useEffect, useState } from "react";

import { Link } from "react-router-dom";

import {
  IndianRupee,
  Wallet,
  CheckCircle2,
  CalendarDays,
  CreditCard,
  History,
  AlertCircle,
} from "lucide-react";

import { feeApi } from "../../api/fees";

import {
  PageHeader,
  StatCard,
  StatusBadge,
  Loading,
  ErrorAlert,
  EmptyState,
  money,
  errorMessage,
} from "../../components/fees/FeeUI";

export default function MyFees() {
  const [allocations, setAllocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Load authenticated student's fee allocations

  useEffect(() => {
    let active = true;

    async function loadMyFees() {
      try {
        const response = await feeApi.getMyFees();

        if (active) {
          setAllocations(response.data);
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

    loadMyFees();

    return () => {
      active = false;
    };
  }, []);

  // Financial summary using integer cents

  const totalAmount =
    allocations.reduce(
      (sum, allocation) =>
        sum +
        Math.round(Number(allocation.total_amount) * 100),
      0
    ) / 100;

  const totalPaid =
    allocations.reduce(
      (sum, allocation) =>
        sum +
        Math.round(Number(allocation.paid_amount) * 100),
      0
    ) / 100;

  const totalOutstanding =
    allocations.reduce(
      (sum, allocation) =>
        sum +
        Math.round(
          Number(allocation.outstanding_amount) * 100
        ),
      0
    ) / 100;

  // Format date without timezone conversion

  function formatDate(value) {
    if (!value) return "Not available";

    const [year, month, day] = value.split("-");

    return new Date(
      Number(year),
      Number(month) - 1,
      Number(day)
    ).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  }

  // Check whether an unpaid allocation is overdue

  function isOverdue(allocation) {
    if (
      !allocation.due_date ||
      Number(allocation.outstanding_amount) <= 0
    ) {
      return false;
    }

    const today = new Date();

    const localDate = [
      today.getFullYear(),
      String(today.getMonth() + 1).padStart(2, "0"),
      String(today.getDate()).padStart(2, "0"),
    ].join("-");

    return allocation.due_date < localDate;
  }

  // Loading and error states

  if (loading) return <Loading />;

  if (error) {
    return <ErrorAlert message={error} />;
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}

      <PageHeader
        title="My Fees"
        description="View your allocated fees, outstanding balances and payment information."
        action={
          <Link
            to="/my-payments"
            className="inline-flex items-center gap-2 rounded-lg
              bg-teal-700 px-4 py-2.5 font-medium text-white
              hover:bg-teal-800"
          >
            <History size={18} />
            Payment History
          </Link>
        }
      />

      {/* Financial Summary Cards */}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <StatCard
          title="Total Allocated Fees"
          value={money(totalAmount)}
          icon={IndianRupee}
          color="text-blue-600"
        />

        <StatCard
          title="Total Paid"
          value={money(totalPaid)}
          icon={CheckCircle2}
          color="text-green-600"
        />

        <StatCard
          title="Outstanding Balance"
          value={money(totalOutstanding)}
          icon={Wallet}
          color="text-orange-600"
        />
      </div>

      {/* Outstanding Balance Notification */}

      {totalOutstanding > 0 && (
        <div className="flex items-start gap-3 rounded-xl
          border border-amber-200 bg-amber-50 p-4"
        >
          <AlertCircle
            size={22}
            className="mt-0.5 shrink-0 text-amber-600"
          />

          <div>
            <p className="font-semibold text-amber-800">
              Outstanding Fee Balance
            </p>

            <p className="mt-1 text-sm text-amber-700">
              You have an outstanding balance of{" "}
              <strong>{money(totalOutstanding)}</strong>.
              You can make full or partial payments using
              the available payment methods.
            </p>
          </div>
        </div>
      )}

      {/* Fully Paid Notification */}

      {allocations.length > 0 &&
        totalOutstanding === 0 && (
          <div className="flex items-center gap-3 rounded-xl
            border border-green-200 bg-green-50 p-4"
          >
            <CheckCircle2
              size={24}
              className="shrink-0 text-green-600"
            />

            <div>
              <p className="font-semibold text-green-800">
                All Fees Paid
              </p>

              <p className="text-sm text-green-700">
                You have no outstanding fee balance.
              </p>
            </div>
          </div>
        )}

      {/* Fee Allocation Heading */}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xl font-semibold text-slate-800">
          Fee Allocations
        </h2>

        <span className="text-sm text-slate-500">
          {allocations.length} allocation(s)
        </span>
      </div>

      {/* Empty State */}

      {allocations.length === 0 ? (
        <EmptyState
          message="No fee allocations have been assigned to your account."
        />
      ) : (
        <div className="grid gap-5 xl:grid-cols-2">
          {allocations.map((allocation) => {
            const total = Number(
              allocation.total_amount
            );

            const paid = Number(
              allocation.paid_amount
            );

            const outstanding = Number(
              allocation.outstanding_amount
            );

            const progress =
              total > 0
                ? Math.min(
                    100,
                    Math.max(0, (paid / total) * 100)
                  )
                : 0;

            const overdue = isOverdue(allocation);

            return (
              <div
                key={allocation.id}
                className="overflow-hidden rounded-xl
                  border border-slate-200 bg-white shadow-sm"
              >
                {/* Allocation Header */}

                <div className="border-b bg-slate-50 p-5">
                  <div className="flex flex-wrap items-start
                    justify-between gap-3"
                  >
                    <div>
                      <h3 className="text-lg font-semibold
                        text-slate-800"
                      >
                        {allocation.structure?.name}
                      </h3>

                      <p className="mt-1 text-sm text-slate-500">
                        {allocation.structure?.program}
                      </p>
                    </div>

                    <StatusBadge
                      status={allocation.status}
                    />
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2">
                    <span className="rounded-md bg-slate-200
                      px-2.5 py-1 text-xs text-slate-700"
                    >
                      Academic Year:{" "}
                      {allocation.structure?.academic_year}
                    </span>

                    <span className="rounded-md bg-slate-200
                      px-2.5 py-1 text-xs text-slate-700"
                    >
                      Semester{" "}
                      {allocation.structure?.semester}
                    </span>
                  </div>
                </div>

                {/* Allocation Financial Details */}

                <div className="space-y-5 p-5">
                  <div className="grid grid-cols-2 gap-4
                    sm:grid-cols-3"
                  >
                    <div>
                      <p className="text-sm text-slate-500">
                        Total Fee
                      </p>

                      <p className="mt-1 text-lg font-semibold
                        text-slate-800"
                      >
                        {money(total)}
                      </p>
                    </div>

                    <div>
                      <p className="text-sm text-slate-500">
                        Paid Amount
                      </p>

                      <p className="mt-1 text-lg font-semibold
                        text-green-600"
                      >
                        {money(paid)}
                      </p>
                    </div>

                    <div>
                      <p className="text-sm text-slate-500">
                        Outstanding
                      </p>

                      <p className="mt-1 text-lg font-semibold
                        text-orange-600"
                      >
                        {money(outstanding)}
                      </p>
                    </div>
                  </div>

                  {/* Payment Progress */}

                  <div>
                    <div className="mb-2 flex items-center
                      justify-between text-sm"
                    >
                      <span className="font-medium text-slate-600">
                        Payment Progress
                      </span>

                      <span className="font-semibold text-teal-700">
                        {progress.toFixed(1)}%
                      </span>
                    </div>

                    <div className="h-3 overflow-hidden
                      rounded-full bg-slate-200"
                    >
                      <div
                        className={`h-full rounded-full
                          transition-all duration-300 ${
                            progress >= 100
                              ? "bg-green-600"
                              : "bg-teal-600"
                          }`}
                        style={{
                          width: `${progress}%`,
                        }}
                      />
                    </div>

                    <p className="mt-2 text-xs text-slate-500">
                      {money(paid)} paid out of{" "}
                      {money(total)}
                    </p>
                  </div>

                  {/* Due Date */}

                  <div className="flex flex-wrap items-center
                    justify-between gap-3 rounded-lg
                    bg-slate-50 p-3"
                  >
                    <div className="flex items-center gap-2">
                      <CalendarDays
                        size={18}
                        className="text-slate-500"
                      />

                      <span className="text-sm text-slate-600">
                        Due Date:
                      </span>

                      <span className="text-sm font-medium
                        text-slate-800"
                      >
                        {formatDate(allocation.due_date)}
                      </span>
                    </div>

                    {overdue && (
                      <span className="rounded-full bg-red-100
                        px-3 py-1 text-xs font-medium text-red-700"
                      >
                        Overdue
                      </span>
                    )}
                  </div>

                  {/* Payment Actions - NEW S02 Integration */}

                  <div className="flex flex-wrap items-center
                    gap-3 border-t pt-4"
                  >
                    {outstanding > 0 ? (
                      <Link
                        to={`/payments/make/${allocation.id}`}
                        className="inline-flex items-center
                          justify-center gap-2 rounded-lg
                          bg-teal-700 px-5 py-2.5
                          font-medium text-white
                          hover:bg-teal-800"
                      >
                        <CreditCard size={18} />
                        Pay Now
                      </Link>
                    ) : (
                      <span className="inline-flex items-center
                        gap-2 rounded-lg bg-green-100
                        px-4 py-2.5 font-medium text-green-700"
                      >
                        <CheckCircle2 size={18} />
                        Fully Paid
                      </span>
                    )}

                    <Link
                      to="/my-payments"
                      className="inline-flex items-center
                        gap-2 rounded-lg border border-slate-300
                        px-5 py-2.5 font-medium text-slate-700
                        hover:bg-slate-50"
                    >
                      <History size={18} />
                      Payment History
                    </Link>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Payment Gateway Notice */}

      <div className="rounded-xl border border-slate-200
        bg-white p-4 text-sm text-slate-500"
      >
        <strong className="text-slate-700">
          Note:
        </strong>{" "}
        Payments are currently processed using a simulated
        payment gateway for academic demonstration.
        No real money is transferred.
      </div>
    </div>
  );
}