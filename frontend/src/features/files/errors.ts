import { normalizeApiError } from "../../shared/api/errors";

export function getStatusCode(error: unknown): number | undefined {
  return (error as { response?: { status?: number } }).response?.status;
}

export function getFileErrorMessage(error: unknown): string {
  const status = getStatusCode(error);

  if (status === 401) {
    return "Your session expired. Please sign in again.";
  }

  if (status === 404) {
    return "File not found or no longer available.";
  }

  if (status === 415) {
    return "Preview is not supported for this file type.";
  }

  if (status === 503) {
    return "File storage is temporarily unavailable.";
  }

  return normalizeApiError(error).message;
}
