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
  Smartphone,
  CreditCard,
  Landmark,
  ShieldCheck,
  ArrowLeft,
} from "lucide-react";

import { feeApi } from "../../api/fees";
import { paymentApi } from "../../api/payments";

import {
  PageHeader,
  Loading,
  ErrorAlert,
  money,
  errorMessage,
  inputClass,
  primaryButton,
  secondaryButton,
} from "../../components/fees/FeeUI";

const methods = [
  {
    value: "upi",
    label: "UPI",
    icon: Smartphone,
  },
  {
    value: "card",
    label: "Debit / Credit Card",
    icon: CreditCard,
  },
  {
    value: "net_banking",
    label: "Net Banking",
    icon: Landmark,
  },
];

function toCents(value) {
  return Math.round(Number(value) * 100);
}

export default function MakePayment() {
  const { allocationId } = useParams();
  const navigate = useNavigate();

  const [allocation, setAllocation] = useState(null);
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("upi");
  const [simulation, setSimulation] = useState("success");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const requestRef = useRef(null);
  const submittingRef = useRef(false);

  useEffect(() => {
    let active = true;

    async function loadAllocation() {
      try {
        const response = await feeApi.getMyFees();

        const selected = response.data.find(
          (item) => item.id === Number(allocationId)
        );

        if (!selected) {
          throw new Error("Fee allocation not found.");
        }

        if (active) {
          setAllocation(selected);
          setAmount(
            Number(selected.outstanding_amount).toFixed(2)
          );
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

    loadAllocation();

    return () => {
      active = false;
    };
  }, [allocationId]);

  const outstanding = Number(
    allocation?.outstanding_amount || 0
  );

  const validAmount =
    /^\d+(\.\d{1,2})?$/.test(amount) &&
    Number.isFinite(Number(amount)) &&
    toCents(amount) > 0 &&
    toCents(amount) <= toCents(outstanding);

  async function handlePayment(event) {
    event.preventDefault();

    if (submittingRef.current) return;

    if (!validAmount) {
      setError("Enter a valid payment amount.");
      return;
    }

    if (
      !window.confirm(
        `Confirm simulated payment of ${money(amount)}?`
      )
    ) {
      return;
    }

    submittingRef.current = true;
    setSaving(true);
    setError("");

    const payload = {
      allocation_id: Number(allocationId),
      amount: (toCents(amount) / 100).toFixed(2),
      payment_method: method,
      simulation_result: simulation,
    };

    const signature = JSON.stringify(payload);

    try {
      const storageKey =
        `edufinance-payment:${allocationId}:${signature}`;

      if (
        !requestRef.current ||
        requestRef.current.signature !== signature
      ) {
        const key =
          sessionStorage.getItem(storageKey) ||
          crypto.randomUUID();

        sessionStorage.setItem(storageKey, key);

        requestRef.current = {
          signature,
          key,
        };
      }

      const response = await paymentApi.makePayment({
        ...payload,
        idempotency_key: requestRef.current.key,
      });

      sessionStorage.removeItem(storageKey);
      requestRef.current = null;

      navigate(`/payments/${response.data.id}`, {
        replace: true,
      });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      submittingRef.current = false;
      setSaving(false);
    }
  }

  if (loading) return <Loading />;

  if (!allocation) {
    return (
      <div className="space-y-4">
        <ErrorAlert message={error} />

        <Link to="/my-fees" className={secondaryButton}>
          Back to My Fees
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Link
        to="/my-fees"
        className="inline-flex items-center gap-2 text-teal-700"
      >
        <ArrowLeft size={18} />
        Back to My Fees
      </Link>

      <PageHeader
        title="Make a Payment"
        description="Complete your fee payment securely using the demo gateway."
      />

      <div className="rounded-xl border bg-white p-6">
        <h2 className="text-xl font-semibold">
          {allocation.structure.name}
        </h2>

        <p className="mt-1 text-sm text-slate-500">
          {allocation.structure.program}
          {" · "}
          {allocation.structure.academic_year}
        </p>

        <div className="mt-5 grid gap-4 sm:grid-cols-3">
          <div>
            <p className="text-sm text-slate-500">
              Total Fee
            </p>
            <p className="text-lg font-semibold">
              {money(allocation.total_amount)}
            </p>
          </div>

          <div>
            <p className="text-sm text-slate-500">
              Already Paid
            </p>
            <p className="text-lg font-semibold text-green-600">
              {money(allocation.paid_amount)}
            </p>
          </div>

          <div>
            <p className="text-sm text-slate-500">
              Outstanding
            </p>
            <p className="text-lg font-semibold text-teal-700">
              {money(outstanding)}
            </p>
          </div>
        </div>
      </div>

      {outstanding <= 0 ? (
        <div className="rounded-xl bg-green-50 p-5 text-green-700">
          This fee allocation is fully paid.
        </div>
      ) : (
        <form
          onSubmit={handlePayment}
          className="space-y-6 rounded-xl border bg-white p-6"
        >
          {error && <ErrorAlert message={error} />}

          <div>
            <label className="mb-2 block font-medium">
              Payment Amount (₹)
            </label>

            <input
              type="number"
              min="0.01"
              max={outstanding}
              step="0.01"
              className={inputClass}
              value={amount}
              disabled={saving}
              required
              onChange={(e) => setAmount(e.target.value)}
            />

            <button
              type="button"
              disabled={saving}
              className="mt-2 text-sm font-medium text-teal-700"
              onClick={() =>
                setAmount(outstanding.toFixed(2))
              }
            >
              Pay full outstanding amount
            </button>
          </div>

          <div>
            <h3 className="mb-3 font-medium">
              Select Payment Method
            </h3>

            <div className="space-y-3">
              {methods.map((item) => {
                const Icon = item.icon;

                return (
                  <label
                    key={item.value}
                    className={`flex cursor-pointer items-center gap-3
                      rounded-lg border p-4
                      ${
                        method === item.value
                          ? "border-teal-600 bg-teal-50"
                          : "border-slate-200"
                      }`}
                  >
                    <input
                      type="radio"
                      name="paymentMethod"
                      checked={method === item.value}
                      disabled={saving}
                      onChange={() => setMethod(item.value)}
                    />

                    <Icon size={20} />

                    <span>{item.label}</span>
                  </label>
                );
              })}
            </div>
          </div>

          <div className="rounded-lg border border-amber-200 bg-amber-50 p-4">
            <p className="font-medium text-amber-800">
              Demo Payment Gateway
            </p>

            <p className="my-2 text-sm text-amber-700">
              No real money will be transferred.
              Select an outcome for demonstration.
            </p>

            <select
              className={inputClass}
              value={simulation}
              disabled={saving}
              onChange={(e) =>
                setSimulation(e.target.value)
              }
            >
              <option value="success">
                Simulate successful payment
              </option>

              <option value="failure">
                Simulate failed payment
              </option>
            </select>
          </div>

          <div className="flex items-center justify-between border-t pt-4">
            <span className="text-slate-600">
              Amount to pay
            </span>

            <span className="text-2xl font-bold">
              {money(validAmount ? amount : 0)}
            </span>
          </div>

          <button
            type="submit"
            disabled={saving || !validAmount}
            className={`${primaryButton} w-full justify-center
              disabled:cursor-not-allowed disabled:opacity-50`}
          >
            <ShieldCheck size={20} />

            {saving
              ? "Processing Payment..."
              : `Pay ${money(validAmount ? amount : 0)}`}
          </button>
        </form>
      )}
    </div>
  );
}