import { useEffect, useState } from "react";

import { Alert } from "../../../shared/ui/Alert";
import { Dialog } from "../../../shared/ui/Dialog";
import { Spinner } from "../../../shared/ui/Spinner";
import { formatBytes, formatDate, formatFileType } from "../../../shared/utils/formatters";
import { getFileErrorMessage } from "../errors";
import { useFileDetailQuery, useFilePreviewQuery } from "../hooks";
import type { FileAssetMetadata } from "../types";

type FilePreviewDialogProps = {
  file: FileAssetMetadata | null;
  onClose: () => void;
};

export function FilePreviewDialog({ file, onClose }: FilePreviewDialogProps) {
  const fileId = file?.id ?? null;
  const detailQuery = useFileDetailQuery(fileId);
  const previewQuery = useFilePreviewQuery(fileId);
  const [objectUrl, setObjectUrl] = useState<string | null>(null);
  const [textPreview, setTextPreview] = useState<string | null>(null);

  useEffect(() => {
    const blob = previewQuery.data;

    setObjectUrl(null);
    setTextPreview(null);

    if (!blob || !file) {
      return undefined;
    }

    let isActive = true;
    let nextObjectUrl: string | null = null;

    if (file.mime_type === "text/plain") {
      readBlobText(blob).then((text) => {
        if (isActive) {
          setTextPreview(text);
        }
      });
    } else {
      nextObjectUrl = URL.createObjectURL(blob);
      setObjectUrl(nextObjectUrl);
    }

    return () => {
      isActive = false;

      if (nextObjectUrl && typeof URL.revokeObjectURL === "function") {
        URL.revokeObjectURL(nextObjectUrl);
      }
    };
  }, [file, previewQuery.data]);

  const detail = detailQuery.data ?? file;
  const isLoading = detailQuery.isLoading || previewQuery.isLoading;
  const error = detailQuery.error ?? previewQuery.error;

  return (
    <Dialog
      description={file ? `${formatFileType(file.mime_type)} preview and metadata` : undefined}
      isOpen={Boolean(file)}
      onClose={onClose}
      title={file?.original_filename ?? "File preview"}
    >
      <div className="preview-dialog-body">
        {error ? <Alert tone="error">{getFileErrorMessage(error)}</Alert> : null}
        {detail ? (
          <dl className="file-metadata">
            <div>
              <dt>Type</dt>
              <dd>{formatFileType(detail.mime_type)}</dd>
            </div>
            <div>
              <dt>Size</dt>
              <dd>{formatBytes(detail.size)}</dd>
            </div>
            <div>
              <dt>Uploaded</dt>
              <dd>{formatDate(detail.uploaded_at)}</dd>
            </div>
            <div>
              <dt>Version</dt>
              <dd>v{detail.current_version_number}</dd>
            </div>
          </dl>
        ) : null}
        <div className="preview-surface">
          {isLoading ? (
            <div className="preview-loading">
              <Spinner />
              <span>Loading preview...</span>
            </div>
          ) : null}
          {!isLoading && file?.mime_type.startsWith("image/") && objectUrl ? (
            <img alt={file.original_filename} src={objectUrl} />
          ) : null}
          {!isLoading && file?.mime_type === "application/pdf" && objectUrl ? (
            <iframe src={objectUrl} title={file.original_filename} />
          ) : null}
          {!isLoading && file?.mime_type === "text/plain" && textPreview !== null ? (
            <pre>{textPreview}</pre>
          ) : null}
        </div>
      </div>
    </Dialog>
  );
}

function readBlobText(blob: Blob): Promise<string> {
  if (typeof blob.text === "function") {
    return blob.text();
  }

  return new Promise((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = () => resolve(String(reader.result ?? ""));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(blob);
  });
}
