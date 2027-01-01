import api from "./client";

export const feeApi = {
  // Fee Categories
  getCategories: (params = {}) =>
    api.get("/fees/categories", { params }),

  getCategory: (id) =>
    api.get(`/fees/categories/${id}`),

  createCategory: (data) =>
    api.post("/fees/categories", data),

  updateCategory: (id, data) =>
    api.patch(`/fees/categories/${id}`, data),

  // Fee Structures
  getStructures: (params = {}) =>
    api.get("/fees/structures", { params }),

  getStructure: (id) =>
    api.get(`/fees/structures/${id}`),

  createStructure: (data) =>
    api.post("/fees/structures", data),

  updateStructure: (id, data) =>
    api.patch(`/fees/structures/${id}`, data),

  addStructureItem: (id, data) =>
    api.post(`/fees/structures/${id}/items`, data),

  updateStructureItem: (id, itemId, data) =>
    api.patch(
      `/fees/structures/${id}/items/${itemId}`,
      data
    ),

  deleteStructureItem: (id, itemId) =>
    api.delete(
      `/fees/structures/${id}/items/${itemId}`
    ),

  activateStructure: (id) =>
    api.post(`/fees/structures/${id}/activate`),

  archiveStructure: (id) =>
    api.post(`/fees/structures/${id}/archive`),

  // Student Fee Allocations
  getAllocations: (params = {}) =>
    api.get("/fees/allocations", { params }),

  getAllocation: (id) =>
    api.get(`/fees/allocations/${id}`),

  createAllocation: (data) =>
    api.post("/fees/allocations", data),

  // Student Dashboard
  getMyFees: () =>
    api.get("/fees/my-fees"),

  // Admin user lookup
 getStudents: () =>
    api.get("/fees/students"),
};