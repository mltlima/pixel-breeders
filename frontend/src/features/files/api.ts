import type { AxiosProgressEvent } from "axios";

import { apiClient } from "../../shared/api/client";
import type {
  ExpiringDownloadLink,
  FileAssetMetadata,
  UploadedFileAsset,
  UploadProgressHandler
} from "./types";

export const filesKeys = {
  all: ["files"] as const,
  detail: (id: string) => ["files", "detail", id] as const,
  preview: (id: string) => ["files", "preview", id] as const
};

export async function listFiles(): Promise<FileAssetMetadata[]> {
  const response = await apiClient.get<FileAssetMetadata[]>("/files/");
  return response.data;
}

export async function uploadFile(
  file: File,
  onProgress?: UploadProgressHandler
): Promise<UploadedFileAsset> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await apiClient.post<UploadedFileAsset>("/files/", formData, {
    onUploadProgress: (event: AxiosProgressEvent) => {
      if (!onProgress || !event.total) {
        return;
      }

      onProgress(Math.round((event.loaded / event.total) * 100));
    }
  });

  return response.data;
}

export async function getFileDetail(id: string): Promise<FileAssetMetadata> {
  const response = await apiClient.get<FileAssetMetadata>(`/files/${id}/`);
  return response.data;
}

export async function getFilePreview(id: string): Promise<Blob> {
  const response = await apiClient.get<Blob>(`/files/${id}/preview/`, {
    responseType: "blob"
  });
  return response.data;
}

export async function getFileDownload(id: string): Promise<Blob> {
  const response = await apiClient.get<Blob>(`/files/${id}/download/`, {
    responseType: "blob"
  });
  return response.data;
}

export async function createExpiringDownloadLink(id: string): Promise<ExpiringDownloadLink> {
  const response = await apiClient.post<ExpiringDownloadLink>(`/files/${id}/download-link/`);
  return response.data;
}

export async function downloadFile(file: FileAssetMetadata): Promise<void> {
  const blob = await getFileDownload(file.id);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = file.original_filename;
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export async function deleteFile(id: string): Promise<void> {
  await apiClient.delete(`/files/${id}/`);
}
