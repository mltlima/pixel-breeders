import { RouterProvider } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { createTestRouter } from "../../app/router";
import { renderWithProviders } from "../../test/renderWithProviders";
import type { User } from "./types";

vi.mock("./api", () => ({
  authKeys: {
    me: ["auth", "me"]
  },
  getMe: vi.fn(),
  login: vi.fn(),
  logout: vi.fn(),
  registerAccount: vi.fn()
}));

vi.mock("../files/api", () => ({
  deleteFile: vi.fn(),
  downloadFile: vi.fn(),
  filesKeys: {
    all: ["files"],
    detail: (id: string) => ["files", "detail", id],
    preview: (id: string) => ["files", "preview", id]
  },
  getFileDetail: vi.fn(),
  getFilePreview: vi.fn(),
  listFiles: vi.fn().mockResolvedValue([]),
  uploadFile: vi.fn()
}));

const authApi = await import("./api");

const testUser: User = {
  id: 1,
  email: "person@example.com"
};

function renderRoute(path: string) {
  const router = createTestRouter([path]);
  return renderWithProviders(
    <RouterProvider future={{ v7_startTransition: true }} router={router} />
  );
}

function apiError(data: unknown, status = 400) {
  return {
    response: {
      status,
      data
    }
  };
}

afterEach(() => {
  vi.clearAllMocks();
});

describe("auth routing flow", () => {
  it("redirects anonymous users from /files to /login", async () => {
    vi.mocked(authApi.getMe).mockResolvedValue(null);

    renderRoute("/files");

    expect(await screen.findByRole("heading", { name: "Welcome back" })).toBeInTheDocument();
  });

  it("redirects authenticated users away from /login", async () => {
    vi.mocked(authApi.getMe).mockResolvedValue(testUser);

    renderRoute("/login");

    expect(await screen.findByRole("heading", { name: "My Files" })).toBeInTheDocument();
    expect(screen.getByText("person@example.com")).toBeInTheDocument();
  });

  it("logs in and navigates to /files", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.getMe).mockResolvedValue(null);
    vi.mocked(authApi.login).mockResolvedValue(testUser);

    renderRoute("/login");

    await user.type(await screen.findByLabelText("Email"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "strong-passphrase-123");
    await user.click(screen.getByRole("button", { name: "Sign In" }));

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith({
        email: "person@example.com",
        password: "strong-passphrase-123"
      });
    });
    expect(await screen.findByRole("heading", { name: "My Files" })).toBeInTheDocument();
  });

  it("shows a server error after failed login", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.getMe).mockResolvedValue(null);
    vi.mocked(authApi.login).mockRejectedValue(
      apiError({ detail: "Invalid email or password." })
    );

    renderRoute("/login");

    await user.type(await screen.findByLabelText("Email"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong-password");
    await user.click(screen.getByRole("button", { name: "Sign In" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Invalid email or password."
    );
  });

  it("registers and navigates to /files", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.getMe).mockResolvedValue(null);
    vi.mocked(authApi.registerAccount).mockResolvedValue(testUser);

    renderRoute("/register");

    await user.type(await screen.findByLabelText("Email"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "strong-passphrase-123");
    await user.type(
      screen.getByLabelText("Confirm Password"),
      "strong-passphrase-123"
    );
    await user.click(screen.getByRole("button", { name: "Register" }));

    await waitFor(() => {
      expect(authApi.registerAccount).toHaveBeenCalledWith({
        email: "person@example.com",
        password: "strong-passphrase-123"
      });
    });
    expect(await screen.findByRole("heading", { name: "My Files" })).toBeInTheDocument();
  });

  it("maps duplicate email register errors to the email field", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.getMe).mockResolvedValue(null);
    vi.mocked(authApi.registerAccount).mockRejectedValue(
      apiError({ errors: { email: ["A user with this email already exists."] } })
    );

    renderRoute("/register");

    await user.type(await screen.findByLabelText("Email"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "strong-passphrase-123");
    await user.type(
      screen.getByLabelText("Confirm Password"),
      "strong-passphrase-123"
    );
    await user.click(screen.getByRole("button", { name: "Register" }));

    expect(
      await screen.findByText("A user with this email already exists.")
    ).toBeInTheDocument();
  });

  it("logs out and returns to /login", async () => {
    const user = userEvent.setup();
    vi.mocked(authApi.getMe).mockResolvedValueOnce(testUser).mockResolvedValue(null);
    vi.mocked(authApi.logout).mockResolvedValue(undefined);

    renderRoute("/files");

    await user.click(await screen.findByRole("button", { name: "Logout" }));

    await waitFor(() => {
      expect(authApi.logout).toHaveBeenCalled();
    });
    expect(await screen.findByRole("heading", { name: "Welcome back" })).toBeInTheDocument();
  });
});
