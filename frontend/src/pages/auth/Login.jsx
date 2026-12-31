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

export default function Login() {
  const { login, user, loading } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setBusy(true);

    try {
      await login({ email, password });

      navigate("/dashboard", { replace: true });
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
      title="Welcome back"
      subtitle="Sign in to your EduFinance account"
    >
      <form
        onSubmit={handleSubmit}
        className="space-y-5"
      >
        {error && (
          <div role="alert" className="error-message">
            {error}
          </div>
        )}

        <label className="block">
          <span className="field-label">
            Email address
          </span>

          <input
            type="email"
            className="input-field"
            placeholder="Enter your email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>

        <PasswordInput
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        <button
          type="submit"
          disabled={busy}
          className="primary-button w-full"
        >
          {busy ? "Signing in..." : "Sign in"}
        </button>
      </form>

      <p className="text-center text-sm mt-6 text-slate-600">
        New student?{" "}
        <Link
          to="/register"
          className="text-teal-700 font-semibold"
        >
          Create an account
        </Link>
      </p>
    </AuthLayout>
  );
}