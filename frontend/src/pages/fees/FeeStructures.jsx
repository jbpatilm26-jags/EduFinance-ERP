import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Eye, Pencil } from "lucide-react";

import { feeApi } from "../../api/fees";

import {
  PageHeader,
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

const emptyForm = {
  name: "",
  academic_year: "2026-2027",
  program: "",
  semester: 1,
};

export default function FeeStructures() {
  const [structures, setStructures] = useState([]);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(emptyForm);

  async function loadStructures() {
    setLoading(true);
    setError("");

    try {
      const response = await feeApi.getStructures();
      setStructures(response.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadStructures();
  }, []);

  function openCreate() {
    setEditing(null);
    setForm({ ...emptyForm });
    setFormError("");
    setShowModal(true);
  }

  function openEdit(structure) {
    setEditing(structure);

    setForm({
      name: structure.name,
      academic_year: structure.academic_year,
      program: structure.program,
      semester: structure.semester,
    });

    setFormError("");
    setShowModal(true);
  }

  function updateField(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setSaving(true);
    setFormError("");
    setSuccess("");

    const payload = {
      name: form.name.trim(),
      academic_year: form.academic_year.trim(),
      program: form.program.trim(),
      semester: Number(form.semester),
    };

    try {
      if (editing) {
        await feeApi.updateStructure(
          editing.id,
          payload
        );
      } else {
        await feeApi.createStructure(payload);
      }

      setShowModal(false);

      setSuccess(
        editing
          ? "Fee structure updated successfully."
          : "Fee structure created successfully."
      );

      await loadStructures();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  const visibleStructures = structures.filter(
    (structure) => {
      const query = search.toLowerCase();

      const matchesSearch = [
        structure.name,
        structure.program,
        structure.academic_year,
      ].some((value) =>
        String(value).toLowerCase().includes(query)
      );

      const matchesStatus =
        filter === "all" ||
        structure.status === filter;

      return matchesSearch && matchesStatus;
    }
  );

  return (
    <div>
      <PageHeader
        title="Fee Structures"
        description="Manage program-wise and semester-wise academic fees."
        action={
          <button
            onClick={openCreate}
            className={primaryButton}
          >
            <Plus size={18} />
            Create Structure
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

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="mb-5 flex flex-wrap gap-3">
          <input
            aria-label="Search fee structures"
            placeholder="Search name, program or academic year..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className={`${inputClass} flex-1`}
          />

          <select
            aria-label="Filter by status"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className={`${inputClass} sm:w-44`}
          >
            <option value="all">All Status</option>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
            <option value="archived">Archived</option>
          </select>
        </div>

        {loading ? (
          <Loading />
        ) : visibleStructures.length === 0 ? (
          <EmptyState message="No fee structures found." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  {[
                    "Structure",
                    "Academic Year",
                    "Program",
                    "Semester",
                    "Total Fee",
                    "Status",
                    "Actions",
                  ].map((heading) => (
                    <th key={heading} className="p-3">
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>
                {visibleStructures.map((structure) => (
                  <tr
                    key={structure.id}
                    className="border-b border-slate-100"
                  >
                    <td className="p-3 font-medium">
                      {structure.name}
                    </td>

                    <td className="p-3">
                      {structure.academic_year}
                    </td>

                    <td className="p-3">
                      {structure.program}
                    </td>

                    <td className="p-3">
                      {structure.semester}
                    </td>

                    <td className="p-3 font-semibold">
                      {money(structure.total_amount)}
                    </td>

                    <td className="p-3">
                      <StatusBadge status={structure.status} />
                    </td>

                    <td className="p-3">
                      <div className="flex gap-3">
                        <Link
                          to={`/fees/structures/${structure.id}`}
                          className="text-blue-600"
                          aria-label={`View ${structure.name}`}
                          title="View details"
                        >
                          <Eye size={19} />
                        </Link>

                        {structure.status === "draft" && (
                          <button
                            onClick={() => openEdit(structure)}
                            className="text-slate-600"
                            aria-label={`Edit ${structure.name}`}
                            title="Edit structure"
                          >
                            <Pencil size={18} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <Modal
          title={
            editing
              ? "Edit Fee Structure"
              : "Create Fee Structure"
          }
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
              Structure Name *
              <input
                name="name"
                required
                minLength={2}
                maxLength={150}
                value={form.name}
                onChange={updateField}
                className={`${inputClass} mt-1`}
                placeholder="M.Tech CE Semester 1"
              />
            </label>

            <label className="block text-sm font-medium">
              Academic Year *
              <input
                name="academic_year"
                required
                pattern="[0-9]{4}-[0-9]{4}"
                value={form.academic_year}
                onChange={updateField}
                className={`${inputClass} mt-1`}
                placeholder="2026-2027"
              />
            </label>

            <label className="block text-sm font-medium">
              Program *
              <input
                name="program"
                required
                maxLength={100}
                value={form.program}
                onChange={updateField}
                className={`${inputClass} mt-1`}
                placeholder="M.Tech Computer Engineering"
              />
            </label>

            <label className="block text-sm font-medium">
              Semester *
              <select
                name="semester"
                value={form.semester}
                onChange={updateField}
                className={`${inputClass} mt-1`}
              >
                {Array.from(
                  { length: 12 },
                  (_, index) => index + 1
                ).map((semester) => (
                  <option
                    key={semester}
                    value={semester}
                  >
                    Semester {semester}
                  </option>
                ))}
              </select>
            </label>

            <div className="rounded-lg bg-blue-50 p-3 text-sm text-blue-700">
              New structures are created in draft status.
              Add fee components before activation.
            </div>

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
                disabled={saving}
                className={primaryButton}
              >
                {saving
                  ? "Saving..."
                  : editing
                    ? "Save Changes"
                    : "Create Structure"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}