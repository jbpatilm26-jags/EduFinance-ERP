import { useEffect, useState } from "react";
import { Plus, Wallet, IndianRupee, CircleCheck } from "lucide-react";

import { feeApi } from "../../api/fees";

import {
  PageHeader,
  StatCard,
  StatusBadge,
  Loading,
  ErrorAlert,
  EmptyState,
  Modal,
  money,
  errorMessage,
  inputClass,
  primaryButton,
  secondaryButton,
} from "../../components/fees/FeeUI";

function localDate() {
  const date = new Date();

  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, "0"),
    String(date.getDate()).padStart(2, "0"),
  ].join("-");
}

const emptyForm = {
  student_id: "",
  fee_structure_id: "",
  due_date: "",
};

export default function FeeAllocations() {
  const [allocations, setAllocations] = useState([]);
  const [students, setStudents] = useState([]);
  const [structures, setStructures] = useState([]);

  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [overdueOnly, setOverdueOnly] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState(emptyForm);

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const [a, s, f] = await Promise.all([
        feeApi.getAllocations(),
        feeApi.getStudents(),
        feeApi.getStructures(),
      ]);

      setAllocations(a.data);
      setStudents(s.data);

      setStructures(
        f.data.filter(
          (item) => item.status === "active"
        )
      );
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const selectedStructure = structures.find(
    (item) => item.id === Number(form.fee_structure_id)
  );

  const alreadyAllocated = allocations.some(
    (item) =>
      item.student_id === Number(form.student_id) &&
      item.fee_structure_id === Number(form.fee_structure_id)
  );

  const sum = (field) =>
    allocations.reduce(
      (total, item) =>
        total + Math.round(Number(item[field] || 0) * 100),
      0
    ) / 100;

  function isOverdue(item) {
    return (
      item.due_date < localDate() &&
      Number(item.outstanding_amount) > 0
    );
  }

  const visibleAllocations = allocations.filter((item) => {
    const query = search.toLowerCase();

    const matchesSearch = [
      item.student?.name,
      item.student?.email,
      item.structure?.name,
    ].some((value) =>
      String(value || "").toLowerCase().includes(query)
    );

    const matchesStatus =
      filter === "all" || item.status === filter;

    return (
      matchesSearch &&
      matchesStatus &&
      (!overdueOnly || isOverdue(item))
    );
  });

  function openCreate() {
    setForm({ ...emptyForm });
    setFormError("");
    setShowModal(true);
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (alreadyAllocated) {
      setFormError(
        "This fee structure is already allocated to the student."
      );
      return;
    }

    setSaving(true);
    setFormError("");
    setSuccess("");

    try {
      await feeApi.createAllocation({
        student_id: Number(form.student_id),
        fee_structure_id: Number(form.fee_structure_id),
        due_date: form.due_date,
      });

      setShowModal(false);
      setSuccess("Fee allocated successfully.");

      await loadData();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <Loading />;

  return (
    <div>
      <PageHeader
        title="Student Fee Allocations"
        description="Assign academic fees and monitor outstanding balances."
        action={
          <button
            onClick={openCreate}
            disabled={
              !!error ||
              students.length === 0 ||
              structures.length === 0
            }
            className={primaryButton}
          >
            <Plus size={18} />
            Allocate Fee
          </button>
        }
      />

      <ErrorAlert message={error} />

      {success && (
        <div
          role="status"
          className="mb-4 rounded-lg bg-green-50 p-3 text-green-700"
        >
          {success}
        </div>
      )}

      {!error && (
        <>
          <div className="mb-6 grid gap-4 md:grid-cols-3">
            <StatCard
              title="Total Allocated"
              value={money(sum("total_amount"))}
              icon={Wallet}
            />

            <StatCard
              title="Total Paid"
              value={money(sum("paid_amount"))}
              icon={CircleCheck}
              color="text-green-600"
            />

            <StatCard
              title="Outstanding"
              value={money(sum("outstanding_amount"))}
              icon={IndianRupee}
              color="text-amber-600"
            />
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="mb-5 flex flex-wrap items-center gap-3">
              <input
                aria-label="Search allocations"
                placeholder="Search student or fee structure..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className={`${inputClass} min-w-48 flex-1`}
              />

              <select
                aria-label="Filter payment status"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                className={`${inputClass} sm:w-44`}
              >
                <option value="all">All Status</option>
                <option value="unpaid">Unpaid</option>
                <option value="partially_paid">
                  Partially Paid
                </option>
                <option value="paid">Paid</option>
              </select>

              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={overdueOnly}
                  onChange={(e) =>
                    setOverdueOnly(e.target.checked)
                  }
                />
                Overdue only
              </label>
            </div>

            {visibleAllocations.length === 0 ? (
              <EmptyState message="No fee allocations found." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-600">
                    <tr>
                      {[
                        "Student",
                        "Fee Structure",
                        "Total",
                        "Paid",
                        "Outstanding",
                        "Due Date",
                        "Status",
                      ].map((heading) => (
                        <th key={heading} className="p-3">
                          {heading}
                        </th>
                      ))}
                    </tr>
                  </thead>

                  <tbody>
                    {visibleAllocations.map((item) => (
                      <tr
                        key={item.id}
                        className="border-b border-slate-100"
                      >
                        <td className="p-3">
                          <p className="font-medium">
                            {item.student?.name}
                          </p>

                          <p className="text-xs text-slate-500">
                            {item.student?.email}
                          </p>
                        </td>

                        <td className="p-3">
                          {item.structure?.name}
                        </td>

                        <td className="p-3">
                          {money(item.total_amount)}
                        </td>

                        <td className="p-3 text-green-600">
                          {money(item.paid_amount)}
                        </td>

                        <td className="p-3 font-semibold text-amber-600">
                          {money(item.outstanding_amount)}
                        </td>

                        <td className="p-3">
                          {item.due_date}

                          {isOverdue(item) && (
                            <p className="text-xs font-medium text-red-600">
                              Overdue
                            </p>
                          )}
                        </td>

                        <td className="p-3">
                          <StatusBadge status={item.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {(students.length === 0 ||
            structures.length === 0) && (
            <p className="mt-4 text-sm text-slate-500">
              An active student and an active fee structure
              are required before allocating fees.
            </p>
          )}
        </>
      )}

      {showModal && (
        <Modal
          title="Allocate Student Fee"
          onClose={() => {
            if (!saving) setShowModal(false);
          }}
        >
          <ErrorAlert message={formError} />

          <form
            onSubmit={handleSubmit}
            className="space-y-4"
          >
            <label className="block text-sm font-medium">
              Student *

              <select
                required
                value={form.student_id}
                onChange={(e) =>
                  setForm({
                    ...form,
                    student_id: e.target.value,
                  })
                }
                className={`${inputClass} mt-1`}
              >
                <option value="">Select Student</option>

                {students.map((student) => (
                  <option key={student.id} value={student.id}>
                    {student.name} — {student.email}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-sm font-medium">
              Fee Structure *

              <select
                required
                value={form.fee_structure_id}
                onChange={(e) =>
                  setForm({
                    ...form,
                    fee_structure_id: e.target.value,
                  })
                }
                className={`${inputClass} mt-1`}
              >
                <option value="">
                  Select Active Structure
                </option>

                {structures.map((structure) => (
                  <option
                    key={structure.id}
                    value={structure.id}
                  >
                    {structure.name} —{" "}
                    {money(structure.total_amount)}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-sm font-medium">
              Due Date *

              <input
                type="date"
                required
                min={localDate()}
                value={form.due_date}
                onChange={(e) =>
                  setForm({
                    ...form,
                    due_date: e.target.value,
                  })
                }
                className={`${inputClass} mt-1`}
              />
            </label>

            {selectedStructure && (
              <div className="rounded-lg bg-blue-50 p-4">
                <p className="text-sm text-blue-700">
                  Total Fee Amount
                </p>

                <p className="mt-1 text-2xl font-bold text-blue-700">
                  {money(selectedStructure.total_amount)}
                </p>

                <p className="mt-2 text-xs text-slate-600">
                  {selectedStructure.program} | Semester{" "}
                  {selectedStructure.semester} |{" "}
                  {selectedStructure.academic_year}
                </p>
              </div>
            )}

            {alreadyAllocated && (
              <ErrorAlert message="This structure is already allocated to the selected student." />
            )}

            <div className="flex justify-end gap-3">
              <button
                type="button"
                disabled={saving}
                onClick={() => setShowModal(false)}
                className={secondaryButton}
              >
                Cancel
              </button>

              <button
                type="submit"
                disabled={saving || alreadyAllocated}
                className={primaryButton}
              >
                {saving ? "Allocating..." : "Allocate Fee"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}