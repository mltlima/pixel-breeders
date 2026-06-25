import axios, { AxiosHeaders, type InternalAxiosRequestConfig } from "axios";

import { ensureCsrfToken } from "./csrf";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

const UNSAFE_METHODS = new Set(["post", "put", "patch", "delete"]);

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true
});

apiClient.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  const method = config.method?.toLowerCase();

  if (!method || !UNSAFE_METHODS.has(method)) {
    return config;
  }

  const csrfToken = await ensureCsrfToken(API_BASE_URL);

  if (csrfToken) {
    const headers = AxiosHeaders.from(config.headers);
    headers.set("X-CSRFToken", csrfToken);
    config.headers = headers;
  }

  return config;
});
