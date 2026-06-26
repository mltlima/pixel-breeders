import { RefreshCcw } from "lucide-react";

import { Button } from "../../../shared/ui/Button";
import { Card } from "../../../shared/ui/Card";
import { formatBytes, formatDate, formatFileType } from "../../../shared/utils/formatters";
import type { FileAssetMetadata } from "../types";
import { FileActions } from "./FileActions";
import { FileIcon } from "./FileIcon";

type FileListProps = {
  copyingLinkFileId?: string;
  downloadingFileId?: string;
  files: FileAssetMetadata[];
  isError: boolean;
  isLoading: boolean;
  onCopyLink: (file: FileAssetMetadata) => void;
  onDelete: (file: FileAssetMetadata) => void;
  onDownload: (file: FileAssetMetadata) => void;
  onPreview: (file: FileAssetMetadata) => void;
  onRetry: () => void;
};

export function FileList({
  copyingLinkFileId,
  downloadingFileId,
  files,
  isError,
  isLoading,
  onCopyLink,
  onDelete,
  onDownload,
  onPreview,
  onRetry
}: FileListProps) {
  if (isLoading) {
    return (
      <Card className="files-table-card">
        <div className="table-state" aria-label="Loading files">
          <span className="skeleton skeleton-title" />
          <span className="skeleton skeleton-row" />
          <span className="skeleton skeleton-row" />
          <span className="skeleton skeleton-row" />
        </div>
      </Card>
    );
  }

  if (isError) {
    return (
      <Card className="files-table-card">
        <div className="table-state">
          <h2>Files could not be loaded</h2>
          <p>Refresh the list and try again.</p>
          <Button icon={<RefreshCcw size={16} />} onClick={onRetry} variant="secondary">
            Retry
          </Button>
        </div>
      </Card>
    );
  }

  if (files.length === 0) {
    return (
      <Card className="files-table-card">
        <div className="table-state">
          <h2>No files yet</h2>
          <p>Upload your first PNG, JPG, PDF, or TXT file to get started.</p>
        </div>
      </Card>
    );
  }

  return (
    <Card className="files-table-card">
      <div className="table-wrap">
        <table className="files-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Type</th>
              <th>Size</th>
              <th>Uploaded</th>
              <th aria-label="Actions" />
            </tr>
          </thead>
          <tbody>
            {files.map((file) => (
              <tr key={file.id}>
                <td>
                  <div className="file-name-cell">
                    <FileIcon mimeType={file.mime_type} />
                    <span title={file.original_filename}>{file.original_filename}</span>
                  </div>
                </td>
                <td>{formatFileType(file.mime_type)}</td>
                <td>{formatBytes(file.size)}</td>
                <td>{formatDate(file.uploaded_at)}</td>
                <td>
                  <FileActions
                    copyingLinkFileId={copyingLinkFileId}
                    downloadingFileId={downloadingFileId}
                    file={file}
                    onCopyLink={onCopyLink}
                    onDelete={onDelete}
                    onDownload={onDownload}
                    onPreview={onPreview}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
