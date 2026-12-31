import { UserCircle } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

export default function Profile() {
  const { user } = useAuth();

  const details = [
    ["User ID", user.id],
    ["Full name", user.name],
    ["Email address", user.email],
    ["Role", user.role],
    ["Account status", user.is_active ? "Active" : "Inactive"],
    [
      "Member since",
      new Date(user.created_at).toLocaleDateString("en-IN"),
    ],
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">
        My Profile
      </h1>

      <section className="panel max-w-3xl">
        <div className="flex items-center gap-4 mb-7">
          <UserCircle
            size={64}
            className="text-teal-700"
          />

          <div>
            <h2 className="text-xl font-semibold">
              {user.name}
            </h2>

            <p className="text-slate-500 capitalize">
              {user.role}
            </p>
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-6">
          {details.map(([label, value]) => (
            <div key={label}>
              <p className="text-sm text-slate-500">
                {label}
              </p>

              <p className="font-medium mt-1 break-words">
                {value}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}