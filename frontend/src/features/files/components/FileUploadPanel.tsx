import { CloudUpload, Upload } from "lucide-react";
import { useRef, useState, type ChangeEvent, type DragEvent } from "react";

import { normalizeApiError } from "../../../shared/api/errors";
import { Alert } from "../../../shared/ui/Alert";
import { Button } from "../../../shared/ui/Button";
import { Card } from "../../../shared/ui/Card";
import { Progress } from "../../../shared/ui/Progress";
import { ACCEPTED_FILE_TYPES, MAX_UPLOAD_SIZE_LABEL } from "../constants";
import { useUploadFileMutation } from "../hooks";
import { validateSelectedFile } from "../validation";

type UploadAlert = {
  message: string;
  tone: "error" | "success";
};

export function FileUploadPanel() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const [alert, setAlert] = useState<UploadAlert | null>(null);
  const uploadMutation = useUploadFileMutation(setProgress);

  function resetInput() {
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  function uploadSelectedFile(file: File | undefined) {
    if (!file) {
      return;
    }

    const validationError = validateSelectedFile(file);

    if (validationError) {
      setAlert({ message: validationError, tone: "error" });
      resetInput();
      return;
    }

    setAlert(null);
    setProgress(0);
    uploadMutation.mutate(file, {
      onSuccess: () => {
        setProgress(100);
        setAlert({
          message: `${file.name} uploaded successfully.`,
          tone: "success"
        });
        resetInput();
      },
      onError: (error) => {
        const apiError = normalizeApiError(error);
        setAlert({
          message: apiError.fieldErrors.file ?? apiError.message,
          tone: "error"
        });
        resetInput();
      }
    });
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    uploadSelectedFile(event.target.files?.[0]);
  }

  function handleDragOver(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(false);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(false);
    uploadSelectedFile(event.dataTransfer.files[0]);
  }

  return (
    <Card className={`upload-panel ${isDragging ? "upload-panel-active" : ""}`}>
      <div
        aria-label="File upload dropzone"
        className="upload-dropzone"
        onDragLeave={handleDragLeave}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
      >
        <div className="upload-icon" aria-hidden="true">
          <CloudUpload size={28} />
        </div>
        <div className="upload-copy">
          <h2>Upload your files</h2>
          <p>Drag and drop a PNG, JPG, PDF, or TXT file here.</p>
          <span>Maximum size: {MAX_UPLOAD_SIZE_LABEL}</span>
        </div>
        <div className="upload-controls">
          <input
            accept={ACCEPTED_FILE_TYPES}
            aria-label="Choose file to upload"
            className="sr-only"
            disabled={uploadMutation.isPending}
            onChange={handleFileChange}
            ref={inputRef}
            type="file"
          />
          <Button
            icon={<Upload size={17} />}
            isLoading={uploadMutation.isPending}
            onClick={() => inputRef.current?.click()}
            variant="secondary"
          >
            Choose File
          </Button>
        </div>
      </div>
      {uploadMutation.isPending ? (
        <div className="upload-progress">
          <Progress label="Upload progress" value={progress} />
          <span>{progress}%</span>
        </div>
      ) : null}
      {alert ? <Alert tone={alert.tone}>{alert.message}</Alert> : null}
    </Card>
  );
}
