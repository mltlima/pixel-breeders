export const MAX_UPLOAD_SIZE_BYTES = 10 * 1024 * 1024;
export const MAX_UPLOAD_SIZE_LABEL = "10MB";

export const ALLOWED_EXTENSIONS = [".png", ".jpg", ".pdf", ".txt"] as const;
export const ALLOWED_MIME_TYPES = [
  "image/png",
  "image/jpeg",
  "application/pdf",
  "text/plain"
] as const;

export const ACCEPTED_FILE_TYPES = ".png,.jpg,.pdf,.txt";
