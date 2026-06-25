import { apiClient } from "../../shared/api/client";
import type { LoginPayload, RegisterPayload, User } from "./types";

export const authKeys = {
  me: ["auth", "me"] as const
};

export async function getCsrf(): Promise<{ csrfToken: string }> {
  const response = await apiClient.get<{ csrfToken: string }>("/auth/csrf/");
  return response.data;
}

export async function getMe(): Promise<User | null> {
  try {
    const response = await apiClient.get<User>("/auth/me/");
    return response.data;
  } catch (error) {
    const status = (error as { response?: { status?: number } }).response?.status;

    if (status === 401) {
      return null;
    }

    throw error;
  }
}

export async function login(payload: LoginPayload): Promise<User> {
  const response = await apiClient.post<User>("/auth/login/", payload);
  return response.data;
}

export async function registerAccount(payload: RegisterPayload): Promise<User> {
  const response = await apiClient.post<User>("/auth/register/", payload);
  return response.data;
}

export async function logout(): Promise<void> {
  await apiClient.post("/auth/logout/");
}
