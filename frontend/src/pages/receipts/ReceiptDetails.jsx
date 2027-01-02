import { useEffect, useState } from "react";

import {
  Link,
  useParams,
} from "react-router-dom";

import {
  ArrowLeft,
  ReceiptText,
  CheckCircle2,
  ShieldCheck,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";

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
  DownloadReceiptButton,
  formatReceiptDate,
  ReceiptStatusBadge,
} from "../../components/receipts/ReceiptUI";

import {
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


export default function ReceiptDetails() {
  const { receiptId } = useParams();

  const { user } = useAuth();

  const [receipt, setReceipt] = useState(null);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");


  const backPath =
    user?.role === "student"
      ? "/my-receipts"
      : "/receipts";


  useEffect(() => {
    let active = true;

    async function loadReceipt() {
      setLoading(true);
      setError("");
      setReceipt(null);

      try {
        const response =
          await receiptApi.getReceipt(receiptId);

        if (active) {
          setReceipt(response.data);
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

    loadReceipt();

    return () => {
      active = false;
    };
  }, [receiptId]);


  if (loading) return <Loading />;

  if (error) {
    return (
      <div className="space-y-4">

        <Link
          to={backPath}
          className={secondaryButton}
        >
          <ArrowLeft size={18} />
          Back to Receipts
        </Link>

        <ErrorAlert message={error} />

      </div>
    );
  }

  if (!receipt) return null;


  return (
    <div className="space-y-6">

      <PageHeader
        title="Receipt Details"
        description="View your issued financial receipt."
        action={
          <Link
            to={backPath}
            className={secondaryButton}
          >
            <ArrowLeft size={18} />
            Back to Receipts
          </Link>
        }
      />


      <div className="mx-auto max-w-3xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">

        {/* Receipt Header */}

        <div className="bg-teal-700 px-6 py-8 text-center text-white">

          <ReceiptText
            size={42}
            className="mx-auto mb-3"
          />

          <h2 className="text-2xl font-bold">
            EduFinance ERP
          </h2>

          <p className="mt-1 text-sm text-teal-100">
            Fee and Financial Management System
          </p>

          <p className="mt-5 font-semibold tracking-wider">
            FEE PAYMENT RECEIPT
          </p>

        </div>


        <div className="space-y-6 p-6 md:p-8">

          {/* Amount Paid */}

          <div className="rounded-xl border border-green-200 bg-green-50 p-6 text-center">

            <CheckCircle2
              size={36}
              className="mx-auto mb-2 text-green-600"
            />

            <p className="text-sm font-medium text-green-700">
              Amount Paid
            </p>

            <h2 className="mt-2 text-4xl font-bold text-green-700">
              {money(receipt.amount)}
            </h2>

            <div className="mt-3 flex justify-center">
              <ReceiptStatusBadge />
            </div>

          </div>


          {/* Transaction Details */}

          <section>

            <h3 className="mb-2 text-lg font-semibold text-slate-800">
              Transaction Information
            </h3>

            <DetailRow label="Receipt Number">
              {receipt.receipt_number}
            </DetailRow>

            <DetailRow label="Transaction Reference">
              {receipt.transaction_reference}
            </DetailRow>

            <DetailRow label="Payment Date">
              {formatReceiptDate(
                receipt.payment_date
              )}
            </DetailRow>

            <DetailRow label="Receipt Issued On">
              {formatReceiptDate(
                receipt.issued_at
              )}
            </DetailRow>

            <DetailRow label="Payment Method">

              <div className="flex sm:justify-end">

                <PaymentMethodLabel
                  method={receipt.payment_method}
                />

              </div>

            </DetailRow>

            <DetailRow label="Payment Status">

              <span className="text-green-700">
                Successful
              </span>

            </DetailRow>

          </section>


          {/* Student Details */}

          <section>

            <h3 className="mb-2 text-lg font-semibold text-slate-800">
              Student Information
            </h3>

            <DetailRow label="Student ID">
              {receipt.student_id}
            </DetailRow>

            <DetailRow label="Student Name">
              {receipt.student_name}
            </DetailRow>

            <DetailRow label="Student Email">
              {receipt.student_email}
            </DetailRow>

            <DetailRow label="Program">
              {receipt.program}
            </DetailRow>

            <DetailRow label="Academic Year">
              {receipt.academic_year}
            </DetailRow>

            <DetailRow label="Semester">
              {receipt.semester}
            </DetailRow>

            <DetailRow label="Fee Structure">
              {receipt.fee_structure_name}
            </DetailRow>

          </section>


          {/* Financial Record Notice */}

          <div className="flex items-start gap-3 rounded-lg bg-slate-50 p-4">

            <ShieldCheck
              size={24}
              className="shrink-0 text-teal-700"
            />

            <div>

              <p className="font-medium text-slate-700">
                Preserved Receipt Record
              </p>

              <p className="mt-1 text-sm text-slate-500">

                This receipt contains the student,
                fee and payment information
                recorded at the time of issuance.

              </p>

            </div>

          </div>


          {/* Actions */}

          <div className="flex flex-wrap gap-3">

            <DownloadReceiptButton
              receipt={receipt}
              className={primaryButton}
            />

            <Link
              to={`/payments/${receipt.payment_id}`}
              className={secondaryButton}
            >
              View Payment
            </Link>

          </div>


          <p className="border-t border-slate-100 pt-4 text-center text-xs text-slate-500">

            Computer-generated demonstration receipt.
            No real money was transferred.

          </p>

        </div>

      </div>

    </div>
  );
}