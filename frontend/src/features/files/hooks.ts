import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createExpiringDownloadLink,
  deleteFile,
  downloadFile,
  filesKeys,
  getFileDetail,
  getFilePreview,
  listFiles,
  uploadFile
} from "./api";
import type { FileAssetMetadata, UploadProgressHandler } from "./types";

export function useFilesQuery() {
  return useQuery({
    queryKey: filesKeys.all,
    queryFn: listFiles
  });
}

export function useUploadFileMutation(onProgress?: UploadProgressHandler) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => uploadFile(file, onProgress),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: filesKeys.all });
    }
  });
}

export function useFileDetailQuery(fileId: string | null) {
  return useQuery({
    queryKey: fileId ? filesKeys.detail(fileId) : ["files", "detail", "none"],
    queryFn: () => getFileDetail(fileId as string),
    enabled: Boolean(fileId)
  });
}

export function useFilePreviewQuery(fileId: string | null) {
  return useQuery({
    queryKey: fileId ? filesKeys.preview(fileId) : ["files", "preview", "none"],
    queryFn: () => getFilePreview(fileId as string),
    enabled: Boolean(fileId)
  });
}

export function useDownloadFileMutation() {
  return useMutation({
    mutationFn: (file: FileAssetMetadata) => downloadFile(file)
  });
}

export function useCreateExpiringDownloadLinkMutation() {
  return useMutation({
    mutationFn: (fileId: string) => createExpiringDownloadLink(fileId)
  });
}

export function useDeleteFileMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (fileId: string) => deleteFile(fileId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: filesKeys.all });
    }
  });
}
