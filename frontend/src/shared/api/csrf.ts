import axios from "axios";

let csrfRequest: Promise<void> | null = null;

export function getCookie(name: string): string | null {
  if (typeof document === "undefined") {
    return null;
  }

  const cookies = document.cookie ? document.cookie.split("; ") : [];

  for (const cookie of cookies) {
    const [rawName, ...rawValue] = cookie.split("=");

    if (decodeURIComponent(rawName) === name) {
      return decodeURIComponent(rawValue.join("="));
    }
  }

  return null;
}

export async function ensureCsrfToken(apiBaseUrl: string): Promise<string | null> {
  const existingToken = getCookie("csrftoken");

  if (existingToken) {
    return existingToken;
  }

  if (!csrfRequest) {
    csrfRequest = axios
      .get(`${apiBaseUrl}/auth/csrf/`, {
        withCredentials: true
      })
      .then(() => undefined)
      .finally(() => {
        csrfRequest = null;
      });
  }

  await csrfRequest;
  return getCookie("csrftoken");
}
