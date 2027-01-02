import { useState } from "react";
import { Link } from "react-router-dom";

import {
  Download,
  Eye,
  ReceiptText,
  CheckCircle2,
} from "lucide-react";

import {
  money,
  EmptyState,
  secondaryButton,
} from "../fees/FeeUI";

import {
  downloadReceiptPdf,
} from "../../api/receipts";


export function formatReceiptDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleString(
    "en-IN",
    {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Asia/Kolkata",
    }
  );
}


export function ReceiptStatusBadge() {
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-3 py-1 text-xs font-medium text-green-700">

      <CheckCircle2 size={14} />

      Issued

    </span>
  );
}


export function DownloadReceiptButton({
  receipt,
  className = secondaryButton,
}) {
  const [downloading, setDownloading] =
    useState(false);

  const [error, setError] = useState("");


  async function handleDownload() {
    if (downloading) return;

    setDownloading(true);
    setError("");

    try {
      await downloadReceiptPdf(receipt);
    } catch {
      setError(
        "Unable to download receipt. Please try again."
      );
    } finally {
      setDownloading(false);
    }
  }


  return (
    <div className="space-y-1">

      <button
        type="button"
        onClick={handleDownload}
        disabled={downloading}
        className={`${className} disabled:cursor-not-allowed disabled:opacity-50`}
      >
        <Download size={17} />

        {downloading
          ? "Downloading..."
          : "Download PDF"}

      </button>

      {error && (
        <p
          role="alert"
          className="text-xs text-red-600"
        >
          {error}
        </p>
      )}

    </div>
  );
}


export function ReceiptTable({
  receipts,
  showStudent = false,
}) {
  if (receipts.length === 0) {
    return (
      <EmptyState
        message="No receipts found."
      />
    );
  }


  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">

      <table className="w-full min-w-[850px] text-left text-sm">

        <thead className="bg-slate-50 text-slate-600">

          <tr>

            <th className="px-4 py-4">
              Receipt Number
            </th>

            {showStudent && (
              <th className="px-4 py-4">
                Student
              </th>
            )}

            <th className="px-4 py-4">
              Fee Structure
            </th>

            <th className="px-4 py-4">
              Amount
            </th>

            <th className="px-4 py-4">
              Issued Date
            </th>

            <th className="px-4 py-4">
              Status
            </th>

            <th className="px-4 py-4">
              Actions
            </th>

          </tr>

        </thead>


        <tbody className="divide-y divide-slate-100">

          {receipts.map((receipt) => (

            <tr
              key={receipt.id}
              className="hover:bg-slate-50"
            >

              <td className="px-4 py-4">

                <div className="flex items-center gap-2">

                  <ReceiptText
                    size={18}
                    className="shrink-0 text-teal-600"
                  />

                  <span
                    className="max-w-[170px] truncate font-medium text-slate-800"
                    title={receipt.receipt_number}
                  >
                    {receipt.receipt_number}
                  </span>

                </div>

              </td>


              {showStudent && (

                <td className="px-4 py-4">

                  <p className="font-medium text-slate-800">
                    {receipt.student_name}
                  </p>

                  <p className="text-xs text-slate-500">
                    {receipt.student_email}
                  </p>

                </td>

              )}


              <td className="px-4 py-4">

                <p className="font-medium text-slate-700">
                  {receipt.fee_structure_name}
                </p>

                <p className="text-xs text-slate-500">
                  {receipt.academic_year}
                </p>

              </td>


              <td className="whitespace-nowrap px-4 py-4 font-semibold text-green-700">
                {money(receipt.amount)}
              </td>


              <td className="whitespace-nowrap px-4 py-4 text-slate-600">
                {formatReceiptDate(
                  receipt.issued_at
                )}
              </td>


              <td className="px-4 py-4">
                <ReceiptStatusBadge />
              </td>


              <td className="px-4 py-4">

                <div className="flex flex-wrap items-center gap-2">

                  <Link
                    to={`/receipts/${receipt.id}`}
                    className={secondaryButton}
                  >
                    <Eye size={16} />
                    View
                  </Link>

                  <DownloadReceiptButton
                    receipt={receipt}
                  />

                </div>

              </td>

            </tr>

          ))}

        </tbody>

      </table>

    </div>
  );
}