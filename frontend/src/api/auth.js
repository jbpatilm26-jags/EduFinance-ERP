import api, { publicApi } from "./client";

export const authApi = {
  login: (data) =>
    publicApi.post("/auth/login", data),

  register: (data) =>
    publicApi.post("/auth/register", data),

  me: () =>
    api.get("/auth/me"),

  logout: () =>
    api.post("/auth/logout"),

  getUsers: () =>
    api.get("/auth/users"),

  createUser: (data) =>
    api.post("/auth/users", data),
};