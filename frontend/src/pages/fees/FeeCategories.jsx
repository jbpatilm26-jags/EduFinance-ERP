import { useEffect, useState } from "react";
import { Plus, Pencil, Search } from "lucide-react";

import { feeApi } from "../../api/fees";

import {
  PageHeader,
  StatusBadge,
  Loading,
  ErrorAlert,
  EmptyState,
  Modal,
  errorMessage,
  inputClass,
  primaryButton,
  secondaryButton,
} from "../../components/fees/FeeUI";

const emptyForm = {
  name: "",
  description: "",
};

export default function FeeCategories() {
  const [categories, setCategories] = useState([]);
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

  async function loadCategories() {
    setLoading(true);
    setError("");

    try {
      const response = await feeApi.getCategories();
      setCategories(response.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCategories();
  }, []);

  function openCreate() {
    setEditing(null);
    setForm({ ...emptyForm });
    setFormError("");
    setShowModal(true);
  }

  function openEdit(category) {
    setEditing(category);

    setForm({
      name: category.name,
      description: category.description || "",
    });

    setFormError("");
    setShowModal(true);
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setSaving(true);
    setFormError("");
    setSuccess("");

    const payload = {
      name: form.name.trim(),
      description: form.description.trim() || null,
    };

    try {
      if (editing) {
        await feeApi.updateCategory(
          editing.id,
          payload
        );
      } else {
        await feeApi.createCategory(payload);
      }

      setShowModal(false);

      setSuccess(
        editing
          ? "Fee category updated successfully."
          : "Fee category created successfully."
      );

      await loadCategories();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function toggleStatus(category) {
    const action = category.is_active
      ? "deactivate"
      : "activate";

    if (
      !window.confirm(
        `Are you sure you want to ${action} this category?`
      )
    ) {
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      await feeApi.updateCategory(category.id, {
        is_active: !category.is_active,
      });

      setSuccess("Category status updated.");
      await loadCategories();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  const visibleCategories = categories.filter(
    (category) => {
      const matchesSearch =
        category.name
          .toLowerCase()
          .includes(search.toLowerCase());

      const matchesStatus =
        filter === "all" ||
        (filter === "active" && category.is_active) ||
        (filter === "inactive" && !category.is_active);

      return matchesSearch && matchesStatus;
    }
  );

  return (
    <div>
      <PageHeader
        title="Fee Categories"
        description="Create and manage reusable academic fee categories."
        action={
          <button
            onClick={openCreate}
            className={primaryButton}
          >
            <Plus size={18} />
            Add Category
          </button>
        }
      />

      <ErrorAlert message={error} />

      {success && (
        <div
          role="status"
          className="mb-4 rounded-lg bg-green-50 p-3 text-sm text-green-700"
        >
          {success}
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="mb-5 flex flex-wrap gap-3">
          <div className="relative min-w-48 flex-1">
            <Search
              size={18}
              className="absolute left-3 top-3 text-slate-400"
            />

            <input
              aria-label="Search categories"
              placeholder="Search categories..."
              value={search}
              onChange={(e) =>
                setSearch(e.target.value)
              }
              className={`${inputClass} pl-10`}
            />
          </div>

          <select
            aria-label="Filter category status"
            value={filter}
            onChange={(e) =>
              setFilter(e.target.value)
            }
            className={`${inputClass} sm:w-44`}
          >
            <option value="all">All Status</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
          </select>
        </div>

        {loading ? (
          <Loading />
        ) : visibleCategories.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  {[
                    "Category",
                    "Description",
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
                {visibleCategories.map((category) => (
                  <tr
                    key={category.id}
                    className="border-b border-slate-100"
                  >
                    <td className="p-3 font-medium">
                      {category.name}
                    </td>

                    <td className="p-3 text-slate-500">
                      {category.description || "—"}
                    </td>

                    <td className="p-3">
                      <StatusBadge
                        status={
                          category.is_active
                            ? "active"
                            : "inactive"
                        }
                      />
                    </td>

                    <td className="p-3">
                      <div className="flex gap-3">
                        <button
                          onClick={() =>
                            openEdit(category)
                          }
                          disabled={saving}
                          className="text-blue-600"
                          aria-label={`Edit ${category.name}`}
                        >
                          <Pencil size={17} />
                        </button>

                        <button
                          disabled={saving}
                          onClick={() =>
                            toggleStatus(category)
                          }
                          className={
                            category.is_active
                              ? "text-red-600"
                              : "text-green-600"
                          }
                        >
                          {category.is_active
                            ? "Deactivate"
                            : "Activate"}
                        </button>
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
              ? "Edit Fee Category"
              : "Create Fee Category"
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
            <div>
              <label
                htmlFor="category-name"
                className="mb-1 block text-sm font-medium"
              >
                Category Name *
              </label>

              <input
                id="category-name"
                required
                minLength={2}
                maxLength={100}
                value={form.name}
                onChange={(e) =>
                  setForm({
                    ...form,
                    name: e.target.value,
                  })
                }
                className={inputClass}
                placeholder="e.g. Tuition Fee"
              />
            </div>

            <div>
              <label
                htmlFor="category-description"
                className="mb-1 block text-sm font-medium"
              >
                Description
              </label>

              <textarea
                id="category-description"
                rows={3}
                maxLength={500}
                value={form.description}
                onChange={(e) =>
                  setForm({
                    ...form,
                    description: e.target.value,
                  })
                }
                className={inputClass}
              />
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
                    : "Create Category"}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}