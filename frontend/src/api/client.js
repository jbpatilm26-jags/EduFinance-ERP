import axios from "axios";

const BASE_URL =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000/api";

export const publicApi = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
});

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
});

export function saveTokens(tokens) {
  sessionStorage.setItem(
    "access_token",
    tokens.access_token
  );

  sessionStorage.setItem(
    "refresh_token",
    tokens.refresh_token
  );
}

export function clearTokens() {
  sessionStorage.removeItem("access_token");
  sessionStorage.removeItem("refresh_token");
}

let refreshPromise = null;

export async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const refreshToken =
        sessionStorage.getItem("refresh_token");

      if (!refreshToken) {
        throw new Error("Session expired");
      }

      const response = await publicApi.post(
        "/auth/refresh",
        { refresh_token: refreshToken }
      );

      saveTokens(response.data);

      return response.data.access_token;
    })().finally(() => {
      refreshPromise = null;
    });
  }

  return refreshPromise;
}

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("access_token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,

  async (error) => {
    const original = error.config;

    if (
      error.response?.status === 401 &&
      original &&
      !original._retry
    ) {
      original._retry = true;

      try {
        const token = await refreshAccessToken();

        original.headers.Authorization =
          `Bearer ${token}`;

        return api(original);
      } catch {
        clearTokens();

        window.dispatchEvent(
          new Event("auth:expired")
        );
      }
    }

    return Promise.reject(error);
  }
);

export function getErrorMessage(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(". ");
  }

  return error.response
    ? "Unable to complete the request."
    : "Unable to connect to the server.";
}

export default api;