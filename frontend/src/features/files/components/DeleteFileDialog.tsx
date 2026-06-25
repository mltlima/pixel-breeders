import { useEffect, useState } from "react";

import { Alert } from "../../../shared/ui/Alert";
import { Button } from "../../../shared/ui/Button";
import { Dialog } from "../../../shared/ui/Dialog";
import { getFileErrorMessage } from "../errors";
import { useDeleteFileMutation } from "../hooks";
import type { FileAssetMetadata } from "../types";

type DeleteFileDialogProps = {
  file: FileAssetMetadata | null;
  onClose: () => void;
};

export function DeleteFileDialog({ file, onClose }: DeleteFileDialogProps) {
  const [error, setError] = useState<string | null>(null);
  const deleteMutation = useDeleteFileMutation();

  useEffect(() => {
    setError(null);
  }, [file]);

  function handleDelete() {
    if (!file) {
      return;
    }

    setError(null);
    deleteMutation.mutate(file.id, {
      onSuccess: onClose,
      onError: (mutationError) => {
        setError(getFileErrorMessage(mutationError));
      }
    });
  }

  return (
    <Dialog
      description="This removes the file from your list."
      isOpen={Boolean(file)}
      onClose={deleteMutation.isPending ? () => undefined : onClose}
      title="Delete file"
    >
      <div className="delete-dialog-body">
        {error ? <Alert tone="error">{error}</Alert> : null}
        <p>
          Delete <strong>{file?.original_filename}</strong>? This action cannot be
          undone from the dashboard.
        </p>
        <div className="dialog-actions">
          <Button disabled={deleteMutation.isPending} onClick={onClose} variant="secondary">
            Cancel
          </Button>
          <Button isLoading={deleteMutation.isPending} onClick={handleDelete} variant="ghost">
            Delete
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
