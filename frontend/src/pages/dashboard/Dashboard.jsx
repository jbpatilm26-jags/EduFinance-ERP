import {
  Wallet,
  CreditCard,
  Receipt,
  GraduationCap,
  ShieldCheck,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";

const staffServices = [
  {
    title: "Fee Management",
    description: "Configure and manage student fees.",
    icon: Wallet,
  },
  {
    title: "Payment Management",
    description: "Record and monitor fee payments.",
    icon: CreditCard,
  },
  {
    title: "Receipt Management",
    description: "Generate and manage receipts.",
    icon: Receipt,
  },
  {
    title: "Scholarships",
    description: "Manage scholarships and concessions.",
    icon: GraduationCap,
  },
];

const studentServices = [
  {
    title: "My Fees",
    description: "View your fee structure and dues.",
    icon: Wallet,
  },
  {
    title: "My Payments",
    description: "View and make fee payments.",
    icon: CreditCard,
  },
  {
    title: "My Receipts",
    description: "Access your payment receipts.",
    icon: Receipt,
  },
  {
    title: "My Scholarships",
    description: "View scholarship information.",
    icon: GraduationCap,
  },
];

const parentServices = [
  {
    title: "Student Fees",
    description: "View linked student fee information.",
    icon: Wallet,
  },
  {
    title: "Student Payments",
    description: "Monitor linked student payments.",
    icon: CreditCard,
  },
  {
    title: "Student Receipts",
    description: "Access linked student receipts.",
    icon: Receipt,
  },
];

export default function Dashboard() {
  const { user } = useAuth();

  const services =
    user.role === "student"
      ? studentServices
      : user.role === "parent"
      ? parentServices
      : staffServices;

  return (
    <div className="space-y-7">
      <div>
        <h1 className="text-2xl lg:text-3xl font-bold">
          Welcome, {user.name}
        </h1>

        <p className="text-slate-500 mt-2">
          Your EduFinance financial management workspace.
        </p>
      </div>

      <section className="panel flex items-center gap-4">
        <div className="bg-teal-100 p-3 rounded-xl">
          <ShieldCheck
            size={28}
            className="text-teal-700"
          />
        </div>

        <div>
          <h2 className="font-semibold">
            Account authenticated
          </h2>

          <p className="text-sm text-slate-500 capitalize">
            Signed in as {user.role}
          </p>
        </div>
      </section>

      <section>
        <h2 className="text-xl font-semibold mb-4">
          Financial Services
        </h2>

        <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-5">
          {services.map(
            ({ title, description, icon: Icon }) => (
              <article key={title} className="panel">
                <div className="bg-teal-50 w-fit p-3 rounded-xl">
                  <Icon
                    size={25}
                    className="text-teal-700"
                  />
                </div>

                <h3 className="font-semibold mt-4">
                  {title}
                </h3>

                <p className="text-sm text-slate-500 mt-2">
                  {description}
                </p>

                <span
                  className="inline-block mt-4 text-xs
                             bg-slate-100 text-slate-600
                             px-3 py-1 rounded-full"
                >
                  Coming soon
                </span>
              </article>
            )
          )}
        </div>
      </section>
    </div>
  );
}