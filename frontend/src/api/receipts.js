import api from "./client";

export const receiptApi = {
  generateReceipt: (paymentId) =>
    api.post("/receipts/generate", {
      payment_id: paymentId,
    }),

  getReceipts: (params = {}) =>
    api.get("/receipts", { params }),

  getMyReceipts: () =>
    api.get("/receipts/my-receipts"),

  getSummary: () =>
    api.get("/receipts/summary"),

  getReceipt: (id) =>
    api.get(`/receipts/${id}`),

  downloadReceipt: (id) =>
    api.get(`/receipts/${id}/download`, {
      responseType: "blob",
    }),
};


export async function downloadReceiptPdf(receipt) {
  const response = await receiptApi.downloadReceipt(
    receipt.id
  );

  const blob = new Blob(
    [response.data],
    { type: "application/pdf" }
  );

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;

  link.download = `${receipt.receipt_number}.pdf`;

  document.body.appendChild(link);

  link.click();

  link.remove();

  setTimeout(() => {
    URL.revokeObjectURL(url);
  }, 1000);
}