import { useEffect, useState } from "react";

import {
  Link,
  useParams,
} from "react-router-dom";

import {
  CheckCircle2,
  XCircle,
  ArrowLeft,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";
import { paymentApi } from "../../api/payments";

import {
  Loading,
  ErrorAlert,
  money,
  errorMessage,
  primaryButton,
  secondaryButton,
} from "../../components/fees/FeeUI";

import {
  PaymentStatusBadge,
  PaymentMethodLabel,
} from "../../components/payments/PaymentUI";

export default function PaymentDetails() {
  const { paymentId } = useParams();
  const { user } = useAuth();

  const [payment, setPayment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const isStudent = user?.role === "student";

  const backPath = isStudent
    ? "/my-payments"
    : "/payments";

  useEffect(() => {
    let active = true;

    paymentApi
      .getPayment(paymentId)
      .then((response) => {
        if (active) {
          setPayment(response.data);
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
  }, [paymentId]);

  if (loading) return <Loading />;

  if (!payment) {
    return (
      <div className="space-y-4">
        <ErrorAlert message={error} />

        <Link
          to={backPath}
          className={secondaryButton}
        >
          Back to Payments
        </Link>
      </div>
    );
  }

  const successful =
    payment.status === "successful";

  const fields = [
    ["Transaction Reference", payment.transaction_reference],
    ["Student", payment.student?.name],
    ["Student Email", payment.student?.email],
    ["Fee Structure", payment.allocation?.structure?.name],
    ["Academic Year", payment.allocation?.structure?.academic_year],
    ["Payment Amount", money(payment.amount)],
    [
      "Processed At",
      new Date(payment.processed_at).toLocaleString("en-IN"),
    ],
    ["Gateway Reference", payment.gateway_reference || "Not available"],
  ];

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Link
        to={backPath}
        className="inline-flex items-center gap-2 text-teal-700"
      >
        <ArrowLeft size={18} />
        Back to Payments
      </Link>

      <div className="overflow-hidden rounded-2xl border bg-white">
        <div
          className={`p-8 text-center ${
            successful
              ? "bg-green-50"
              : "bg-red-50"
          }`}
        >
          {successful ? (
            <CheckCircle2
              size={64}
              className="mx-auto text-green-600"
            />
          ) : (
            <XCircle
              size={64}
              className="mx-auto text-red-600"
            />
          )}

          <h1 className="mt-4 text-2xl font-bold">
            {successful
              ? "Payment Successful"
              : "Payment Failed"}
          </h1>

          <p className="mt-3 text-4xl font-bold">
            {money(payment.amount)}
          </p>

          <div className="mt-4">
            <PaymentStatusBadge
              status={payment.status}
            />
          </div>

          {!successful && (
            <p className="mt-3 text-red-700">
              {payment.failure_reason}
            </p>
          )}
        </div>

        <div className="space-y-4 p-6">
          {fields.map(([label, value]) => (
            <div
              key={label}
              className="flex flex-wrap justify-between gap-2 border-b pb-3"
            >
              <span className="text-slate-500">
                {label}
              </span>

              <span className="max-w-full break-all font-medium">
                {value || "—"}
              </span>
            </div>
          ))}

          <div className="flex justify-between border-b pb-3">
            <span className="text-slate-500">
              Payment Method
            </span>

            <PaymentMethodLabel
              method={payment.payment_method}
            />
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <h3 className="mb-3 font-semibold">
              Current Fee Balance
            </h3>

            <div className="flex justify-between">
              <span>Total Fee</span>
              <strong>
                {money(payment.allocation.total_amount)}
              </strong>
            </div>

            <div className="mt-2 flex justify-between">
              <span>Total Paid</span>
              <strong className="text-green-700">
                {money(payment.allocation.paid_amount)}
              </strong>
            </div>

            <div className="mt-2 flex justify-between">
              <span>Outstanding</span>
              <strong className="text-teal-700">
                {money(
                  payment.allocation.outstanding_amount
                )}
              </strong>
            </div>
          </div>

          <p className="text-center text-sm text-slate-500">
            Simulated transaction — no real money transferred.
          </p>

          <div className="flex flex-wrap justify-center gap-3">
            <Link
              to={backPath}
              className={secondaryButton}
            >
              Payment History
            </Link>

            {isStudent && (
              <Link
                to="/my-fees"
                className={primaryButton}
              >
                My Fees
              </Link>
            )}

            {isStudent &&
              !successful &&
              Number(
                payment.allocation.outstanding_amount
              ) > 0 && (
                <Link
                  to={`/payments/make/${payment.allocation_id}`}
                  className={primaryButton}
                >
                  Retry Payment
                </Link>
              )}
          </div>
        </div>
      </div>
    </div>
  );
}