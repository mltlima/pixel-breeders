import { useState } from "react";

import { Alert } from "../../../shared/ui/Alert";
import { getFileErrorMessage } from "../errors";
import { useDownloadFileMutation, useFilesQuery } from "../hooks";
import type { FileAssetMetadata } from "../types";
import { DeleteFileDialog } from "./DeleteFileDialog";
import { FileList } from "./FileList";
import { FilePreviewDialog } from "./FilePreviewDialog";
import { FileUploadPanel } from "./FileUploadPanel";

type DashboardAlert = {
  message: string;
  tone: "error" | "success";
};

export function FileDashboard() {
  const filesQuery = useFilesQuery();
  const downloadMutation = useDownloadFileMutation();
  const [previewFile, setPreviewFile] = useState<FileAssetMetadata | null>(null);
  const [deleteFile, setDeleteFile] = useState<FileAssetMetadata | null>(null);
  const [alert, setAlert] = useState<DashboardAlert | null>(null);
  const files = filesQuery.data ?? [];

  function handleDownload(file: FileAssetMetadata) {
    setAlert(null);
    downloadMutation.mutate(file, {
      onError: (error) => {
        setAlert({
          message: getFileErrorMessage(error),
          tone: "error"
        });
      }
    });
  }

  return (
    <section className="files-dashboard" aria-label="File dashboard">
      <FileUploadPanel />
      {alert ? <Alert tone={alert.tone}>{alert.message}</Alert> : null}
      <FileList
        downloadingFileId={downloadMutation.isPending ? downloadMutation.variables?.id : undefined}
        files={files}
        isError={filesQuery.isError}
        isLoading={filesQuery.isLoading}
        onDelete={setDeleteFile}
        onDownload={handleDownload}
        onPreview={setPreviewFile}
        onRetry={() => filesQuery.refetch()}
      />
      <FilePreviewDialog file={previewFile} onClose={() => setPreviewFile(null)} />
      <DeleteFileDialog file={deleteFile} onClose={() => setDeleteFile(null)} />
    </section>
  );
}
