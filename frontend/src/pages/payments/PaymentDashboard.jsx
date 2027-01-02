import { useEffect, useState } from "react";

import {
  IndianRupee,
  CreditCard,
  CheckCircle2,
  XCircle,
  Smartphone,
  Landmark,
} from "lucide-react";

import { paymentApi } from "../../api/payments";

import {
  PageHeader,
  StatCard,
  Loading,
  ErrorAlert,
  money,
  errorMessage,
  inputClass,
} from "../../components/fees/FeeUI";

import {
  PaymentTable,
} from "../../components/payments/PaymentUI";

export default function PaymentDashboard() {
  const [payments, setPayments] = useState([]);
  const [summary, setSummary] = useState(null);

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [method, setMethod] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadData() {
      try {
        const [paymentResponse, summaryResponse] =
          await Promise.all([
            paymentApi.getPayments(),
            paymentApi.getSummary(),
          ]);

        if (active) {
          setPayments(paymentResponse.data);
          setSummary(summaryResponse.data);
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

    loadData();

    return () => {
      active = false;
    };
  }, []);

  const filtered = payments.filter((payment) => {
    const query = search.toLowerCase().trim();

    const matchesSearch = [
      payment.transaction_reference,
      payment.student?.name,
      payment.student?.email,
      payment.allocation?.structure?.name,
    ].some((value) =>
      String(value || "")
        .toLowerCase()
        .includes(query)
    );

    return (
      matchesSearch &&
      (!status || payment.status === status) &&
      (!method || payment.payment_method === method)
    );
  });

  if (loading) return <Loading />;

  if (error) {
    return <ErrorAlert message={error} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Payment Management"
        description="Monitor simulated fee payments and financial transactions."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Total Collected"
          value={money(summary?.total_collected)}
          icon={IndianRupee}
          color="text-teal-600"
        />

        <StatCard
          title="Total Transactions"
          value={summary?.total_transactions || 0}
          icon={CreditCard}
        />

        <StatCard
          title="Successful"
          value={summary?.successful_transactions || 0}
          icon={CheckCircle2}
          color="text-green-600"
        />

        <StatCard
          title="Failed"
          value={summary?.failed_transactions || 0}
          icon={XCircle}
          color="text-red-600"
        />
      </div>

      <h2 className="text-lg font-semibold">
        Collection by Payment Method
      </h2>

      <div className="grid gap-4 md:grid-cols-3">
        <StatCard
          title="UPI Collection"
          value={money(summary?.upi_collected)}
          icon={Smartphone}
        />

        <StatCard
          title="Card Collection"
          value={money(summary?.card_collected)}
          icon={CreditCard}
        />

        <StatCard
          title="Net Banking"
          value={money(summary?.net_banking_collected)}
          icon={Landmark}
        />
      </div>

      <div className="rounded-xl border bg-white p-4">
        <h2 className="mb-4 text-lg font-semibold">
          Transaction History
        </h2>

        <div className="grid gap-3 md:grid-cols-3">
          <input
            className={inputClass}
            placeholder="Search student or reference..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />

          <select
            className={inputClass}
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            <option value="successful">Successful</option>
            <option value="failed">Failed</option>
          </select>

          <select
            className={inputClass}
            value={method}
            onChange={(e) => setMethod(e.target.value)}
          >
            <option value="">All methods</option>
            <option value="upi">UPI</option>
            <option value="card">Card</option>
            <option value="net_banking">
              Net Banking
            </option>
          </select>
        </div>

        <p className="mt-3 text-sm text-slate-500">
          Showing {filtered.length} transactions
        </p>
      </div>

      <PaymentTable
        payments={filtered}
        showStudent
      />
    </div>
  );
}