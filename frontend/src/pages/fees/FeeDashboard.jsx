import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  Layers,
  FileText,
  Users,
  Wallet,
  CircleCheck,
  IndianRupee,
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
  primaryButton,
} from "../../components/fees/FeeUI";

export default function FeeDashboard() {
  const [categories, setCategories] = useState([]);
  const [structures, setStructures] = useState([]);
  const [allocations, setAllocations] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      try {
        const [c, s, a] = await Promise.all([
          feeApi.getCategories(),
          feeApi.getStructures(),
          feeApi.getAllocations(),
        ]);

        if (!active) return;

        setCategories(c.data);
        setStructures(s.data);
        setAllocations(a.data);
      } catch (err) {
        if (active) setError(errorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }

    loadDashboard();

    return () => {
      active = false;
    };
  }, []);

  const activeStructures = structures.filter(
    (item) => item.status === "active"
  ).length;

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
        title="Fee Management"
        description="Manage academic fees and student financial records."
        action={
          <Link
            to="/fees/allocations"
            className={primaryButton}
          >
            Manage Allocations
          </Link>
        }
      />

      <ErrorAlert message={error} />

      {!error && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            <StatCard
              title="Fee Categories"
              value={categories.length}
              icon={Layers}
            />

            <StatCard
              title="Active Structures"
              value={activeStructures}
              icon={FileText}
            />

            <StatCard
              title="Student Allocations"
              value={allocations.length}
              icon={Users}
            />

            <StatCard
              title="Total Allocated"
              value={money(sum("total_amount"))}
              icon={Wallet}
            />

            <StatCard
              title="Total Collected"
              value={money(sum("paid_amount"))}
              icon={CircleCheck}
              color="text-green-600"
            />

            <StatCard
              title="Outstanding Balance"
              value={money(sum("outstanding_amount"))}
              icon={IndianRupee}
              color="text-amber-600"
            />
          </div>

          <div className="mt-6 rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="mb-4 text-lg font-semibold">
              Recent Student Allocations
            </h2>

            {allocations.length === 0 ? (
              <EmptyState message="No fee allocations yet." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-600">
                    <tr>
                      {[
                        "Student",
                        "Fee Structure",
                        "Total",
                        "Outstanding",
                        "Status",
                      ].map((heading) => (
                        <th
                          key={heading}
                          className="p-3"
                        >
                          {heading}
                        </th>
                      ))}
                    </tr>
                  </thead>

                  <tbody>
                    {[...allocations]
                      .sort((a, b) => b.id - a.id)
                      .slice(0, 5)
                      .map((item) => (
                        <tr
                          key={item.id}
                          className="border-b border-slate-100"
                        >
                          <td className="p-3 font-medium">
                            {item.student?.name}
                          </td>

                          <td className="p-3">
                            {item.structure?.name}
                          </td>

                          <td className="p-3">
                            {money(item.total_amount)}
                          </td>

                          <td className="p-3">
                            {money(item.outstanding_amount)}
                          </td>

                          <td className="p-3">
                            <StatusBadge status={item.status} />
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}