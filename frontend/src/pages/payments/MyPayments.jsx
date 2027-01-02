import { useEffect, useState } from "react";

import { Link } from "react-router-dom";

import {
  IndianRupee,
  CheckCircle2,
  XCircle,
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
  primaryButton,
} from "../../components/fees/FeeUI";

import {
  PaymentTable,
} from "../../components/payments/PaymentUI";

export default function MyPayments() {
  const [payments, setPayments] = useState([]);
  const [status, setStatus] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    paymentApi
      .getMyPayments()
      .then((response) => {
        if (active) {
          setPayments(response.data);
        }
      })
      .catch((err) => {
        if (active) {
          setError(errorMessage(err));
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  const successful = payments.filter(
    (payment) => payment.status === "successful"
  );

  const failed = payments.filter(
    (payment) => payment.status === "failed"
  );

  const totalPaid =
    successful.reduce(
      (sum, payment) =>
        sum + Math.round(Number(payment.amount) * 100),
      0
    ) / 100;

  const filtered = payments.filter(
    (payment) => !status || payment.status === status
  );

  if (loading) return <Loading />;

  if (error) {
    return <ErrorAlert message={error} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Payments"
        description="View your fee payment history and transaction details."
        action={
          <Link
            to="/my-fees"
            className={primaryButton}
          >
            View My Fees
          </Link>
        }
      />

      <div className="grid gap-4 md:grid-cols-3">
        <StatCard
          title="Total Paid"
          value={money(totalPaid)}
          icon={IndianRupee}
          color="text-teal-600"
        />

        <StatCard
          title="Successful Payments"
          value={successful.length}
          icon={CheckCircle2}
          color="text-green-600"
        />

        <StatCard
          title="Failed Payments"
          value={failed.length}
          icon={XCircle}
          color="text-red-600"
        />
      </div>

      <div className="flex items-center justify-between gap-4">
        <h2 className="text-lg font-semibold">
          Transaction History
        </h2>

        <select
          className={`${inputClass} max-w-48`}
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="">All payments</option>
          <option value="successful">Successful</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      <PaymentTable payments={filtered} />
    </div>
  );
}