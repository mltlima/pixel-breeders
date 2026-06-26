import { Download, Eye, Link2, Trash2 } from "lucide-react";

import { Button } from "../../../shared/ui/Button";
import type { FileAssetMetadata } from "../types";

type FileActionsProps = {
  copyingLinkFileId?: string;
  downloadingFileId?: string;
  file: FileAssetMetadata;
  onCopyLink: (file: FileAssetMetadata) => void;
  onDelete: (file: FileAssetMetadata) => void;
  onDownload: (file: FileAssetMetadata) => void;
  onPreview: (file: FileAssetMetadata) => void;
};

export function FileActions({
  copyingLinkFileId,
  downloadingFileId,
  file,
  onCopyLink,
  onDelete,
  onDownload,
  onPreview
}: FileActionsProps) {
  const isCopyingLink = copyingLinkFileId === file.id;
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
      <Button
        aria-label={`Copy temporary link for ${file.original_filename}`}
        icon={<Link2 size={16} />}
        isLoading={isCopyingLink}
        onClick={() => onCopyLink(file)}
        variant="secondary"
      >
        Link
      </Button>
      <Button icon={<Trash2 size={16} />} onClick={() => onDelete(file)} variant="ghost">
        Delete
      </Button>
    </div>
  );
}
