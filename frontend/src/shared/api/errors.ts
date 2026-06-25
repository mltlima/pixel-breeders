type ErrorMap = Record<string, unknown>;

export type NormalizedApiError = {
  message: string;
  fieldErrors: Record<string, string>;
};

function isObject(value: unknown): value is ErrorMap {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function firstMessage(value: unknown): string | null {
  if (typeof value === "string") {
    return value;
  }

  if (Array.isArray(value)) {
    return value.map(firstMessage).filter(Boolean).join(" ");
  }

  if (isObject(value)) {
    return Object.values(value).map(firstMessage).filter(Boolean).join(" ");
  }

  return null;
}

export function normalizeApiError(error: unknown): NormalizedApiError {
  const responseData = isObject(error)
    ? (error.response as { data?: unknown } | undefined)?.data
    : undefined;

  if (isObject(responseData)) {
    const detail = firstMessage(responseData.detail);
    const rawErrors = responseData.errors;
    const fieldErrors: Record<string, string> = {};

    if (isObject(rawErrors)) {
      for (const [field, value] of Object.entries(rawErrors)) {
        const message = firstMessage(value);

        if (message) {
          fieldErrors[field] = message;
        }
      }
    }

    return {
      message:
        detail ??
        fieldErrors.non_field_errors ??
        "Please review the highlighted fields.",
      fieldErrors
    };
  }

  return {
    message: "Something went wrong. Please try again.",
    fieldErrors: {}
  };
}
