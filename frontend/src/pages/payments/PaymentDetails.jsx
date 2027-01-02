import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  Link,
  useNavigate,
  useParams,
} from "react-router-dom";

import {
  ArrowLeft,
  CheckCircle2,
  XCircle,
  ReceiptText,
  CreditCard,
  Wallet,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";

import { paymentApi } from "../../api/payments";

import { receiptApi } from "../../api/receipts";

import {
  PageHeader,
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


function DetailRow({ label, children }) {
  return (
    <div className="grid gap-1 border-b border-slate-100 py-3 sm:grid-cols-2">

      <span className="text-sm text-slate-500">
        {label}
      </span>

      <div className="break-all text-sm font-medium text-slate-800 sm:text-right">
        {children}
      </div>

    </div>
  );
}


function formatDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleString(
    "en-IN",
    {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: "Asia/Kolkata",
    }
  );
}


export default function PaymentDetails() {
  const { paymentId } = useParams();

  const { user } = useAuth();

  const navigate = useNavigate();

  const [payment, setPayment] = useState(null);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const [receiptError, setReceiptError] =
    useState("");

  const [generating, setGenerating] =
    useState(false);

  const generatingRef = useRef(false);


  const isStudent =
    user?.role === "student";


  const backPath = isStudent
    ? "/my-payments"
    : "/payments";


  useEffect(() => {
    let active = true;

    async function loadPayment() {
      setLoading(true);
      setError("");
      setReceiptError("");
      setPayment(null);

      try {
        const response =
          await paymentApi.getPayment(paymentId);

        if (active) {
          setPayment(response.data);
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

    loadPayment();

    return () => {
      active = false;
    };
  }, [paymentId]);


  async function handleGenerateReceipt() {
    if (
      !payment ||
      payment.status !== "successful" ||
      generatingRef.current
    ) {
      return;
    }

    generatingRef.current = true;

    setGenerating(true);

    setReceiptError("");

    try {
      const response =
        await receiptApi.generateReceipt(
          payment.id
        );

      navigate(
        `/receipts/${response.data.id}`
      );

    } catch (err) {
      setReceiptError(errorMessage(err));

    } finally {
      generatingRef.current = false;

      setGenerating(false);
    }
  }


  if (loading) return <Loading />;

  if (error) {
    return (
      <div className="space-y-4">

        <Link
          to={backPath}
          className={secondaryButton}
        >
          <ArrowLeft size={18} />
          Back to Payments
        </Link>

        <ErrorAlert message={error} />

      </div>
    );
  }

  if (!payment) return null;


  const successful =
    payment.status === "successful";

  const allocation = payment.allocation;

  const outstanding = Number(
    allocation?.outstanding_amount || 0
  );


  return (
    <div className="space-y-6">

      <PageHeader
        title="Payment Details"
        description="View transaction information and payment confirmation."
        action={
          <Link
            to={backPath}
            className={secondaryButton}
          >
            <ArrowLeft size={18} />
            Back to Payments
          </Link>
        }
      />


      <div className="mx-auto max-w-3xl space-y-6">

        {/* Payment Result */}

        <div
          className={`rounded-2xl border p-8 text-center ${
            successful
              ? "border-green-200 bg-green-50"
              : "border-red-200 bg-red-50"
          }`}
        >

          {successful ? (

            <CheckCircle2
              size={58}
              className="mx-auto mb-4 text-green-600"
            />

          ) : (

            <XCircle
              size={58}
              className="mx-auto mb-4 text-red-600"
            />

          )}


          <h2
            className={`text-2xl font-bold ${
              successful
                ? "text-green-800"
                : "text-red-800"
            }`}
          >

            {successful
              ? "Payment Successful"
              : "Payment Failed"}

          </h2>


          <p className="mt-3 text-4xl font-bold text-slate-800">
            {money(payment.amount)}
          </p>


          <div className="mt-4 flex justify-center">

            <PaymentStatusBadge
              status={payment.status}
            />

          </div>


          {!successful && (

            <p className="mt-4 text-sm text-red-700">

              {payment.failure_reason ||
                "Payment could not be completed."}

            </p>

          )}

        </div>


        {/* Transaction Information */}

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">

          <h3 className="mb-3 text-lg font-semibold text-slate-800">
            Transaction Information
          </h3>


          <DetailRow label="Transaction Reference">
            {payment.transaction_reference}
          </DetailRow>


          <DetailRow label="Student Name">
            {payment.student?.name || "—"}
          </DetailRow>


          <DetailRow label="Student Email">
            {payment.student?.email || "—"}
          </DetailRow>


          <DetailRow label="Fee Structure">
            {allocation?.structure?.name || "—"}
          </DetailRow>


          <DetailRow label="Academic Year">
            {allocation?.structure?.academic_year || "—"}
          </DetailRow>


          <DetailRow label="Payment Method">

            <div className="flex sm:justify-end">

              <PaymentMethodLabel
                method={payment.payment_method}
              />

            </div>

          </DetailRow>


          <DetailRow label="Processed On">
            {formatDate(payment.processed_at)}
          </DetailRow>


          <DetailRow label="Gateway Reference">
            {payment.gateway_reference || "—"}
          </DetailRow>

        </div>


        {/* Current Fee Balance */}

        {allocation && (

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">

            <h3 className="mb-3 flex items-center gap-2 text-lg font-semibold text-slate-800">

              <Wallet size={21} />

              Current Fee Balance

            </h3>


            <DetailRow label="Total Allocated Fee">
              {money(allocation.total_amount)}
            </DetailRow>


            <DetailRow label="Total Paid">

              <span className="text-green-700">
                {money(allocation.paid_amount)}
              </span>

            </DetailRow>


            <DetailRow label="Outstanding Balance">

              <span
                className={
                  outstanding > 0
                    ? "text-orange-600"
                    : "text-green-700"
                }
              >
                {money(outstanding)}
              </span>

            </DetailRow>

          </div>

        )}


        {/* Receipt Management Integration */}

        {successful && (

          <div className="rounded-xl border border-teal-200 bg-teal-50 p-6">

            <div className="flex items-start gap-3">

              <ReceiptText
                size={30}
                className="shrink-0 text-teal-700"
              />

              <div>

                <h3 className="text-lg font-semibold text-teal-800">
                  Payment Receipt
                </h3>

                <p className="mt-2 text-sm leading-relaxed text-teal-700">

                  Generate and download the receipt
                  for this successful transaction.
                  If a receipt has already been
                  issued, the existing receipt
                  will be retrieved automatically.

                </p>

              </div>

            </div>


            {receiptError && (

              <div className="mt-4">

                <ErrorAlert
                  message={receiptError}
                />

              </div>

            )}


            <button
              type="button"
              onClick={handleGenerateReceipt}
              disabled={generating}
              className={`${primaryButton} mt-5 disabled:cursor-not-allowed disabled:opacity-50`}
            >

              <ReceiptText size={18} />

              {generating
                ? "Generating Receipt..."
                : "Generate / View Receipt"}

            </button>

          </div>

        )}


        {/* Navigation Actions */}

        <div className="flex flex-wrap gap-3">

          <Link
            to={backPath}
            className={secondaryButton}
          >
            Payment History
          </Link>


          {isStudent && (

            <Link
              to="/my-fees"
              className={secondaryButton}
            >
              My Fees
            </Link>

          )}


          {successful && (

            <Link
              to={
                isStudent
                  ? "/my-receipts"
                  : "/receipts"
              }
              className={secondaryButton}
            >
              <ReceiptText size={18} />

              {isStudent
                ? "My Receipts"
                : "All Receipts"}

            </Link>

          )}


          {!successful &&
            isStudent &&
            outstanding > 0 && (

              <Link
                to={`/payments/make/${payment.allocation_id}`}
                className={primaryButton}
              >
                <CreditCard size={18} />
                Retry Payment
              </Link>

            )}

        </div>


        <div className="rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-700">

          This transaction was processed through
          a simulated payment gateway.
          No real money was transferred.

        </div>

      </div>

    </div>
  );
}