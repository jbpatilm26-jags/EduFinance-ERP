import { useEffect, useState } from "react";
import { UserPlus, X } from "lucide-react";

import { authApi } from "../../api/auth";
import { getErrorMessage } from "../../api/client";
import PasswordInput from "../../components/PasswordInput";

const emptyForm = {
  name: "",
  email: "",
  password: "",
  role: "student",
};

export default function Users() {
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  async function loadUsers() {
    try {
      const response = await authApi.getUsers();
      setUsers(response.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadUsers();
  }, []);

  function update(field, value) {
    setForm((old) => ({
      ...old,
      [field]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setSuccess("");
    setBusy(true);

    try {
      await authApi.createUser(form);

      setSuccess("User account created successfully.");
      setForm(emptyForm);
      setShowForm(false);

      await loadUsers();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">
            User Management
          </h1>

          <p className="text-slate-500 mt-1">
            Manage institutional user accounts.
          </p>
        </div>

        <button
          className="primary-button flex items-center gap-2"
          onClick={() => setShowForm(!showForm)}
        >
          {showForm ? <X size={18} /> : <UserPlus size={18} />}
          {showForm ? "Cancel" : "Create User"}
        </button>
      </div>

      {error && (
        <div role="alert" className="error-message">
          {error}
        </div>
      )}

      {success && (
        <div className="bg-teal-50 text-teal-800 p-4 rounded-lg">
          {success}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="panel grid md:grid-cols-2 gap-5"
        >
          <label>
            <span className="field-label">Full name</span>

            <input
              className="input-field"
              value={form.name}
              onChange={(e) => update("name", e.target.value)}
              required
            />
          </label>

          <label>
            <span className="field-label">Email address</span>

            <input
              type="email"
              className="input-field"
              value={form.email}
              onChange={(e) => update("email", e.target.value)}
              required
            />
          </label>

          <PasswordInput
            value={form.password}
            onChange={(e) => update("password", e.target.value)}
            minLength={12}
            autoComplete="new-password"
          />

          <label>
            <span className="field-label">User role</span>

            <select
              className="input-field"
              value={form.role}
              onChange={(e) => update("role", e.target.value)}
            >
              <option value="student">Student</option>
              <option value="parent">Parent</option>
              <option value="accountant">Accountant</option>
              <option value="admin">Administrator</option>
            </select>
          </label>

          <button
            type="submit"
            disabled={busy}
            className="primary-button md:col-span-2"
          >
            {busy ? "Creating..." : "Create account"}
          </button>
        </form>
      )}

      <div className="panel overflow-x-auto">
        {loading ? (
          <p>Loading users...</p>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                {["ID", "Name", "Email", "Role", "Status"].map(
                  (heading) => (
                    <th key={heading} className="p-3">
                      {heading}
                    </th>
                  )
                )}
              </tr>
            </thead>

            <tbody>
              {users.map((user) => (
                <tr
                  key={user.id}
                  className="border-b border-slate-100"
                >
                  <td className="p-3">{user.id}</td>
                  <td className="p-3 font-medium">{user.name}</td>
                  <td className="p-3">{user.email}</td>
                  <td className="p-3 capitalize">{user.role}</td>
                  <td className="p-3">
                    <span
                      className={
                        user.is_active
                          ? "text-teal-700"
                          : "text-slate-500"
                      }
                    >
                      {user.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}