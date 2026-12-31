import { useState } from "react";
import {
  Link,
  Navigate,
  useNavigate,
} from "react-router-dom";

import { useAuth } from "../../context/AuthContext";
import { getErrorMessage } from "../../api/client";
import AuthLayout from "../../layouts/AuthLayout";
import PasswordInput from "../../components/PasswordInput";

export default function Register() {
  const { register, user, loading } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function update(field, value) {
    setForm((old) => ({
      ...old,
      [field]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");

    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);

    try {
      await register({
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password,
      });

      window.alert(
        "Registration successful. Please sign in."
      );

      navigate("/login", { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="p-8">Loading...</p>;

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <AuthLayout
      title="Create an account"
      subtitle="Register as a student"
    >
      <form
        onSubmit={handleSubmit}
        className="space-y-4"
      >
        {error && (
          <div role="alert" className="error-message">
            {error}
          </div>
        )}

        <label className="block">
          <span className="field-label">Full name</span>

          <input
            className="input-field"
            value={form.name}
            onChange={(e) =>
              update("name", e.target.value)
            }
            autoComplete="name"
            minLength={2}
            required
          />
        </label>

        <label className="block">
          <span className="field-label">
            Email address
          </span>

          <input
            type="email"
            className="input-field"
            value={form.email}
            onChange={(e) =>
              update("email", e.target.value)
            }
            autoComplete="email"
            required
          />
        </label>

        <PasswordInput
          value={form.password}
          onChange={(e) =>
            update("password", e.target.value)
          }
          autoComplete="new-password"
          minLength={12}
        />

        <PasswordInput
          label="Confirm password"
          value={form.confirmPassword}
          onChange={(e) =>
            update("confirmPassword", e.target.value)
          }
          autoComplete="new-password"
          minLength={12}
        />

        <p className="text-xs text-slate-500">
          Use at least 12 characters and a strong,
          unique password.
        </p>

        <button
          type="submit"
          disabled={busy}
          className="primary-button w-full"
        >
          {busy ? "Creating account..." : "Register"}
        </button>
      </form>

      <p className="text-center text-sm mt-6">
        Already registered?{" "}
        <Link
          to="/login"
          className="font-semibold text-teal-700"
        >
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}