
import { useEffect, useState } from "react";
import { GraduationCap, IndianRupee } from "lucide-react";
import { Link } from "react-router-dom";

import { scholarshipApi } from "../../api/scholarships";
import { feeApi } from "../../api/fees";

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

export default function MyScholarships() {
  const [schemes, setSchemes] = useState([]);
  const [applications, setApplications] = useState([]);
  const [allocations, setAllocations] = useState([]);

  const [selectedScheme, setSelectedScheme] = useState(null);
  const [allocationId, setAllocationId] = useState("");
  const [reason, setReason] = useState("");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadData() {
    try {
      setLoading(true);

      const [s, a, f] = await Promise.all([
        scholarshipApi.getSchemes({ active_only: true }),
        scholarshipApi.getMyApplications(),
        feeApi.getMyFees(),
      ]);

      setSchemes(s.data);
      setApplications(a.data);
      setAllocations(f.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const eligibleAllocations = allocations.filter(
    (allocation) =>
      Number(allocation.outstanding_amount) > 0 &&
      !applications.some(
        (application) =>
          application.scheme_id === selectedScheme?.id &&
          application.allocation_id === allocation.id
      )
  );

  const selectedAllocation = eligibleAllocations.find(
    (allocation) => allocation.id === Number(allocationId)
  );

  const estimatedAmount =
    selectedScheme && selectedAllocation
      ? Math.round(
          (
            selectedScheme.concession_type === "percentage"
              ? Number(selectedAllocation.total_amount) *
                Number(selectedScheme.concession_value) / 100
              : Number(selectedScheme.concession_value)
          ) * 100
        ) / 100
      : 0;

  const exceedsBalance =
    selectedAllocation &&
    estimatedAmount >
      Number(selectedAllocation.outstanding_amount);

  const totalApproved = applications.reduce(
    (sum, application) =>
      sum +
      (
        application.status === "approved"
          ? Math.round(Number(application.approved_amount) * 100)
          : 0
      ),
    0
  ) / 100;

  function openApplication(scheme) {
    setSelectedScheme(scheme);
    setAllocationId("");
    setReason("");
    setError("");
    setSuccess("");
  }

  async function handleApply(event) {
    event.preventDefault();

    if (busy || !selectedScheme) return;

    if (!selectedAllocation) {
      setError("Select a valid fee allocation.");
      return;
    }

    if (exceedsBalance || estimatedAmount <= 0) {
      setError("The estimated concession is not valid for this balance.");
      return;
    }

    if (reason.trim().length < 10) {
      setError("Please enter at least 10 characters.");
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await scholarshipApi.submitApplication({
        scheme_id: selectedScheme.id,
        allocation_id: Number(allocationId),
        reason: reason.trim(),
      });

      setSelectedScheme(null);
      setReason("");
      setAllocationId("");

      setSuccess(
        "Application submitted successfully. Awaiting review."
      );

      await loadData();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <Loading />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Scholarships"
        description="Apply for financial assistance and track your applications."
        action={
          <Link to="/my-fees" className={secondaryButton}>
            View My Fees
          </Link>
        }
      />

      {error && <ErrorAlert message={error} />}

      {success && (
        <div className="rounded-lg bg-green-50 p-4 text-green-700">
          {success}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <StatCard
          title="My Applications"
          value={applications.length}
          icon={GraduationCap}
        />

        <StatCard
          title="Total Approved Concessions"
          value={money(totalApproved)}
          icon={IndianRupee}
          color="text-green-600"
        />
      </div>

      <section className="space-y-4">
        <h2 className="text-xl font-semibold">
          Available Scholarships
        </h2>

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {schemes.map((scheme) => (
            <div
              key={scheme.id}
              className="flex flex-col space-y-3 rounded-xl border bg-white p-5"
            >
              <GraduationCap
                size={32}
                className="text-teal-600"
              />

              <h3 className="text-lg font-semibold">
                {scheme.name}
              </h3>

              <p className="text-2xl font-bold text-teal-700">
                {scheme.concession_type === "percentage"
                  ? `${scheme.concession_value}%`
                  : money(scheme.concession_value)}
              </p>

              <p className="flex-1 text-sm text-slate-500">
                {scheme.description ||
                  "Financial assistance for eligible students."}
              </p>

              <button
                className={primaryButton}
                onClick={() => openApplication(scheme)}
              >
                Apply Now
              </button>
            </div>
          ))}

          {schemes.length === 0 && (
            <p className="rounded-lg border bg-white p-5 text-slate-500">
              No active scholarship schemes are available.
            </p>
          )}
        </div>
      </section>

      {selectedScheme && (
        <form
          onSubmit={handleApply}
          className="space-y-4 rounded-xl border bg-white p-6"
        >
          <h2 className="text-lg font-semibold">
            Apply for {selectedScheme.name}
          </h2>

          <div>
            <label className="mb-1 block text-sm font-medium">
              Select Fee Allocation
            </label>

            <select
              className={inputClass}
              value={allocationId}
              onChange={(e) => setAllocationId(e.target.value)}
              required
            >
              <option value="">Select allocation</option>

              {eligibleAllocations.map((allocation) => (
                <option
                  key={allocation.id}
                  value={allocation.id}
                >
                  {allocation.structure.name} — Outstanding:{" "}
                  {money(allocation.outstanding_amount)}
                </option>
              ))}
            </select>

            {eligibleAllocations.length === 0 && (
              <p className="mt-2 text-sm text-amber-700">
                No unpaid allocations are available for this scheme,
                or you have already applied.
              </p>
            )}
          </div>

          {selectedAllocation && (
            <div className="space-y-2 rounded-lg bg-teal-50 p-4 text-sm">
              <p>
                Original Fees:{" "}
                {money(selectedAllocation.total_amount)}
              </p>

              <p>
                Outstanding:{" "}
                {money(selectedAllocation.outstanding_amount)}
              </p>

              <p className="font-semibold text-teal-700">
                Estimated Concession: {money(estimatedAmount)}
              </p>

              {exceedsBalance ? (
                <p className="text-red-600">
                  The concession exceeds the outstanding balance.
                </p>
              ) : (
                <p>
                  Estimated Remaining Balance:{" "}
                  {money(
                    Number(selectedAllocation.outstanding_amount) -
                    estimatedAmount
                  )}
                </p>
              )}

              <p className="text-xs text-slate-500">
                This is an estimate. The backend calculates the
                final concession during review.
              </p>
            </div>
          )}

          <div>
            <label className="mb-1 block text-sm font-medium">
              Reason for Application
            </label>

            <textarea
              className={inputClass}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Explain why you are applying..."
              rows={4}
              minLength={10}
              maxLength={1000}
              required
            />
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              className={primaryButton}
              disabled={
                busy ||
                !selectedAllocation ||
                exceedsBalance ||
                estimatedAmount <= 0
              }
            >
              {busy ? "Submitting..." : "Submit Application"}
            </button>

            <button
              type="button"
              className={secondaryButton}
              disabled={busy}
              onClick={() => setSelectedScheme(null)}
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <section className="space-y-4">
        <h2 className="text-xl font-semibold">
          My Applications
        </h2>

        {applications.map((application) => (
          <div
            key={application.id}
            className="space-y-3 rounded-xl border bg-white p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-semibold">
                {application.scheme.name}
              </h3>

              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${
                  application.status === "approved"
                    ? "bg-green-100 text-green-700"
                    : application.status === "rejected"
                      ? "bg-red-100 text-red-700"
                      : "bg-amber-100 text-amber-700"
                }`}
              >
                {application.status}
              </span>
            </div>

            <p className="text-sm text-slate-500">
              Application #{application.id} ·{" "}
              {new Date(application.applied_at).toLocaleDateString(
                "en-IN"
              )}
            </p>

            <p className="text-sm">
              <strong>Reason:</strong> {application.reason}
            </p>

            <p className="text-sm">
              <strong>Requested Benefit:</strong>{" "}
              {application.concession_type === "percentage"
                ? `${application.concession_value}%`
                : money(application.concession_value)}
            </p>

            {application.status === "approved" && (
              <div className="rounded-lg bg-green-50 p-3">
                <p className="text-sm text-green-700">
                  Approved Concession
                </p>
                <p className="text-xl font-bold text-green-700">
                  {money(application.approved_amount)}
                </p>
              </div>
            )}

            {application.review_remarks && (
              <p className="text-sm">
                <strong>Review Remarks:</strong>{" "}
                {application.review_remarks}
              </p>
            )}
          </div>
        ))}

        {applications.length === 0 && (
          <p className="rounded-lg border bg-white p-5 text-slate-500">
            You have not submitted any scholarship applications.
          </p>
        )}
      </section>
    </div>
  );
}
