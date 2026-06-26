import { useState } from "react";

import { Alert } from "../../../shared/ui/Alert";
import { getFileErrorMessage } from "../errors";
import {
  useCreateExpiringDownloadLinkMutation,
  useDownloadFileMutation,
  useFilesQuery
} from "../hooks";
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
  const createLinkMutation = useCreateExpiringDownloadLinkMutation();
  const [previewFile, setPreviewFile] = useState<FileAssetMetadata | null>(null);
  const [deleteFile, setDeleteFile] = useState<FileAssetMetadata | null>(null);
  const [copyingLinkFileId, setCopyingLinkFileId] = useState<string | undefined>();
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

  async function handleCopyLink(file: FileAssetMetadata) {
    setAlert(null);
    setCopyingLinkFileId(file.id);

    try {
      const temporaryLink = await createLinkMutation.mutateAsync(file.id);

      try {
        if (!navigator.clipboard?.writeText) {
          throw new Error("Clipboard unavailable");
        }

        await navigator.clipboard.writeText(temporaryLink.url);
      } catch {
        setAlert({
          message: "Temporary link was created, but it could not be copied. Please try again.",
          tone: "error"
        });
        return;
      }

      setAlert({
        message: `Temporary authenticated link copied. It expires in ${formatExpiry(
          temporaryLink.expires_in_seconds
        )}.`,
        tone: "success"
      });
    } catch (error) {
      setAlert({
        message: getFileErrorMessage(error),
        tone: "error"
      });
    } finally {
      setCopyingLinkFileId(undefined);
    }
  }

  return (
    <section className="files-dashboard" aria-label="File dashboard">
      <FileUploadPanel />
      {alert ? <Alert tone={alert.tone}>{alert.message}</Alert> : null}
      <FileList
        copyingLinkFileId={copyingLinkFileId}
        downloadingFileId={downloadMutation.isPending ? downloadMutation.variables?.id : undefined}
        files={files}
        isError={filesQuery.isError}
        isLoading={filesQuery.isLoading}
        onCopyLink={handleCopyLink}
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

function formatExpiry(seconds: number) {
  const minutes = Math.ceil(seconds / 60);

  if (minutes <= 1) {
    return "1 minute";
  }

  return `${minutes} minutes`;
}
