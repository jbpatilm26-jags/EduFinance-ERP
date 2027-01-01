import { useEffect, useState } from "react";

import {
  Wallet,
  CircleCheck,
  IndianRupee,
  CalendarDays,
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

function localDate() {
  const date = new Date();

  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, "0"),
    String(date.getDate()).padStart(2, "0"),
  ].join("-");
}

function formatDate(value) {
  return new Date(`${value}T00:00:00`).toLocaleDateString(
    "en-IN",
    {
      day: "numeric",
      month: "long",
      year: "numeric",
    }
  );
}

export default function MyFees() {
  const [allocations, setAllocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadMyFees() {
      try {
        const response = await feeApi.getMyFees();

        if (active) setAllocations(response.data);
      } catch (err) {
        if (active) setError(errorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }

    loadMyFees();

    return () => {
      active = false;
    };
  }, []);

  const sum = (field) =>
    allocations.reduce(
      (total, item) =>
        total + Math.round(Number(item[field] || 0) * 100),
      0
    ) / 100;

  if (loading) return <Loading />;

  return (
    <div>
      <PageHeader
        title="My Fees"
        description="View your academic fees and payment information."
      />

      <ErrorAlert message={error} />

      {!error && (
        <>
          <div className="mb-6 grid gap-4 md:grid-cols-3">
            <StatCard
              title="Total Fees"
              value={money(sum("total_amount"))}
              icon={Wallet}
            />

            <StatCard
              title="Amount Paid"
              value={money(sum("paid_amount"))}
              icon={CircleCheck}
              color="text-green-600"
            />

            <StatCard
              title="Outstanding"
              value={money(sum("outstanding_amount"))}
              icon={IndianRupee}
              color="text-amber-600"
            />
          </div>

          <h2 className="mb-4 text-lg font-semibold">
            My Fee Allocations
          </h2>

          {allocations.length === 0 ? (
            <div className="rounded-xl border border-slate-200 bg-white">
              <EmptyState message="No fees have been allocated to your account yet." />
            </div>
          ) : (
            <div className="space-y-4">
              {allocations.map((item) => {
                const total = Number(item.total_amount);
                const paid = Number(item.paid_amount);

                const progress =
                  total > 0
                    ? Math.min(
                        100,
                        Math.max(0, (paid / total) * 100)
                      )
                    : 0;

                const overdue =
                  item.due_date < localDate() &&
                  Number(item.outstanding_amount) > 0;

                return (
                  <div
                    key={item.id}
                    className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                  >
                    <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h3 className="text-lg font-bold">
                          {item.structure?.name}
                        </h3>

                        <p className="mt-1 text-sm text-slate-500">
                          {item.structure?.program}
                        </p>

                        <p className="text-sm text-slate-500">
                          {item.structure?.academic_year}
                          {" | Semester "}
                          {item.structure?.semester}
                        </p>
                      </div>

                      <StatusBadge status={item.status} />
                    </div>

                    <div className="grid gap-4 sm:grid-cols-3">
                      <div>
                        <p className="text-sm text-slate-500">
                          Total Fee
                        </p>

                        <p className="mt-1 text-xl font-semibold">
                          {money(item.total_amount)}
                        </p>
                      </div>

                      <div>
                        <p className="text-sm text-slate-500">
                          Amount Paid
                        </p>

                        <p className="mt-1 text-xl font-semibold text-green-600">
                          {money(item.paid_amount)}
                        </p>
                      </div>

                      <div>
                        <p className="text-sm text-slate-500">
                          Outstanding
                        </p>

                        <p className="mt-1 text-xl font-semibold text-amber-600">
                          {money(item.outstanding_amount)}
                        </p>
                      </div>
                    </div>

                    <div className="mt-5">
                      <div className="mb-2 flex justify-between text-sm text-slate-500">
                        <span>Payment Progress</span>
                        <span>{progress.toFixed(1)}%</span>
                      </div>

                      <div
                        role="progressbar"
                        aria-label="Payment progress"
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-valuenow={progress}
                        className="h-2 overflow-hidden rounded-full bg-slate-200"
                      >
                        <div
                          className="h-full rounded-full bg-green-500"
                          style={{ width: `${progress}%` }}
                        />
                      </div>
                    </div>

                    <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4 text-sm">
                      <CalendarDays
                        size={18}
                        className="text-slate-500"
                      />

                      <span>
                        Due Date: {formatDate(item.due_date)}
                      </span>

                      {overdue && (
                        <span className="rounded-full bg-red-100 px-3 py-1 text-xs font-medium text-red-700">
                          Overdue
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}