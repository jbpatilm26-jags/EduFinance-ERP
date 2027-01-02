import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  ReceiptText,
  IndianRupee,
  CreditCard,
  Search,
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


export default function MyReceipts() {
  const [receipts, setReceipts] = useState([]);

  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");


  useEffect(() => {
    let active = true;

    async function loadReceipts() {
      try {
        const response =
          await receiptApi.getMyReceipts();

        if (active) {
          setReceipts(response.data);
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


  const totalAmount =
    receipts.reduce(
      (sum, receipt) =>
        sum +
        Math.round(
          Number(receipt.amount) * 100
        ),
      0
    ) / 100;


  const filteredReceipts = receipts.filter(
    (receipt) => {
      const query = search.trim().toLowerCase();

      return [
        receipt.receipt_number,
        receipt.transaction_reference,
        receipt.fee_structure_name,
      ].some((value) =>
        String(value || "")
          .toLowerCase()
          .includes(query)
      );
    }
  );


  if (loading) return <Loading />;

  if (error) {
    return <ErrorAlert message={error} />;
  }


  return (
    <div className="space-y-6">

      <PageHeader
        title="My Receipts"
        description="View and download your issued fee payment receipts."
        action={
          <Link
            to="/my-payments"
            className={secondaryButton}
          >
            <CreditCard size={18} />
            My Payments
          </Link>
        }
      />


      <div className="grid gap-4 md:grid-cols-2">

        <StatCard
          title="My Receipts"
          value={receipts.length}
          icon={ReceiptText}
          color="text-blue-600"
        />

        <StatCard
          title="Total Receipted Amount"
          value={money(totalAmount)}
          icon={IndianRupee}
          color="text-green-600"
        />

      </div>


      <div className="rounded-xl border border-teal-200 bg-teal-50 p-5">

        <h3 className="font-semibold text-teal-800">
          How to generate a receipt?
        </h3>

        <p className="mt-2 text-sm leading-relaxed text-teal-700">

          Open My Payments, select a successful
          transaction and click Generate Receipt.
          Your receipt will appear here and can
          be downloaded as a PDF.

        </p>

        <Link
          to="/my-payments"
          className="mt-3 inline-flex text-sm font-semibold text-teal-800 hover:underline"
        >
          Go to My Payments
        </Link>

      </div>


      <div className="relative">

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
          placeholder="Search your receipts..."
          aria-label="Search your receipts"
          className={`${inputClass} pl-10`}
        />

      </div>


      <div className="flex items-center justify-between">

        <h2 className="text-lg font-semibold text-slate-800">
          Receipt History
        </h2>

        <span className="text-sm text-slate-500">
          {filteredReceipts.length} records
        </span>

      </div>


      <ReceiptTable
        receipts={filteredReceipts}
      />

    </div>
  );
}