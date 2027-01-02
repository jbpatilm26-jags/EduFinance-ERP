
import { useEffect, useState } from "react";
import {
  GraduationCap,
  Clock,
  CheckCircle,
  IndianRupee,
  Plus,
} from "lucide-react";

import { scholarshipApi } from "../../api/scholarships";

import {
  PageHeader,
  StatCard,
  Loading,
  ErrorAlert,
  money,
  errorMessage,
  inputClass,
  primaryButton,
  secondaryButton,
} from "../../components/fees/FeeUI";

const initialForm = {
  name: "",
  description: "",
  concession_type: "percentage",
  concession_value: "",
};

export default function ScholarshipDashboard() {
  const [schemes, setSchemes] = useState([]);
  const [applications, setApplications] = useState([]);
  const [summary, setSummary] = useState({});
  const [tab, setTab] = useState("schemes");
  const [filter, setFilter] = useState("all");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState(initialForm);

  const [selected, setSelected] = useState(null);
  const [decision, setDecision] = useState("approved");
  const [remarks, setRemarks] = useState("");

  async function loadData() {
    try {
      setLoading(true);

      const [s, a, d] = await Promise.all([
        scholarshipApi.getSchemes(),
        scholarshipApi.getApplications(),
        scholarshipApi.getSummary(),
      ]);

      setSchemes(s.data);
      setApplications(a.data);
      setSummary(d.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  function updateForm(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  async function handleCreate(event) {
    event.preventDefault();

    if (busy) return;

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await scholarshipApi.createScheme({
        ...form,
        description: form.description.trim() || null,
        concession_value: form.concession_value,
      });

      setForm(initialForm);
      setShowCreate(false);
      setSuccess("Scholarship scheme created successfully.");

      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function toggleScheme(scheme) {
    if (busy) return;

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await scholarshipApi.updateSchemeStatus(
        scheme.id,
        !scheme.is_active
      );

      setSuccess("Scheme status updated successfully.");

      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function openApplication(application) {
    setSelected(application);
    setDecision("approved");
    setRemarks("");
    setError("");
    setSuccess("");
  }

  async function handleReview(event) {
    event.preventDefault();

    if (busy || !selected) return;

    if (decision === "rejected" && !remarks.trim()) {
      setError("Rejection remarks are required.");
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await scholarshipApi.reviewApplication(
        selected.id,
        {
          status: decision,
          remarks: remarks.trim() || null,
        }
      );

      setSelected(null);
      setSuccess(`Application ${decision} successfully.`);

      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const visibleApplications = applications.filter(
    (application) =>
      filter === "all" || application.status === filter
  );

  if (loading) return <Loading />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Scholarship Management"
        description="Manage schemes, applications and fee concessions."
        action={
          <button
            className={primaryButton}
            onClick={() => {
              setShowCreate(!showCreate);
              setError("");
              setSuccess("");
            }}
          >
            <Plus size={18} />
            Create Scheme
          </button>
        }
      />

      {error && <ErrorAlert message={error} />}

      {success && (
        <div className="rounded-lg bg-green-50 p-4 text-green-700">
          {success}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Active Schemes"
          value={summary.active_schemes ?? 0}
          icon={GraduationCap}
        />

        <StatCard
          title="Pending Applications"
          value={summary.pending_applications ?? 0}
          icon={Clock}
          color="text-amber-600"
        />

        <StatCard
          title="Approved Applications"
          value={summary.approved_applications ?? 0}
          icon={CheckCircle}
          color="text-green-600"
        />

        <StatCard
          title="Total Concessions"
          value={money(summary.total_concession_amount ?? 0)}
          icon={IndianRupee}
          color="text-teal-600"
        />
      </div>

      {showCreate && (
        <form
          onSubmit={handleCreate}
          className="space-y-4 rounded-xl border bg-white p-6"
        >
          <h2 className="text-lg font-semibold">
            Create Scholarship Scheme
          </h2>

          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium">
                Scheme Name
              </label>
              <input
                className={inputClass}
                name="name"
                value={form.name}
                onChange={updateForm}
                minLength={3}
                maxLength={150}
                required
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium">
                Concession Type
              </label>
              <select
                className={inputClass}
                name="concession_type"
                value={form.concession_type}
                onChange={updateForm}
              >
                <option value="percentage">Percentage</option>
                <option value="fixed">Fixed Amount</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium">
                Concession Value
              </label>
              <input
                className={inputClass}
                type="number"
                name="concession_value"
                value={form.concession_value}
                onChange={updateForm}
                min="0.01"
                max={
                  form.concession_type === "percentage"
                    ? "100"
                    : "9999999999.99"
                }
                step="0.01"
                required
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium">
                Description
              </label>
              <textarea
                className={inputClass}
                name="description"
                value={form.description}
                onChange={updateForm}
                maxLength={1000}
              />
            </div>
          </div>

          <div className="flex gap-3">
            <button
              className={primaryButton}
              disabled={busy}
              type="submit"
            >
              {busy ? "Saving..." : "Save Scheme"}
            </button>

            <button
              className={secondaryButton}
              type="button"
              disabled={busy}
              onClick={() => setShowCreate(false)}
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <div className="flex flex-wrap gap-3">
        <button
          className={
            tab === "schemes"
              ? primaryButton
              : secondaryButton
          }
          onClick={() => setTab("schemes")}
        >
          Scholarship Schemes
        </button>

        <button
          className={
            tab === "applications"
              ? primaryButton
              : secondaryButton
          }
          onClick={() => setTab("applications")}
        >
          Applications ({applications.length})
        </button>
      </div>

      {tab === "schemes" && (
        <div className="overflow-x-auto rounded-xl border bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                {["Scheme", "Benefit", "Status", "Action"].map(
                  (heading) => (
                    <th key={heading} className="p-4">
                      {heading}
                    </th>
                  )
                )}
              </tr>
            </thead>

            <tbody>
              {schemes.map((scheme) => (
                <tr key={scheme.id} className="border-t">
                  <td className="p-4">
                    <p className="font-semibold">
                      {scheme.name}
                    </p>
                    <p className="text-xs text-slate-500">
                      {scheme.description}
                    </p>
                  </td>

                  <td className="p-4 font-medium">
                    {scheme.concession_type === "percentage"
                      ? `${scheme.concession_value}%`
                      : money(scheme.concession_value)}
                  </td>

                  <td className="p-4">
                    <span
                      className={
                        scheme.is_active
                          ? "text-green-700"
                          : "text-slate-500"
                      }
                    >
                      {scheme.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>

                  <td className="p-4">
                    <button
                      className={secondaryButton}
                      disabled={busy}
                      onClick={() => toggleScheme(scheme)}
                    >
                      {scheme.is_active
                        ? "Deactivate"
                        : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}

              {schemes.length === 0 && (
                <tr>
                  <td
                    colSpan={4}
                    className="p-8 text-center text-slate-500"
                  >
                    No scholarship schemes found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === "applications" && (
        <div className="space-y-4">
          <select
            className={inputClass}
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            <option value="all">All Applications</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
          </select>

          <div className="overflow-x-auto rounded-xl border bg-white">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50">
                <tr>
                  {[
                    "Student",
                    "Scheme",
                    "Status",
                    "Approved Amount",
                    "Action",
                  ].map((heading) => (
                    <th key={heading} className="p-4">
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>
                {visibleApplications.map((application) => (
                  <tr
                    key={application.id}
                    className="border-t"
                  >
                    <td className="p-4">
                      <p className="font-medium">
                        {application.student.name}
                      </p>
                      <p className="text-xs text-slate-500">
                        {application.student.email}
                      </p>
                    </td>

                    <td className="p-4">
                      {application.scheme.name}
                    </td>

                    <td className="p-4 capitalize">
                      {application.status}
                    </td>

                    <td className="p-4">
                      {money(application.approved_amount)}
                    </td>

                    <td className="p-4">
                      <button
                        className={secondaryButton}
                        onClick={() =>
                          openApplication(application)
                        }
                      >
                        {application.status === "pending"
                          ? "Review"
                          : "View"}
                      </button>
                    </td>
                  </tr>
                ))}

                {visibleApplications.length === 0 && (
                  <tr>
                    <td
                      colSpan={5}
                      className="p-8 text-center text-slate-500"
                    >
                      No applications found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="review-title"
            className="max-h-[90vh] w-full max-w-xl space-y-4 overflow-y-auto rounded-xl bg-white p-6 shadow-xl"
          >
            <h2 id="review-title" className="text-xl font-bold">
              Scholarship Application #{selected.id}
            </h2>

            <div className="space-y-2 text-sm">
              <p>
                <strong>Student:</strong>{" "}
                {selected.student.name}
              </p>

              <p>
                <strong>Scheme:</strong>{" "}
                {selected.scheme.name}
              </p>

              <p>
                <strong>Requested Benefit:</strong>{" "}
                {selected.concession_type === "percentage"
                  ? `${selected.concession_value}%`
                  : money(selected.concession_value)}
              </p>

              <p>
                <strong>Reason:</strong> {selected.reason}
              </p>

              <p>
                <strong>Outstanding:</strong>{" "}
                {money(selected.allocation.outstanding_amount)}
              </p>

              <p className="capitalize">
                <strong>Status:</strong> {selected.status}
              </p>

              <p>
                <strong>Approved Amount:</strong>{" "}
                {money(selected.approved_amount)}
              </p>

              {selected.review_remarks && (
                <p>
                  <strong>Remarks:</strong>{" "}
                  {selected.review_remarks}
                </p>
              )}
            </div>

            {error && <ErrorAlert message={error} />}

            {selected.status === "pending" && (
              <form
                onSubmit={handleReview}
                className="space-y-4"
              >
                <select
                  className={inputClass}
                  value={decision}
                  onChange={(e) => setDecision(e.target.value)}
                  aria-label="Review decision"
                >
                  <option value="approved">Approve</option>
                  <option value="rejected">Reject</option>
                </select>

                <textarea
                  className={inputClass}
                  placeholder="Review remarks"
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  required={decision === "rejected"}
                  maxLength={1000}
                />

                <button
                  className={primaryButton}
                  disabled={busy}
                  type="submit"
                >
                  {busy ? "Processing..." : "Confirm Decision"}
                </button>
              </form>
            )}

            <button
              className={secondaryButton}
              disabled={busy}
              onClick={() => setSelected(null)}
            >
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
