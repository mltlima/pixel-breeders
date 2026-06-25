import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  authKeys,
  getMe,
  login,
  logout,
  registerAccount
} from "./api";
import type { LoginPayload, RegisterPayload, User } from "./types";

export function useMeQuery() {
  return useQuery({
    queryKey: authKeys.me,
    queryFn: getMe,
    staleTime: 30_000
  });
}

export function useLoginMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: LoginPayload) => login(payload),
    onSuccess: (user: User) => {
      queryClient.setQueryData(authKeys.me, user);
    }
  });
}

export function useRegisterMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: RegisterPayload) => registerAccount(payload),
    onSuccess: (user: User) => {
      queryClient.setQueryData(authKeys.me, user);
    }
  });
}

export function useLogoutMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: logout,
    onSettled: () => {
      queryClient.setQueryData(authKeys.me, null);
      queryClient.invalidateQueries({ queryKey: authKeys.me });
    }
  });
}
