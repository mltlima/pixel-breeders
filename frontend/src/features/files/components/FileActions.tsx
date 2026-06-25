import { Download, Eye, Trash2 } from "lucide-react";

import { Button } from "../../../shared/ui/Button";
import type { FileAssetMetadata } from "../types";

type FileActionsProps = {
  downloadingFileId?: string;
  file: FileAssetMetadata;
  onDelete: (file: FileAssetMetadata) => void;
  onDownload: (file: FileAssetMetadata) => void;
  onPreview: (file: FileAssetMetadata) => void;
};

export function FileActions({
  downloadingFileId,
  file,
  onDelete,
  onDownload,
  onPreview
}: FileActionsProps) {
  const isDownloading = downloadingFileId === file.id;

  return (
    <div className="file-actions">
      <Button icon={<Eye size={16} />} onClick={() => onPreview(file)} variant="secondary">
        Preview
      </Button>
      <Button
        icon={<Download size={16} />}
        isLoading={isDownloading}
        onClick={() => onDownload(file)}
        variant="secondary"
      >
        Download
      </Button>
      <Button icon={<Trash2 size={16} />} onClick={() => onDelete(file)} variant="ghost">
        Delete
      </Button>
    </div>
  );
}
