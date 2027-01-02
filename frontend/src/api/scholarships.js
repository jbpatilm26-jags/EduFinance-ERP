
import api from "./client";

export const scholarshipApi = {
  getSchemes: (params = {}) =>
    api.get("/scholarships/schemes", { params }),

  createScheme: (data) =>
    api.post("/scholarships/schemes", data),

  updateSchemeStatus: (id, isActive) =>
    api.patch(`/scholarships/schemes/${id}/status`, {
      is_active: isActive,
    }),

  getApplications: (params = {}) =>
    api.get("/scholarships/applications", { params }),

  submitApplication: (data) =>
    api.post("/scholarships/applications", data),

  getMyApplications: () =>
    api.get("/scholarships/my-applications"),

  getApplication: (id) =>
    api.get(`/scholarships/applications/${id}`),

  reviewApplication: (id, data) =>
    api.post(`/scholarships/applications/${id}/review`, data),

  getSummary: () =>
    api.get("/scholarships/summary"),
};
