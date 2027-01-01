import {
  AlertCircle,
  LoaderCircle,
  Inbox,
  X,
} from "lucide-react";

export const inputClass =
  "w-full rounded-lg border border-slate-300 " +
  "bg-white px-3 py-2 outline-none " +
  "focus:border-blue-500 focus:ring-2 " +
  "focus:ring-blue-100";

export const primaryButton =
  "inline-flex items-center justify-center gap-2 " +
  "rounded-lg bg-blue-600 px-4 py-2 text-white " +
  "font-medium hover:bg-blue-700 " +
  "disabled:opacity-50 disabled:cursor-not-allowed";

export const secondaryButton =
  "inline-flex items-center justify-center gap-2 " +
  "rounded-lg border border-slate-300 bg-white " +
  "px-4 py-2 text-slate-700 hover:bg-slate-50";

export function money(value) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(value ?? 0));
}

export function errorMessage(error) {
  const detail = error?.response?.data?.detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join("; ");
  }

  return (
    typeof detail === "string"
      ? detail
      : error?.message || "Something went wrong."
  );
}

export function PageHeader({
  title,
  description,
  action,
}) {
  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          {title}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          {description}
        </p>
      </div>
      {action}
    </div>
  );
}

export function StatCard({
  title,
  value,
  icon: Icon,
  color = "text-blue-600",
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">
          {title}
        </p>
        {Icon && <Icon className={color} size={22} />}
      </div>

      <p className={`mt-3 text-2xl font-bold ${color}`}>
        {value}
      </p>
    </div>
  );
}

export function StatusBadge({ status }) {
  const styles = {
    active: "bg-green-100 text-green-700",
    inactive: "bg-slate-100 text-slate-600",
    draft: "bg-blue-100 text-blue-700",
    archived: "bg-slate-200 text-slate-700",
    unpaid: "bg-amber-100 text-amber-800",
    partially_paid: "bg-blue-100 text-blue-700",
    paid: "bg-green-100 text-green-700",
  };

  return (
    <span
      className={`inline-flex rounded-full px-3 py-1 text-xs font-medium capitalize ${
        styles[status] || styles.inactive
      }`}
    >
      {String(status).replaceAll("_", " ")}
    </span>
  );
}

export function Loading() {
  return (
    <div
      role="status"
      className="flex items-center justify-center gap-3 py-16 text-slate-500"
    >
      <LoaderCircle className="animate-spin" />
      Loading...
    </div>
  );
}

export function ErrorAlert({ message }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className="mb-4 flex items-center gap-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"
    >
      <AlertCircle size={20} />
      {message}
    </div>
  );
}

export function EmptyState({
  message = "No records found.",
}) {
  return (
    <div className="py-14 text-center text-slate-500">
      <Inbox size={40} className="mx-auto mb-3" />
      <p>{message}</p>
    </div>
  );
}

export function Modal({
  title,
  children,
  onClose,
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <section
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-xl bg-white p-6 shadow-xl"
      >
        <div className="mb-5 flex items-center justify-between">
          <h2 className="text-lg font-bold">
            {title}
          </h2>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
          >
            <X size={22} />
          </button>
        </div>

        {children}
      </section>
    </div>
  );
}