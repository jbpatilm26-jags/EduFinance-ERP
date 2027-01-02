import {
  CheckCircle2,
  XCircle,
  CreditCard,
  Smartphone,
  Landmark,
} from "lucide-react";

import { Link } from "react-router-dom";

import { money } from "../fees/FeeUI";

export function PaymentStatusBadge({ status }) {
  const successful = status === "successful";

  const Icon = successful
    ? CheckCircle2
    : XCircle;

  return (
    <span
      className={`inline-flex items-center gap-1
        rounded-full px-3 py-1 text-xs font-medium
        ${
          successful
            ? "bg-green-100 text-green-700"
            : "bg-red-100 text-red-700"
        }`}
    >
      <Icon size={14} />
      {successful ? "Successful" : "Failed"}
    </span>
  );
}

export function PaymentMethodLabel({ method }) {
  const methods = {
    upi: {
      label: "UPI",
      icon: Smartphone,
    },
    card: {
      label: "Card",
      icon: CreditCard,
    },
    net_banking: {
      label: "Net Banking",
      icon: Landmark,
    },
  };

  const selected = methods[method] || {
    label: method,
    icon: CreditCard,
  };

  const Icon = selected.icon;

  return (
    <span className="inline-flex items-center gap-2">
      <Icon size={16} />
      {selected.label}
    </span>
  );
}

export function PaymentTable({
  payments,
  showStudent = false,
}) {
  if (!payments.length) {
    return (
      <div className="rounded-xl border bg-white p-10 text-center text-slate-500">
        No payment transactions found.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border bg-white">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-50 text-slate-600">
          <tr>
            <th className="p-4">Reference</th>

            {showStudent && (
              <th className="p-4">Student</th>
            )}

            <th className="p-4">Fee Structure</th>
            <th className="p-4">Amount</th>
            <th className="p-4">Method</th>
            <th className="p-4">Status</th>
            <th className="p-4">Date</th>
            <th className="p-4">Action</th>
          </tr>
        </thead>

        <tbody>
          {payments.map((payment) => (
            <tr
              key={payment.id}
              className="border-t hover:bg-slate-50"
            >
              <td className="p-4 font-mono text-xs">
                {payment.transaction_reference.slice(0, 16)}...
              </td>

              {showStudent && (
                <td className="p-4">
                  <div className="font-medium">
                    {payment.student?.name}
                  </div>

                  <div className="text-xs text-slate-500">
                    {payment.student?.email}
                  </div>
                </td>
              )}

              <td className="p-4">
                {payment.allocation?.structure?.name}
              </td>

              <td className="p-4 font-semibold">
                {money(payment.amount)}
              </td>

              <td className="p-4">
                <PaymentMethodLabel
                  method={payment.payment_method}
                />
              </td>

              <td className="p-4">
                <PaymentStatusBadge
                  status={payment.status}
                />
              </td>

              <td className="p-4 whitespace-nowrap">
                {new Date(
                  payment.created_at
                ).toLocaleDateString("en-IN")}
              </td>

              <td className="p-4">
                <Link
                  to={`/payments/${payment.id}`}
                  className="font-medium text-teal-700 hover:underline"
                >
                  View
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}