import {
  ALLOWED_EXTENSIONS,
  ALLOWED_MIME_TYPES,
  MAX_UPLOAD_SIZE_BYTES,
  MAX_UPLOAD_SIZE_LABEL
} from "./constants";

function extensionFor(filename: string): string {
  const dotIndex = filename.lastIndexOf(".");

  if (dotIndex === -1) {
    return "";
  }

  return filename.slice(dotIndex).toLowerCase();
}

export function validateSelectedFile(file: File): string | null {
  const extension = extensionFor(file.name);

  if (!ALLOWED_EXTENSIONS.includes(extension as (typeof ALLOWED_EXTENSIONS)[number])) {
    return "Only PNG, JPG, PDF, and TXT files are allowed.";
  }

  if (!ALLOWED_MIME_TYPES.includes(file.type as (typeof ALLOWED_MIME_TYPES)[number])) {
    return "Selected file type is not allowed.";
  }

  if (file.size === 0) {
    return "Selected file cannot be empty.";
  }

  if (file.size > MAX_UPLOAD_SIZE_BYTES) {
    return `Selected file cannot exceed ${MAX_UPLOAD_SIZE_LABEL}.`;
  }

  return null;
}
