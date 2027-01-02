import api from "./client";

export const paymentApi = {
  makePayment: (data) =>
    api.post("/payments", data),

  getPayments: (params = {}) =>
    api.get("/payments", { params }),

  getMyPayments: () =>
    api.get("/payments/my-payments"),

  getSummary: () =>
    api.get("/payments/summary"),

  getPayment: (id) =>
    api.get(`/payments/${id}`),
};