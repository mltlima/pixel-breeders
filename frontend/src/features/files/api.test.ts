import type { AxiosAdapter, AxiosResponse, InternalAxiosRequestConfig } from "axios";
import { afterEach, describe, expect, it, vi } from "vitest";

import { apiClient } from "../../shared/api/client";
import { createExpiringDownloadLink, downloadFile } from "./api";
import type { FileAssetMetadata } from "./types";

const originalAdapter = apiClient.defaults.adapter;
const originalCreateObjectUrl = URL.createObjectURL;
const originalRevokeObjectUrl = URL.revokeObjectURL;
const originalClick = HTMLAnchorElement.prototype.click;

const sampleFile: FileAssetMetadata = {
  id: "file-1",
  original_filename: "report.pdf",
  mime_type: "application/pdf",
  size: 1234,
  current_version_number: 1,
  uploaded_at: "2026-06-25T12:00:00Z",
  updated_at: "2026-06-25T12:00:00Z"
};

function captureAdapter(captured: InternalAxiosRequestConfig[], data: unknown): AxiosAdapter {
  return async (config) => {
    captured.push(config);

    return {
      config,
      data,
      headers: {},
      status: 200,
      statusText: "OK"
    } satisfies AxiosResponse;
  };
}

afterEach(() => {
  apiClient.defaults.adapter = originalAdapter;
  URL.createObjectURL = originalCreateObjectUrl;
  URL.revokeObjectURL = originalRevokeObjectUrl;
  HTMLAnchorElement.prototype.click = originalClick;
  document.cookie = "csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});

describe("file api", () => {
  it("downloads through the backend and saves with the original filename", async () => {
    const captured: InternalAxiosRequestConfig[] = [];
    const createObjectUrl = vi.fn(() => "blob:download-url");
    const revokeObjectUrl = vi.fn();
    const click = vi.fn();
    apiClient.defaults.adapter = captureAdapter(captured, new Blob(["pdf"], { type: "application/pdf" }));
    URL.createObjectURL = createObjectUrl;
    URL.revokeObjectURL = revokeObjectUrl;
    HTMLAnchorElement.prototype.click = click;

    await downloadFile(sampleFile);

    expect(captured[0].url).toBe("/files/file-1/download/");
    expect(captured[0].responseType).toBe("blob");
    expect(createObjectUrl).toHaveBeenCalledOnce();
    expect(click).toHaveBeenCalledOnce();
    expect(revokeObjectUrl).toHaveBeenCalledWith("blob:download-url");
  });

  it("creates authenticated expiring download links through the backend", async () => {
    const captured: InternalAxiosRequestConfig[] = [];
    document.cookie = "csrftoken=test-token; path=/";
    apiClient.defaults.adapter = captureAdapter(captured, {
      url: "http://localhost:8000/api/files/file-1/download-link/?token=signed",
      expires_at: "2026-06-26T12:05:00Z",
      expires_in_seconds: 300
    });

    const result = await createExpiringDownloadLink("file-1");

    expect(captured[0].method).toBe("post");
    expect(captured[0].url).toBe("/files/file-1/download-link/");
    expect(result.expires_in_seconds).toBe(300);
  });
});
