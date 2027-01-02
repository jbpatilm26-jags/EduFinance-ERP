import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  ReceiptText,
  IndianRupee,
  Search,
  CreditCard,
} from "lucide-react";

import { receiptApi } from "../../api/receipts";

import {
  PageHeader,
  StatCard,
  Loading,
  ErrorAlert,
  money,
  errorMessage,
  inputClass,
  secondaryButton,
} from "../../components/fees/FeeUI";

import {
  ReceiptTable,
} from "../../components/receipts/ReceiptUI";


export default function ReceiptDashboard() {
  const [receipts, setReceipts] = useState([]);

  const [summary, setSummary] = useState(null);

  const [search, setSearch] = useState("");

  const [method, setMethod] = useState("");

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");


  useEffect(() => {
    let active = true;

    async function loadReceipts() {
      try {
        const [receiptResponse, summaryResponse] =
          await Promise.all([
            receiptApi.getReceipts(),
            receiptApi.getSummary(),
          ]);

        if (active) {
          setReceipts(receiptResponse.data);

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

    loadReceipts();

    return () => {
      active = false;
    };
  }, []);


  const filteredReceipts = receipts.filter(
    (receipt) => {
      const query = search.trim().toLowerCase();

      const matchesSearch = [
        receipt.receipt_number,
        receipt.transaction_reference,
        receipt.student_name,
        receipt.student_email,
        receipt.fee_structure_name,
      ].some((value) =>
        String(value || "")
          .toLowerCase()
          .includes(query)
      );

      const matchesMethod =
        !method ||
        receipt.payment_method === method;

      return matchesSearch && matchesMethod;
    }
  );


  if (loading) return <Loading />;

  if (error) {
    return <ErrorAlert message={error} />;
  }


  return (
    <div className="space-y-6">

      <PageHeader
        title="Receipt Management"
        description="Manage issued fee receipts and download financial documents."
        action={
          <Link
            to="/payments"
            className={secondaryButton}
          >
            <CreditCard size={18} />
            View Payments
          </Link>
        }
      />


      {/* Summary Cards */}

      <div className="grid gap-4 md:grid-cols-2">

        <StatCard
          title="Total Receipts Issued"
          value={summary?.total_receipts ?? 0}
          icon={ReceiptText}
          color="text-blue-600"
        />

        <StatCard
          title="Total Receipted Amount"
          value={money(
            summary?.total_receipted_amount ?? 0
          )}
          icon={IndianRupee}
          color="text-green-600"
        />

      </div>


      {/* Search and Filters */}

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

        <div className="grid gap-4 md:grid-cols-3">

          <div className="relative md:col-span-2">

            <Search
              size={18}
              className="absolute left-3 top-3 text-slate-400"
            />

            <input
              type="search"
              value={search}
              onChange={(event) =>
                setSearch(event.target.value)
              }
              placeholder="Search receipt, student or transaction..."
              aria-label="Search receipts"
              className={`${inputClass} pl-10`}
            />

          </div>


          <select
            value={method}
            onChange={(event) =>
              setMethod(event.target.value)
            }
            aria-label="Filter payment method"
            className={inputClass}
          >

            <option value="">
              All Payment Methods
            </option>

            <option value="upi">UPI</option>

            <option value="card">Card</option>

            <option value="net_banking">
              Net Banking
            </option>

          </select>

        </div>

      </div>


      <div className="flex items-center justify-between">

        <h2 className="text-lg font-semibold text-slate-800">
          Issued Receipts
        </h2>

        <span className="text-sm text-slate-500">
          {filteredReceipts.length} records
        </span>

      </div>


      <ReceiptTable
        receipts={filteredReceipts}
        showStudent
      />


      <div className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm text-blue-700">

        Receipts are generated from successful
        payment transactions. Issued receipts
        cannot be edited or deleted through
        the application.

      </div>

    </div>
  );
}