import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import {
  ArrowLeft,
  Plus,
  Pencil,
  Trash2,
  CircleCheck,
  Archive,
} from "lucide-react";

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
  fee_category_id: "",
  amount: "",
};

export default function FeeStructureDetails() {
  const { id } = useParams();

  const [structure, setStructure] = useState(null);
  const [categories, setCategories] = useState([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  const [showModal, setShowModal] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(emptyForm);

  async function loadDetails() {
    setLoading(true);
    setError("");

    try {
      const [structureResponse, categoryResponse] =
        await Promise.all([
          feeApi.getStructure(id),
          feeApi.getCategories(),
        ]);

      setStructure(structureResponse.data);
      setCategories(categoryResponse.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDetails();
  }, [id]);

  const items = structure?.items || [];
  const isDraft = structure?.status === "draft";
  const isActive = structure?.status === "active";

  const availableCategories = categories.filter(
    (category) =>
      category.is_active &&
      !items.some(
        (item) => item.fee_category_id === category.id
      )
  );

  function categoryName(item) {
    return (
      item.category?.name ||
      categories.find(
        (category) =>
          category.id === item.fee_category_id
      )?.name ||
      `Category #${item.fee_category_id}`
    );
  }

  function openAdd() {
    setEditing(null);
    setForm({ ...emptyForm });
    setFormError("");
    setShowModal(true);
  }

  function openEdit(item) {
    setEditing(item);

    setForm({
      fee_category_id: item.fee_category_id,
      amount: String(item.amount),
    });

    setFormError("");
    setShowModal(true);
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setSaving(true);
    setFormError("");
    setSuccess("");

    try {
      if (editing) {
        await feeApi.updateStructureItem(
          id,
          editing.id,
          {
            amount: form.amount,
          }
        );
      } else {
        await feeApi.addStructureItem(id, {
          fee_category_id: Number(form.fee_category_id),
          amount: form.amount,
        });
      }

      setShowModal(false);

      setSuccess(
        editing
          ? "Fee component updated successfully."
          : "Fee component added successfully."
      );

      await loadDetails();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function removeItem(item) {
    if (
      !window.confirm(
        `Remove ${categoryName(item)} from this structure?`
      )
    ) {
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await feeApi.deleteStructureItem(id, item.id);

      setSuccess("Fee component removed successfully.");
      await loadDetails();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function changeStatus(action) {
    const message =
      action === "activate"
        ? "Activate this structure? Its fee components can no longer be edited."
        : "Archive this structure? It will no longer be available for new allocations.";

    if (!window.confirm(message)) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      if (action === "activate") {
        await feeApi.activateStructure(id);
      } else {
        await feeApi.archiveStructure(id);
      }

      setSuccess(
        action === "activate"
          ? "Fee structure activated successfully."
          : "Fee structure archived successfully."
      );

      await loadDetails();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <Loading />;

  if (!structure) {
    return (
      <div>
        <Link
          to="/fees/structures"
          className={secondaryButton}
        >
          <ArrowLeft size={18} />
          Back to Structures
        </Link>

        <div className="mt-4">
          <ErrorAlert
            message={error || "Fee structure not found."}
          />
        </div>
      </div>
    );
  }

  return (
    <div>
      <Link
        to="/fees/structures"
        className="mb-5 inline-flex items-center gap-2 text-sm text-blue-600"
      >
        <ArrowLeft size={18} />
        Back to Fee Structures
      </Link>

      <PageHeader
        title={structure.name}
        description="Manage fee components and structure lifecycle."
        action={
          <StatusBadge status={structure.status} />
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

      {/* Structure Information */}

      <div className="mb-6 grid gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-2 xl:grid-cols-4">
        <div>
          <p className="text-sm text-slate-500">
            Academic Year
          </p>
          <p className="mt-1 font-semibold">
            {structure.academic_year}
          </p>
        </div>

        <div>
          <p className="text-sm text-slate-500">
            Program
          </p>
          <p className="mt-1 font-semibold">
            {structure.program}
          </p>
        </div>

        <div>
          <p className="text-sm text-slate-500">
            Semester
          </p>
          <p className="mt-1 font-semibold">
            {structure.semester}
          </p>
        </div>

        <div>
          <p className="text-sm text-slate-500">
            Total Fee
          </p>
          <p className="mt-1 text-xl font-bold text-blue-600">
            {money(structure.total_amount)}
          </p>
        </div>
      </div>

      {/* Fee Components */}

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">
            Fee Components
          </h2>

          {isDraft && (
            <button
              onClick={openAdd}
              disabled={
                saving ||
                availableCategories.length === 0
              }
              className={primaryButton}
            >
              <Plus size={18} />
              Add Component
            </button>
          )}
        </div>

        {items.length === 0 ? (
          <EmptyState message="No fee components added yet." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="p-3">Sr. No.</th>
                  <th className="p-3">Fee Category</th>
                  <th className="p-3">Amount</th>

                  {isDraft && (
                    <th className="p-3">Actions</th>
                  )}
                </tr>
              </thead>

              <tbody>
                {items.map((item, index) => (
                  <tr
                    key={item.id}
                    className="border-b border-slate-100"
                  >
                    <td className="p-3">
                      {index + 1}
                    </td>

                    <td className="p-3 font-medium">
                      {categoryName(item)}
                    </td>

                    <td className="p-3">
                      {money(item.amount)}
                    </td>

                    {isDraft && (
                      <td className="p-3">
                        <div className="flex gap-4">
                          <button
                            disabled={saving}
                            onClick={() => openEdit(item)}
                            className="text-blue-600"
                            aria-label={`Edit ${categoryName(item)}`}
                          >
                            <Pencil size={18} />
                          </button>

                          <button
                            disabled={saving}
                            onClick={() => removeItem(item)}
                            className="text-red-600"
                            aria-label={`Remove ${categoryName(item)}`}
                          >
                            <Trash2 size={18} />
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>

              <tfoot className="bg-slate-50">
                <tr>
                  <td
                    colSpan={2}
                    className="p-3 font-bold"
                  >
                    Total Fee Amount
                  </td>

                  <td className="p-3 font-bold text-blue-600">
                    {money(structure.total_amount)}
                  </td>

                  {isDraft && <td />}
                </tr>
              </tfoot>
            </table>
          </div>
        )}

        {isDraft && availableCategories.length === 0 && (
          <p className="mt-4 text-sm text-slate-500">
            No unused active fee categories are available.
            Create or activate a category to add more components.
          </p>
        )}
      </div>

      {/* Lifecycle Actions */}

      <div className="mt-6 rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="mb-3 text-lg font-semibold">
          Structure Lifecycle
        </h2>

        {isDraft && (
          <>
            <p className="mb-4 text-sm text-slate-500">
              Review all fee components before activating
              this structure. Active structures cannot
              be edited.
            </p>

            <button
              disabled={saving || items.length === 0}
              onClick={() => changeStatus("activate")}
              className="inline-flex items-center gap-2 rounded-lg bg-green-600 px-4 py-2 font-medium text-white hover:bg-green-700 disabled:opacity-50"
            >
              <CircleCheck size={18} />
              Activate Structure
            </button>
          </>
        )}

        {isActive && (
          <>
            <p className="mb-4 text-sm text-slate-500">
              This structure is active and available
              for student fee allocations. Its fee
              components are locked.
            </p>

            <button
              disabled={saving}
              onClick={() => changeStatus("archive")}
              className="inline-flex items-center gap-2 rounded-lg bg-slate-700 px-4 py-2 text-white hover:bg-slate-800 disabled:opacity-50"
            >
              <Archive size={18} />
              Archive Structure
            </button>
          </>
        )}

        {structure.status === "archived" && (
          <div className="rounded-lg bg-slate-100 p-3 text-sm text-slate-600">
            This structure is archived and read-only.
            Existing student allocations are preserved.
          </div>
        )}
      </div>

      {/* Add/Edit Component Modal */}

      {showModal && (
        <Modal
          title={
            editing
              ? "Edit Fee Component"
              : "Add Fee Component"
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
              Fee Category *

              {editing ? (
                <input
                  disabled
                  value={categoryName(editing)}
                  className={`${inputClass} mt-1 bg-slate-100`}
                />
              ) : (
                <select
                  required
                  value={form.fee_category_id}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      fee_category_id: e.target.value,
                    })
                  }
                  className={`${inputClass} mt-1`}
                >
                  <option value="">
                    Select Fee Category
                  </option>

                  {availableCategories.map((category) => (
                    <option
                      key={category.id}
                      value={category.id}
                    >
                      {category.name}
                    </option>
                  ))}
                </select>
              )}
            </label>

            <label className="block text-sm font-medium">
              Amount (INR) *
              <input
                type="number"
                required
                min="0.01"
                max="9999999999.99"
                step="0.01"
                value={form.amount}
                onChange={(e) =>
                  setForm({
                    ...form,
                    amount: e.target.value,
                  })
                }
                placeholder="Enter amount"
                className={`${inputClass} mt-1`}
              />
            </label>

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
                    : "Add Component"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}