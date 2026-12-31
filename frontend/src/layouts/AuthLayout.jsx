import {
  GraduationCap,
  ShieldCheck,
  Wallet,
  ChartNoAxesCombined,
} from "lucide-react";

export default function AuthLayout({
  title,
  subtitle,
  children,
}) {
  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      <aside
        className="hidden lg:flex flex-col
                   justify-between bg-slate-900
                   text-white p-12"
      >
        <div className="flex items-center gap-3">
          <GraduationCap size={36} />

          <div>
            <h1 className="text-2xl font-bold">
              EduFinance ERP
            </h1>
            <p className="text-slate-400 text-sm">
              Financial Management System
            </p>
          </div>
        </div>

        <div>
          <Wallet
            size={80}
            className="text-teal-400 mb-8"
          />

          <h2 className="text-4xl font-bold leading-tight">
            Simplifying campus financial management.
          </h2>

          <p className="text-slate-300 mt-5 leading-relaxed">
            Manage institutional fees, payments,
            receipts and scholarships through
            one secure platform.
          </p>

          <div className="space-y-4 mt-8">
            <p className="flex items-center gap-3">
              <ShieldCheck className="text-teal-400" />
              Secure role-based access
            </p>

            <p className="flex items-center gap-3">
              <ChartNoAxesCombined
                className="text-teal-400"
              />
              Centralized financial management
            </p>
          </div>
        </div>

        <p className="text-sm text-slate-400">
          EduFinance ERP | Academic Project
        </p>
      </aside>

      <main className="flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <div className="lg:hidden flex items-center gap-2 mb-8">
            <GraduationCap className="text-teal-700" />
            <strong>EduFinance ERP</strong>
          </div>

          <h2 className="text-3xl font-bold text-slate-900">
            {title}
          </h2>

          <p className="text-slate-500 mt-2 mb-8">
            {subtitle}
          </p>

          {children}
        </div>
      </main>
    </div>
  );
}