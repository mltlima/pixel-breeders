import type { AxiosAdapter, AxiosResponse, InternalAxiosRequestConfig } from "axios";
import { afterEach, describe, expect, it } from "vitest";

import { apiClient } from "./client";

const originalAdapter = apiClient.defaults.adapter;

function clearCookie(name: string) {
  document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/`;
}

function getHeader(config: InternalAxiosRequestConfig, name: string): string | undefined {
  const headers = config.headers as unknown as {
    get?: (headerName: string) => string | undefined;
    [key: string]: unknown;
  };

  return headers.get?.(name) ?? (headers[name] as string | undefined);
}

function captureAdapter(captured: InternalAxiosRequestConfig[]): AxiosAdapter {
  return async (config) => {
    captured.push(config);

    return {
      config,
      data: {},
      headers: {},
      status: 200,
      statusText: "OK"
    } satisfies AxiosResponse;
  };
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  clearCookie("csrftoken");
});

describe("apiClient", () => {
  it("sends credentials with requests", () => {
    expect(apiClient.defaults.withCredentials).toBe(true);
  });

  it("does not send csrf headers for safe GET requests", async () => {
    const captured: InternalAxiosRequestConfig[] = [];
    document.cookie = "csrftoken=test-token; path=/";
    apiClient.defaults.adapter = captureAdapter(captured);

    await apiClient.get("/auth/me/");

    expect(getHeader(captured[0], "X-CSRFToken")).toBeUndefined();
  });

  it("sends csrf headers for unsafe requests", async () => {
    const captured: InternalAxiosRequestConfig[] = [];
    document.cookie = "csrftoken=test-token; path=/";
    apiClient.defaults.adapter = captureAdapter(captured);

    await apiClient.post("/auth/login/", {
      email: "person@example.com",
      password: "strong-passphrase-123"
    });

    expect(getHeader(captured[0], "X-CSRFToken")).toBe("test-token");
  });
});
